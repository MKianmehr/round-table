from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.assistants.service import AssistantService
from src.core.dependencies import get_db


def get_assistant_service(
    session: AsyncSession = Depends(get_db),
) -> AssistantService:
    return AssistantService(session)
