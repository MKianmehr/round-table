from functools import lru_cache

from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI

from src.llm.config import LLMProvider, LLMSettings, ModelConfig
from src.llm.exceptions import LLMProviderNotConfiguredError


@lru_cache
def _get_llm_settings() -> LLMSettings:
    return LLMSettings()


def create_chat_model(config: ModelConfig | None = None) -> BaseChatModel:
    """Factory that returns the right LangChain chat model for the given config."""
    settings = _get_llm_settings()
    config = config or settings.default_model_config

    if config.provider == LLMProvider.OPENAI:
        if not settings.OPENAI_API_KEY:
            raise LLMProviderNotConfiguredError("OPENAI_API_KEY is not set")
        return ChatOpenAI(
            api_key=settings.OPENAI_API_KEY,
            model=config.model_name,
            temperature=config.temperature,
            max_tokens=config.max_tokens,
            streaming=config.streaming,
        )

    if config.provider == LLMProvider.ANTHROPIC:
        if not settings.ANTHROPIC_API_KEY:
            raise LLMProviderNotConfiguredError("ANTHROPIC_API_KEY is not set")
        return ChatAnthropic(
            api_key=settings.ANTHROPIC_API_KEY,
            model_name=config.model_name,
            temperature=config.temperature,
            max_tokens=config.max_tokens,
            streaming=config.streaming,
        )

    raise LLMProviderNotConfiguredError(f"Unsupported provider: {config.provider}")
