"""Chat service — thread CRUD + message rehydration + persistence helpers.

All reads go through ``ChatThreadRepository.get_user_thread`` /
``list_user_threads`` which already filter ``deleted == False``. Streaming
persistence (user + assistant rows) is separated out so the router can call
it after the stream completes under ``shielded_session``.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Iterable

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from sqlalchemy.ext.asyncio import AsyncSession

from src.chat.exceptions import ChatThreadNotFoundError
from src.chat.models import ChatMessage, ChatThread, MessageRole
from src.chat.repository import ChatMessageRepository, ChatThreadRepository
from src.chat.schemas import (
    ChatMessageRead,
    ChatThreadCreate,
    ChatThreadDetail,
    ChatThreadListItem,
    ChatThreadRead,
)


class ChatService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.thread_repo = ChatThreadRepository(session)
        self.message_repo = ChatMessageRepository(session)

    # ── Thread CRUD ─────────────────────────────────────────

    async def create_thread(
        self, user_id: uuid.UUID, data: ChatThreadCreate
    ) -> ChatThreadRead:
        thread = await self.thread_repo.create(title=data.title, user_id=user_id)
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
        thread = await self.thread_repo.get_user_thread(thread_id, user_id)
        if not thread:
            raise ChatThreadNotFoundError
        messages = await self.message_repo.get_thread_messages(
            thread_id, skip=skip, limit=limit
        )
        return [ChatMessageRead.model_validate(m) for m in messages]

    # ── Streaming-path helpers ──────────────────────────────

    async def resolve_or_create_thread(
        self,
        thread_id: uuid.UUID | None,
        user_id: uuid.UUID,
        *,
        title_fallback: str,
    ) -> ChatThread:
        """Return a live thread owned by ``user_id``.

        If ``thread_id`` is None OR not a live owned thread, create a new one
        using the supplied id (if provided — keeps client/server ids in sync
        for the Vercel ``useChat({id})`` contract).
        """
        if thread_id is not None:
            existing = await self.thread_repo.get_user_thread(thread_id, user_id)
            if existing is not None:
                return existing
        title = title_fallback.strip()[:60] or "New chat"
        thread = ChatThread(
            id=thread_id or uuid.uuid4(),
            title=title,
            user_id=user_id,
        )
        self.session.add(thread)
        await self.session.flush()
        await self.session.refresh(thread)
        return thread

    async def save_user_message(
        self, thread_id: uuid.UUID, user_id: uuid.UUID, text: str
    ) -> ChatMessage:
        return await self.message_repo.create_message(
            thread_id=thread_id,
            role=MessageRole.USER,
            content={"text": text},
            user_id=user_id,
        )

    async def save_assistant_message(
        self,
        *,
        thread_id: uuid.UUID,
        agent_id: uuid.UUID,
        agent_name: str,
        text: str,
        thinking: str | None = None,
    ) -> ChatMessage:
        content: dict = {"text": text}
        if thinking:
            content["thinking"] = thinking
        return await self.message_repo.create_message(
            thread_id=thread_id,
            role=MessageRole.ASSISTANT,
            content=content,
            sender_name=agent_name,
            agent_id=agent_id,
        )

    async def save_assistant_messages(
        self, thread_id: uuid.UUID, turns: Iterable
    ) -> None:
        """Bulk-save accumulated turns from the streaming driver in one flush.

        ``turns`` is iterated as ``AccumulatedTurn`` from the streaming layer
        but typed loosely here to keep the chat package free of streaming imports.
        """
        rows: list[ChatMessage] = []
        for turn in turns:
            text = getattr(turn, "text", "")
            if not text:
                continue
            content: dict = {"text": text}
            thinking = getattr(turn, "thinking", "")
            if thinking:
                content["thinking"] = thinking
            rows.append(
                ChatMessage(
                    thread_id=thread_id,
                    role=MessageRole.ASSISTANT,
                    content=content,
                    sender_name=getattr(turn, "agent_name", None),
                    agent_id=getattr(turn, "agent_id", None),
                )
            )
        if rows:
            self.session.add_all(rows)
            await self.session.flush()

    async def rehydrate_messages(
        self, thread_id: uuid.UUID, *, limit: int = 500
    ) -> list[BaseMessage]:
        """Convert persisted ``ChatMessage`` rows to LangChain messages.

        - USER      → HumanMessage(text)
        - ASSISTANT → AIMessage(text, name=sender_name, kwargs.agent_id=...)
        - SYSTEM    → SystemMessage(text)
        - TOOL      → ToolMessage reconstructed from content dict
        """
        rows = await self.message_repo.get_thread_messages(
            thread_id, skip=0, limit=limit
        )
        out: list[BaseMessage] = []
        for row in rows:
            content = row.content or {}
            if row.role == MessageRole.USER:
                out.append(HumanMessage(content=str(content.get("text") or "")))
            elif row.role == MessageRole.ASSISTANT:
                out.append(
                    AIMessage(
                        content=str(content.get("text") or ""),
                        name=row.sender_name or "assistant",
                        additional_kwargs={
                            "agent_id": str(row.agent_id) if row.agent_id else "",
                        },
                    )
                )
            elif row.role == MessageRole.SYSTEM:
                out.append(SystemMessage(content=str(content.get("text") or "")))
            elif row.role == MessageRole.TOOL:
                tool_call_id = str(content.get("tool_call_id") or row.id)
                output = content.get("output")
                out.append(
                    ToolMessage(
                        content=json.dumps(output) if output is not None else "",
                        tool_call_id=tool_call_id,
                        name=str(content.get("name") or ""),
                    )
                )
        return out


def latest_user_text(messages: list[dict]) -> str:
    """Extract the latest USER message's concatenated text parts.

    Matches the Vercel AI SDK v5 ``parts`` shape: last message → filter parts
    with ``type == "text"`` → concat ``text`` fields.
    """
    if not messages:
        return ""
    last = messages[-1]
    if last.get("role") != "user":
        return ""
    parts = last.get("parts") or []
    return "".join(str(p.get("text") or "") for p in parts if p.get("type") == "text")
