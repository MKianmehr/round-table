"""Reusable SQLAlchemy mixins.

Mixins are opt-in — apply only to tables that actually need the behavior,
rather than putting it on the base class where it would weigh down every table.
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column


class SoftDeleteMixin:
    """Marks a row as deleted without removing it.

    Usage:
        class ChatThread(Base, SoftDeleteMixin): ...

    Query active rows:  .where(ChatThread.deleted.is_(False))
    Soft delete:        obj.deleted = True; obj.deleted_at = datetime.now(UTC)
    Restore:            obj.deleted = False; obj.deleted_at = None
    Purge job:          DELETE ... WHERE deleted AND deleted_at < now() - '30 days'
    """

    deleted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
