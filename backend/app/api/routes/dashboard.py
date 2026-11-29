from fastapi import APIRouter

from app.api.routes.scans import _scan_summary
from app.core.deps import CurrentUser, DbSession
from app.schemas.scan import DashboardStats
from app.services import scan_service

router = APIRouter()


@router.get("", response_model=DashboardStats)
async def dashboard(db: DbSession, user: CurrentUser) -> DashboardStats:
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