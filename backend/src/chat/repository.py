import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.chat.models import ChatMessage, ChatThread
from src.core.repository import BaseRepository


class ChatThreadRepository(BaseRepository[ChatThread]):
    def __init__(self, session: AsyncSession):
        super().__init__(ChatThread, session)

    async def get_user_threads(
        self, user_id: uuid.UUID, *, skip: int = 0, limit: int = 100
    ) -> list[ChatThread]:
        stmt = (
            select(ChatThread)
            .where(ChatThread.user_id == user_id)
            .order_by(ChatThread.updated_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_user_thread(
        self, thread_id: uuid.UUID, user_id: uuid.UUID
    ) -> ChatThread | None:
        stmt = select(ChatThread).where(
            ChatThread.id == thread_id,
            ChatThread.user_id == user_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()


class ChatMessageRepository(BaseRepository[ChatMessage]):
    def __init__(self, session: AsyncSession):
        super().__init__(ChatMessage, session)

    async def get_thread_messages(
        self, thread_id: uuid.UUID, *, skip: int = 0, limit: int = 100
    ) -> list[ChatMessage]:
        stmt = (
            select(ChatMessage)
            .where(ChatMessage.thread_id == thread_id)
            .order_by(ChatMessage.created_at.asc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create_message(
        self,
        thread_id: uuid.UUID,
        role: str,
        content: dict,
        sender_name: str | None = None,
    ) -> ChatMessage:
        return await self.create(
            thread_id=thread_id,
            role=role,
            content=content,
            sender_name=sender_name,
        )
