"""Let a student add words of their own and mark the hard ones.

Revision ID: 0051
Revises: 0050

Two flags on the vocabulary cards. Both default to false on the server too, so
an API version that does not know them yet keeps inserting cards.
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0051"
down_revision = "0050"
branch_labels = None
depends_on = None

COLUMNS = ("is_hard", "is_custom")


def upgrade() -> None:
    existing = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("reviewitem")}
    for name in COLUMNS:
        if name not in existing:
            op.add_column("reviewitem", sa.Column(name, sa.Boolean(), nullable=False, server_default=sa.text("false")))


def downgrade() -> None:
    existing = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("reviewitem")}
    with op.batch_alter_table("reviewitem") as batch:
        for name in COLUMNS:
            if name in existing:
                batch.drop_column(name)
