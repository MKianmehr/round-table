from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.chat.service import ChatService
from src.core.dependencies import get_db


def get_chat_service(session: AsyncSession = Depends(get_db)) -> ChatService:
    return ChatService(session)
