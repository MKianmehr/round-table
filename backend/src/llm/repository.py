import uuid

from sqlalchemy import select, update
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

    async def get_memory_credential(self, user_id: uuid.UUID) -> LLMCredential | None:
        """Return the credential this user has designated for memory tasks.

        Lookup order:
          1. The row with ``is_memory_default = True`` (at most one per user,
             enforced by a partial unique index).
          2. Fall back to the earliest-created credential the user owns.
          3. ``None`` if the user has no credentials.
        """
        flagged = await self.session.execute(
            select(LLMCredential)
            .where(
                LLMCredential.user_id == user_id,
                LLMCredential.is_memory_default.is_(True),
            )
            .limit(1)
        )
        cred = flagged.scalar_one_or_none()
        if cred is not None:
            return cred
        earliest = await self.session.execute(
            select(LLMCredential)
            .where(LLMCredential.user_id == user_id)
            .order_by(LLMCredential.created_at.asc())
            .limit(1)
        )
        return earliest.scalar_one_or_none()

    async def clear_memory_default(
        self, user_id: uuid.UUID, *, except_id: uuid.UUID | None = None
    ) -> None:
        """Unset ``is_memory_default`` on all of this user's credentials.

        Use before setting another row's flag to True so the partial unique
        index never sees two True rows mid-transaction.
        """
        stmt = (
            update(LLMCredential)
            .where(
                LLMCredential.user_id == user_id,
                LLMCredential.is_memory_default.is_(True),
            )
            .values(is_memory_default=False)
        )
        if except_id is not None:
            stmt = stmt.where(LLMCredential.id != except_id)
        await self.session.execute(stmt)
