import uuid
from typing import TYPE_CHECKING

from sqlalchemy import JSON, Boolean, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base

if TYPE_CHECKING:
    from src.chat.models import ChatMessage
    from src.llm.models import LLMCredential
    from src.users.models import User


class Agent(Base):
    __tablename__ = "agents"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_agents_user_name"),)

    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    icon: Mapped[str | None] = mapped_column(String(50), nullable=True)

    system_prompt: Mapped[str] = mapped_column(Text, nullable=False)

    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    model_settings: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    tools: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    starter_messages: Mapped[list[dict]] = mapped_column(
        JSON, nullable=False, default=list
    )

    is_public: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    llm_credential_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("llm_credentials.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    llm_credential: Mapped["LLMCredential"] = relationship(back_populates="agents")

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user: Mapped["User"] = relationship(back_populates="agents")

    messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="agent",
        passive_deletes=True,
    )
