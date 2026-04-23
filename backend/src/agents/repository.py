import uuid
from collections.abc import Sequence

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.agents.models import Agent
from src.core.repository import BaseRepository


class AgentRepository(BaseRepository[Agent]):
    def __init__(self, session: AsyncSession):
        super().__init__(Agent, session)

    async def list_by_ids_with_credential(
        self, agent_ids: Sequence[uuid.UUID]
    ) -> list[Agent]:
        """Fetch agents by id with ``Agent.llm_credential`` eager-loaded.

        No visibility or active checks — the service layer enforces those.
        Eager-loading the credential is required because the chat hot path
        constructs LLMs from it; lazy loading would trigger N+1 selects
        during streaming (sometimes on a closed session).
        """
        if not agent_ids:
            return []
        stmt = (
            select(Agent)
            .options(selectinload(Agent.llm_credential))
            .where(Agent.id.in_(agent_ids))
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_user_agent(
        self, agent_id: uuid.UUID, user_id: uuid.UUID
    ) -> Agent | None:
        """Get an agent the user can read: own row OR public from any user."""
        stmt = select(Agent).where(
            Agent.id == agent_id,
            or_(Agent.user_id == user_id, Agent.is_public.is_(True)),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_owned_agent(
        self, agent_id: uuid.UUID, user_id: uuid.UUID
    ) -> Agent | None:
        """Strict ownership lookup — used by update/delete."""
        stmt = select(Agent).where(
            Agent.id == agent_id,
            Agent.user_id == user_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_user_agents(
        self, user_id: uuid.UUID, *, skip: int = 0, limit: int = 100
    ) -> list[Agent]:
        """List own agents + public agents from any user."""
        stmt = (
            select(Agent)
            .where(or_(Agent.user_id == user_id, Agent.is_public.is_(True)))
            .order_by(Agent.updated_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
