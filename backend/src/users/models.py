from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String
from sqlalchemy import Enum as SQLAlchemyEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.auth.constants import UserRole
from src.core.database import Base

if TYPE_CHECKING:
    from src.assistants.models import Assistant
    from src.auth.models import RefreshToken
    from src.chat.models import ChatMessage, ChatThread
    from src.llm.models import LLMCredential


class User(Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(
        String(320), unique=True, index=True, nullable=False
    )

    hashed_password: Mapped[str] = mapped_column(String(1024), nullable=False)

    full_name: Mapped[str] = mapped_column(String(256), nullable=False)

    role: Mapped[UserRole] = mapped_column(
        SQLAlchemyEnum(UserRole, native_enum=False, length=20),
        default=UserRole.USER,
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    chat_threads: Mapped[list["ChatThread"]] = relationship(
        back_populates="created_by",
        passive_deletes=True,
    )

    chat_messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="user",
        passive_deletes=True,
    )

    llm_credentials: Mapped[list["LLMCredential"]] = relationship(
        back_populates="user",
        passive_deletes=True,
    )

    assistants: Mapped[list["Assistant"]] = relationship(
        back_populates="user",
        passive_deletes=True,
    )

    refresh_tokens: Mapped[list["RefreshToken"]] = relationship(
        back_populates="user",
        passive_deletes=True,
    )
