"""Add events.description and events.image_url (nullable, additive).

Revision ID: 001
Revises:
Create Date: 2026-12-12

Note: this repository previously had no migration history (tables were
created via Base.metadata.create_all in tests/demo seeding). This first
revision is for databases that already have an `events` table; on a
completely fresh database run `alembic upgrade head` after creating the
schema, or create tables from the models.
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("events", sa.Column("description", sa.Text(), nullable=True))
    op.add_column("events", sa.Column("image_url", sa.String(length=500), nullable=True))


def downgrade() -> None:
    op.drop_column("events", "image_url")
    op.drop_column("events", "description")
