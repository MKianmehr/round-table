from collections.abc import AsyncGenerator

import pytest
from dotenv import find_dotenv, load_dotenv
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

# Load .env before any `src.*` imports so SECURITY_ENCRYPTION_KEYS etc. are set.
load_dotenv(find_dotenv(usecwd=False) or None)

import src.models  # noqa: E402, F401  — register all ORM models on Base.metadata
from src.core.config import get_settings  # noqa: E402
from src.core.database import Base  # noqa: E402
from src.core.dependencies import get_db  # noqa: E402

settings = get_settings()

# Use a separate test database or the same one — configure via TEST_DATABASE_URL
TEST_DATABASE_URL = settings.db.async_url

# NullPool disables connection pooling so every new session opens a fresh
# asyncpg connection on the current event loop. Without this, pytest-asyncio's
# per-test loops collide with pooled connections bound to an earlier loop.
test_engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
test_session_factory = async_sessionmaker(
    test_engine, class_=AsyncSession, expire_on_commit=False
)


@pytest.fixture(scope="session", autouse=True)
async def setup_database():
    async with test_engine.begin() as conn:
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
