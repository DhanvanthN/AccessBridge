from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import get_settings


def build_limiter() -> Limiter:
    settings = get_settings()
    limits = [] if settings.environment == "test" else [f"{settings.rate_limit_per_minute}/minute"]
    return Limiter(key_func=get_remote_address, default_limits=limits)


limiter = build_limiter()


def _exempt_tests() -> bool:
    return get_settings().environment == "test"