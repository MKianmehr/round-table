"""Seed initial data — runs on every startup, must be idempotent."""

import asyncio
import logging

from sqlalchemy import inspect, select

from src import models as _models  # noqa: F401  # populate mapper registry
from src.auth.constants import UserRole
from src.core.config import get_settings
from src.core.database import engine, get_session
from src.core.security import hash_password
from src.users.models import User

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def seed() -> None:
    # Check if the users table exists before trying to seed
    async with engine.connect() as conn:
        table_exists = await conn.run_sync(
            lambda sync_conn: inspect(sync_conn).has_table("users")
        )

    if not table_exists:
        logger.warning("Table 'users' does not exist yet — skipping seed.")
        logger.warning(
            "Run: alembic revision --autogenerate -m 'initial' && alembic upgrade head"
        )
        return

    settings = get_settings()
    su = settings.superuser

    async with get_session() as session:
        result = await session.execute(select(User).where(User.email == su.EMAIL))
        if result.scalar_one_or_none() is None:
            admin = User(
                email=su.EMAIL,
                hashed_password=hash_password(su.PASSWORD),
                full_name=su.FULL_NAME,
                role=UserRole.ADMIN,
            )
            session.add(admin)
            await session.commit()
            logger.info("Created superuser: %s", su.EMAIL)
        else:
            logger.info("Superuser %s already exists, skipping.", su.EMAIL)


if __name__ == "__main__":
    asyncio.run(seed())
