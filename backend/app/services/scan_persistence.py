from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.scan import Scan
from app.models.violation import Violation, ViolationNode
from app.scanner.models import AccessibilityScanResult


async def persist_scan_result(
    session: AsyncSession,
    scan: Scan,
    result: AccessibilityScanResult,
) -> None:
    scan.passes_count = result.passes_count
    scan.incomplete_count = result.incomplete_count
    scan.inapplicable_count = result.inapplicable_count
    scan.scanner_version = result.scanner_version

    for v in result.violations:
        violation = Violation(
            scan_id=scan.id,
            rule_id=v.rule_id,
            impact=v.impact,
            description=v.description,
            help=v.help,
            help_url=v.help_url,
            wcag_tags=v.wcag_tags,
            affected_node_count=v.affected_node_count,
        )
        session.add(violation)
        await session.flush()

        for node in v.nodes:
            session.add(
                ViolationNode(
                    violation_id=violation.id,
                    html=node.html,
                    target_selector=node.target_selector,
                    failure_summary=node.failure_summary,
                    remediation_guidance=node.remediation_guidance,
                )
            )