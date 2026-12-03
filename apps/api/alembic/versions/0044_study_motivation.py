"""Give studying something to aim at: an exam date, a daily reading goal, parts read.

Revision ID: 0044
Revises: 0043

The streak said whether a day was studied, but not how far the student was from
the exam or from today's target. Three nullable columns hold what the study
page needs to say that:

- programmingsubject.exam_date: when the subject's exam is, for the countdown.
- childprofile.daily_reading_goal: how many lesson parts to read per day.
- studyday.reading_parts: how many new parts were read on that day.

All nullable, so existing rows mean "no exam set", "no goal" and "nothing read".
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0044"
down_revision = "0043"
branch_labels = None
depends_on = None


COLUMNS = (
    ("programmingsubject", "exam_date", sa.Date()),
    ("childprofile", "daily_reading_goal", sa.Integer()),
    ("studyday", "reading_parts", sa.Integer()),
)


def _column_names(table_name: str) -> set[str]:
    return {column["name"] for column in sa.inspect(op.get_bind()).get_columns(table_name)}


def upgrade() -> None:
    for table_name, column_name, column_type in COLUMNS:
        if column_name not in _column_names(table_name):
            op.add_column(table_name, sa.Column(column_name, column_type, nullable=True))


def downgrade() -> None:
    for table_name, column_name, _ in COLUMNS:
        if column_name in _column_names(table_name):
            with op.batch_alter_table(table_name) as batch:
                batch.drop_column(column_name)
