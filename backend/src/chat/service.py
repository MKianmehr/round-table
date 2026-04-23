"""Chat service — thread CRUD + message rehydration + persistence helpers.

All reads go through ``ChatThreadRepository.get_user_thread`` /
``list_user_threads`` which already filter ``deleted == False``. Streaming
persistence (user + assistant rows) is separated out so the router can call
it after the stream completes under ``shielded_session``.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Iterable, Sequence

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.schemas import AgentRead
from src.agents.service import AgentService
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
        # Validate agent ids first so a failure doesn't leave an orphan thread
        # behind (the session would rollback anyway, but fail-fast is clearer).
        agents_to_assign: list = []
        if data.agent_ids:
            agents_to_assign = await AgentService(self.session).load_for_chat(
                data.agent_ids, user_id
            )
        thread = await self.thread_repo.create(title=data.title, user_id=user_id)
        if agents_to_assign:
            thread.agents = agents_to_assign
            await self.session.flush()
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

    # ── Thread ↔ Agents roster ──────────────────────────────

    async def list_thread_agents(
        self, thread_id: uuid.UUID, user_id: uuid.UUID
    ) -> list[AgentRead]:
        thread = await self.thread_repo.get_user_thread_with_agents(thread_id, user_id)
        if not thread:
            raise ChatThreadNotFoundError
        return [AgentRead.model_validate(a) for a in thread.agents]

    async def set_thread_agents(
        self,
        thread_id: uuid.UUID,
        agent_ids: Sequence[uuid.UUID],
        user_id: uuid.UUID,
    ) -> list[AgentRead]:
        thread = await self.thread_repo.get_user_thread_with_agents(thread_id, user_id)
        if not thread:
            raise ChatThreadNotFoundError
        agents_to_assign: list = []
        if agent_ids:
            agents_to_assign = await AgentService(self.session).load_for_chat(
                list(agent_ids), user_id
            )
        thread.agents = agents_to_assign
        await self.session.flush()
        return [AgentRead.model_validate(a) for a in thread.agents]

    async def add_thread_agent(
        self, thread_id: uuid.UUID, agent_id: uuid.UUID, user_id: uuid.UUID
    ) -> None:
        thread = await self.thread_repo.get_user_thread_with_agents(thread_id, user_id)
        if not thread:
            raise ChatThreadNotFoundError
        agents = await AgentService(self.session).load_for_chat([agent_id], user_id)
        agent = agents[0]
        if agent.id not in {a.id for a in thread.agents}:
            thread.agents.append(agent)
            await self.session.flush()

    async def remove_thread_agent(
        self, thread_id: uuid.UUID, agent_id: uuid.UUID, user_id: uuid.UUID
    ) -> None:
        thread = await self.thread_repo.get_user_thread_with_agents(thread_id, user_id)
        if not thread:
            raise ChatThreadNotFoundError
        for agent in list(thread.agents):
            if agent.id == agent_id:
                thread.agents.remove(agent)
                await self.session.flush()
                return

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
