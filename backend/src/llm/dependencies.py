from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import get_db
from src.llm.service import LLMCredentialService


def get_llm_credential_service(
    session: AsyncSession = Depends(get_db),
) -> LLMCredentialService:
    return LLMCredentialService(session)
