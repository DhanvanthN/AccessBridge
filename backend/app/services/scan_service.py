from __future__ import annotations

import uuid
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.core.url_safety import URLSafetyError, normalize_scan_url
from app.models.scan import Scan, ScanStatus
from app.models.user import User
from app.models.violation import Violation
from app.scanner.worker import get_scan_worker_pool
from app.services.comparison import compare_scans


async def create_scan(
    session: AsyncSession,
    user: User,
    raw_url: str,
    *,
    parent_scan_id: uuid.UUID | None = None,
) -> Scan:
    try:
        validated = normalize_scan_url(raw_url)
    except URLSafetyError:
        raise

    pool = get_scan_worker_pool()
    settings = get_settings()
    active = await pool.count_active_for_user(session, user.id)
    if active >= settings.max_concurrent_scans_per_user:
        raise ValueError("Concurrent scan limit reached for this account")
    pending_global = await pool.count_pending_global(session)
    if pending_global >= settings.max_pending_scans_global:
        raise ValueError("The scan queue is at capacity. Try again later.")

    scan = Scan(
        user_id=user.id,
        target_url=validated.normalized,
        status=ScanStatus.PENDING,
        parent_scan_id=parent_scan_id,
    )
    session.add(scan)
    await session.flush()
    await session.refresh(scan)
    try:
        await pool.enqueue(scan.id, user.id)
    except RuntimeError as exc:
        await session.delete(scan)
        await session.commit()
        raise ValueError(str(exc)) from exc
    await session.commit()
    return scan


async def rescan(session: AsyncSession, user: User, scan_id: uuid.UUID) -> Scan:
    original = await get_user_scan(session, user.id, scan_id)
    if original is None:
        raise LookupError("Scan not found")
    return await create_scan(session, user, original.target_url, parent_scan_id=original.id)


async def get_user_scan(session: AsyncSession, user_id: uuid.UUID, scan_id: uuid.UUID) -> Scan | None:
    result = await session.execute(
        select(Scan)
        .options(selectinload(Scan.violations).selectinload(Violation.nodes))
        .where(Scan.id == scan_id, Scan.user_id == user_id)
    )
    return result.scalar_one_or_none()


def _list_query(
    user_id: uuid.UUID,
    *,
    status: ScanStatus | None,
    q: str | None,
) -> Select:
    stmt: Select = select(Scan).where(Scan.user_id == user_id)
    if status is not None:
        stmt = stmt.where(Scan.status == status)
    if q:
        stmt = stmt.where(Scan.target_url.ilike(f"%{q}%"))
    return stmt


async def list_user_scans(
    session: AsyncSession,
    user_id: uuid.UUID,
    *,
    limit: int = 20,
    offset: int = 0,
    status: ScanStatus | None = None,
    q: str | None = None,
) -> tuple[list[Scan], int]:
    limit = min(max(limit, 1), 100)
    offset = max(offset, 0)
    filters = _list_query(user_id, status=status, q=q)
    total = int((await session.execute(select(func.count()).select_from(filters.subquery()))).scalar_one())
    result = await session.execute(
        filters.options(selectinload(Scan.violations)).order_by(Scan.started_at.desc()).limit(limit).offset(offset)
    )
    return list(result.scalars().all()), total


async def compare_user_scans(
    session: AsyncSession,
    user_id: uuid.UUID,
    baseline_id: uuid.UUID,
    current_id: uuid.UUID,
) -> tuple[Scan, Scan, dict]:
    if baseline_id == current_id:
        raise ValueError("Select two different scans")
    baseline = await get_user_scan(session, user_id, baseline_id)
    current = await get_user_scan(session, user_id, current_id)
    if baseline is None or current is None:
        raise LookupError("Scan not found")
    if baseline.status != ScanStatus.COMPLETED or current.status != ScanStatus.COMPLETED:
        raise ValueError("Only completed scans can be compared")
    return baseline, current, compare_scans(baseline, current)


async def dashboard_stats(session: AsyncSession, user_id: uuid.UUID) -> dict:
    total_scans = int(
        (await session.execute(select(func.count()).select_from(Scan).where(Scan.user_id == user_id))).scalar_one()
    )
    distinct_urls = int(
        (
            await session.execute(
                select(func.count(func.distinct(Scan.target_url))).where(Scan.user_id == user_id)
            )
        ).scalar_one()
    )

    status_rows = (
        await session.execute(
            select(Scan.status, func.count()).where(Scan.user_id == user_id).group_by(Scan.status)
        )
    ).all()
    by_status = {str(row[0].value if hasattr(row[0], "value") else row[0]): int(row[1]) for row in status_rows}

    total_violations = int(
        (
            await session.execute(
                select(func.count())
                .select_from(Violation)
                .join(Scan, Scan.id == Violation.scan_id)
                .where(Scan.user_id == user_id, Scan.status == ScanStatus.COMPLETED)
            )
        ).scalar_one()
    )

    impact_rows = (
        await session.execute(
            select(Violation.impact, func.count())
            .join(Scan, Scan.id == Violation.scan_id)
            .where(Scan.user_id == user_id, Scan.status == ScanStatus.COMPLETED)
            .group_by(Violation.impact)
        )
    ).all()
    impacts = {str(row[0]).lower(): int(row[1]) for row in impact_rows}

    pass_row = (
        await session.execute(
            select(func.coalesce(func.sum(Scan.passes_count), 0)).where(
                Scan.user_id == user_id, Scan.status == ScanStatus.COMPLETED
            )
        )
    ).scalar_one()
    passes = int(pass_row)
    denom = passes + total_violations
    pass_ratio = round(100 * passes / denom) if denom else None

    recent_result = await session.execute(
        select(Scan)
        .options(selectinload(Scan.violations))
        .where(Scan.user_id == user_id)
        .order_by(Scan.started_at.desc())
        .limit(8)
    )
    recent = list(recent_result.scalars().all())
    latest = recent[0] if recent else None

    return {
        "total_scans": total_scans,
        "distinct_urls": distinct_urls,
        "total_violations": total_violations,
        "passes_count": passes,
        "automated_pass_ratio": pass_ratio,
        "by_status": {
            "pending": by_status.get("pending", 0),
            "running": by_status.get("running", 0),
            "completed": by_status.get("completed", 0),
            "failed": by_status.get("failed", 0),
        },
        "impacts": {
            "critical": impacts.get("critical", 0),
            "serious": impacts.get("serious", 0),
            "moderate": impacts.get("moderate", 0),
            "minor": impacts.get("minor", 0),
        },
        "latest": latest,
        "recent": recent,
    }