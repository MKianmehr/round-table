import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.repository import BaseRepository
from src.llm.models import LLMCredential


class LLMCredentialRepository(BaseRepository[LLMCredential]):
    def __init__(self, session: AsyncSession):
        super().__init__(LLMCredential, session)

    async def get_user_credential(
        self, credential_id: uuid.UUID, user_id: uuid.UUID
    ) -> LLMCredential | None:
        stmt = select(LLMCredential).where(
            LLMCredential.id == credential_id,
            LLMCredential.user_id == user_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_user_credentials(
        self, user_id: uuid.UUID, *, skip: int = 0, limit: int = 100
    ) -> list[LLMCredential]:
        stmt = (
            select(LLMCredential)
            .where(LLMCredential.user_id == user_id)
            .order_by(LLMCredential.updated_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
