"""Bounded background queue for scan jobs."""

from __future__ import annotations

import asyncio
import logging
import uuid
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import get_settings
from app.models.scan import Scan, ScanStatus
from app.scanner.engine import AccessibilityScanEngine
from app.services.scan_persistence import persist_scan_result

logger = logging.getLogger(__name__)
settings = get_settings()


@dataclass
class ScanJob:
    scan_id: uuid.UUID
    user_id: uuid.UUID


class ScanWorkerPool:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory
        self._queue: asyncio.Queue[ScanJob | None] = asyncio.Queue(maxsize=settings.max_queued_scans)
        self._global_sem = asyncio.Semaphore(settings.max_concurrent_scans_global)
        self._user_sems: dict[uuid.UUID, asyncio.Semaphore] = defaultdict(
            lambda: asyncio.Semaphore(settings.max_concurrent_scans_per_user)
        )
        self._workers: list[asyncio.Task] = []
        self._engine = AccessibilityScanEngine()
        self._started = False

    async def start(self, worker_count: int | None = None) -> None:
        if self._started:
            return
        count = worker_count or settings.max_concurrent_scans_global
        self._started = True
        for idx in range(count):
            self._workers.append(asyncio.create_task(self._worker_loop(idx), name=f"scan-worker-{idx}"))
        logger.info("Started %s scan workers", count)

    async def stop(self) -> None:
        if not self._started:
            return
        for _ in self._workers:
            await self._queue.put(None)
        await asyncio.gather(*self._workers, return_exceptions=True)
        self._workers.clear()
        self._started = False
        global _worker_pool
        _worker_pool = None

    async def enqueue(self, scan_id: uuid.UUID, user_id: uuid.UUID) -> None:
        try:
            self._queue.put_nowait(ScanJob(scan_id=scan_id, user_id=user_id))
        except asyncio.QueueFull as exc:
            raise RuntimeError("Scan queue is full. Try again later.") from exc

    async def count_active_for_user(self, session: AsyncSession, user_id: uuid.UUID) -> int:
        result = await session.execute(
            select(func.count())
            .select_from(Scan)
            .where(
                Scan.user_id == user_id,
                Scan.status.in_([ScanStatus.PENDING, ScanStatus.RUNNING]),
            )
        )
        return int(result.scalar_one())

    async def count_pending_global(self, session: AsyncSession) -> int:
        result = await session.execute(
            select(func.count())
            .select_from(Scan)
            .where(Scan.status.in_([ScanStatus.PENDING, ScanStatus.RUNNING]))
        )
        return int(result.scalar_one())

    async def _worker_loop(self, worker_id: int) -> None:
        while True:
            job = await self._queue.get()
            try:
                if job is None:
                    break
                async with self._global_sem, self._user_sems[job.user_id]:
                    await self._run_job(job)
            except Exception:
                logger.exception("Worker %s crashed processing job", worker_id)
            finally:
                self._queue.task_done()

    async def _run_job(self, job: ScanJob) -> None:
        async with self._session_factory() as session:
            scan = await session.get(Scan, job.scan_id)
            if scan is None:
                return
            if scan.user_id != job.user_id:
                logger.error("Scan %s ownership mismatch", job.scan_id)
                return

            scan.status = ScanStatus.RUNNING
            await session.commit()

            try:
                result = await asyncio.wait_for(
                    self._engine.scan_url(scan.target_url),
                    timeout=settings.scan_timeout_seconds + 15,
                )
            except asyncio.TimeoutError:
                from app.scanner.models import AccessibilityScanResult

                result = AccessibilityScanResult(
                    status="failed",
                    target_url=scan.target_url,
                    scanner_version=settings.scanner_version,
                    error_message="Scan exceeded the worker timeout",
                )

            scan = await session.get(Scan, job.scan_id)
            if scan is None:
                return

            if result.status == "completed":
                await persist_scan_result(session, scan, result)
                scan.status = ScanStatus.COMPLETED
                scan.completed_at = datetime.now(timezone.utc)
                scan.scanner_version = result.scanner_version
                scan.error_message = None
            else:
                scan.status = ScanStatus.FAILED
                scan.completed_at = datetime.now(timezone.utc)
                scan.scanner_version = result.scanner_version
                scan.error_message = (result.error_message or "Scan failed")[:4000]
                scan.passes_count = 0
                scan.incomplete_count = 0
                scan.inapplicable_count = 0

            await session.commit()


_worker_pool: ScanWorkerPool | None = None


def get_scan_worker_pool() -> ScanWorkerPool:
    if _worker_pool is None:
        raise RuntimeError("Scan worker pool is not initialized")
    return _worker_pool


def init_scan_worker_pool(session_factory: async_sessionmaker[AsyncSession]) -> ScanWorkerPool:
    global _worker_pool
    if _worker_pool is not None:
        return _worker_pool
    _worker_pool = ScanWorkerPool(session_factory)
    return _worker_pool