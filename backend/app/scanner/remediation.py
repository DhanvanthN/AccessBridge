"""Deterministic remediation templates keyed by axe rule ID."""

from __future__ import annotations

RULE_TEMPLATES: dict[str, str] = {
    "image-alt": (
        "Problem: An image is missing appropriate alternative text.\n"
        "Example fix:\n"
        '<img src="classroom.jpg" alt="Students studying in a classroom">'
    ),
    "label": (
        "Problem: A form control does not have an associated label.\n"
        "Example fix:\n"
        '<label for="email">Email</label>\n<input id="email" type="email" name="email">'
    ),
    "color-contrast": (
        "Problem: Text does not meet WCAG minimum contrast (4.5:1 for normal text, 3:1 for large text).\n"
        "Choose foreground/background colors with sufficient contrast and verify with a contrast checker."
    ),
    "button-name": (
        "Problem: A button has no discernible accessible name.\n"
        "Example fix: add visible text or aria-label=\"Save changes\"."
    ),
    "html-has-lang": (
        "Problem: The <html> element is missing a lang attribute.\n"
        'Example fix: <html lang="en">'
    ),
    "document-title": (
        "Problem: The page is missing a <title> element.\n"
        "Example fix: <title>My page title</title>"
    ),
}

DEFAULT_TEMPLATE = (
    "Review the element against the rule help link. Apply the correction suggested in the "
    "axe rule documentation and re-test with assistive technology where appropriate."
)


def remediation_for_rule(rule_id: str, failure_summary: str = "") -> str:
    base = RULE_TEMPLATES.get(rule_id, DEFAULT_TEMPLATE)
    if failure_summary:
        return f"{base}\n\nFailure detail: {failure_summary}"
    return base