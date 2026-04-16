import uuid
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import JSON, ForeignKey, String, UniqueConstraint
from sqlalchemy import Enum as SQLAlchemyEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base
from src.core.encryption import EncryptedString

if TYPE_CHECKING:
    from src.assistants.models import Assistant
    from src.users.models import User


class LLMProvider(StrEnum):
    """Providers supported by LangChain's `init_chat_model`."""

    OPENAI = "openai"
    ANTHROPIC = "anthropic"


class LLMConfig(Base):
    __tablename__ = "llm_configs"
    __table_args__ = (
        UniqueConstraint("user_id", "name", name="uq_llm_configs_user_name"),
    )

    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)

    provider: Mapped[LLMProvider] = mapped_column(
        SQLAlchemyEnum(LLMProvider, native_enum=False, length=32), nullable=False
    )
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    api_key: Mapped[str] = mapped_column(EncryptedString, nullable=False)
    base_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    model_kwargs: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    user: Mapped["User"] = relationship(back_populates="llm_configs")

    assistants: Mapped[list["Assistant"]] = relationship(
        back_populates="llm_config",
        passive_deletes=True,
    )
