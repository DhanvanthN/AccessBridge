"""Structured scan results (not ORM models)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ViolationNodeResult(BaseModel):
    html: str
    target_selector: str
    failure_summary: str
    remediation_guidance: str


class ViolationResult(BaseModel):
    rule_id: str
    impact: str
    description: str
    help: str
    help_url: str
    wcag_tags: list[str] = Field(default_factory=list)
    affected_node_count: int
    nodes: list[ViolationNodeResult] = Field(default_factory=list)


class AccessibilityScanResult(BaseModel):
    status: Literal["completed", "failed"]
    target_url: str
    final_url: str | None = None
    scanner_version: str
    violation_count: int = 0
    violations: list[ViolationResult] = Field(default_factory=list)
    passes_count: int = 0
    incomplete_count: int = 0
    inapplicable_count: int = 0
    error_message: str | None = None
    raw_summary: dict[str, Any] | None = None