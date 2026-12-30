"""0051 adds the two word flags without touching anybody's progress.

The server default matters: the migration runs before the API is deployed, and
the version still on the air inserts cards without naming the new columns.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, text
from sqlmodel import SQLModel
import database_bootstrap

FLAGS = {"is_hard", "is_custom"}
INSERT = text(
    "INSERT INTO reviewitem (id,word_en,word_pt,target_language,difficulty_score,attempt_count,"
    "correct_count,error_count,streak,last_reviewed,next_review,child_id) "
    "VALUES (:id,'Hello','Oi','English',0.5,3,2,1,1,'2026-12-01','2026-12-02',7)"
)


def head_revision(url):
    return ScriptDirectory.from_config(database_bootstrap._alembic_config(url)).get_current_head()


def columns(engine):
    return {column["name"] for column in inspect(engine).get_columns("reviewitem")}


def verify_existing_words_and_old_inserts():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        url = f"sqlite:///{Path(tmp).as_posix()}/test.sqlite"
        os.environ["DATABASE_URL"] = url
        config = database_bootstrap._alembic_config(url)
        command.upgrade(config, "0050")
        engine = create_engine(url)
        assert not FLAGS & columns(engine)
        with engine.begin() as db:
            db.execute(INSERT, {"id": 1})

        command.upgrade(config, "0051")
        with engine.begin() as db:
            db.execute(INSERT, {"id": 2})
            rows = db.execute(text("SELECT is_hard, is_custom, streak FROM reviewitem ORDER BY id")).all()
        assert [tuple(row) for row in rows] == [(0, 0, 1), (0, 0, 1)], rows
        assert database_bootstrap.bootstrap_database(url) == head_revision(url)

        command.downgrade(config, "0050")
        assert not FLAGS & columns(engine)
        with engine.connect() as db:
            assert db.execute(text("SELECT COUNT(*) FROM reviewitem")).scalar() == 2
        engine.dispose()


def verify_unversioned(flags_missing: bool):
    """A create_all database is recognised, from before the flags or with them."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        url = f"sqlite:///{Path(tmp).as_posix()}/unversioned.sqlite"
        os.environ["DATABASE_URL"] = url
        engine = create_engine(url)
        SQLModel.metadata.create_all(engine)
        with engine.begin() as db:
            for name in sorted(FLAGS) if flags_missing else ():
                db.execute(text(f"ALTER TABLE reviewitem DROP COLUMN {name}"))
        assert database_bootstrap.bootstrap_database(url) == head_revision(url)
        assert FLAGS <= columns(engine)
        engine.dispose()


if __name__ == "__main__":
    verify_existing_words_and_old_inserts()
    verify_unversioned(flags_missing=True)
    verify_unversioned(flags_missing=False)
    print("PASS 0051 word flags keep progress, old inserts and create_all schemas")
