from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import get_db
from src.llm.service import LLMConfigService


def get_llm_config_service(
    session: AsyncSession = Depends(get_db),
) -> LLMConfigService:
    return LLMConfigService(session)
