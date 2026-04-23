import uuid
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Text,
    func,
)
from sqlalchemy import Enum as SQLAlchemyEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base
from src.core.mixins import SoftDeleteMixin

if TYPE_CHECKING:
    from src.agents.models import Agent
    from src.users.models import User


class MessageRole(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


chat_thread_agents = Table(
    "chat_thread_agents",
    Base.metadata,
    Column(
        "thread_id",
        UUID(as_uuid=True),
        ForeignKey("chat_threads.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "agent_id",
        UUID(as_uuid=True),
        ForeignKey("agents.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "created_at",
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    ),
    Index("ix_chat_thread_agents_agent_id", "agent_id"),
)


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

    agents: Mapped[list["Agent"]] = relationship(
        "Agent",
        secondary=chat_thread_agents,
        lazy="selectin",
        order_by="Agent.name",
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    __table_args__ = (
        Index("ix_chat_messages_thread_created", "thread_id", "created_at"),
        CheckConstraint(
            "(user_id IS NULL) OR (agent_id IS NULL)",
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
    agent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agents.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    thread: Mapped["ChatThread"] = relationship(back_populates="messages")
    user: Mapped["User | None"] = relationship(back_populates="chat_messages")
    agent: Mapped["Agent | None"] = relationship(back_populates="messages")
