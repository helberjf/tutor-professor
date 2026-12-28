"""Keep lessons once and let every account copy them instead of calling the AI again.

Revision ID: 0049
Revises: 0048

Two new tables, no change to existing ones. Neither has an account or child
column: what goes in is lesson content only.
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0049"
down_revision = "0048"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    tables = sa.inspect(bind).get_table_names()
    if "sharedcourse" not in tables:
        op.create_table(
            "sharedcourse",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("course_key", sa.String(length=64), nullable=False),
            sa.Column("track", sa.String(length=20), nullable=False),
            sa.Column("listed", sa.Boolean(), nullable=False),
            sa.Column("discipline_name", sa.String(length=100), nullable=False),
            sa.Column("discipline_description", sa.String(length=500), nullable=True),
            sa.Column("discipline_emoji", sa.String(length=10), nullable=True),
            sa.Column("subject_name", sa.String(length=100), nullable=False),
            sa.Column("description", sa.String(length=500), nullable=True),
            sa.Column("icon_emoji", sa.String(length=10), nullable=True),
            sa.Column("relevance", sa.Integer(), nullable=False),
            sa.Column("exam_date", sa.Date(), nullable=True),
            sa.Column("position", sa.Integer(), nullable=False),
            sa.Column("titles", sa.JSON(), nullable=False),
            sa.Column("question_count", sa.Integer(), nullable=False),
            sa.Column("flashcard_count", sa.Integer(), nullable=False),
            sa.Column("use_count", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_sharedcourse_course_key", "sharedcourse", ["course_key"], unique=True)
        op.create_index("ix_sharedcourse_listed", "sharedcourse", ["listed"])
    if "sharedlesson" not in tables:
        op.create_table(
            "sharedlesson",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("lesson_key", sa.String(length=64), nullable=False),
            sa.Column("title", sa.String(length=200), nullable=False),
            sa.Column("ai_content", sa.JSON(), nullable=False),
            sa.Column("questions", sa.JSON(), nullable=False),
            sa.Column("flashcards", sa.JSON(), nullable=False),
            sa.Column("use_count", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_sharedlesson_lesson_key", "sharedlesson", ["lesson_key"], unique=True)
    # Same deny-by-default Data API policy as every other table on hosted Postgres.
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE sharedcourse ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE sharedlesson ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    tables = sa.inspect(op.get_bind()).get_table_names()
    for name in ("sharedlesson", "sharedcourse"):
        if name in tables:
            op.drop_table(name)
