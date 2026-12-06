from functools import lru_cache
from typing import List

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "AccessBridge"
    environment: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    jwt_secret_key: str = "change-me-to-a-long-random-secret"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    database_url: str = "sqlite+aiosqlite:///./accessbridge.db"
    database_url_sync: str = "sqlite:///./accessbridge.db"

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    rate_limit_per_minute: int = 30
    login_rate_limit_per_minute: int = 8
    scan_create_rate_limit_per_minute: int = 6

    scan_timeout_seconds: int = 90
    max_concurrent_scans_per_user: int = 2
    max_concurrent_scans_global: int = 2
    max_queued_scans: int = 40
    max_pending_scans_global: int = 20

    scan_allow_private_targets: bool = False
    scan_safe_mode: bool = False
    scan_allowed_hosts: str = ""
    scan_restrict_ports: bool = False

    scanner_version: str = "axe-core@4.10.2"

    @field_validator("jwt_secret_key")
    @classmethod
    def jwt_secret_must_be_set(cls, v: str) -> str:
        if not v:
            raise ValueError("JWT_SECRET_KEY is required")
        return v

    @model_validator(mode="after")
    def production_guards(self):
        if self.environment == "production":
            if self.jwt_secret_key == "change-me-to-a-long-random-secret" or len(self.jwt_secret_key) < 32:
                raise ValueError("Production JWT_SECRET_KEY must be a long random secret")
            if self.scan_allow_private_targets:
                raise ValueError("SCAN_ALLOW_PRIVATE_TARGETS must be false in production")
            if self.debug:
                raise ValueError("DEBUG must be false in production")
            if not self.database_url.startswith("postgresql"):
                raise ValueError("Production DATABASE_URL must be a PostgreSQL URL")
            if "+asyncpg" not in self.database_url:
                raise ValueError("Production DATABASE_URL must use the asyncpg driver")
            if not self.database_url_sync.startswith("postgresql"):
                raise ValueError("Production DATABASE_URL_SYNC must be a PostgreSQL URL")
            if "+psycopg" not in self.database_url_sync:
                raise ValueError("Production DATABASE_URL_SYNC must use the psycopg driver")
            origins = self.cors_origin_list
            if not origins or all(
                o.startswith("http://localhost") or o.startswith("http://127.0.0.1") for o in origins
            ):
                raise ValueError("Production CORS_ORIGINS must include the public frontend origin")
            object.__setattr__(self, "scan_restrict_ports", True)
            if not self.scan_safe_mode and not self.scan_allowed_host_list:
                # Default production to safe mode when unrestricted scanning is not explicitly configured.
                object.__setattr__(self, "scan_safe_mode", True)
        return self

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def scan_allowed_host_list(self) -> List[str]:
        return [h.strip().lower().rstrip(".") for h in self.scan_allowed_hosts.split(",") if h.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()