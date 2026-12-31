"""Keep the FSRS state on the item so deletion and profile ownership stay atomic."""
from datetime import datetime

from alembic import op
import sqlalchemy as sa

revision = "0053"
down_revision = "0052"
branch_labels = None
depends_on = None

BANKS = ("studyquestion", "programmingquestion", "examquestion")
TABLES = BANKS + ("lessonquestion", "reviewitem")


def upgrade() -> None:
    bind = op.get_bind()
    for table in TABLES:
        columns = {col["name"] for col in sa.inspect(bind).get_columns(table)}
        if "review_state" not in columns:
            op.add_column(table, sa.Column("review_state", sa.JSON(), nullable=True))
        if table not in BANKS or "next_review" in columns:
            continue
        op.add_column(table, sa.Column("next_review", sa.DateTime(), nullable=True))
        # Legacy answers get one placement review. Do not fabricate FSRS history
        # or count past attempts as missed deadlines.
        if table == "examquestion":
            predicate = """id IN (
                SELECT a.exam_question_id FROM examattemptanswer a
                JOIN examattempt e ON e.id = a.attempt_id
                WHERE e.status = 'finished' AND a.answered_at IS NOT NULL
                  AND CAST(a.selected_options AS TEXT) <> '[]'
            )"""
        else:
            predicate = "attempt_count > 0"
        op.execute(sa.text(f"UPDATE {table} SET next_review = :now WHERE {predicate}")
                   .bindparams(now=datetime.utcnow()))


def downgrade() -> None:
    for table in TABLES:
        if table in BANKS:
            op.drop_column(table, "next_review")
        op.drop_column(table, "review_state")
