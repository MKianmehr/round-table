"""add chat_thread_agents junction table

Revision ID: c4e8b7a92f31
Revises: b1c4d2e5a7f0
Create Date: 2026-04-23 11:30:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c4e8b7a92f31"
down_revision: str | Sequence[str] | None = "b1c4d2e5a7f0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "chat_thread_agents",
        sa.Column("thread_id", sa.UUID(), nullable=False),
        sa.Column("agent_id", sa.UUID(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["thread_id"], ["chat_threads.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["agent_id"], ["agents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("thread_id", "agent_id"),
    )
    op.create_index(
        "ix_chat_thread_agents_agent_id",
        "chat_thread_agents",
        ["agent_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_chat_thread_agents_agent_id", table_name="chat_thread_agents")
    op.drop_table("chat_thread_agents")
