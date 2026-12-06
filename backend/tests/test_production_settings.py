import pytest
from pydantic import ValidationError

from app.config import Settings, get_settings


def _prod_env(monkeypatch: pytest.MonkeyPatch, **overrides: str) -> None:
    values = {
        "ENVIRONMENT": "production",
        "DEBUG": "false",
        "JWT_SECRET_KEY": "a" * 32,
        "DATABASE_URL": "postgresql+asyncpg://user:pass@host:5432/postgres?ssl=require",
        "DATABASE_URL_SYNC": "postgresql+psycopg://user:pass@host:5432/postgres?sslmode=require",
        "CORS_ORIGINS": "https://accessbridge.vercel.app",
        "SCAN_ALLOW_PRIVATE_TARGETS": "false",
        "SCAN_SAFE_MODE": "true",
        "SCAN_ALLOWED_HOSTS": "example.com",
    }
    values.update(overrides)
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    get_settings.cache_clear()


def test_production_accepts_complete_config(monkeypatch: pytest.MonkeyPatch) -> None:
    _prod_env(monkeypatch)
    settings = Settings()
    assert settings.environment == "production"
    assert settings.scan_restrict_ports is True
    assert settings.scan_safe_mode is True
    assert settings.cors_origin_list == ["https://accessbridge.vercel.app"]


@pytest.mark.parametrize(
    "overrides",
    [
        {"JWT_SECRET_KEY": "short"},
        {"DATABASE_URL": "sqlite+aiosqlite:///./accessbridge.db"},
        {"DATABASE_URL": "postgresql://user:pass@host/db"},
        {"DATABASE_URL_SYNC": "sqlite:///./accessbridge.db"},
        {"DATABASE_URL_SYNC": "postgresql://user:pass@host/db"},
        {"CORS_ORIGINS": "http://localhost:5173"},
        {"SCAN_ALLOW_PRIVATE_TARGETS": "true"},
        {"DEBUG": "true"},
    ],
)
def test_production_rejects_unsafe_or_incomplete_config(
    monkeypatch: pytest.MonkeyPatch, overrides: dict[str, str]
) -> None:
    _prod_env(monkeypatch, **overrides)
    with pytest.raises(ValidationError):
        Settings()


def test_production_forces_safe_mode_without_allowlist(monkeypatch: pytest.MonkeyPatch) -> None:
    _prod_env(monkeypatch, SCAN_SAFE_MODE="false", SCAN_ALLOWED_HOSTS="")
    settings = Settings()
    assert settings.scan_safe_mode is True
