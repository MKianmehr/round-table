"""ARQ worker settings.

Lifecycle:
  - on_startup builds a fresh ``Resources`` instance (its own pg_pool, saver,
    store, ARQ pool — independent from the FastAPI app process).
  - on_shutdown closes everything.

Cron jobs:
  - ``consolidate_memories_nightly`` at 03:17 server time.

Job retry policy: ARQ is at-least-once. All tasks below are idempotent.
"""

from __future__ import annotations

import logging
from typing import ClassVar

from arq import cron
from arq.connections import RedisSettings as ArqRedisSettings

from src.core.config import get_settings
from src.core.resources import build_resources, close_resources
from src.workers.tasks import (
    consolidate_memories_nightly,
    extract_memories,
    send_email,
)

logger = logging.getLogger(__name__)


async def _on_startup(ctx: dict) -> None:
    settings = get_settings()
    ctx["resources"] = await build_resources(settings)
    logger.info("Worker resources built")


async def _on_shutdown(ctx: dict) -> None:
    resources = ctx.get("resources")
    if resources is not None:
        await close_resources(resources)
        logger.info("Worker resources closed")


class WorkerSettings:
    # ARQ reads these as class-level config via reflection; ClassVar makes
    # ruff's mutable-default rule (RUF012) happy without changing runtime
    # behavior.
    functions: ClassVar = [extract_memories, consolidate_memories_nightly, send_email]
    cron_jobs: ClassVar = [
        cron(consolidate_memories_nightly, hour={3}, minute=17, max_tries=1),
    ]
    on_startup = _on_startup
    on_shutdown = _on_shutdown
    redis_settings = ArqRedisSettings.from_dsn(get_settings().redis.REDIS_URL)
    # Tune as the workload grows; defaults are conservative.
    max_jobs = 10
    job_timeout = 300  # seconds
