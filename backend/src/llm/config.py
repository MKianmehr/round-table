from enum import StrEnum

from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMProvider(StrEnum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"


class ModelConfig(BaseModel):
    """Configuration for a single LLM model."""

    provider: LLMProvider
    model_name: str
    temperature: float = 0.7
    max_tokens: int = 4096
    streaming: bool = True


class LLMSettings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""

    DEFAULT_PROVIDER: LLMProvider = LLMProvider.OPENAI
    DEFAULT_MODEL: str = "gpt-4o"
    DEFAULT_TEMPERATURE: float = 0.7
    DEFAULT_MAX_TOKENS: int = 4096

    @property
    def default_model_config(self) -> ModelConfig:
        return ModelConfig(
            provider=self.DEFAULT_PROVIDER,
            model_name=self.DEFAULT_MODEL,
            temperature=self.DEFAULT_TEMPERATURE,
            max_tokens=self.DEFAULT_MAX_TOKENS,
        )
