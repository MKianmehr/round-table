"""rename llm_configs to llm_credentials and drop unused fields

Revision ID: d2f52c4c4def
Revises: a636936983f7
Create Date: 2026-04-17 21:00:25.005319

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

import src.core.encryption
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d2f52c4c4def"
down_revision: str | Sequence[str] | None = "a636936983f7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema.

    Dev environment — no data preserved. We drop the assistants FK column
    pointing at llm_configs, drop that table, create llm_credentials with
    the slimmed-down column set, then re-add the FK column on assistants.
    """
    # 1. Drop assistants FK to llm_configs so the referenced table can be removed.
    op.drop_constraint(
        op.f("assistants_llm_config_id_fkey"), "assistants", type_="foreignkey"
    )
    op.drop_index(op.f("ix_assistants_llm_config_id"), table_name="assistants")
    op.drop_column("assistants", "llm_config_id")

    # 2. Drop the old llm_configs table and its indexes.
    op.drop_index(op.f("ix_llm_configs_name"), table_name="llm_configs")
    op.drop_index(op.f("ix_llm_configs_user_id"), table_name="llm_configs")
    op.drop_table("llm_configs")

    # 3. Create llm_credentials — credential-store columns only.
    op.create_table(
        "llm_credentials",
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.Column(
            "provider",
            sa.Enum(
                "OPENAI",
                "ANTHROPIC",
                name="llmprovider",
                native_enum=False,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("api_key", src.core.encryption.EncryptedString(), nullable=False),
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
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "name", name="uq_llm_credentials_user_name"),
    )
    op.create_index(
        op.f("ix_llm_credentials_name"),
        "llm_credentials",
        ["name"],
        unique=False,
    )
    op.create_index(
        op.f("ix_llm_credentials_user_id"),
        "llm_credentials",
        ["user_id"],
        unique=False,
    )

    # 4. Re-add the FK column on assistants pointing at llm_credentials.
    op.add_column(
        "assistants",
        sa.Column("llm_credential_id", sa.UUID(), nullable=False),
    )
    op.create_index(
        op.f("ix_assistants_llm_credential_id"),
        "assistants",
        ["llm_credential_id"],
        unique=False,
    )
    op.create_foreign_key(
        op.f("assistants_llm_credential_id_fkey"),
        "assistants",
        "llm_credentials",
        ["llm_credential_id"],
        ["id"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    """Downgrade schema. Mirrors upgrade() in reverse."""
    # 1. Drop the new FK column on assistants.
    op.drop_constraint(
        op.f("assistants_llm_credential_id_fkey"),
        "assistants",
        type_="foreignkey",
    )
    op.drop_index(op.f("ix_assistants_llm_credential_id"), table_name="assistants")
    op.drop_column("assistants", "llm_credential_id")

    # 2. Drop llm_credentials.
    op.drop_index(op.f("ix_llm_credentials_user_id"), table_name="llm_credentials")
    op.drop_index(op.f("ix_llm_credentials_name"), table_name="llm_credentials")
    op.drop_table("llm_credentials")

    # 3. Recreate the old llm_configs table.
    op.create_table(
        "llm_configs",
        sa.Column("name", sa.VARCHAR(length=100), autoincrement=False, nullable=False),
        sa.Column(
            "description",
            sa.VARCHAR(length=500),
            autoincrement=False,
            nullable=True,
        ),
        sa.Column(
            "provider", sa.VARCHAR(length=32), autoincrement=False, nullable=False
        ),
        sa.Column(
            "model_name",
            sa.VARCHAR(length=100),
            autoincrement=False,
            nullable=False,
        ),
        sa.Column("api_key", postgresql.BYTEA(), autoincrement=False, nullable=False),
        sa.Column(
            "base_url", sa.VARCHAR(length=500), autoincrement=False, nullable=True
        ),
        sa.Column(
            "model_kwargs",
            postgresql.JSON(astext_type=sa.Text()),
            autoincrement=False,
            nullable=False,
        ),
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
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("llm_configs_user_id_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("llm_configs_pkey")),
        sa.UniqueConstraint("user_id", "name", name=op.f("uq_llm_configs_user_name")),
    )
    op.create_index(
        op.f("ix_llm_configs_user_id"),
        "llm_configs",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_llm_configs_name"),
        "llm_configs",
        ["name"],
        unique=False,
    )

    # 4. Restore the assistants FK column pointing at llm_configs.
    op.add_column(
        "assistants",
        sa.Column("llm_config_id", sa.UUID(), autoincrement=False, nullable=False),
    )
    op.create_index(
        op.f("ix_assistants_llm_config_id"),
        "assistants",
        ["llm_config_id"],
        unique=False,
    )
    op.create_foreign_key(
        op.f("assistants_llm_config_id_fkey"),
        "assistants",
        "llm_configs",
        ["llm_config_id"],
        ["id"],
        ondelete="RESTRICT",
    )
