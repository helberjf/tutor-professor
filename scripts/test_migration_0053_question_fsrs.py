"""Historical answers enter the queue once, without changing scores."""
import importlib.util
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, text


def check():
    path = Path(__file__).resolve().parents[1] / "apps/api/alembic/versions/0053_question_fsrs.py"
    spec = importlib.util.spec_from_file_location("migration0053", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    with create_engine("sqlite://").begin() as db:
        for table in migration.TABLES:
            db.execute(text(f"CREATE TABLE {table} (id INTEGER PRIMARY KEY, attempt_count INTEGER)"))
            db.execute(text(f"INSERT INTO {table} VALUES (1, 2), (2, 0), (3, 0)"))
        db.execute(text("CREATE TABLE examattempt (id INTEGER PRIMARY KEY, status TEXT)"))
        db.execute(text("INSERT INTO examattempt VALUES (1, 'finished'), (2, 'in_progress')"))
        db.execute(text("""CREATE TABLE examattemptanswer (
            attempt_id INTEGER, exam_question_id INTEGER, answered_at DATETIME, selected_options JSON
        )"""))
        db.execute(text("""INSERT INTO examattemptanswer VALUES
            (1, 1, CURRENT_TIMESTAMP, '["SQS"]'),
            (1, 2, CURRENT_TIMESTAMP, '[]'),
            (2, 3, CURRENT_TIMESTAMP, '["Lambda"]')"""))
        with Operations.context(MigrationContext.configure(db)):
            migration.upgrade()
            for bank in migration.BANKS:
                ids = db.execute(text(f"SELECT id FROM {bank} WHERE next_review IS NOT NULL")).scalars().all()
                assert ids == [1], (bank, ids)
                db.execute(text(f"UPDATE {bank} SET next_review = '2035-02-03' WHERE id = 1"))
            migration.upgrade()
            for bank in migration.BANKS:
                assert db.scalar(text(f"SELECT next_review FROM {bank} WHERE id = 1")) == "2035-02-03"
            migration.downgrade()
            for table in migration.TABLES:
                assert {c["name"] for c in inspect(db).get_columns(table)} == {"id", "attempt_count"}
                assert db.scalar(text(f"SELECT attempt_count FROM {table} WHERE id = 1")) == 2
            migration.upgrade()
    print("0053 legacy schedules, safe repeat, downgrade and re-upgrade passed")


if __name__ == "__main__":
    check()
