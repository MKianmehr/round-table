import uuid
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import Enum as SQLAlchemyEnum
from sqlalchemy import ForeignKey, String, UniqueConstraint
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


class LLMCredential(Base):
    __tablename__ = "llm_credentials"
    __table_args__ = (
        UniqueConstraint("user_id", "name", name="uq_llm_credentials_user_name"),
    )

    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)

    provider: Mapped[LLMProvider] = mapped_column(
        SQLAlchemyEnum(LLMProvider, native_enum=False, length=32), nullable=False
    )
    api_key: Mapped[str] = mapped_column(EncryptedString, nullable=False)

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    user: Mapped["User"] = relationship(back_populates="llm_credentials")

    assistants: Mapped[list["Assistant"]] = relationship(
        back_populates="llm_credential",
        passive_deletes=True,
    )
