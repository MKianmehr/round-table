import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from src.llm.models import LLMProvider


class LLMCredentialCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    provider: LLMProvider
    api_key: str = Field(min_length=1)


class LLMCredentialUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    provider: LLMProvider | None = None
    api_key: str | None = Field(default=None, min_length=1)


class LLMCredentialRead(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    provider: LLMProvider
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class LLMProviderDescriptor(BaseModel):
    name: LLMProvider
    display_name: str
    api_key_placeholder: str
    docs_url: str
