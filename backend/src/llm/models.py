import uuid
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Index, String, UniqueConstraint, text
from sqlalchemy import Enum as SQLAlchemyEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base
from src.core.encryption import EncryptedString

if TYPE_CHECKING:
    from src.agents.models import Agent
    from src.users.models import User


class LLMProvider(StrEnum):
    """Providers supported by LangChain's `init_chat_model`."""

    OPENAI = "openai"
    ANTHROPIC = "anthropic"


class LLMCredential(Base):
    __tablename__ = "llm_credentials"
    __table_args__ = (
        UniqueConstraint("user_id", "name", name="uq_llm_credentials_user_name"),
        # Partial unique index: at most one row per user may be flagged as
        # the memory default. Enforces "only one checkbox per user" at the DB.
        Index(
            "uq_llm_credentials_user_memory_default",
            "user_id",
            unique=True,
            postgresql_where=text("is_memory_default"),
        ),
    )

    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)

    provider: Mapped[LLMProvider] = mapped_column(
        SQLAlchemyEnum(LLMProvider, native_enum=False, length=32), nullable=False
    )
    api_key: Mapped[str] = mapped_column(EncryptedString, nullable=False)

    # Checkbox: when True, this credential is the one used for server-side
    # memory/summarization tasks (SummarizationMiddleware, orchestrator
    # compress/supervisor, background memory extractor). At most one per user.
    is_memory_default: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    user: Mapped["User"] = relationship(back_populates="llm_credentials")

    agents: Mapped[list["Agent"]] = relationship(
        back_populates="llm_credential",
        passive_deletes=True,
    )
