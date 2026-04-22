from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.service import AgentService
from src.core.dependencies import get_db


def get_agent_service(
    session: AsyncSession = Depends(get_db),
) -> AgentService:
    return AgentService(session)
