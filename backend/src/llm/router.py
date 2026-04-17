import uuid

from fastapi import APIRouter, Depends, Query, status

from src.auth.dependencies import get_current_user
from src.llm.dependencies import get_llm_config_service
from src.llm.schemas import LLMConfigCreate, LLMConfigRead, LLMConfigUpdate
from src.llm.service import LLMConfigService
from src.users.models import User

router = APIRouter(prefix="/llm-configs", tags=["LLM Configs"])


@router.post(
    "/",
    response_model=LLMConfigRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_llm_config(
    data: LLMConfigCreate,
    current_user: User = Depends(get_current_user),
    service: LLMConfigService = Depends(get_llm_config_service),
):
    return await service.create(current_user.id, data)


@router.get("/", response_model=list[LLMConfigRead])
async def list_llm_configs(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    service: LLMConfigService = Depends(get_llm_config_service),
):
    return await service.list(current_user.id, skip=skip, limit=limit)


@router.get("/{config_id}", response_model=LLMConfigRead)
async def get_llm_config(
    config_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: LLMConfigService = Depends(get_llm_config_service),
):
    return await service.get(config_id, current_user.id)


@router.patch("/{config_id}", response_model=LLMConfigRead)
async def update_llm_config(
    config_id: uuid.UUID,
    data: LLMConfigUpdate,
    current_user: User = Depends(get_current_user),
    service: LLMConfigService = Depends(get_llm_config_service),
):
    return await service.update(config_id, current_user.id, data)


@router.delete("/{config_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_llm_config(
    config_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: LLMConfigService = Depends(get_llm_config_service),
):
    await service.delete(config_id, current_user.id)
