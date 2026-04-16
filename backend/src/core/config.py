from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    """Reads: DATABASE_URL"""

    model_config = SettingsConfigDict(extra="ignore")

    DATABASE_URL: str = (
        "postgresql+asyncpg://postgres:postgres@localhost:5433/roundtable"
    )

    @property
    def async_url(self) -> str:
        """Ensure the URL uses the asyncpg driver."""
        url = self.DATABASE_URL
        if url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return url


class RedisSettings(BaseSettings):
    """Reads: REDIS_URL"""

    model_config = SettingsConfigDict(env_prefix="REDIS_", extra="ignore")

    URL: str = "redis://localhost:6379/0"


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

    # LLM settings live in src.llm.config.LLMSettings (loaded independently)
    # to avoid circular imports — access via: from src.llm.config import LLMSettings


@lru_cache
def get_settings() -> Settings:
    return Settings()
