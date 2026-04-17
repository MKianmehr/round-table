import uuid

from fastapi import APIRouter, Depends, Query, status

from src.assistants.dependencies import get_assistant_service
from src.assistants.schemas import AssistantCreate, AssistantRead, AssistantUpdate
from src.assistants.service import AssistantService
from src.auth.dependencies import get_current_user
from src.users.models import User

router = APIRouter(prefix="/assistants", tags=["Assistants"])


@router.post(
    "/",
    response_model=AssistantRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_assistant(
    data: AssistantCreate,
    current_user: User = Depends(get_current_user),
    service: AssistantService = Depends(get_assistant_service),
):
    return await service.create(current_user.id, data)


@router.get("/", response_model=list[AssistantRead])
async def list_assistants(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    service: AssistantService = Depends(get_assistant_service),
):
    return await service.list(current_user.id, skip=skip, limit=limit)


@router.get("/{assistant_id}", response_model=AssistantRead)
async def get_assistant(
    assistant_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: AssistantService = Depends(get_assistant_service),
):
    return await service.get(assistant_id, current_user.id)


@router.patch("/{assistant_id}", response_model=AssistantRead)
async def update_assistant(
    assistant_id: uuid.UUID,
    data: AssistantUpdate,
    current_user: User = Depends(get_current_user),
    service: AssistantService = Depends(get_assistant_service),
):
    return await service.update(assistant_id, current_user.id, data)


@router.delete("/{assistant_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_assistant(
    assistant_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: AssistantService = Depends(get_assistant_service),
):
    await service.delete(assistant_id, current_user.id)
