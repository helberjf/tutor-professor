"""Allow daily reading goals measured in complete topics as well as parts."""
import sqlalchemy as sa
from alembic import op

revision = "0046"
down_revision = "0045"
branch_labels = None
depends_on = None


def upgrade():
    names = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("childprofile")}
    if "daily_reading_goal_unit" not in names:
        op.add_column("childprofile", sa.Column("daily_reading_goal_unit", sa.String(16), nullable=True))


def downgrade():
    names = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("childprofile")}
    if "daily_reading_goal_unit" in names:
        with op.batch_alter_table("childprofile") as batch:
            batch.drop_column("daily_reading_goal_unit")
