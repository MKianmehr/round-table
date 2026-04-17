from src.llm.models import LLMProvider
from src.llm.schemas import LLMProviderDescriptor

_PROVIDERS: tuple[LLMProviderDescriptor, ...] = (
    LLMProviderDescriptor(
        name=LLMProvider.OPENAI,
        display_name="OpenAI",
        api_key_placeholder="sk-...",
        docs_url="https://platform.openai.com/api-keys",
    ),
    LLMProviderDescriptor(
        name=LLMProvider.ANTHROPIC,
        display_name="Anthropic",
        api_key_placeholder="sk-ant-...",
        docs_url="https://console.anthropic.com/settings/keys",
    ),
)


def list_wellknown_providers() -> tuple[LLMProviderDescriptor, ...]:
    return _PROVIDERS
