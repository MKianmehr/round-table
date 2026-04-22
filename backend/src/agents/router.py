import uuid

from fastapi import APIRouter, Depends, Query, status

from src.agents.dependencies import get_agent_service
from src.agents.schemas import AgentCreate, AgentRead, AgentUpdate
from src.agents.service import AgentService
from src.auth.dependencies import get_current_user
from src.users.models import User

router = APIRouter(prefix="/agents", tags=["Agents"])


@router.post(
    "/",
    response_model=AgentRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_agent(
    data: AgentCreate,
    current_user: User = Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
):
    return await service.create(current_user.id, data)


@router.get("/", response_model=list[AgentRead])
async def list_agents(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
):
    return await service.list(current_user.id, skip=skip, limit=limit)


@router.get("/{agent_id}", response_model=AgentRead)
async def get_agent(
    agent_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
):
    return await service.get(agent_id, current_user.id)


@router.patch("/{agent_id}", response_model=AgentRead)
async def update_agent(
    agent_id: uuid.UUID,
    data: AgentUpdate,
    current_user: User = Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
):
    return await service.update(agent_id, current_user.id, data)


@router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_agent(
    agent_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
):
    await service.delete(agent_id, current_user.id)
