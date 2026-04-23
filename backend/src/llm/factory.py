"""LLM + embeddings factory.

``LLMCredential.api_key`` is auto-decrypted by ``EncryptedString`` on read —
never log, serialize, or re-persist it.
"""

from __future__ import annotations

from typing import Any

from langchain.chat_models import init_chat_model
from langchain.embeddings import init_embeddings
from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel

from src.agents.settings import AgentSettings
from src.core.config import get_settings
from src.llm.models import LLMCredential, LLMProvider


def build_embeddings_model(api_key: str) -> Embeddings:
    """OpenAI ``Embeddings`` instance for ``AsyncPostgresStore.IndexConfig.embed``."""
    return init_embeddings(
        f"openai:{get_settings().embeddings.EMBEDDING_MODEL}",
        api_key=api_key,
    )


# ── Chat model construction ───────────────────────────────────


def build_chat_model(
    credential: LLMCredential,
    model_name: str,
    settings: AgentSettings,
    *,
    tags: list[str] | None = None,
) -> BaseChatModel:
    """Build a chat model from an ``LLMCredential`` + per-agent settings."""
    kwargs: dict[str, Any] = {
        "api_key": credential.api_key,
        "temperature": settings.temperature,
    }
    if settings.max_tokens is not None:
        kwargs["max_tokens"] = settings.max_tokens

    if (
        credential.provider == LLMProvider.ANTHROPIC
        and settings.thinking_budget is not None
    ):
        # Anthropic rejects thinking unless temperature == 1.
        kwargs["temperature"] = 1
        kwargs["thinking"] = {
            "type": "enabled",
            "budget_tokens": settings.thinking_budget,
        }

    spec = f"{credential.provider.value}:{model_name}"
    model: BaseChatModel = init_chat_model(spec, **kwargs)
    if tags:
        model = model.with_config(tags=tags)
    return model


def build_summarizer_model(
    credential: LLMCredential,
    *,
    tags: list[str] | None = None,
) -> BaseChatModel:
    """Summarizer for ``SummarizationMiddleware`` + orchestrator ``compress``.

    Uses the user's memory ``LLMCredential`` (see
    ``LLMCredentialRepository.get_memory_credential``). The model name is
    selected from settings by the credential's provider. Tagged
    ``["nostream"]`` so the streaming adapter filters its tokens out.
    """
    settings = get_settings()
    model = settings.summarizer.model_for(credential.provider)
    effective_tags = ["nostream", *list(tags or [])]
    return init_chat_model(
        f"{credential.provider.value}:{model}",
        api_key=credential.api_key,
    ).with_config(tags=effective_tags)


# ── Spec-based helpers used by src/graphs/researcher ──────────


def _parse(spec: str) -> tuple[str, str]:
    provider, _, model = spec.partition(":")
    if not provider or not model:
        raise ValueError(f"Invalid LLM spec {spec!r}. Expected 'provider:model'.")
    return provider, model


def _build_from_spec(spec: str, **kwargs: Any) -> BaseChatModel:
    provider, model = _parse(spec)
    return init_chat_model(model, model_provider=provider, **kwargs)


def fast_llm(**kwargs: Any) -> BaseChatModel:
    from src.llm.config import get_settings as get_llm_settings

    return _build_from_spec(get_llm_settings().FAST_LLM, **kwargs)


def smart_llm(**kwargs: Any) -> BaseChatModel:
    from src.llm.config import get_settings as get_llm_settings

    return _build_from_spec(get_llm_settings().SMART_LLM, **kwargs)


def strategic_llm(**kwargs: Any) -> BaseChatModel:
    from src.llm.config import get_settings as get_llm_settings

    return _build_from_spec(get_llm_settings().STRATEGIC_LLM, **kwargs)


def custom_llm(spec: str, **kwargs: Any) -> BaseChatModel:
    return _build_from_spec(spec, **kwargs)
