"""add is_memory_default to llm_credentials

Revision ID: b1c4d2e5a7f0
Revises: 9d354f75f698
Create Date: 2026-04-23 09:30:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b1c4d2e5a7f0"
down_revision: str | Sequence[str] | None = "9d354f75f698"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "llm_credentials",
        sa.Column(
            "is_memory_default",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    # Partial unique index: at most one row per user where the flag is True.
    op.create_index(
        "uq_llm_credentials_user_memory_default",
        "llm_credentials",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("is_memory_default"),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_llm_credentials_user_memory_default", table_name="llm_credentials"
    )
    op.drop_column("llm_credentials", "is_memory_default")
