import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.assistants.exceptions import (
    AssistantAlreadyExistsError,
    AssistantNotFoundError,
    InvalidAssistantLLMCredentialError,
)
from src.assistants.repository import AssistantRepository
from src.assistants.schemas import AssistantCreate, AssistantRead, AssistantUpdate
from src.llm.repository import LLMCredentialRepository


class AssistantService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = AssistantRepository(session)
        self.llm_repo = LLMCredentialRepository(session)

    async def _assert_llm_credential_owned(
        self, llm_credential_id: uuid.UUID, user_id: uuid.UUID
    ) -> None:
        credential = await self.llm_repo.get_user_credential(llm_credential_id, user_id)
        if not credential:
            raise InvalidAssistantLLMCredentialError

    async def create(self, user_id: uuid.UUID, data: AssistantCreate) -> AssistantRead:
        await self._assert_llm_credential_owned(data.llm_credential_id, user_id)
        payload = data.model_dump()
        try:
            assistant = await self.repo.create(user_id=user_id, **payload)
        except IntegrityError as exc:
            await self.session.rollback()
            raise AssistantAlreadyExistsError from exc
        return AssistantRead.model_validate(assistant)

    async def list(
        self, user_id: uuid.UUID, *, skip: int = 0, limit: int = 100
    ) -> list[AssistantRead]:
        assistants = await self.repo.list_user_assistants(
            user_id, skip=skip, limit=limit
        )
        return [AssistantRead.model_validate(a) for a in assistants]

    async def get(self, assistant_id: uuid.UUID, user_id: uuid.UUID) -> AssistantRead:
        assistant = await self.repo.get_user_assistant(assistant_id, user_id)
        if not assistant:
            raise AssistantNotFoundError
        return AssistantRead.model_validate(assistant)

    async def update(
        self,
        assistant_id: uuid.UUID,
        user_id: uuid.UUID,
        data: AssistantUpdate,
    ) -> AssistantRead:
        assistant = await self.repo.get_user_assistant(assistant_id, user_id)
        if not assistant:
            raise AssistantNotFoundError
        updates = data.model_dump(exclude_unset=True)
        if not updates:
            return AssistantRead.model_validate(assistant)
        if "llm_credential_id" in updates:
            await self._assert_llm_credential_owned(
                updates["llm_credential_id"], user_id
            )
        for key, value in updates.items():
            setattr(assistant, key, value)
        try:
            await self.session.flush()
            await self.session.refresh(assistant)
        except IntegrityError as exc:
            await self.session.rollback()
            raise AssistantAlreadyExistsError from exc
        return AssistantRead.model_validate(assistant)

    async def delete(self, assistant_id: uuid.UUID, user_id: uuid.UUID) -> None:
        assistant = await self.repo.get_user_assistant(assistant_id, user_id)
        if not assistant:
            raise AssistantNotFoundError
        await self.repo.delete(assistant_id)
