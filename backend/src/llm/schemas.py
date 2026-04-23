import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from src.llm.models import LLMProvider


class LLMCredentialCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    provider: LLMProvider
    api_key: str = Field(min_length=1)
    is_memory_default: bool = Field(
        default=False,
        description=(
            "Use this credential for memory/summarization tasks. At most "
            "one credential per user may be the memory default; setting it "
            "here clears the flag on any previous default."
        ),
    )


class LLMCredentialUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    provider: LLMProvider | None = None
    api_key: str | None = Field(default=None, min_length=1)
    is_memory_default: bool | None = None


class LLMCredentialRead(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    provider: LLMProvider
    is_memory_default: bool
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class LLMProviderDescriptor(BaseModel):
    name: LLMProvider
    display_name: str
    api_key_placeholder: str
    docs_url: str
