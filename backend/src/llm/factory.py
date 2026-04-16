from typing import Any

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

from src.llm.config import get_settings


def _parse(spec: str) -> tuple[str, str]:
    provider, _, model = spec.partition(":")
    if not provider or not model:
        raise ValueError(
            f"Invalid LLM spec {spec!r}. Expected 'provider:model', e.g. 'openai:gpt-4o-mini'."
        )
    return provider, model


def _build(spec: str, **kwargs: Any) -> BaseChatModel:
    provider, model = _parse(spec)
    return init_chat_model(model, model_provider=provider, **kwargs)  # type: ignore[no-any-return]


def fast_llm(**kwargs: Any) -> BaseChatModel:
    return _build(get_settings().FAST_LLM, **kwargs)


def smart_llm(**kwargs: Any) -> BaseChatModel:
    return _build(get_settings().SMART_LLM, **kwargs)


def strategic_llm(**kwargs: Any) -> BaseChatModel:
    return _build(get_settings().STRATEGIC_LLM, **kwargs)


def custom_llm(spec: str, **kwargs: Any) -> BaseChatModel:
    """Build a chat model from an explicit 'provider:model' spec — e.g. custom_llm('anthropic:claude-haiku-4-5', temperature=0)."""
    return _build(spec, **kwargs)
