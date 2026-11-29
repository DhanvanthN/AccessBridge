import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.scan import Scan, ScanStatus
from app.models.violation import Violation, ViolationNode


async def add_completed_scan(
    session: AsyncSession,
    user_id: uuid.UUID,
    url: str,
    rules: list[tuple[str, str, int]],
) -> Scan:
    scan = Scan(
        user_id=user_id,
        target_url=url,
        status=ScanStatus.COMPLETED,
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
        scanner_version="axe-core@4.10.2",
        passes_count=4,
        incomplete_count=0,
        inapplicable_count=10,
    )
    session.add(scan)
    await session.flush()
    for rule_id, impact, nodes in rules:
        violation = Violation(
            scan_id=scan.id,
            rule_id=rule_id,
            impact=impact,
            description=f"{rule_id} description",
            help=f"{rule_id} help",
            help_url=f"https://dequeuniversity.com/rules/axe/4.10/{rule_id}",
            wcag_tags=["wcag2a", "wcag111"],
            affected_node_count=nodes,
        )
        session.add(violation)
        await session.flush()
        session.add(
            ViolationNode(
                violation_id=violation.id,
                html=f"<{rule_id}>",
                target_selector=rule_id,
                failure_summary=f"{rule_id} failed",
                remediation_guidance=f"Fix {rule_id}",
            )
        )
    await session.commit()
    await session.refresh(scan)
    return scan