"""Let an adult publish a discipline for everybody, and let readers report it.

Revision ID: 0050
Revises: 0049

Two new tables, no change to existing ones. Nothing is published by the
migration: every discipline that already exists stays private.
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0050"
down_revision = "0049"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    tables = sa.inspect(bind).get_table_names()
    if "disciplinepublication" not in tables:
        op.create_table(
            "disciplinepublication",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("discipline_id", sa.Integer(), sa.ForeignKey("studydiscipline.id"), nullable=False),
            sa.Column("active", sa.Boolean(), nullable=False),
            sa.Column("blocked", sa.Boolean(), nullable=False),
            sa.Column("terms_version", sa.String(length=20), nullable=False),
            sa.Column("published_at", sa.DateTime(), nullable=False),
            sa.Column("use_count", sa.Integer(), nullable=False),
        )
        op.create_index("ix_disciplinepublication_discipline_id", "disciplinepublication", ["discipline_id"], unique=True)
        op.create_index("ix_disciplinepublication_active", "disciplinepublication", ["active"])
    if "contentreport" not in tables:
        op.create_table(
            "contentreport",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("reporter_user_id", sa.Integer(), sa.ForeignKey("user.id"), nullable=False),
            sa.Column("kind", sa.String(length=20), nullable=False),
            sa.Column("target_id", sa.Integer(), nullable=False),
            sa.Column("target_name", sa.String(length=220), nullable=False),
            sa.Column("reason", sa.String(length=20), nullable=False),
            sa.Column("details", sa.String(length=500), nullable=True),
            sa.Column("status", sa.String(length=20), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("resolved_at", sa.DateTime(), nullable=True),
            sa.UniqueConstraint("reporter_user_id", "kind", "target_id"),
        )
        op.create_index("ix_contentreport_reporter_user_id", "contentreport", ["reporter_user_id"])
        op.create_index("ix_contentreport_target_id", "contentreport", ["target_id"])
        op.create_index("ix_contentreport_status", "contentreport", ["status"])
    # Same deny-by-default Data API policy as every other table on hosted Postgres.
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE disciplinepublication ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE contentreport ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    tables = sa.inspect(op.get_bind()).get_table_names()
    for name in ("contentreport", "disciplinepublication"):
        if name in tables:
            op.drop_table(name)
