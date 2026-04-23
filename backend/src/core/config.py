from functools import lru_cache
from typing import TYPE_CHECKING

from pydantic_settings import BaseSettings, SettingsConfigDict

if TYPE_CHECKING:
    from src.llm.models import LLMProvider


class DatabaseSettings(BaseSettings):
    """Reads: DATABASE_URL (asyncpg), DATABASE_URL_SYNC (psycopg3)."""

    model_config = SettingsConfigDict(extra="ignore")

    DATABASE_URL: str = (
        "postgresql+asyncpg://postgres:postgres@localhost:5433/roundtable"
    )
    # psycopg3 URL (no +asyncpg). Used by LangGraph Saver/Store pool.
    DATABASE_URL_SYNC: str = "postgresql://postgres:postgres@localhost:5433/roundtable"

    @property
    def async_url(self) -> str:
        """Ensure the URL uses the asyncpg driver."""
        url = self.DATABASE_URL
        if url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return url


class RedisSettings(BaseSettings):
    """Reads: REDIS_URL"""

    model_config = SettingsConfigDict(extra="ignore")

    REDIS_URL: str = "redis://localhost:6379/0"


class AuthSettings(BaseSettings):
    """Reads: AUTH_SECRET_KEY, AUTH_ALGORITHM, etc."""

    model_config = SettingsConfigDict(env_prefix="AUTH_", extra="ignore")

    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7


class SuperuserSettings(BaseSettings):
    """Reads: SUPERUSER_EMAIL, SUPERUSER_PASSWORD, SUPERUSER_FULL_NAME"""

    model_config = SettingsConfigDict(env_prefix="SUPERUSER_", extra="ignore")

    EMAIL: str = "admin@roundtable.local"
    PASSWORD: str = "changeme123"
    FULL_NAME: str = "Admin"


class SecuritySettings(BaseSettings):
    """Reads: SECURITY_ENCRYPTION_KEYS (comma-separated Fernet keys).

    First key encrypts new values; all keys are tried on decrypt (enables rotation).
    Generate a key with:
        python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    """

    model_config = SettingsConfigDict(env_prefix="SECURITY_", extra="ignore")

    ENCRYPTION_KEYS: str = ""

    @property
    def encryption_key_list(self) -> list[str]:
        return [k.strip() for k in self.ENCRYPTION_KEYS.split(",") if k.strip()]


class EmbeddingsSettings(BaseSettings):
    """Embedding model config for the LangGraph Store.

    The API key is NOT read from env — it comes from an OpenAI
    ``LLMCredential`` row looked up at startup. If no such credential
    exists, long-term memory is disabled process-wide.
    """

    model_config = SettingsConfigDict(extra="ignore")

    EMBEDDING_MODEL: str = "text-embedding-3-small"
    EMBEDDING_DIMS: int = 1536


class SummarizerSettings(BaseSettings):
    """Per-provider model used when a user's memory credential provider dictates which.

    The factory looks up the model by the credential's ``provider`` — so a
    user whose memory credential is Anthropic gets the Anthropic-side model.
    Tagged ``["nostream"]`` in the factory so tokens never leak to the wire.
    """

    model_config = SettingsConfigDict(env_prefix="SUMMARIZER_", extra="ignore")

    OPENAI_MODEL: str = "gpt-4o-mini"
    ANTHROPIC_MODEL: str = "claude-haiku-4-5"

    def model_for(self, provider: "LLMProvider") -> str:
        # Import here to avoid a config → llm.models → core.database → config
        # cycle at module load time.
        from src.llm.models import LLMProvider

        match provider:
            case LLMProvider.OPENAI:
                return self.OPENAI_MODEL
            case LLMProvider.ANTHROPIC:
                return self.ANTHROPIC_MODEL


class MemorySettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MEMORY_", extra="ignore")

    RECALL_SCORE_THRESHOLD: float = 0.35
    DEDUPE_SCORE_THRESHOLD: float = 0.90
    TTL_MINUTES: int = 60 * 24 * 90  # 90 days
    SWEEP_INTERVAL_MINUTES: int = 60


class StreamSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="STREAM_", extra="ignore")

    QUEUE_MAXSIZE: int = 512
    HEARTBEAT_SECONDS: float = 15.0


class OrchestratorSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AGENT_TRANSCRIPT_", extra="ignore")

    COMPRESS_THRESHOLD: int = 30
    KEEP_LAST: int = 8


class AppSettings(BaseSettings):
    """Reads: APP_NAME, DEBUG, ENVIRONMENT, LANGSMITH_*, etc."""

    model_config = SettingsConfigDict(extra="ignore")

    APP_NAME: str = "Round Table"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"

    BACKEND_CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:3001"]

    # LangSmith
    LANGSMITH_API_KEY: str = ""
    LANGSMITH_TRACING: bool = False
    LANGSMITH_PROJECT: str = "round-table"


class Settings(BaseSettings):
    app: AppSettings = AppSettings()
    db: DatabaseSettings = DatabaseSettings()
    redis: RedisSettings = RedisSettings()
    auth: AuthSettings = AuthSettings()
    superuser: SuperuserSettings = SuperuserSettings()
    security: SecuritySettings = SecuritySettings()
    embeddings: EmbeddingsSettings = EmbeddingsSettings()
    summarizer: SummarizerSettings = SummarizerSettings()
    memory: MemorySettings = MemorySettings()
    stream: StreamSettings = StreamSettings()
    orchestrator: OrchestratorSettings = OrchestratorSettings()


@lru_cache
def get_settings() -> Settings:
    return Settings()
