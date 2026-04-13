from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import async_session_factory


async def get_db() -> AsyncGenerator[AsyncSession]:
    """FastAPI dependency — yields a session scoped to the request lifetime.

    Use for read-only or simple CRUD endpoints. The caller manages
    commits explicitly via ``await session.commit()``.
    """
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def get_db_transaction() -> AsyncGenerator[AsyncSession]:
    """FastAPI dependency — yields a session with automatic transaction.

    The transaction auto-commits on clean exit, auto-rolls-back on exception.
    Use for write endpoints that need atomicity without manual commit calls.
    """
    async with async_session_factory.begin() as session:
        yield session


# Annotated shortcuts — use these in route signatures to reduce boilerplate.
#
#   @router.get("/users")
#   async def list_users(db: CurrentSession):
#       ...
#
#   @router.post("/users")
#   async def create_user(data: UserCreate, db: TransactionSession):
#       ...

CurrentSession = Annotated[AsyncSession, Depends(get_db)]
TransactionSession = Annotated[AsyncSession, Depends(get_db_transaction)]
