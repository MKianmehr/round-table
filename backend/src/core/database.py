# ruff: noqa: ERA001
import uuid
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime

import anyio
from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from src.core.config import get_settings

settings = get_settings()

engine = create_async_engine(
    settings.db.async_url,
    echo=settings.app.DEBUG,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    pool_recycle=3600,
    pool_timeout=30,
)

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Declarative base with common columns."""

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )


# ── Session Strategies ────────────────────────────────────────
#
# 1. get_db()             — FastAPI Depends(). Session lives for the request.
#                            Use for fast CRUD endpoints.
#
# 2. get_db_transaction() — FastAPI Depends() with auto-commit/rollback.
#                            Use for write CRUD endpoints needing atomicity.
#
# 3. get_session()        — Async context manager. Session lives for the block.
#                            Use in agents, workers, or anywhere outside FastAPI DI
#                            where you need manual control over session lifetime.
#
# 4. shielded_session()   — Cancel-safe async context manager.
#                            Use for DB writes after streaming / during client
#                            disconnects where anyio would cancel your cleanup.
#
# For LLM streaming endpoints, the pattern is:
#
#     session = async_session_factory()
#     try:
#         data = await session.get(Model, id)
#         await session.commit()
#         session.expunge_all()       # detach ORM objects from session
#         # ← connection returned to pool, safe to call LLM
#
#         async for chunk in agent.astream(state):
#             yield chunk
#     finally:
#         with anyio.CancelScope(shield=True):
#             await session.close()
#
#     # post-stream DB work
#     async with shielded_session() as db:
#         db.add(Result(...))
#         await db.commit()


@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession]:
    """Short-lived session context manager.

    Use in agents, background workers, or any code outside FastAPI's
    dependency injection where you need explicit control over when
    the DB connection is held and released.
    """
    async with async_session_factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


@asynccontextmanager
async def shielded_session() -> AsyncGenerator[AsyncSession]:
    """Cancellation-safe async session context manager.

    When a client disconnects during SSE streaming, Starlette cancels
    the task via an anyio cancel scope. A plain ``async with`` has its
    ``__aexit__`` (which awaits ``session.close()``) cancelled, orphaning
    the underlying database connection.

    This wrapper ensures ``session.close()`` always completes by running
    it inside ``anyio.CancelScope(shield=True)``.

    Use for post-stream DB writes or any cleanup that must survive
    client disconnects.
    """
    session = async_session_factory()
    try:
        yield session
    finally:
        with anyio.CancelScope(shield=True):
            await session.close()
