import uuid
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import Response

from app.core.deps import CurrentUser, DbSession
from app.core.url_safety import URLSafetyError
from app.models.scan import Scan, ScanStatus
from app.schemas.scan import (
    DashboardStats,
    ScanComparisonResponse,
    ScanCreateRequest,
    ScanCreateResponse,
    ScanDetail,
    ScanListResponse,
    ScanSummary,
    ViolationPublic,
)
from app.services import scan_service
from app.services.reports import build_scan_pdf

router = APIRouter()


def _scan_summary(scan: Scan, violation_count: int | None = None) -> ScanSummary:
    vcount = violation_count
    if vcount is None:
        try:
            vcount = len(scan.violations)
        except Exception:
            vcount = None
        if scan.status != ScanStatus.COMPLETED and vcount == 0:
            vcount = None if scan.status != ScanStatus.COMPLETED else 0
    if scan.status == ScanStatus.COMPLETED and vcount is None:
        vcount = 0
    return ScanSummary(
        id=scan.id,
        target_url=scan.target_url,
        status=scan.status,
        started_at=scan.started_at,
        completed_at=scan.completed_at,
        scanner_version=scan.scanner_version,
        error_message=scan.error_message,
        passes_count=scan.passes_count,
        incomplete_count=scan.incomplete_count,
        inapplicable_count=scan.inapplicable_count,
        violation_count=vcount,
    )


@router.post("", response_model=ScanCreateResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_scan(body: ScanCreateRequest, db: DbSession, user: CurrentUser) -> ScanCreateResponse:
    try:
        scan = await scan_service.create_scan(db, user, body.url)
    except URLSafetyError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)) from exc

    return ScanCreateResponse(scan=_scan_summary(scan, violation_count=None))


@router.get("", response_model=ScanListResponse)
async def list_scans(
    db: DbSession,
    user: CurrentUser,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    status_filter: Optional[ScanStatus] = Query(None, alias="status"),
    q: Optional[str] = Query(None, max_length=200),
) -> ScanListResponse:
    scans, total = await scan_service.list_user_scans(
        db,
        user.id,
        limit=limit,
        offset=offset,
        status=status_filter,
        q=q,
    )
    return ScanListResponse(
        items=[_scan_summary(scan, violation_count=len(scan.violations)) for scan in scans],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/stats", response_model=DashboardStats)
async def scan_stats(db: DbSession, user: CurrentUser) -> DashboardStats:
    raw = await scan_service.dashboard_stats(db, user.id)
    latest = raw["latest"]
    recent = raw["recent"]
    return DashboardStats(
        total_scans=raw["total_scans"],
        distinct_urls=raw["distinct_urls"],
        total_violations=raw["total_violations"],
        passes_count=raw["passes_count"],
        automated_pass_ratio=raw["automated_pass_ratio"],
        by_status=raw["by_status"],
        impacts=raw["impacts"],
        latest=_scan_summary(latest, violation_count=len(latest.violations)) if latest else None,
        recent=[_scan_summary(s, violation_count=len(s.violations)) for s in recent],
    )


@router.get("/compare", response_model=ScanComparisonResponse)
async def compare_scans(
    db: DbSession,
    user: CurrentUser,
    baseline_id: uuid.UUID,
    current_id: uuid.UUID,
) -> ScanComparisonResponse:
    try:
        baseline, current, payload = await scan_service.compare_user_scans(
            db, user.id, baseline_id, current_id
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return ScanComparisonResponse(
        baseline=_scan_summary(baseline, violation_count=len(baseline.violations)),
        current=_scan_summary(current, violation_count=len(current.violations)),
        **payload,
    )


@router.get("/{scan_id}", response_model=ScanDetail)
async def get_scan(scan_id: uuid.UUID, db: DbSession, user: CurrentUser) -> ScanDetail:
    scan = await scan_service.get_user_scan(db, user.id, scan_id)
    if scan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found")

    violations = [ViolationPublic.model_validate(v) for v in scan.violations]
    summary = _scan_summary(scan, violation_count=len(violations))
    return ScanDetail(**summary.model_dump(), violations=violations)


@router.post("/{scan_id}/rescan", response_model=ScanCreateResponse, status_code=status.HTTP_202_ACCEPTED)
async def rescan(scan_id: uuid.UUID, db: DbSession, user: CurrentUser) -> ScanCreateResponse:
    try:
        scan = await scan_service.rescan(db, user, scan_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except URLSafetyError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)) from exc
    return ScanCreateResponse(scan=_scan_summary(scan, violation_count=None), message="Rescan queued")


@router.get("/{scan_id}/report.pdf")
async def scan_report_pdf(scan_id: uuid.UUID, db: DbSession, user: CurrentUser) -> Response:
    scan = await scan_service.get_user_scan(db, user.id, scan_id)
    if scan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found")
    if scan.status != ScanStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="PDF reports are available only for completed scans",
        )
    pdf = build_scan_pdf(scan)
    filename = f"accessbridge-{scan.id}.pdf"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )