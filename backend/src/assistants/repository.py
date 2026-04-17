import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.assistants.models import Assistant
from src.core.repository import BaseRepository


class AssistantRepository(BaseRepository[Assistant]):
    def __init__(self, session: AsyncSession):
        super().__init__(Assistant, session)

    async def get_user_assistant(
        self, assistant_id: uuid.UUID, user_id: uuid.UUID
    ) -> Assistant | None:
        stmt = select(Assistant).where(
            Assistant.id == assistant_id,
            Assistant.user_id == user_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_user_assistants(
        self, user_id: uuid.UUID, *, skip: int = 0, limit: int = 100
    ) -> list[Assistant]:
        stmt = (
            select(Assistant)
            .where(Assistant.user_id == user_id)
            .order_by(Assistant.updated_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
