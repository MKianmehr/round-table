"""rename assistants to agents and add model fields

Revision ID: 9d354f75f698
Revises: d2f52c4c4def
Create Date: 2026-04-22 07:48:53.971041

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "9d354f75f698"
down_revision: str | Sequence[str] | None = "d2f52c4c4def"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema.

    Dev environment — no data preserved. We drop the chat_messages FK column
    pointing at assistants, drop that table, create the renamed `agents` table
    with the new `model_name` / `model_settings` columns, then re-add the FK
    column on chat_messages as `agent_id`.
    """
    # 1. Drop chat_messages constraints and column tied to assistants.
    op.drop_constraint("ck_chat_messages_single_author", "chat_messages", type_="check")
    op.drop_constraint(
        op.f("chat_messages_assistant_id_fkey"), "chat_messages", type_="foreignkey"
    )
    op.drop_index(op.f("ix_chat_messages_assistant_id"), table_name="chat_messages")
    op.drop_column("chat_messages", "assistant_id")

    # 2. Drop the old assistants table and its indexes.
    op.drop_index(op.f("ix_assistants_llm_credential_id"), table_name="assistants")
    op.drop_index(op.f("ix_assistants_name"), table_name="assistants")
    op.drop_index(op.f("ix_assistants_user_id"), table_name="assistants")
    op.drop_table("assistants")

    # 3. Create the renamed agents table with the new model_* columns.
    op.create_table(
        "agents",
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.Column("icon", sa.String(length=50), nullable=True),
        sa.Column("system_prompt", sa.Text(), nullable=False),
        sa.Column("model_name", sa.String(length=100), nullable=False),
        sa.Column("model_settings", sa.JSON(), nullable=False),
        sa.Column("tools", sa.JSON(), nullable=False),
        sa.Column("starter_messages", sa.JSON(), nullable=False),
        sa.Column("is_public", sa.Boolean(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("llm_credential_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["llm_credential_id"], ["llm_credentials.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "name", name="uq_agents_user_name"),
    )
    op.create_index(
        op.f("ix_agents_llm_credential_id"),
        "agents",
        ["llm_credential_id"],
        unique=False,
    )
    op.create_index(op.f("ix_agents_name"), "agents", ["name"], unique=False)
    op.create_index(op.f("ix_agents_user_id"), "agents", ["user_id"], unique=False)

    # 4. Re-add the FK column on chat_messages pointing at agents.
    op.add_column("chat_messages", sa.Column("agent_id", sa.UUID(), nullable=True))
    op.create_index(
        op.f("ix_chat_messages_agent_id"),
        "chat_messages",
        ["agent_id"],
        unique=False,
    )
    op.create_foreign_key(
        op.f("chat_messages_agent_id_fkey"),
        "chat_messages",
        "agents",
        ["agent_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_check_constraint(
        "ck_chat_messages_single_author",
        "chat_messages",
        "(user_id IS NULL) OR (agent_id IS NULL)",
    )


def downgrade() -> None:
    """Downgrade schema. Mirrors upgrade() in reverse."""
    # 1. Drop chat_messages constraints and column tied to agents.
    op.drop_constraint("ck_chat_messages_single_author", "chat_messages", type_="check")
    op.drop_constraint(
        op.f("chat_messages_agent_id_fkey"), "chat_messages", type_="foreignkey"
    )
    op.drop_index(op.f("ix_chat_messages_agent_id"), table_name="chat_messages")
    op.drop_column("chat_messages", "agent_id")

    # 2. Drop agents table.
    op.drop_index(op.f("ix_agents_user_id"), table_name="agents")
    op.drop_index(op.f("ix_agents_name"), table_name="agents")
    op.drop_index(op.f("ix_agents_llm_credential_id"), table_name="agents")
    op.drop_table("agents")

    # 3. Recreate the old assistants table.
    op.create_table(
        "assistants",
        sa.Column("name", sa.VARCHAR(length=100), autoincrement=False, nullable=False),
        sa.Column(
            "description",
            sa.VARCHAR(length=500),
            autoincrement=False,
            nullable=True,
        ),
        sa.Column("icon", sa.VARCHAR(length=50), autoincrement=False, nullable=True),
        sa.Column("system_prompt", sa.TEXT(), autoincrement=False, nullable=False),
        sa.Column(
            "tools",
            postgresql.JSON(astext_type=sa.Text()),
            autoincrement=False,
            nullable=False,
        ),
        sa.Column(
            "starter_messages",
            postgresql.JSON(astext_type=sa.Text()),
            autoincrement=False,
            nullable=False,
        ),
        sa.Column("is_public", sa.BOOLEAN(), autoincrement=False, nullable=False),
        sa.Column("is_active", sa.BOOLEAN(), autoincrement=False, nullable=False),
        sa.Column("user_id", sa.UUID(), autoincrement=False, nullable=False),
        sa.Column("id", sa.UUID(), autoincrement=False, nullable=False),
        sa.Column(
            "created_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            autoincrement=False,
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            autoincrement=False,
            nullable=False,
        ),
        sa.Column("llm_credential_id", sa.UUID(), autoincrement=False, nullable=False),
        sa.ForeignKeyConstraint(
            ["llm_credential_id"],
            ["llm_credentials.id"],
            name=op.f("assistants_llm_credential_id_fkey"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("assistants_user_id_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("assistants_pkey")),
        sa.UniqueConstraint("user_id", "name", name=op.f("uq_assistants_user_name")),
    )
    op.create_index(
        op.f("ix_assistants_user_id"), "assistants", ["user_id"], unique=False
    )
    op.create_index(op.f("ix_assistants_name"), "assistants", ["name"], unique=False)
    op.create_index(
        op.f("ix_assistants_llm_credential_id"),
        "assistants",
        ["llm_credential_id"],
        unique=False,
    )

    # 4. Restore the chat_messages FK column pointing at assistants.
    op.add_column(
        "chat_messages",
        sa.Column("assistant_id", sa.UUID(), autoincrement=False, nullable=True),
    )
    op.create_index(
        op.f("ix_chat_messages_assistant_id"),
        "chat_messages",
        ["assistant_id"],
        unique=False,
    )
    op.create_foreign_key(
        op.f("chat_messages_assistant_id_fkey"),
        "chat_messages",
        "assistants",
        ["assistant_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_check_constraint(
        "ck_chat_messages_single_author",
        "chat_messages",
        "(user_id IS NULL) OR (assistant_id IS NULL)",
    )
