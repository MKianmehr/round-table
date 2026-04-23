"""Chat API schemas.

POST /chat accepts the Vercel AI SDK ``useChat`` payload shape (``{id,
messages: [{id, role, parts: [{type, text}]}]}``) plus three custom fields
shallow-merged from the frontend's ``sendMessage(_, {body: {...}})``:
``agent_ids``, ``mode``, ``max_rounds``.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from src.agents.schemas import AgentRead
from src.chat.models import MessageRole

__all__ = ["MessageRole"]


# ── Inbound (useChat shape + custom fields) ─────────────────────


class ChatMessagePart(BaseModel):
    """A single message part as sent by the Vercel AI SDK.

    We only extract user text — parts of other types are ignored by the
    server (files/tool outputs aren't echoed back on the resume path).
    """

    model_config = ConfigDict(extra="allow")

    type: str
    text: str | None = None


class ChatMessageIn(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str | None = None
    role: Literal["user", "assistant", "system"]
    parts: list[ChatMessagePart] = Field(default_factory=list)


class ChatRequest(BaseModel):
    """Top-level chat POST payload.

    ``id`` — ``ChatThread.id`` (client-generated; we honor it if the user owns
    it as a live thread, otherwise we create a new thread using it as the id).
    """

    model_config = ConfigDict(extra="allow")

    id: uuid.UUID | None = None
    messages: list[ChatMessageIn]
    agent_ids: list[uuid.UUID] = Field(default_factory=list)
    mode: Literal["ordered", "supervised"] = "ordered"
    max_rounds: int = Field(default=1, ge=1, le=10)


# ── Outbound (REST, not streaming) ─────────────────────────────


class ChatThreadCreate(BaseModel):
    title: str = Field(min_length=1, max_length=256)
    agent_ids: list[uuid.UUID] = Field(default_factory=list)


class ChatThreadAgentsUpdate(BaseModel):
    agent_ids: list[uuid.UUID] = Field(default_factory=list)


class ChatMessageRead(BaseModel):
    id: uuid.UUID
    thread_id: uuid.UUID
    role: MessageRole
    content: dict[str, Any]
    sender_name: str | None
    user_id: uuid.UUID | None
    agent_id: uuid.UUID | None
    error: str | None
    token_count: int | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatThreadRead(BaseModel):
    id: uuid.UUID
    title: str
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatThreadListItem(BaseModel):
    id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatThreadDetail(ChatThreadRead):
    messages: list[ChatMessageRead] = Field(default_factory=list)
    agents: list[AgentRead] = Field(default_factory=list)
