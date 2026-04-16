import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from src.chat.models import MessageRole

__all__ = ["MessageRole"]


# ── Request Schemas ──────────────────────────────────────────


class ChatThreadCreate(BaseModel):
    title: str = Field(min_length=1, max_length=256)


class NewChatRequest(BaseModel):
    user_query: str = Field(min_length=1)
    participants: list[str] = Field(min_length=1, max_length=10)
    topic: str = Field(min_length=1, max_length=500)


# ── Response Schemas ─────────────────────────────────────────


class ChatMessageRead(BaseModel):
    id: uuid.UUID
    thread_id: uuid.UUID
    role: MessageRole
    content: dict
    sender_name: str | None
    user_id: uuid.UUID | None
    assistant_id: uuid.UUID | None
    error: str | None
    token_count: int | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatThreadRead(BaseModel):
    id: uuid.UUID
    title: str
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ChatThreadListItem(BaseModel):
    id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ChatThreadDetail(ChatThreadRead):
    messages: list[ChatMessageRead] = []
