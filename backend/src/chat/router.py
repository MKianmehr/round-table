"""Chat router — HTTP layer only.

Thread CRUD uses ``Depends(get_current_user)`` for DB-backed ``is_active``
enforcement. The streaming endpoint reads ``request.state.user_id`` from
``UserIdMiddleware`` (already-decoded JWT) to skip a pre-stream DB lookup,
and delegates the whole workflow to :class:`ChatOrchestrationService`.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, Request, status

from src.agents.schemas import AgentRead
from src.auth.dependencies import get_current_user
from src.chat.dependencies import get_chat_service
from src.chat.orchestration_service import ChatOrchestrationService
from src.chat.schemas import (
    ChatMessageRead,
    ChatRequest,
    ChatThreadAgentsUpdate,
    ChatThreadCreate,
    ChatThreadDetail,
    ChatThreadListItem,
    ChatThreadRead,
)
from src.chat.service import ChatService
from src.chat.streaming import make_streaming_response
from src.core.config import get_settings
from src.core.exceptions import UnauthorizedError
from src.users.models import User

router = APIRouter(prefix="/chat", tags=["Chat"])


# ── Thread CRUD ──────────────────────────────────────────────


@router.post(
    "/threads", response_model=ChatThreadRead, status_code=status.HTTP_201_CREATED
)
async def create_thread(
    data: ChatThreadCreate,
    current_user: User = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service),
):
    return await service.create_thread(current_user.id, data)


@router.get("/threads", response_model=list[ChatThreadListItem])
async def list_threads(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service),
):
    return await service.list_threads(current_user.id, skip=skip, limit=limit)


@router.get("/threads/{thread_id}", response_model=ChatThreadDetail)
async def get_thread(
    thread_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service),
):
    return await service.get_thread(thread_id, current_user.id)


@router.delete("/threads/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_thread(
    thread_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service),
):
    await service.delete_thread(thread_id, current_user.id)


@router.get("/threads/{thread_id}/messages", response_model=list[ChatMessageRead])
async def list_messages(
    thread_id: uuid.UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service),
):
    return await service.list_messages(
        thread_id, current_user.id, skip=skip, limit=limit
    )


# ── Thread ↔ Agents roster ───────────────────────────────────


@router.get("/threads/{thread_id}/agents", response_model=list[AgentRead])
async def list_thread_agents(
    thread_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service),
):
    return await service.list_thread_agents(thread_id, current_user.id)


@router.put("/threads/{thread_id}/agents", response_model=list[AgentRead])
async def replace_thread_agents(
    thread_id: uuid.UUID,
    body: ChatThreadAgentsUpdate,
    current_user: User = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service),
):
    return await service.set_thread_agents(thread_id, body.agent_ids, current_user.id)


@router.post(
    "/threads/{thread_id}/agents/{agent_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def add_thread_agent(
    thread_id: uuid.UUID,
    agent_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service),
):
    await service.add_thread_agent(thread_id, agent_id, current_user.id)


@router.delete(
    "/threads/{thread_id}/agents/{agent_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_thread_agent(
    thread_id: uuid.UUID,
    agent_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service),
):
    await service.remove_thread_agent(thread_id, agent_id, current_user.id)


# ── Round-table streaming endpoint ───────────────────────────


@router.post("")
async def post_chat(request: Request, body: ChatRequest):
    """Run the round-table graph and stream the Vercel AI SDK wire format."""
    user_id = _require_user_id(request)

    orchestration = ChatOrchestrationService(
        resources=request.app.state.resources,
        graph=request.app.state.orchestrator,
    )
    emitter, driver_task = await orchestration.start_round_table(
        user_id=user_id, body=body, request=request
    )

    return make_streaming_response(
        emitter,
        driver_task,
        heartbeat_seconds=get_settings().stream.HEARTBEAT_SECONDS,
    )


# ── Helpers ─────────────────────────────────────────────────


def _require_user_id(request: Request) -> uuid.UUID:
    user_id = getattr(request.state, "user_id", None)
    if not isinstance(user_id, uuid.UUID):
        raise UnauthorizedError("Missing or invalid bearer token")
    return user_id
