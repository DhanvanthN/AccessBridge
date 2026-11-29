import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request  # Request used by SecurityHeadersMiddleware
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from starlette.middleware.base import BaseHTTPMiddleware

from sqlalchemy import inspect, text

from app.api.router import api_router
from app.config import get_settings
from app.core.ratelimit import limiter
from app.database import AsyncSessionLocal, Base, engine
from app.scanner.worker import init_scan_worker_pool

logger = logging.getLogger(__name__)


def _sqlite_additive_schema(sync_conn) -> None:
    """create_all does not add new columns to an existing SQLite file."""
    if sync_conn.dialect.name != "sqlite":
        return
    inspector = inspect(sync_conn)
    if "scans" not in inspector.get_table_names():
        return
    columns = {col["name"] for col in inspector.get_columns("scans")}
    if "parent_scan_id" not in columns:
        sync_conn.execute(text("ALTER TABLE scans ADD COLUMN parent_scan_id CHAR(32)"))
        logger.info("Added missing scans.parent_scan_id column")
    indexes = {idx["name"] for idx in inspector.get_indexes("scans")}
    if "ix_scans_parent_scan_id" not in indexes:
        sync_conn.execute(text("CREATE INDEX IF NOT EXISTS ix_scans_parent_scan_id ON scans (parent_scan_id)"))


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Scan-Disclaimer"] = "automated-only-not-a-certification"
        return response


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    if settings.environment in ("development", "test") and settings.database_url.startswith("sqlite"):
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            await conn.run_sync(_sqlite_additive_schema)

    pool = init_scan_worker_pool(AsyncSessionLocal)
    await pool.start()
    app.state.scan_worker_pool = pool

    try:
        yield
    finally:
        await pool.stop()
        await engine.dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs" if settings.debug or settings.environment == "development" else None,
        redoc_url="/redoc" if settings.debug or settings.environment == "development" else None,
    )

    app.state.limiter = limiter
    app.add_exception_handler(
        RateLimitExceeded,
        lambda _r, _e: JSONResponse({"detail": "Rate limit exceeded"}, status_code=429),
    )
    app.add_middleware(SlowAPIMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    app.include_router(api_router, prefix=settings.api_v1_prefix)

    @app.get("/health")
    async def health_root() -> dict:
        return {"status": "ok"}

    @app.get("/")
    async def root() -> dict:
        return {"message": f"{settings.app_name} API", "service": "accessbridge-api"}

    return app


app = create_app()