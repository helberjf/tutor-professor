"""Serverless worker outbox, encrypted inputs and expiring results."""
import sqlalchemy as sa
from alembic import op

revision = "0052"
down_revision = "0051"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    if "workitem" not in sa.inspect(bind).get_table_names():
        op.create_table(
            "workitem",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("user_id", sa.Integer, sa.ForeignKey("user.id", ondelete="CASCADE"), nullable=False),
            sa.Column("child_id", sa.Integer, sa.ForeignKey("childprofile.id", ondelete="CASCADE")),
            sa.Column("module", sa.String(24)),
            sa.Column("lane", sa.String(16), nullable=False),
            sa.Column("kind", sa.String(24), nullable=False),
            sa.Column("state", sa.String(16), nullable=False),
            sa.Column("active_key", sa.String(64), unique=True),
            sa.Column("payload", sa.Text, nullable=False),
            sa.Column("result", sa.Text),
            sa.Column("attempts", sa.Integer, nullable=False),
            sa.Column("receipt", sa.String(36)),
            sa.Column("stop_requested", sa.Boolean, nullable=False),
            sa.Column("error_code", sa.Integer),
            sa.Column("available_at", sa.DateTime, nullable=False),
            sa.Column("created_at", sa.DateTime, nullable=False),
            sa.Column("updated_at", sa.DateTime, nullable=False),
        )
        op.create_index("ix_workitem_due", "workitem", ["state", "available_at"])
        op.create_index("ix_workitem_owner", "workitem", ["user_id", "child_id"])
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE workitem ENABLE ROW LEVEL SECURITY")


def downgrade():
    op.drop_table("workitem")
