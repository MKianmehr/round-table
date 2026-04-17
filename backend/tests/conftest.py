import os
from collections.abc import AsyncGenerator

import pytest
from dotenv import find_dotenv, load_dotenv
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.engine.url import URL, make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

# Load .env before any `src.*` imports so SECURITY_ENCRYPTION_KEYS etc. are set.
load_dotenv(find_dotenv(usecwd=False) or None)

import src.models  # noqa: E402, F401  — register all ORM models on Base.metadata
from src.core.config import get_settings  # noqa: E402
from src.core.database import Base  # noqa: E402
from src.core.dependencies import get_db  # noqa: E402

settings = get_settings()


def _resolve_test_database_url() -> URL:
    # Returns a URL (not str) because str(url) masks the password as `***`.
    explicit = os.environ.get("TEST_DATABASE_URL")
    if explicit:
        return make_url(explicit)
    main_url = make_url(settings.db.async_url)
    return main_url.set(database=f"{main_url.database}_test")


TEST_DATABASE_URL: URL = _resolve_test_database_url()

# Session teardown runs Base.metadata.drop_all. If it ran against the dev
# DB, alembic_version would remain at head while every ORM table got wiped —
# next backend boot would 500 on "relation users does not exist".
if TEST_DATABASE_URL.database == make_url(settings.db.async_url).database:
    raise RuntimeError(
        "TEST_DATABASE_URL points at the main database. Set TEST_DATABASE_URL "
        "to a separate database, or leave it unset for the auto-derived "
        "`<dbname>_test` default."
    )


async def _ensure_test_database() -> None:
    # Connects to the cluster's `postgres` maintenance DB in AUTOCOMMIT mode
    # because CREATE DATABASE is not transactional and can't run from inside
    # the target DB.
    admin_url = TEST_DATABASE_URL.set(database="postgres")
    admin_engine = create_async_engine(
        admin_url, isolation_level="AUTOCOMMIT", poolclass=NullPool
    )
    try:
        async with admin_engine.connect() as conn:
            exists = await conn.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": TEST_DATABASE_URL.database},
            )
            if not exists:
                # Quote the identifier so DB names with hyphens / mixed case work.
                await conn.execute(
                    text(f'CREATE DATABASE "{TEST_DATABASE_URL.database}"')
                )
    finally:
        await admin_engine.dispose()


# NullPool disables connection pooling so every new session opens a fresh
# asyncpg connection on the current event loop. Without this, pytest-asyncio's
# per-test loops collide with pooled connections bound to an earlier loop.
test_engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
test_session_factory = async_sessionmaker(
    test_engine, class_=AsyncSession, expire_on_commit=False
)


@pytest.fixture(scope="session", autouse=True)
async def setup_database():
    await _ensure_test_database()
    async with test_engine.begin() as conn:
        # Start from a clean slate even if a previous run crashed mid-session.
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession]:
    async with test_session_factory() as session:
        yield session
        await session.rollback()


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient]:
    from main import app

    async def override_get_db():
        async with test_session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
def register_and_login(client: AsyncClient):
    """Factory fixture: register a user and return their access token.

    Usage:
        async def test_x(register_and_login):
            token = await register_and_login("alice@example.com")
    """

    async def _do(
        email: str = "user@example.com",
        password: str = "strongpass123",  # noqa: S107
        full_name: str = "Test User",
    ) -> str:
        await client.post(
            "/api/v1/auth/register",
            json={"email": email, "password": password, "full_name": full_name},
        )
        resp = await client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
        )
        return resp.json()["access_token"]

    return _do


@pytest.fixture
def auth_headers():
    """Build an Authorization header dict from a token."""

    def _do(token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    return _do
