import pytest

from app.config import get_settings
from app.core.url_safety import URLSafetyError, normalize_scan_url, validate_request_url

get_settings.cache_clear()


@pytest.fixture(autouse=True)
def deny_private(monkeypatch):
    monkeypatch.setenv("SCAN_ALLOW_PRIVATE_TARGETS", "false")
    monkeypatch.setenv("SCAN_SAFE_MODE", "false")
    get_settings.cache_clear()


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost/",
        "http://127.0.0.1/",
        "http://[::1]/",
        "http://0.0.0.0/",
        "http://10.0.0.1/",
        "http://192.168.1.1/",
        "http://172.16.0.1/",
        "http://169.254.169.254/latest/meta-data/",
        "http://100.100.100.200/",
        "ftp://example.com/",
        "file:///etc/passwd",
        "javascript:alert(1)",
        "http://user:pass@example.com/",
    ],
)
def test_ssrf_rejects_blocked_urls(url: str) -> None:
    with pytest.raises(URLSafetyError):
        normalize_scan_url(url)


def test_rejects_missing_scheme() -> None:
    with pytest.raises(URLSafetyError, match="http"):
        normalize_scan_url("example.com")


def test_allows_public_http_url(monkeypatch) -> None:
    # example.com resolves to public documentation address space in most environments
    monkeypatch.setenv("SCAN_ALLOW_PRIVATE_TARGETS", "false")
    get_settings.cache_clear()
    validated = normalize_scan_url("https://example.com/")
    assert validated.scheme == "https"
    assert validated.hostname == "example.com"


def test_rejects_ipv4_mapped_loopback() -> None:
    with pytest.raises(URLSafetyError):
        normalize_scan_url("http://[::ffff:127.0.0.1]/")


def test_rejects_internal_suffix() -> None:
    with pytest.raises(URLSafetyError):
        normalize_scan_url("http://foo.internal/")


def test_safe_mode_allowlist(monkeypatch) -> None:
    monkeypatch.setenv("SCAN_SAFE_MODE", "true")
    monkeypatch.setenv("SCAN_ALLOWED_HOSTS", "example.com")
    get_settings.cache_clear()
    validated = normalize_scan_url("https://example.com/")
    assert validated.hostname == "example.com"
    with pytest.raises(URLSafetyError, match="allowlist"):
        normalize_scan_url("https://wikipedia.org/")


def test_request_url_blocks_out_of_scope_host() -> None:
    with pytest.raises(URLSafetyError):
        validate_request_url(
            "https://evil.example/",
            allowed_hostnames=["example.com"],
            allow_private=False,
        )