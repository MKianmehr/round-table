import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.exceptions import (
    AgentAlreadyExistsError,
    AgentNotFoundError,
    InvalidAgentLLMCredentialError,
)
from src.agents.repository import AgentRepository
from src.agents.schemas import AgentCreate, AgentRead, AgentUpdate
from src.llm.repository import LLMCredentialRepository


class AgentService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = AgentRepository(session)
        self.llm_repo = LLMCredentialRepository(session)

    async def _assert_llm_credential_owned(
        self, llm_credential_id: uuid.UUID, user_id: uuid.UUID
    ) -> None:
        credential = await self.llm_repo.get_user_credential(llm_credential_id, user_id)
        if not credential:
            raise InvalidAgentLLMCredentialError

    async def create(self, user_id: uuid.UUID, data: AgentCreate) -> AgentRead:
        await self._assert_llm_credential_owned(data.llm_credential_id, user_id)
        payload = data.model_dump()
        try:
            agent = await self.repo.create(user_id=user_id, **payload)
        except IntegrityError as exc:
            await self.session.rollback()
            raise AgentAlreadyExistsError from exc
        return AgentRead.model_validate(agent)

    async def list(
        self, user_id: uuid.UUID, *, skip: int = 0, limit: int = 100
    ) -> list[AgentRead]:
        agents = await self.repo.list_user_agents(user_id, skip=skip, limit=limit)
        return [AgentRead.model_validate(a) for a in agents]

    async def get(self, agent_id: uuid.UUID, user_id: uuid.UUID) -> AgentRead:
        agent = await self.repo.get_user_agent(agent_id, user_id)
        if not agent:
            raise AgentNotFoundError
        return AgentRead.model_validate(agent)

    async def update(
        self,
        agent_id: uuid.UUID,
        user_id: uuid.UUID,
        data: AgentUpdate,
    ) -> AgentRead:
        agent = await self.repo.get_user_agent(agent_id, user_id)
        if not agent:
            raise AgentNotFoundError
        updates = data.model_dump(exclude_unset=True)
        if not updates:
            return AgentRead.model_validate(agent)
        if "llm_credential_id" in updates:
            await self._assert_llm_credential_owned(
                updates["llm_credential_id"], user_id
            )
        for key, value in updates.items():
            setattr(agent, key, value)
        try:
            await self.session.flush()
            await self.session.refresh(agent)
        except IntegrityError as exc:
            await self.session.rollback()
            raise AgentAlreadyExistsError from exc
        return AgentRead.model_validate(agent)

    async def delete(self, agent_id: uuid.UUID, user_id: uuid.UUID) -> None:
        agent = await self.repo.get_user_agent(agent_id, user_id)
        if not agent:
            raise AgentNotFoundError
        await self.repo.delete(agent_id)
