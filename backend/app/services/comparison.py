"""Rule-ID comparison of two stored scans. Does not mutate originals."""

from __future__ import annotations

from typing import Literal

from app.models.scan import Scan
from app.models.violation import Violation

IMPACT_RANK = {
    "critical": 4,
    "serious": 3,
    "moderate": 2,
    "minor": 1,
}

COMPARISON_DISCLAIMER = (
    "This comparison only reflects differences between two automated axe-core scans. "
    "A rule that is absent from a later scan is not proof that the underlying issue is "
    "fixed in every context, for every user, or against the full WCAG standard."
)

RuleStatus = Literal["new", "resolved", "persistent"]
ImpactChange = Literal["increased", "decreased", "unchanged", "n/a"]


def _rank(impact: str) -> int:
    return IMPACT_RANK.get((impact or "").lower(), 0)


def _index(violations: list[Violation]) -> dict[str, Violation]:
    indexed: dict[str, Violation] = {}
    for item in violations:
        existing = indexed.get(item.rule_id)
        if existing is None:
            indexed[item.rule_id] = item
            continue
        if item.affected_node_count > existing.affected_node_count:
            indexed[item.rule_id] = item
    return indexed


def impact_change(baseline_impact: str | None, current_impact: str | None) -> ImpactChange:
    if not baseline_impact or not current_impact:
        return "n/a"
    left, right = _rank(baseline_impact), _rank(current_impact)
    if right > left:
        return "increased"
    if right < left:
        return "decreased"
    return "unchanged"


def compare_scans(baseline: Scan, current: Scan) -> dict:
    left = _index(list(baseline.violations))
    right = _index(list(current.violations))
    all_ids = sorted(set(left) | set(right))

    items: list[dict] = []
    new_count = resolved_count = persistent_count = severity_changed = 0

    for rule_id in all_ids:
        b = left.get(rule_id)
        c = right.get(rule_id)
        if b and c:
            status: RuleStatus = "persistent"
            persistent_count += 1
            change = impact_change(b.impact, c.impact)
            if change in {"increased", "decreased"}:
                severity_changed += 1
        elif c and not b:
            status = "new"
            new_count += 1
            change = "n/a"
        else:
            status = "resolved"
            resolved_count += 1
            change = "n/a"

        source = c or b
        assert source is not None
        items.append(
            {
                "rule_id": rule_id,
                "status": status,
                "baseline_impact": b.impact if b else None,
                "current_impact": c.impact if c else None,
                "impact_change": change,
                "baseline_node_count": b.affected_node_count if b else 0,
                "current_node_count": c.affected_node_count if c else 0,
                "help": source.help,
                "description": source.description,
                "wcag_tags": source.wcag_tags or [],
            }
        )

    baseline_n = len(left)
    current_n = len(right)
    return {
        "same_url": baseline.target_url == current.target_url,
        "disclaimer": COMPARISON_DISCLAIMER,
        "new_count": new_count,
        "resolved_count": resolved_count,
        "persistent_count": persistent_count,
        "severity_changed_count": severity_changed,
        "violation_delta": current_n - baseline_n,
        "items": items,
    }