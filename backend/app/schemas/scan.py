import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict

from app.models.scan import ScanStatus


class ScanCreateRequest(BaseModel):
    url: str = Field(min_length=8, max_length=2048)


class ViolationNodePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    html: str
    target_selector: str
    failure_summary: str
    remediation_guidance: str


class ViolationPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    rule_id: str
    impact: str
    description: str
    help: str
    help_url: str
    wcag_tags: list
    affected_node_count: int
    nodes: list[ViolationNodePublic] = Field(default_factory=list)


class ScanSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    target_url: str
    status: ScanStatus
    started_at: datetime
    completed_at: datetime | None
    scanner_version: str | None
    error_message: str | None
    passes_count: int
    incomplete_count: int
    inapplicable_count: int
    violation_count: int | None = None


class ScanDetail(ScanSummary):
    violations: list[ViolationPublic] = Field(default_factory=list)


class ScanCreateResponse(BaseModel):
    scan: ScanSummary
    message: str = "Scan queued"


class ScanListResponse(BaseModel):
    items: list[ScanSummary]
    total: int
    limit: int
    offset: int


class DashboardStats(BaseModel):
    total_scans: int
    distinct_urls: int
    total_violations: int
    passes_count: int
    automated_pass_ratio: int | None
    by_status: dict[str, int]
    impacts: dict[str, int]
    latest: ScanSummary | None
    recent: list[ScanSummary]


class ComparedRule(BaseModel):
    rule_id: str
    status: Literal["new", "resolved", "persistent"]
    baseline_impact: str | None
    current_impact: str | None
    impact_change: Literal["increased", "decreased", "unchanged", "n/a"]
    baseline_node_count: int
    current_node_count: int
    help: str
    description: str
    wcag_tags: list


class ScanComparisonResponse(BaseModel):
    baseline: ScanSummary
    current: ScanSummary
    same_url: bool
    disclaimer: str
    new_count: int
    resolved_count: int
    persistent_count: int
    severity_changed_count: int
    violation_delta: int
    items: list[ComparedRule]


class ScanEngineResult(BaseModel):
    """Standalone engine JSON shape (POC)."""

    status: Literal["completed", "failed"]
    target_url: str
    final_url: str | None
    scanner_version: str
    violation_count: int
    violations: list[dict]
    passes_count: int
    incomplete_count: int
    inapplicable_count: int
    error_message: str | None = None