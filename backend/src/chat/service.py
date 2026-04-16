import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.chat.exceptions import ChatThreadNotFoundError
from src.chat.models import ChatMessage
from src.chat.repository import ChatMessageRepository, ChatThreadRepository
from src.chat.schemas import (
    ChatMessageRead,
    ChatThreadCreate,
    ChatThreadDetail,
    ChatThreadListItem,
    ChatThreadRead,
    MessageRole,
)


class ChatService:
    def __init__(self, session: AsyncSession):
        self.thread_repo = ChatThreadRepository(session)
        self.message_repo = ChatMessageRepository(session)

    async def create_thread(
        self, user_id: uuid.UUID, data: ChatThreadCreate
    ) -> ChatThreadRead:
        thread = await self.thread_repo.create(
            title=data.title,
            user_id=user_id,
        )
        return ChatThreadRead.model_validate(thread)

    async def list_threads(
        self, user_id: uuid.UUID, *, skip: int = 0, limit: int = 100
    ) -> list[ChatThreadListItem]:
        threads = await self.thread_repo.get_user_threads(
            user_id, skip=skip, limit=limit
        )
        return [ChatThreadListItem.model_validate(t) for t in threads]

    async def get_thread(
        self, thread_id: uuid.UUID, user_id: uuid.UUID
    ) -> ChatThreadDetail:
        thread = await self.thread_repo.get_user_thread(thread_id, user_id)
        if not thread:
            raise ChatThreadNotFoundError
        return ChatThreadDetail.model_validate(thread)

    async def delete_thread(self, thread_id: uuid.UUID, user_id: uuid.UUID) -> None:
        thread = await self.thread_repo.get_user_thread(thread_id, user_id)
        if not thread:
            raise ChatThreadNotFoundError
        await self.thread_repo.soft_delete(thread)

    async def list_messages(
        self,
        thread_id: uuid.UUID,
        user_id: uuid.UUID,
        *,
        skip: int = 0,
        limit: int = 100,
    ) -> list[ChatMessageRead]:
        # Verify ownership
        thread = await self.thread_repo.get_user_thread(thread_id, user_id)
        if not thread:
            raise ChatThreadNotFoundError
        messages = await self.message_repo.get_thread_messages(
            thread_id, skip=skip, limit=limit
        )
        return [ChatMessageRead.model_validate(m) for m in messages]

    async def save_user_message(
        self, thread_id: uuid.UUID, user_id: uuid.UUID, content: dict
    ) -> ChatMessage:
        return await self.message_repo.create_message(
            thread_id=thread_id,
            role=MessageRole.USER,
            content=content,
            user_id=user_id,
        )
