import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.exceptions import EmailAlreadyExistsError, InvalidCredentialsError
from src.auth.schemas import LoginRequest, UserCreate
from src.auth.service import AuthService


@pytest.mark.asyncio
async def test_register_creates_user(db_session: AsyncSession):
    service = AuthService(db_session)
    user = await service.register(
        UserCreate(
            email="svc@example.com",
            password="strongpass123",
            full_name="Service User",
        )
    )
    assert user.email == "svc@example.com"
    assert user.full_name == "Service User"


@pytest.mark.asyncio
async def test_register_duplicate_raises(db_session: AsyncSession):
    service = AuthService(db_session)
    data = UserCreate(
        email="dup_svc@example.com",
        password="strongpass123",
        full_name="Dup Service",
    )
    await service.register(data)
    with pytest.raises(EmailAlreadyExistsError):
        await service.register(data)


@pytest.mark.asyncio
async def test_login_returns_tokens(db_session: AsyncSession):
    service = AuthService(db_session)
    await service.register(
        UserCreate(
            email="login_svc@example.com",
            password="strongpass123",
            full_name="Login Svc",
        )
    )
    tokens = await service.login(
        LoginRequest(email="login_svc@example.com", password="strongpass123")
    )
    assert tokens.access_token
    assert tokens.refresh_token


@pytest.mark.asyncio
async def test_login_bad_password_raises(db_session: AsyncSession):
    service = AuthService(db_session)
    await service.register(
        UserCreate(
            email="bad_pwd@example.com",
            password="strongpass123",
            full_name="Bad Pwd",
        )
    )
    with pytest.raises(InvalidCredentialsError):
        await service.login(
            LoginRequest(email="bad_pwd@example.com", password="wrongpassword")
        )
