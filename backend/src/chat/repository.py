import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.chat.models import ChatMessage, ChatThread, MessageRole
from src.core.repository import BaseRepository


class ChatThreadRepository(BaseRepository[ChatThread]):
    def __init__(self, session: AsyncSession):
        super().__init__(ChatThread, session)

    async def get_user_threads(
        self, user_id: uuid.UUID, *, skip: int = 0, limit: int = 100
    ) -> list[ChatThread]:
        stmt = (
            select(ChatThread)
            .where(
                ChatThread.user_id == user_id,
                ChatThread.deleted.is_(False),
            )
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
            ChatThread.deleted.is_(False),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_thread_with_agents(
        self, thread_id: uuid.UUID, user_id: uuid.UUID
    ) -> ChatThread | None:
        """Thread lookup that explicitly eager-loads the agents roster.

        Management endpoints mutate ``thread.agents`` and read it back in the
        same request; making the eager load explicit documents the intent and
        keeps the path robust if the relationship's default loading strategy
        ever changes.
        """
        stmt = (
            select(ChatThread)
            .options(selectinload(ChatThread.agents))
            .where(
                ChatThread.id == thread_id,
                ChatThread.user_id == user_id,
                ChatThread.deleted.is_(False),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def soft_delete(self, thread: ChatThread) -> None:
        thread.deleted = True
        thread.deleted_at = datetime.now(UTC)
        await self.session.flush()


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
        role: MessageRole,
        content: dict,
        *,
        sender_name: str | None = None,
        user_id: uuid.UUID | None = None,
        agent_id: uuid.UUID | None = None,
        error: str | None = None,
        token_count: int | None = None,
    ) -> ChatMessage:
        return await self.create(
            thread_id=thread_id,
            role=role,
            content=content,
            sender_name=sender_name,
            user_id=user_id,
            agent_id=agent_id,
            error=error,
            token_count=token_count,
        )
