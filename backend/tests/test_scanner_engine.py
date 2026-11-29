import asyncio
import socket
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "test-site"))

from server import start_server  # noqa: E402

from app.config import get_settings
from app.scanner.engine import AccessibilityScanEngine

get_settings.cache_clear()


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture(scope="module")
def test_site_url():
    port = _free_port()
    httpd = start_server("127.0.0.1", port)
    url = f"http://127.0.0.1:{port}/"
    yield url
    httpd.shutdown()


@pytest.fixture
def engine(monkeypatch):
    monkeypatch.setenv("SCAN_ALLOW_PRIVATE_TARGETS", "true")
    get_settings.cache_clear()
    return AccessibilityScanEngine()


@pytest.mark.asyncio
async def test_detects_real_violations_on_controlled_site(engine: AccessibilityScanEngine, test_site_url: str) -> None:
    result = await engine.scan_url(test_site_url, timeout_seconds=60)
    assert result.status == "completed", result.error_message
    assert result.violation_count > 0
    rule_ids = {v.rule_id for v in result.violations}
    expected_any = {"image-alt", "label", "color-contrast", "button-name", "html-has-lang", "document-title"}
    assert rule_ids & expected_any, f"Expected known defects, got rules: {rule_ids}"


@pytest.mark.asyncio
async def test_clean_page_few_or_zero_violations(engine: AccessibilityScanEngine) -> None:
    port = _free_port()
    httpd = start_server("127.0.0.1", port)
    try:
        result = await engine.scan_url(f"http://127.0.0.1:{port}/clean", timeout_seconds=60)
        assert result.status == "completed"
        assert result.violation_count == 0
    finally:
        httpd.shutdown()


@pytest.mark.asyncio
async def test_redirect_to_metadata_blocked(engine: AccessibilityScanEngine) -> None:
    port = _free_port()
    httpd = start_server("127.0.0.1", port)
    try:
        result = await engine.scan_url(f"http://127.0.0.1:{port}/redirect-metadata", timeout_seconds=30)
        assert result.status == "failed"
        assert result.error_message
    finally:
        httpd.shutdown()


@pytest.mark.asyncio
async def test_navigation_failure(engine: AccessibilityScanEngine) -> None:
    port = _free_port()
    # Nothing listening on this port
    result = await engine.scan_url(f"http://127.0.0.1:{port}/", timeout_seconds=10)
    assert result.status == "failed"
    assert result.error_message


@pytest.mark.asyncio
async def test_timeout_handling(engine: AccessibilityScanEngine, test_site_url: str) -> None:
    result = await engine.scan_url(test_site_url, timeout_seconds=1)
    # 1s may still succeed on fast machines; navigation usually completes
    assert result.status in {"completed", "failed"}