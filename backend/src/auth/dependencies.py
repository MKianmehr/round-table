import uuid

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.constants import UserRole
from src.auth.exceptions import InvalidTokenError
from src.auth.repository import UserRepository
from src.core.dependencies import get_db
from src.core.exceptions import ForbiddenError
from src.core.security import decode_token
from src.users.models import User

bearer_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    session: AsyncSession = Depends(get_db),
) -> User:
    payload = decode_token(credentials.credentials)
    if not payload or payload.get("type") != "access":
        raise InvalidTokenError

    try:
        user_id = uuid.UUID(payload["sub"])
    except (KeyError, ValueError) as err:
        raise InvalidTokenError from err

    repo = UserRepository(session)
    user = await repo.get(user_id)
    if not user or not user.is_active:
        raise InvalidTokenError

    return user


async def require_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    if current_user.role != UserRole.ADMIN:
        raise ForbiddenError
    return current_user
