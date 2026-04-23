import uuid

from langchain_core.language_models import BaseChatModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.llm.exceptions import (
    LLMCredentialAlreadyExistsError,
    LLMCredentialInUseError,
    LLMCredentialNotFoundError,
)
from src.llm.factory import build_summarizer_model
from src.llm.repository import LLMCredentialRepository
from src.llm.schemas import (
    LLMCredentialCreate,
    LLMCredentialRead,
    LLMCredentialUpdate,
)


class LLMCredentialService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = LLMCredentialRepository(session)

    async def create(
        self, user_id: uuid.UUID, data: LLMCredentialCreate
    ) -> LLMCredentialRead:
        payload = data.model_dump()
        if payload.get("is_memory_default"):
            # Clear any existing flag on this user first so the partial
            # unique index never sees two True rows at commit time.
            await self.repo.clear_memory_default(user_id)
        try:
            credential = await self.repo.create(user_id=user_id, **payload)
        except IntegrityError as exc:
            await self.session.rollback()
            raise LLMCredentialAlreadyExistsError from exc
        return LLMCredentialRead.model_validate(credential)

    async def list(
        self, user_id: uuid.UUID, *, skip: int = 0, limit: int = 100
    ) -> list[LLMCredentialRead]:
        credentials = await self.repo.list_user_credentials(
            user_id, skip=skip, limit=limit
        )
        return [LLMCredentialRead.model_validate(c) for c in credentials]

    async def get(
        self, credential_id: uuid.UUID, user_id: uuid.UUID
    ) -> LLMCredentialRead:
        credential = await self.repo.get_user_credential(credential_id, user_id)
        if not credential:
            raise LLMCredentialNotFoundError
        return LLMCredentialRead.model_validate(credential)

    async def update(
        self,
        credential_id: uuid.UUID,
        user_id: uuid.UUID,
        data: LLMCredentialUpdate,
    ) -> LLMCredentialRead:
        credential = await self.repo.get_user_credential(credential_id, user_id)
        if not credential:
            raise LLMCredentialNotFoundError
        updates = data.model_dump(exclude_unset=True)
        if not updates:
            return LLMCredentialRead.model_validate(credential)
        if updates.get("is_memory_default") is True:
            await self.repo.clear_memory_default(user_id, except_id=credential_id)
        for key, value in updates.items():
            setattr(credential, key, value)
        try:
            await self.session.flush()
            await self.session.refresh(credential)
        except IntegrityError as exc:
            await self.session.rollback()
            raise LLMCredentialAlreadyExistsError from exc
        return LLMCredentialRead.model_validate(credential)

    async def delete(self, credential_id: uuid.UUID, user_id: uuid.UUID) -> None:
        credential = await self.repo.get_user_credential(credential_id, user_id)
        if not credential:
            raise LLMCredentialNotFoundError
        try:
            await self.repo.delete(credential_id)
        except IntegrityError as exc:
            await self.session.rollback()
            raise LLMCredentialInUseError from exc

    async def get_memory_summarizer(self, user_id: uuid.UUID) -> BaseChatModel | None:
        """Build the summarizer LLM for this user, or None if they have none.

        Picks the credential flagged ``is_memory_default``; falls back to
        the user's earliest-created credential. Used by orchestrator
        compress + supervised router + agent factory's
        SummarizationMiddleware + the background memory extractor.
        """
        credential = await self.repo.get_memory_credential(user_id)
        if credential is None:
            return None
        return build_summarizer_model(credential)
