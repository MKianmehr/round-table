import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.agents.settings import AgentSettings


class StarterMessage(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=2000)


class AgentCreate(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    icon: str | None = Field(default=None, max_length=50)
    system_prompt: str = Field(min_length=1)
    model_name: str = Field(min_length=1, max_length=100)
    model_settings: dict = Field(default_factory=dict)
    tools: list[str] = Field(default_factory=list)
    starter_messages: list[StarterMessage] = Field(default_factory=list)
    is_public: bool = False
    is_active: bool = True
    llm_credential_id: uuid.UUID

    @field_validator("model_settings")
    @classmethod
    def _validate_model_settings(cls, v: dict) -> dict:
        # Validate typed keys via AgentSettings (raises on e.g.
        # thinking_budget < 1024), then return the user's dict verbatim so
        # unknown keys are preserved and partial input round-trips on GET.
        # The factory applies defaults at read time via AgentSettings.from_dict.
        AgentSettings.from_dict(v)
        return v


class AgentUpdate(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    icon: str | None = Field(default=None, max_length=50)
    system_prompt: str | None = Field(default=None, min_length=1)
    model_name: str | None = Field(default=None, min_length=1, max_length=100)
    model_settings: dict | None = None
    tools: list[str] | None = None
    starter_messages: list[StarterMessage] | None = None
    is_public: bool | None = None
    is_active: bool | None = None
    llm_credential_id: uuid.UUID | None = None

    @field_validator("model_settings")
    @classmethod
    def _validate_model_settings(cls, v: dict | None) -> dict | None:
        if v is None:
            return None
        AgentSettings.from_dict(v)
        return v


class AgentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: uuid.UUID
    name: str
    description: str | None
    icon: str | None
    system_prompt: str
    model_name: str
    model_settings: dict
    tools: list[str]
    starter_messages: list[StarterMessage]
    is_public: bool
    is_active: bool
    llm_credential_id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
