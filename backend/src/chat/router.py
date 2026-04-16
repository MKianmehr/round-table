import uuid

from fastapi import APIRouter, Depends, Query, status
from starlette.responses import StreamingResponse

from src.auth.dependencies import get_current_user
from src.chat.dependencies import get_chat_service
from src.chat.schemas import (
    ChatMessageRead,
    ChatThreadCreate,
    ChatThreadDetail,
    ChatThreadListItem,
    ChatThreadRead,
    NewChatRequest,
)
from src.chat.service import ChatService
from src.chat.streaming import stream_round_table
from src.core.database import get_session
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


# ── Messages ─────────────────────────────────────────────────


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


@router.post("/threads/{thread_id}/messages")
async def send_message(
    thread_id: uuid.UUID,
    data: NewChatRequest,
    current_user: User = Depends(get_current_user),
):
    """Send a message and stream the Round Table discussion as SSE.

    Flow:
      1. Verify thread ownership and save the user message (short-lived session)
      2. Release DB connection back to pool
      3. Return SSE StreamingResponse (no connection held during LLM streaming)
      4. Post-stream: assistant messages saved via shielded_session()
    """
    # Pre-stream DB work with explicit session lifetime
    async with get_session() as session:
        from src.chat.service import ChatService

        service = ChatService(session)
        # Verify the user owns this thread (raises 404 if not)
        await service.get_thread(thread_id, current_user.id)
        # Persist the user's message before streaming begins
        await service.save_user_message(
            thread_id=thread_id,
            user_id=current_user.id,
            content={
                "text": data.user_query,
                "metadata": {
                    "participants": data.participants,
                    "topic": data.topic,
                },
            },
        )
        await session.commit()
    # Session closed — connection returned to pool

    return StreamingResponse(
        stream_round_table(
            thread_id=thread_id,
            user_query=data.user_query,
            participants=data.participants,
            topic=data.topic,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
            "x-vercel-ai-ui-message-stream": "v1",
        },
    )
