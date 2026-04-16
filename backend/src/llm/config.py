from functools import lru_cache

from dotenv import find_dotenv, load_dotenv
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

_ENV_FILE = find_dotenv(usecwd=False) or None
# Export to os.environ so third-party SDKs (openai, tavily, langsmith) that
# read env vars directly also pick them up — not just pydantic-settings.
load_dotenv(_ENV_FILE)


class LLMSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Provider credentials
    OPENAI_API_KEY: SecretStr
    ANTHROPIC_API_KEY: SecretStr | None = None
    TAVILY_API_KEY: SecretStr

    # Tracing
    LANGSMITH_API_KEY: SecretStr | None = None
    LANGSMITH_TRACING: bool = False
    LANGSMITH_PROJECT: str = "researcher"

    # Agent chat models (provider:model specs, consumed by src.llm.factory)
    FAST_LLM: str = Field(default="openai:gpt-4o-mini")
    SMART_LLM: str = Field(default="openai:gpt-4.1")
    STRATEGIC_LLM: str = Field(default="openai:o4-mini")

    EMBEDDING_MODEL: str = Field(default="text-embedding-3-small")
    PINECONE_RESEARCHER_INDEX_NAME: str = Field(default="researcher")

    # Research subgraph
    MAX_SUBQUERIES: int = Field(default=4, ge=1, le=10)
    SEARCH_RESULTS_PER_SUBQUERY: int = Field(default=5, ge=1, le=20)
    TOP_CHUNKS_PER_SUBQUERY: int = Field(default=5, ge=1, le=20)
    CHUNK_SIZE: int = Field(default=1000, ge=100, le=8000)
    CHUNK_OVERLAP: int = Field(default=100, ge=0, le=1000)

    SCRAPE_TIMEOUT_SECONDS: int = Field(default=15, ge=1, le=120)
    SCRAPE_REQUESTS_PER_SECOND: int = Field(default=4, ge=1, le=20)

    # Retry
    LLM_RETRY_ATTEMPTS: int = Field(default=3, ge=1, le=10)
    LLM_RETRY_MIN_WAIT_SECONDS: float = Field(default=1.0, ge=0.1)
    LLM_RETRY_MAX_WAIT_SECONDS: float = Field(default=10.0, ge=1.0)

    RECURSION_LIMIT: int = Field(default=25, ge=5, le=200)

    # Report defaults
    DEFAULT_TOTAL_WORDS: int = Field(default=1000, ge=100, le=10000)
    DEFAULT_REPORT_FORMAT: str = Field(default="apa")
    DEFAULT_TONE: str = Field(default="objective")
    DEFAULT_LANGUAGE: str = Field(default="english")


@lru_cache
def get_settings() -> LLMSettings:
    return LLMSettings()  # type: ignore[call-arg]
