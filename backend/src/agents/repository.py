import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.models import Agent
from src.core.repository import BaseRepository


class AgentRepository(BaseRepository[Agent]):
    def __init__(self, session: AsyncSession):
        super().__init__(Agent, session)

    async def get_user_agent(
        self, agent_id: uuid.UUID, user_id: uuid.UUID
    ) -> Agent | None:
        stmt = select(Agent).where(
            Agent.id == agent_id,
            Agent.user_id == user_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_user_agents(
        self, user_id: uuid.UUID, *, skip: int = 0, limit: int = 100
    ) -> list[Agent]:
        stmt = (
            select(Agent)
            .where(Agent.user_id == user_id)
            .order_by(Agent.updated_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
