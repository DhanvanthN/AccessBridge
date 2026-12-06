"""Playwright + axe-core accessibility scanning engine."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from playwright.async_api import Browser, Page, Playwright, Request, Route, async_playwright

from app.config import Settings, get_settings
from urllib.parse import urlparse

from app.core.url_safety import (
    URLSafetyError,
    ValidatedURL,
    normalize_scan_url,
    revalidate_hostname,
    validate_request_url,
)
from app.scanner.axe_assets import load_axe_script_content
from app.scanner.models import AccessibilityScanResult, ViolationNodeResult, ViolationResult
from app.scanner.remediation import remediation_for_rule

logger = logging.getLogger(__name__)

AXE_RUN_CONFIG = {
    "runOnly": {
        "type": "tag",
        "values": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"],
    }
}


class AccessibilityScanEngine:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._axe_source: str | None = None

    def _axe_script(self) -> str:
        if self._axe_source is None:
            self._axe_source = load_axe_script_content()
        return self._axe_source

    async def scan_url(self, raw_url: str, *, timeout_seconds: int | None = None) -> AccessibilityScanResult:
        timeout = timeout_seconds or self.settings.scan_timeout_seconds
        scanner_version = self.settings.scanner_version

        validated: ValidatedURL | None = None

        try:
            validated = normalize_scan_url(raw_url)
        except URLSafetyError as exc:
            return AccessibilityScanResult(
                status="failed",
                target_url=raw_url,
                scanner_version=scanner_version,
                error_message=str(exc),
            )

        playwright: Playwright | None = None
        browser: Browser | None = None
        page: Page | None = None

        try:
            playwright = await async_playwright().start()
            # no-sandbox + disable-dev-shm-usage are required in typical Linux
            # containers (including Render) where /dev/shm is small and the
            # sandbox user namespace is unavailable.
            browser = await playwright.chromium.launch(
                headless=True,
                args=[
                    "--disable-dev-shm-usage",
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-gpu",
                ],
            )
            context = await browser.new_context(
                ignore_https_errors=False,
                java_script_enabled=True,
            )
            page = await context.new_page()
            page.set_default_timeout(timeout * 1000)
            page.set_default_navigation_timeout(timeout * 1000)

            allow_private = self.settings.scan_allow_private_targets
            allowed_hosts = {validated.hostname}

            async def enforce_route(route: Route, request: Request) -> None:
                try:
                    validate_request_url(
                        request.url,
                        allowed_hostnames=allowed_hosts,
                        allow_private=allow_private,
                    )
                except URLSafetyError as err:
                    logger.warning("Blocked browser request %s: %s", request.url, err)
                    await route.abort("blockedbyclient")
                    return
                await route.continue_()

            await page.route("**/*", enforce_route)

            response = await page.goto(
                validated.normalized,
                wait_until="domcontentloaded",
                timeout=timeout * 1000,
            )
            if response is None:
                raise RuntimeError("Navigation returned no response")

            final_url = page.url
            final_parsed_host = urlparse(final_url).hostname
            if final_parsed_host and final_parsed_host.lower() not in allowed_hosts:
                raise URLSafetyError(
                    f"Navigation ended on disallowed host '{final_parsed_host}'",
                    code="redirect_blocked",
                )
            revalidate_hostname(validated.hostname, previous_ips=validated.resolved_ips)

            await page.wait_for_load_state("domcontentloaded", timeout=10_000)
            axe_js = self._axe_script()
            await page.add_script_tag(content=axe_js)
            axe_payload = await page.evaluate(
                """async (config) => {
                    if (typeof axe === 'undefined') {
                        throw new Error('axe-core failed to load');
                    }
                    axe.configure({ branding: { application: 'AccessBridge' } });
                    return await axe.run(document, config);
                }""",
                AXE_RUN_CONFIG,
            )

            if not isinstance(axe_payload, dict):
                raise RuntimeError("Unexpected axe-core response shape")

            return self._parse_axe_results(
                validated=validated,
                final_url=final_url,
                axe_payload=axe_payload,
                scanner_version=scanner_version,
            )
        except URLSafetyError as exc:
            return AccessibilityScanResult(
                status="failed",
                target_url=raw_url,
                final_url=page.url if page else None,
                scanner_version=scanner_version,
                error_message=str(exc),
            )
        except asyncio.TimeoutError:
            return AccessibilityScanResult(
                status="failed",
                target_url=validated.normalized if validated else raw_url,
                scanner_version=scanner_version,
                error_message=f"Scan timed out after {timeout} seconds",
            )
        except Exception as exc:
            logger.exception("Scan failed for %s", raw_url)
            return AccessibilityScanResult(
                status="failed",
                target_url=validated.normalized if validated else raw_url,
                scanner_version=scanner_version,
                error_message=str(exc),
            )
        finally:
            if browser:
                await browser.close()
            if playwright:
                await playwright.stop()

    def _parse_axe_results(
        self,
        *,
        validated: ValidatedURL,
        final_url: str,
        axe_payload: dict[str, Any],
        scanner_version: str,
    ) -> AccessibilityScanResult:
        violations_raw = axe_payload.get("violations") or []
        violations: list[ViolationResult] = []

        for item in violations_raw:
            if not isinstance(item, dict):
                continue
            rule_id = str(item.get("id", "unknown"))
            nodes_out: list[ViolationNodeResult] = []
            for node in item.get("nodes") or []:
                if not isinstance(node, dict):
                    continue
                targets = node.get("target") or []
                selector = " ".join(str(t) for t in targets) if targets else ""
                html = str(node.get("html") or "")[:8000]
                summaries = node.get("failureSummary") or node.get("any", [])
                failure_parts: list[str] = []
                if isinstance(summaries, str):
                    failure_parts.append(summaries)
                elif isinstance(summaries, list):
                    for entry in summaries:
                        if isinstance(entry, dict) and entry.get("message"):
                            failure_parts.append(str(entry["message"]))
                failure_summary = "; ".join(failure_parts) or str(node.get("impact") or "")

                nodes_out.append(
                    ViolationNodeResult(
                        html=html,
                        target_selector=selector[:2048],
                        failure_summary=failure_summary[:4000],
                        remediation_guidance=remediation_for_rule(rule_id, failure_summary),
                    )
                )

            tags = item.get("tags") or []
            wcag_tags = [str(t) for t in tags if str(t).startswith("wcag") or "wcag" in str(t).lower()]

            violations.append(
                ViolationResult(
                    rule_id=rule_id,
                    impact=str(item.get("impact") or "unknown"),
                    description=str(item.get("description") or ""),
                    help=str(item.get("help") or ""),
                    help_url=str(item.get("helpUrl") or ""),
                    wcag_tags=wcag_tags,
                    affected_node_count=len(nodes_out),
                    nodes=nodes_out,
                )
            )

        return AccessibilityScanResult(
            status="completed",
            target_url=validated.normalized,
            final_url=final_url,
            scanner_version=scanner_version,
            violation_count=len(violations),
            violations=violations,
            passes_count=len(axe_payload.get("passes") or []),
            incomplete_count=len(axe_payload.get("incomplete") or []),
            inapplicable_count=len(axe_payload.get("inapplicable") or []),
            raw_summary={
                "url": axe_payload.get("url"),
                "timestamp": axe_payload.get("timestamp"),
                "testEngine": axe_payload.get("testEngine"),
                "testRunner": axe_payload.get("testRunner"),
            },
        )

    def to_json_dict(self, result: AccessibilityScanResult) -> dict[str, Any]:
        return json.loads(result.model_dump_json())


async def run_accessibility_scan(url: str, *, timeout_seconds: int | None = None) -> AccessibilityScanResult:
    engine = AccessibilityScanEngine()
    return await engine.scan_url(url, timeout_seconds=timeout_seconds)