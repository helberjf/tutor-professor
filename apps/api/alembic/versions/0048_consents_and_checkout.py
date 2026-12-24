"""Record the accepted terms and supervision, and the checkout still open."""
import sqlalchemy as sa
from alembic import op

revision = "0048"
down_revision = "0047"
branch_labels = None
depends_on = None

COLUMNS = (
    ("user", "terms_accepted_at", sa.DateTime()),
    ("user", "terms_version", sa.String(20)),
    ("childprofile", "supervision_accepted_at", sa.DateTime()),
    ("subscription", "pending_subscription_id", sa.String(120)),
)


def _columns(table: str) -> set[str]:
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table(table):
        return set()
    return {column["name"] for column in inspector.get_columns(table)}


def upgrade():
    for table, name, kind in COLUMNS:
        existing = _columns(table)
        if existing and name not in existing:
            op.add_column(table, sa.Column(name, kind, nullable=True))


def downgrade():
    for table, name, _kind in reversed(COLUMNS):
        if name in _columns(table):
            with op.batch_alter_table(table) as batch:
                batch.drop_column(name)
