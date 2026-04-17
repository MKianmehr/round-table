import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.llm.exceptions import (
    LLMCredentialAlreadyExistsError,
    LLMCredentialInUseError,
    LLMCredentialNotFoundError,
)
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
        try:
            credential = await self.repo.create(
                user_id=user_id,
                **data.model_dump(),
            )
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
