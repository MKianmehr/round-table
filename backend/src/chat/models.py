import uuid
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, String, Text
from sqlalchemy import Enum as SQLAlchemyEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base
from src.core.mixins import SoftDeleteMixin

if TYPE_CHECKING:
    from src.assistants.models import Assistant
    from src.users.models import User


class MessageRole(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


class ChatThread(Base, SoftDeleteMixin):
    __tablename__ = "chat_threads"
    __table_args__ = (Index("ix_chat_threads_user_active", "user_id", "deleted"),)

    title: Mapped[str] = mapped_column(String(256), nullable=False)

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    created_by: Mapped["User"] = relationship(back_populates="chat_threads")

    messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="thread",
        cascade="all, delete-orphan",
        order_by="ChatMessage.created_at",
        lazy="selectin",
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    __table_args__ = (
        Index("ix_chat_messages_thread_created", "thread_id", "created_at"),
        CheckConstraint(
            "(user_id IS NULL) OR (assistant_id IS NULL)",
            name="ck_chat_messages_single_author",
        ),
    )

    thread_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("chat_threads.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role: Mapped[MessageRole] = mapped_column(
        SQLAlchemyEnum(MessageRole, native_enum=False, length=20), nullable=False
    )
    content: Mapped[dict] = mapped_column(JSONB, nullable=False)
    sender_name: Mapped[str | None] = mapped_column(String(100), nullable=True)

    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    token_count: Mapped[int | None] = mapped_column(Integer, nullable=True)

    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    assistant_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("assistants.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    thread: Mapped["ChatThread"] = relationship(back_populates="messages")
    user: Mapped["User | None"] = relationship(back_populates="chat_messages")
    assistant: Mapped["Assistant | None"] = relationship(back_populates="messages")
