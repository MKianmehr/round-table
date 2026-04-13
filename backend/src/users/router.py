import uuid

from fastapi import APIRouter, Depends, Query, status

from src.auth.dependencies import get_current_user, require_admin
from src.users.dependencies import get_user_service
from src.users.models import User
from src.users.schemas import UserAdminUpdate, UserRead, UserUpdate
from src.users.service import UserService

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserRead)
async def get_me(current_user: User = Depends(get_current_user)):
    return UserRead.model_validate(current_user)


@router.patch("/me", response_model=UserRead)
async def update_me(
    data: UserUpdate,
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
):
    return await service.update_user(current_user.id, data)


@router.get("/", response_model=list[UserRead])
async def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    _admin: User = Depends(require_admin),
    service: UserService = Depends(get_user_service),
):
    return await service.list_users(skip=skip, limit=limit)


@router.get("/{user_id}", response_model=UserRead)
async def get_user(
    user_id: uuid.UUID,
    _admin: User = Depends(require_admin),
    service: UserService = Depends(get_user_service),
):
    return await service.get_user(user_id)


@router.patch("/{user_id}", response_model=UserRead)
async def update_user(
    user_id: uuid.UUID,
    data: UserAdminUpdate,
    _admin: User = Depends(require_admin),
    service: UserService = Depends(get_user_service),
):
    return await service.update_user(user_id, data)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: uuid.UUID,
    _admin: User = Depends(require_admin),
    service: UserService = Depends(get_user_service),
):
    await service.delete_user(user_id)
