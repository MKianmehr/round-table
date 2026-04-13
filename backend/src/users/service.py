import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.users.exceptions import UserNotFoundError
from src.users.repository import UserRepository
from src.users.schemas import UserAdminUpdate, UserRead, UserUpdate


class UserService:
    def __init__(self, session: AsyncSession):
        self.repo = UserRepository(session)

    async def get_user(self, user_id: uuid.UUID) -> UserRead:
        user = await self.repo.get(user_id)
        if not user:
            raise UserNotFoundError
        return UserRead.model_validate(user)

    async def list_users(self, skip: int = 0, limit: int = 100) -> list[UserRead]:
        users = await self.repo.get_multi(skip=skip, limit=limit)
        return [UserRead.model_validate(u) for u in users]

    async def update_user(
        self, user_id: uuid.UUID, data: UserUpdate | UserAdminUpdate
    ) -> UserRead:
        updates = data.model_dump(exclude_unset=True)
        if not updates:
            return await self.get_user(user_id)
        user = await self.repo.update(user_id, **updates)
        if not user:
            raise UserNotFoundError
        return UserRead.model_validate(user)

    async def delete_user(self, user_id: uuid.UUID) -> None:
        deleted = await self.repo.delete(user_id)
        if not deleted:
            raise UserNotFoundError
