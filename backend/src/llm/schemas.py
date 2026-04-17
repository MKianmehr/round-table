import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from src.llm.models import LLMProvider


class LLMConfigCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    provider: LLMProvider
    model_name: str = Field(min_length=1, max_length=100)
    api_key: str = Field(min_length=1)
    base_url: str | None = Field(default=None, max_length=500)
    model_kwargs: dict = Field(default_factory=dict)


class LLMConfigUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    provider: LLMProvider | None = None
    model_name: str | None = Field(default=None, min_length=1, max_length=100)
    api_key: str | None = Field(default=None, min_length=1)
    base_url: str | None = Field(default=None, max_length=500)
    model_kwargs: dict | None = None


class LLMConfigRead(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    provider: LLMProvider
    model_name: str
    base_url: str | None
    model_kwargs: dict
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
