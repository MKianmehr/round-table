import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.repository import BaseRepository
from src.llm.models import LLMConfig


class LLMConfigRepository(BaseRepository[LLMConfig]):
    def __init__(self, session: AsyncSession):
        super().__init__(LLMConfig, session)

    async def get_user_config(
        self, config_id: uuid.UUID, user_id: uuid.UUID
    ) -> LLMConfig | None:
        stmt = select(LLMConfig).where(
            LLMConfig.id == config_id,
            LLMConfig.user_id == user_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_user_configs(
        self, user_id: uuid.UUID, *, skip: int = 0, limit: int = 100
    ) -> list[LLMConfig]:
        stmt = (
            select(LLMConfig)
            .where(LLMConfig.user_id == user_id)
            .order_by(LLMConfig.updated_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
