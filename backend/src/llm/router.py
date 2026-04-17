import uuid

from fastapi import APIRouter, Depends, Query, status

from src.auth.dependencies import get_current_user
from src.llm.dependencies import get_llm_credential_service
from src.llm.providers import list_wellknown_providers
from src.llm.schemas import (
    LLMCredentialCreate,
    LLMCredentialRead,
    LLMCredentialUpdate,
    LLMProviderDescriptor,
)
from src.llm.service import LLMCredentialService
from src.users.models import User

router = APIRouter(prefix="/llm-credentials", tags=["LLM Credentials"])


@router.get("/providers", response_model=list[LLMProviderDescriptor])
async def list_available_providers(
    _current_user: User = Depends(get_current_user),
):
    return list_wellknown_providers()


@router.post(
    "/",
    response_model=LLMCredentialRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_llm_credential(
    data: LLMCredentialCreate,
    current_user: User = Depends(get_current_user),
    service: LLMCredentialService = Depends(get_llm_credential_service),
):
    return await service.create(current_user.id, data)


@router.get("/", response_model=list[LLMCredentialRead])
async def list_llm_credentials(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    service: LLMCredentialService = Depends(get_llm_credential_service),
):
    return await service.list(current_user.id, skip=skip, limit=limit)


@router.get("/{credential_id}", response_model=LLMCredentialRead)
async def get_llm_credential(
    credential_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: LLMCredentialService = Depends(get_llm_credential_service),
):
    return await service.get(credential_id, current_user.id)


@router.patch("/{credential_id}", response_model=LLMCredentialRead)
async def update_llm_credential(
    credential_id: uuid.UUID,
    data: LLMCredentialUpdate,
    current_user: User = Depends(get_current_user),
    service: LLMCredentialService = Depends(get_llm_credential_service),
):
    return await service.update(credential_id, current_user.id, data)


@router.delete("/{credential_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_llm_credential(
    credential_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: LLMCredentialService = Depends(get_llm_credential_service),
):
    await service.delete(credential_id, current_user.id)
