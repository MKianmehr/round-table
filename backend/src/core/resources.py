"""Shared, process-wide resources created once at app startup.

Spec-mandated singletons (lives on ``app.state.resources``):
  - ``pg_pool``       : ONE ``AsyncConnectionPool`` shared by saver AND store.
                        psycopg3 kwargs required: autocommit=True,
                        prepare_threshold=0, row_factory=dict_row.
  - ``checkpointer``  : ONE ``AsyncPostgresSaver`` for LangGraph thread state.
  - ``store``         : ONE ``AsyncPostgresStore`` with pgvector ``IndexConfig``
                        (embed only ``["text"]``) and ``TTLConfig``
                        (``refresh_on_read=True``).
  - ``arq_redis``     : ONE ``ArqRedis`` pool for enqueueing background jobs.

Prerequisite (documented in README, not auto-run):
    CREATE EXTENSION IF NOT EXISTS vector;
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass

from arq import create_pool
from arq.connections import ArqRedis
from arq.connections import RedisSettings as ArqRedisSettings
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.store.base import IndexConfig, TTLConfig
from langgraph.store.postgres.aio import AsyncPostgresStore
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from src.core.config import Settings

logger = logging.getLogger(__name__)


@dataclass
class Resources:
    pg_pool: AsyncConnectionPool
    checkpointer: AsyncPostgresSaver
    arq_redis: ArqRedis
    # Store is optional: without an OpenAI LLMCredential in the DB, we
    # have no embedding key, so long-term (semantic) memory is simply
    # disabled. The chat flow still works end-to-end — just without
    # recall / save_memory tools.
    store: AsyncPostgresStore | None = None


async def build_resources(settings: Settings) -> Resources:
    """Open the Postgres pool, initialize saver schema, open the ARQ pool.

    Long-term memory is powered by the first OpenAI ``LLMCredential``
    present in the DB (by ``created_at``). If none exists at startup,
    ``resources.store`` is ``None`` and every memory-touching code path
    no-ops. Adding a credential afterwards requires a restart to pick up.
    """
    # Imported at use-time to avoid a circular import with src.llm.factory.
    from src.llm.factory import build_embeddings_model

    pool = AsyncConnectionPool(
        conninfo=settings.db.DATABASE_URL_SYNC,
        min_size=5,
        max_size=30,
        max_lifetime=1800,
        max_idle=300,
        kwargs={
            "autocommit": True,
            "prepare_threshold": 0,
            "row_factory": dict_row,
        },
        open=False,
    )
    await pool.open()
    await pool.wait()
    logger.info("Postgres pool opened (LangGraph saver + store)")

    saver = AsyncPostgresSaver(conn=pool)

    openai_key = await _load_any_openai_api_key()
    store: AsyncPostgresStore | None = None
    if openai_key is not None:
        store = AsyncPostgresStore(
            conn=pool,
            index=IndexConfig(
                dims=settings.embeddings.EMBEDDING_DIMS,
                embed=build_embeddings_model(openai_key),
                # Embed only the "text" key of each MemoryValue — NOT `["$"]`
                # which would embed arbitrary metadata along with the payload.
                fields=["text"],
            ),
            ttl=TTLConfig(
                refresh_on_read=True,
                default_ttl=settings.memory.TTL_MINUTES,
                sweep_interval_minutes=settings.memory.SWEEP_INTERVAL_MINUTES,
            ),
        )
    else:
        logger.warning(
            "No OpenAI LLMCredential in DB; long-term memory disabled "
            "(restart the app after adding one to enable)"
        )

    setup_tasks = [saver.setup()]
    if store is not None:
        setup_tasks.append(store.setup())
    setup_tasks.append(create_pool(ArqRedisSettings.from_dsn(settings.redis.REDIS_URL)))

    results = await asyncio.gather(*setup_tasks)
    arq_redis = results[-1]

    if store is not None:
        await store.start_ttl_sweeper()
    logger.info(
        "Saver + ARQ pool ready; store=%s",
        "enabled" if store is not None else "disabled",
    )

    return Resources(pg_pool=pool, checkpointer=saver, store=store, arq_redis=arq_redis)


async def _load_any_openai_api_key() -> str | None:
    """Return the earliest OpenAI credential's plaintext api_key, if any.

    ``EncryptedString`` auto-decrypts on read, so ``LLMCredential.api_key``
    is already plaintext here.
    """
    # Imports are scoped here to keep the core package free of ORM imports
    # at module-load time.
    from sqlalchemy import select

    from src.core.database import async_session_factory
    from src.llm.models import LLMCredential, LLMProvider

    async with async_session_factory() as session:
        stmt = (
            select(LLMCredential.api_key)
            .where(LLMCredential.provider == LLMProvider.OPENAI)
            .order_by(LLMCredential.created_at.asc())
            .limit(1)
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()


async def close_resources(resources: Resources) -> None:
    """Graceful shutdown in reverse order of creation."""
    if resources.store is not None:
        try:
            await resources.store.stop_ttl_sweeper()
        except Exception:
            logger.exception("Failed to stop TTL sweeper")

    try:
        await resources.arq_redis.close()
    except Exception:
        logger.exception("Failed to close ARQ Redis pool")

    try:
        await resources.pg_pool.close()
    except Exception:
        logger.exception("Failed to close Postgres pool")
