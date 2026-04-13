"""PostgreSQL-backed LangGraph checkpointer for persistent conversation state.

Uses psycopg3's AsyncConnectionPool for connection lifecycle management.
The checkpointer stores graph state (messages, round info, etc.) so that
conversations survive across multiple HTTP requests.
"""

import logging

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from src.core.config import get_settings

logger = logging.getLogger(__name__)

_checkpointer: AsyncPostgresSaver | None = None
_pool: AsyncConnectionPool | None = None
_tables_ready: bool = False


def _get_psycopg_conninfo() -> str:
    """Convert the SQLAlchemy DATABASE_URL to a plain psycopg3 connection string.

    DATABASE_URL is postgresql+asyncpg://user:pass@host:port/db
    psycopg3 needs   postgresql://user:pass@host:port/db
    """
    url = get_settings().db.DATABASE_URL
    if "+asyncpg" in url:
        url = url.replace("+asyncpg", "")
    return url


async def get_checkpointer() -> AsyncPostgresSaver:
    """Get or create the global checkpointer (lazily initialized).

    First call creates the connection pool and runs the idempotent
    ``setup()`` to create checkpoint tables if they don't exist.
    """
    global _checkpointer, _pool, _tables_ready

    if _checkpointer is None:
        _pool = AsyncConnectionPool(
            conninfo=_get_psycopg_conninfo(),
            min_size=2,
            max_size=5,
            max_lifetime=1800,
            max_idle=300,
            open=False,
            kwargs={
                "autocommit": True,
                "prepare_threshold": 0,
                "row_factory": dict_row,
            },
        )
        await _pool.open(wait=True)
        _checkpointer = AsyncPostgresSaver(conn=_pool)
        logger.info("Checkpointer connection pool opened")

    if not _tables_ready:
        await _checkpointer.setup()
        _tables_ready = True
        logger.info("Checkpoint tables ready")

    return _checkpointer


async def close_checkpointer() -> None:
    """Close the checkpointer pool. Call on app shutdown."""
    global _checkpointer, _pool, _tables_ready

    if _pool is not None:
        await _pool.close()
        logger.info("Checkpointer connection pool closed")

    _checkpointer = None
    _pool = None
    _tables_ready = False
