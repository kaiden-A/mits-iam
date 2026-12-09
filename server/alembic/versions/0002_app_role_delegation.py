"""add delegated role management to registered apps

Revision ID: 0002_app_role_delegation
Revises: 0001_initial
Create Date: 2026-12-09
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0002_app_role_delegation"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA = "mits_iam"


def upgrade() -> None:
    op.add_column(
        "registered_apps",
        sa.Column(
            "assignable_role_keys",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        schema=SCHEMA,
    )
    op.add_column(
        "registered_apps",
        sa.Column(
            "delegator_role_keys",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        schema=SCHEMA,
    )


def downgrade() -> None:
    op.drop_column("registered_apps", "delegator_role_keys", schema=SCHEMA)
    op.drop_column("registered_apps", "assignable_role_keys", schema=SCHEMA)
