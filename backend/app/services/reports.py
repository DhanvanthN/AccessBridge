"""Generate PDF reports from stored scan rows (in-memory only)."""

from __future__ import annotations

import io
from datetime import datetime, timezone

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app import __version__ as app_version
from app.models.scan import Scan

LIMITATIONS = (
    "This report is produced by automated testing (Playwright + axe-core). It is not an "
    "accessibility certification, legal compliance statement, or substitute for manual testing "
    "with assistive technologies. Incomplete or inapplicable checks are recorded separately "
    "from violations. Absence of a violation in this scan does not prove the page is accessible."
)

NAVY = colors.HexColor("#0c1118")
COPPER = colors.HexColor("#c8893a")
INK = colors.HexColor("#1c2735")
MIST = colors.HexColor("#6b7c93")


def _text(value: str, limit: int = 1200) -> str:
    cleaned = (
        (value or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br/>")
    )
    if len(cleaned) > limit:
        return cleaned[:limit] + "…"
    return cleaned


def build_scan_pdf(scan: Scan) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        leftMargin=0.7 * inch,
        rightMargin=0.7 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title=f"AccessBridge report — {scan.target_url}",
        author="AccessBridge",
    )
    styles = getSampleStyleSheet()
    title = ParagraphStyle(
        "ABTitle",
        parent=styles["Heading1"],
        textColor=NAVY,
        fontSize=18,
        spaceAfter=6,
    )
    h2 = ParagraphStyle("ABH2", parent=styles["Heading2"], textColor=INK, fontSize=12, spaceBefore=12, spaceAfter=6)
    body = ParagraphStyle("ABBody", parent=styles["Normal"], fontSize=9, leading=12, alignment=TA_LEFT)
    mono = ParagraphStyle("ABMono", parent=body, fontName="Courier", fontSize=8, leading=10)
    muted = ParagraphStyle("ABMuted", parent=body, textColor=MIST, fontSize=8)

    story = []
    story.append(Paragraph("AccessBridge", title))
    story.append(Paragraph("Automated accessibility scan report", muted))
    story.append(Spacer(1, 10))

    completed = scan.completed_at.isoformat() if scan.completed_at else "—"
    started = scan.started_at.isoformat() if scan.started_at else "—"
    vcount = len(scan.violations)
    impacts: dict[str, int] = {}
    for v in scan.violations:
        key = (v.impact or "unknown").lower()
        impacts[key] = impacts.get(key, 0) + 1

    meta = [
        ["Website", _text(scan.target_url, 400)],
        ["Status", str(scan.status.value if hasattr(scan.status, "value") else scan.status)],
        ["Started", started],
        ["Completed", completed],
        ["Scanner", _text(scan.scanner_version or "axe-core", 80)],
        ["AccessBridge", app_version],
        ["Violations", str(vcount)],
        ["Passes", str(scan.passes_count)],
        ["Incomplete", str(scan.incomplete_count)],
        ["Inapplicable", str(scan.inapplicable_count)],
        ["Critical / serious / moderate / minor", f"{impacts.get('critical', 0)} / {impacts.get('serious', 0)} / {impacts.get('moderate', 0)} / {impacts.get('minor', 0)}"],
    ]
    table = Table([[Paragraph(a, muted), Paragraph(b, body)] for a, b in meta], colWidths=[1.7 * inch, 5.1 * inch])
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, 8))
    story.append(Paragraph(LIMITATIONS, muted))

    story.append(Paragraph("Findings", h2))
    if not scan.violations:
        story.append(Paragraph("No violations were stored for this completed scan.", body))
    for v in scan.violations:
        tags = ", ".join(str(t) for t in (v.wcag_tags or []))
        story.append(Paragraph(f"<b>{_text(v.rule_id, 80)}</b> — {_text(v.impact, 32)}", body))
        story.append(Paragraph(_text(v.help or v.description, 500), body))
        if tags:
            story.append(Paragraph(f"WCAG tags: {_text(tags, 300)}", muted))
        for node in v.nodes:
            story.append(Paragraph(f"Selector: {_text(node.target_selector, 400)}", mono))
            story.append(Paragraph(f"HTML: {_text(node.html, 800)}", mono))
            story.append(Paragraph(f"Failure: {_text(node.failure_summary, 800)}", body))
            story.append(Paragraph(f"Suggested correction: {_text(node.remediation_guidance, 800)}", body))
            story.append(Spacer(1, 6))
        story.append(Spacer(1, 8))

    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    story.append(Paragraph(f"Generated {generated}. Suggested corrections are templates, not applied patches.", muted))
    doc.build(story)
    return buffer.getvalue()