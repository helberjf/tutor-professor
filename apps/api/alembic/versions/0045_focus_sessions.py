"""Keep each focus pomodoro: its goal, how often the learner left, how it went.

Revision ID: 0045
Revises: 0044

Focus mode asks for a goal before the timer starts, counts the times the
learner switches away while it runs, parks stray thoughts for later and asks at
the end whether the goal was met. One new table holds a row per pomodoro; no
existing table changes.
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0045"
down_revision = "0044"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if "focussession" in sa.inspect(op.get_bind()).get_table_names():
        return
    op.create_table(
        "focussession",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("child_id", sa.Integer(), sa.ForeignKey("childprofile.id"), nullable=False),
        sa.Column("study_date", sa.Date(), nullable=False),
        sa.Column("goal", sa.String(length=200), nullable=False),
        sa.Column("planned_seconds", sa.Integer(), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("ended_at", sa.DateTime(), nullable=True),
        sa.Column("leave_count", sa.Integer(), nullable=False),
        sa.Column("away_seconds", sa.Integer(), nullable=False),
        sa.Column("outcome", sa.String(length=20), nullable=True),
        sa.Column("thoughts", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_focussession_child_id", "focussession", ["child_id"])
    op.create_index("ix_focussession_child_id_study_date", "focussession", ["child_id", "study_date"])


def downgrade() -> None:
    if "focussession" in sa.inspect(op.get_bind()).get_table_names():
        op.drop_index("ix_focussession_child_id_study_date", table_name="focussession")
        op.drop_index("ix_focussession_child_id", table_name="focussession")
        op.drop_table("focussession")
