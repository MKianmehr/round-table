"""Wait for the database to accept connections before running migrations."""

import asyncio
import logging
import sys

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from src.core.config import get_settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MAX_RETRIES = 30
RETRY_INTERVAL = 2


async def wait() -> None:
    settings = get_settings()
    engine = create_async_engine(settings.db.async_url)

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            logger.info("Database is ready.")
            await engine.dispose()
            return
        except Exception as exc:
            logger.info(
                "Database not ready (attempt %d/%d), retrying in %ds... (%s)",
                attempt,
                MAX_RETRIES,
                RETRY_INTERVAL,
                exc,
            )
            await asyncio.sleep(RETRY_INTERVAL)

    logger.error("Could not connect to database after %d attempts.", MAX_RETRIES)
    await engine.dispose()
    sys.exit(1)


if __name__ == "__main__":
    asyncio.run(wait())
