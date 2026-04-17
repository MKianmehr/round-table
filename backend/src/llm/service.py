import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.llm.exceptions import (
    LLMConfigAlreadyExistsError,
    LLMConfigInUseError,
    LLMConfigNotFoundError,
)
from src.llm.repository import LLMConfigRepository
from src.llm.schemas import LLMConfigCreate, LLMConfigRead, LLMConfigUpdate


class LLMConfigService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = LLMConfigRepository(session)

    async def create(self, user_id: uuid.UUID, data: LLMConfigCreate) -> LLMConfigRead:
        try:
            config = await self.repo.create(
                user_id=user_id,
                **data.model_dump(),
            )
        except IntegrityError as exc:
            await self.session.rollback()
            raise LLMConfigAlreadyExistsError from exc
        return LLMConfigRead.model_validate(config)

    async def list(
        self, user_id: uuid.UUID, *, skip: int = 0, limit: int = 100
    ) -> list[LLMConfigRead]:
        configs = await self.repo.list_user_configs(user_id, skip=skip, limit=limit)
        return [LLMConfigRead.model_validate(c) for c in configs]

    async def get(self, config_id: uuid.UUID, user_id: uuid.UUID) -> LLMConfigRead:
        config = await self.repo.get_user_config(config_id, user_id)
        if not config:
            raise LLMConfigNotFoundError
        return LLMConfigRead.model_validate(config)

    async def update(
        self,
        config_id: uuid.UUID,
        user_id: uuid.UUID,
        data: LLMConfigUpdate,
    ) -> LLMConfigRead:
        config = await self.repo.get_user_config(config_id, user_id)
        if not config:
            raise LLMConfigNotFoundError
        updates = data.model_dump(exclude_unset=True)
        if not updates:
            return LLMConfigRead.model_validate(config)
        for key, value in updates.items():
            setattr(config, key, value)
        try:
            await self.session.flush()
            await self.session.refresh(config)
        except IntegrityError as exc:
            await self.session.rollback()
            raise LLMConfigAlreadyExistsError from exc
        return LLMConfigRead.model_validate(config)

    async def delete(self, config_id: uuid.UUID, user_id: uuid.UUID) -> None:
        config = await self.repo.get_user_config(config_id, user_id)
        if not config:
            raise LLMConfigNotFoundError
        try:
            await self.repo.delete(config_id)
        except IntegrityError as exc:
            await self.session.rollback()
            raise LLMConfigInUseError from exc
