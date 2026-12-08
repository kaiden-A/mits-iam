"""initial mits_iam schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-08
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA = "mits_iam"


def upgrade() -> None:
    op.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")

    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("zitadel_sub", sa.String(length=200), nullable=True),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column(
            "roles",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_mits_iam_users_email", "users", ["email"], unique=True, schema=SCHEMA
    )
    op.create_index(
        "ix_mits_iam_users_zitadel_sub",
        "users",
        ["zitadel_sub"],
        unique=True,
        schema=SCHEMA,
    )

    op.create_table(
        "sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ip", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.String(length=500), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"], [f"{SCHEMA}.users.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_mits_iam_sessions_user_id", "sessions", ["user_id"], schema=SCHEMA
    )
    op.create_index(
        "ix_mits_iam_sessions_token_hash",
        "sessions",
        ["token_hash"],
        unique=True,
        schema=SCHEMA,
    )

    op.create_table(
        "roles",
        sa.Column("key", sa.String(length=64), nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column(
            "group", sa.String(length=120), server_default="", nullable=False
        ),
        sa.Column(
            "description", sa.String(length=400), server_default="", nullable=False
        ),
        sa.Column(
            "is_granted", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("key"),
        schema=SCHEMA,
    )

    op.create_table(
        "registered_apps",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("zitadel_app_id", sa.String(length=64), nullable=False),
        sa.Column("client_id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column(
            "description", sa.String(length=400), server_default="", nullable=False
        ),
        sa.Column(
            "allowed_role_keys",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "redirect_uris",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "post_logout_redirect_uris",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "status", sa.String(length=24), server_default="active", nullable=False
        ),
        sa.Column(
            "is_console", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_mits_iam_apps_zitadel_app_id",
        "registered_apps",
        ["zitadel_app_id"],
        unique=True,
        schema=SCHEMA,
    )
    op.create_index(
        "ix_mits_iam_apps_client_id",
        "registered_apps",
        ["client_id"],
        unique=True,
        schema=SCHEMA,
    )
    op.create_index(
        "ix_mits_iam_apps_slug", "registered_apps", ["slug"], unique=True, schema=SCHEMA
    )

    op.create_table(
        "audit_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=True),
        sa.Column(
            "actor_name", sa.String(length=200), server_default="", nullable=False
        ),
        sa.Column(
            "actor_email", sa.String(length=320), server_default="", nullable=False
        ),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("target_type", sa.String(length=32), nullable=False),
        sa.Column(
            "target_id", sa.String(length=128), server_default="", nullable=False
        ),
        sa.Column(
            "target_name", sa.String(length=200), server_default="", nullable=False
        ),
        sa.Column(
            "metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["actor_user_id"], [f"{SCHEMA}.users.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_mits_iam_audit_created_at",
        "audit_events",
        ["created_at"],
        schema=SCHEMA,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_mits_iam_audit_created_at", table_name="audit_events", schema=SCHEMA
    )
    op.drop_table("audit_events", schema=SCHEMA)
    op.drop_index("ix_mits_iam_apps_slug", table_name="registered_apps", schema=SCHEMA)
    op.drop_index(
        "ix_mits_iam_apps_client_id", table_name="registered_apps", schema=SCHEMA
    )
    op.drop_index(
        "ix_mits_iam_apps_zitadel_app_id",
        table_name="registered_apps",
        schema=SCHEMA,
    )
    op.drop_table("registered_apps", schema=SCHEMA)
    op.drop_table("roles", schema=SCHEMA)
    op.drop_index(
        "ix_mits_iam_sessions_token_hash", table_name="sessions", schema=SCHEMA
    )
    op.drop_index("ix_mits_iam_sessions_user_id", table_name="sessions", schema=SCHEMA)
    op.drop_table("sessions", schema=SCHEMA)
    op.drop_index(
        "ix_mits_iam_users_zitadel_sub", table_name="users", schema=SCHEMA
    )
    op.drop_index("ix_mits_iam_users_email", table_name="users", schema=SCHEMA)
    op.drop_table("users", schema=SCHEMA)
    op.execute(f"DROP SCHEMA IF EXISTS {SCHEMA}")
