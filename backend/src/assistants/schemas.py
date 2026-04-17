import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class StarterMessage(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=2000)


class AssistantCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    icon: str | None = Field(default=None, max_length=50)
    system_prompt: str = Field(min_length=1)
    tools: list[str] = Field(default_factory=list)
    starter_messages: list[StarterMessage] = Field(default_factory=list)
    is_public: bool = False
    is_active: bool = True
    llm_credential_id: uuid.UUID


class AssistantUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    icon: str | None = Field(default=None, max_length=50)
    system_prompt: str | None = Field(default=None, min_length=1)
    tools: list[str] | None = None
    starter_messages: list[StarterMessage] | None = None
    is_public: bool | None = None
    is_active: bool | None = None
    llm_credential_id: uuid.UUID | None = None


class AssistantRead(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    icon: str | None
    system_prompt: str
    tools: list[str]
    starter_messages: list[StarterMessage]
    is_public: bool
    is_active: bool
    llm_credential_id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
