"""Round-table orchestration service.

Owns the pre-stream and post-stream workflow of ``POST /chat`` so the
router stays HTTP-only. This module is the ONLY service that touches
LangGraph + the streaming layer + ARQ — keeping that dependency footprint
out of ``chat/service.py`` (which remains cheap to import and unit-test).

Two public methods:

- :meth:`start_round_table` — pre-stream DB work, agent + summarizer
  construction, driver task creation. Returns ``(Emitter, Task)`` for the
  router to hand to :func:`src.chat.streaming.response.make_streaming_response`.
- :meth:`run_driver` — the task body: drive the graph, persist assistant
  rows on completion (via ``shielded_session``), enqueue ARQ extraction.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import timedelta
from typing import TYPE_CHECKING

from langchain_core.messages import HumanMessage

from src.agents.factory import build_agent_runtime
from src.agents.service import AgentService
from src.chat.schemas import ChatRequest
from src.chat.service import ChatService, latest_user_text
from src.chat.streaming import Emitter
from src.chat.streaming.adapter import AccumulatedTurn, drive
from src.core.config import get_settings
from src.core.database import get_session, shielded_session
from src.core.exceptions import BadRequestError
from src.graphs.round_table import initial_state, make_context
from src.llm.service import LLMCredentialService

if TYPE_CHECKING:
    from arq.connections import ArqRedis
    from fastapi import Request
    from langgraph.graph.state import CompiledStateGraph

    from src.core.resources import Resources

logger = logging.getLogger(__name__)


class ChatOrchestrationService:
    """Workflow for the streaming chat endpoint.

    Instances are cheap — held only for the duration of one request. The
    heavy things (``resources``, the compiled graph) are process-level
    singletons pulled from ``app.state`` and passed in by the router.
    """

    def __init__(
        self,
        *,
        resources: Resources,
        graph: CompiledStateGraph,
    ) -> None:
        self._resources = resources
        self._graph = graph

    async def start_round_table(
        self,
        *,
        user_id: uuid.UUID,
        body: ChatRequest,
        request: Request,
    ) -> tuple[Emitter, asyncio.Task[None]]:
        """Run the pre-stream DB work and kick off the driver task.

        Returns an ``Emitter`` + the background ``asyncio.Task`` running
        :meth:`run_driver`. The caller (router) wires both into a
        ``StreamingResponse``.
        """
        user_text = self._extract_user_text(body)
        self._validate_body(body, user_text)

        settings = get_settings()

        async with get_session() as session:
            chat = ChatService(session)
            thread = await chat.resolve_or_create_thread(
                body.id, user_id, title_fallback=user_text
            )
            await chat.save_user_message(thread.id, user_id, user_text)

            agents = await AgentService(session).load_for_chat(body.agent_ids, user_id)
            summarizer = await LLMCredentialService(session).get_memory_summarizer(
                user_id
            )
            runtimes = [
                build_agent_runtime(
                    agent,
                    resources=self._resources,
                    user_id=user_id,
                    thread_id=thread.id,
                    summarizer=summarizer,
                )
                for agent in agents
            ]

            await session.commit()
        # Session closed. Prior transcript lives in the LangGraph checkpointer
        # keyed by thread.id — we pass only the new user message here and
        # the add_messages reducer appends it.

        emitter = Emitter(maxsize=settings.stream.QUEUE_MAXSIZE)

        graph_input = initial_state(
            new_messages=[HumanMessage(content=user_text)],
            max_rounds=body.max_rounds,
            mode=body.mode,
            user_id=user_id,
            thread_id=thread.id,
        )
        graph_context = make_context(runtimes=runtimes, summarizer=summarizer)
        graph_config = {"configurable": {"thread_id": str(thread.id)}}

        driver_task = asyncio.create_task(
            self.run_driver(
                graph_input=graph_input,
                graph_config=graph_config,
                graph_context=graph_context,
                emitter=emitter,
                request=request,
                thread_id=thread.id,
            )
        )
        return emitter, driver_task

    async def run_driver(
        self,
        *,
        graph_input: dict,
        graph_config: dict,
        graph_context: dict,
        emitter: Emitter,
        request: Request,
        thread_id: uuid.UUID,
    ) -> None:
        """Drive the graph, persist assistant rows, enqueue memory extraction.

        Runs as a background task; exceptions surface via the SSE stream
        (the adapter emits an ``error`` part and closes cleanly). The
        persistence + enqueue stages in ``finally`` are best-effort — a
        failed DB write or a down Redis must NOT reopen the stream.
        """
        turns: list[AccumulatedTurn] = []
        try:
            turns = await drive(
                self._graph,
                graph_input,
                graph_config,
                emitter,
                context=graph_context,
                request=request,
            )
        finally:
            await self._persist_turns(thread_id, turns)
            await self._enqueue_memory_extraction(thread_id)

    @staticmethod
    def _extract_user_text(body: ChatRequest) -> str:
        return latest_user_text([m.model_dump(mode="json") for m in body.messages])

    @staticmethod
    def _validate_body(body: ChatRequest, user_text: str) -> None:
        if not user_text.strip():
            raise BadRequestError("Message text is required")
        if not body.agent_ids:
            raise BadRequestError(
                "Select at least one agent (agent_ids must not be empty)"
            )

    @staticmethod
    async def _persist_turns(
        thread_id: uuid.UUID, turns: list[AccumulatedTurn]
    ) -> None:
        if not turns:
            return
        try:
            async with shielded_session() as session:
                await ChatService(session).save_assistant_messages(thread_id, turns)
                await session.commit()
        except Exception:
            logger.exception(
                "Failed to persist assistant messages for thread %s", thread_id
            )

    async def _enqueue_memory_extraction(self, thread_id: uuid.UUID) -> None:
        arq: ArqRedis = self._resources.arq_redis
        try:
            await arq.enqueue_job(
                "extract_memories",
                str(thread_id),
                _defer_by=timedelta(seconds=5),
            )
        except Exception:
            logger.exception(
                "Failed to enqueue extract_memories for thread %s", thread_id
            )
