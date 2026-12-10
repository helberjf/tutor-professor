"""Durable source-grounded competition papers and attempt duration snapshots."""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0047"
down_revision = "0046"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if "exampaper" not in sa.inspect(bind).get_table_names():
        op.create_table("exampaper",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("exam_id", sa.Integer(), sa.ForeignKey("exam.id"), nullable=False),
            sa.Column("child_id", sa.Integer(), sa.ForeignKey("childprofile.id"), nullable=False),
            sa.Column("status", sa.String(20), nullable=False, server_default="planned"),
            sa.Column("question_count", sa.Integer(), nullable=False),
            sa.Column("duration_minutes", sa.Integer(), nullable=False),
            sa.Column("context", sa.String(2000), nullable=False, server_default=""),
            sa.Column("plan", sa.JSON(), nullable=False),
            sa.Column("sources", sa.JSON(), nullable=False),
            sa.Column("question_ids", sa.JSON(), nullable=False),
            sa.Column("generation_token", sa.String(40), nullable=True),
            sa.Column("generation_started_at", sa.DateTime(), nullable=True),
            sa.Column("error", sa.String(1000), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False))
        op.create_index("ix_exampaper_exam_id", "exampaper", ["exam_id"])
        op.create_index("ix_exampaper_child_id", "exampaper", ["child_id"])
    additions = {
        "examquestion": [sa.Column("paper_id", sa.Integer(), nullable=True),
                         sa.Column("option_explanations", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
                         sa.Column("source_excerpt", sa.Text(), nullable=True)],
        "examattempt": [sa.Column("mode", sa.String(20), nullable=False, server_default="standard"),
                        sa.Column("paper_id", sa.Integer(), nullable=True),
                        sa.Column("duration_minutes", sa.Integer(), nullable=True)],
    }
    for table, columns in additions.items():
        existing = {c["name"] for c in sa.inspect(bind).get_columns(table)}
        for column in columns:
            if column.name not in existing:
                op.add_column(table, column)
        indexes = {i["name"] for i in sa.inspect(bind).get_indexes(table)}
        if f"ix_{table}_paper_id" not in indexes:
            op.create_index(f"ix_{table}_paper_id", table, ["paper_id"])
    op.execute(sa.text("UPDATE examattempt SET duration_minutes = (SELECT duration_minutes FROM exam WHERE exam.id = examattempt.exam_id) WHERE duration_minutes IS NULL"))
    # Competition papers inherit the same deny-by-default Data API policy as all
    # other application-owned tables on hosted Postgres.
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE exampaper ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    for table, columns in (("examattempt", ["duration_minutes", "paper_id", "mode"]),
                           ("examquestion", ["source_excerpt", "option_explanations", "paper_id"])):
        existing = {c["name"] for c in sa.inspect(op.get_bind()).get_columns(table)}
        indexes = {i["name"] for i in sa.inspect(op.get_bind()).get_indexes(table)}
        if f"ix_{table}_paper_id" in indexes:
            op.drop_index(f"ix_{table}_paper_id", table_name=table)
        with op.batch_alter_table(table) as batch:
            for name in columns:
                if name in existing:
                    batch.drop_column(name)
    if "exampaper" in sa.inspect(op.get_bind()).get_table_names():
        op.drop_table("exampaper")
