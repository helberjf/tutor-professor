"""Add the exam date, daily goal and parts read without touching existing rows."""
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

NEW_COLUMNS = {
    "programmingsubject": "exam_date",
    "childprofile": "daily_reading_goal",
    "studyday": "reading_parts",
}


def head_revision(url):
    return ScriptDirectory.from_config(database_bootstrap._alembic_config(url)).get_current_head()


def columns(engine, table):
    return {column["name"]: column for column in inspect(engine).get_columns(table)}


def verify():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        url = f"sqlite:///{Path(tmp).as_posix()}/test.sqlite"
        os.environ["DATABASE_URL"] = url
        config = database_bootstrap._alembic_config(url)
        command.upgrade(config, "0043")
        engine = create_engine(url)
        with engine.begin() as db:
            db.execute(text("INSERT INTO studyday (id,child_id,study_date,plan_text,studied_text,distractions,pomodoro_count,created_at,updated_at) "
                            "VALUES (1,1,'2026-12-01','plano','estudei','[]',2,'2026-12-01','2026-12-01')"))
        command.upgrade(config, "0044")
        for table, column in NEW_COLUMNS.items():
            assert columns(engine, table)[column]["nullable"], (table, column)
        with engine.connect() as db:
            row = db.execute(text("SELECT plan_text,studied_text,pomodoro_count,reading_parts FROM studyday")).one()
            assert tuple(row) == ("plano", "estudei", 2, None), row
        assert database_bootstrap.bootstrap_database(url) == head_revision(url)
        command.downgrade(config, "0043")
        for table, column in NEW_COLUMNS.items():
            assert column not in columns(engine, table), (table, column)
        with engine.connect() as db:
            assert db.execute(text("SELECT studied_text FROM studyday")).scalar() == "estudei"
        engine.dispose()


def verify_unversioned():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        url = f"sqlite:///{Path(tmp).as_posix()}/unversioned.sqlite"
        os.environ["DATABASE_URL"] = url
        engine = create_engine(url)
        SQLModel.metadata.create_all(engine)
        with engine.begin() as db:
            for table, column in NEW_COLUMNS.items():
                db.execute(text(f"ALTER TABLE {table} DROP COLUMN {column}"))
        assert database_bootstrap.bootstrap_database(url) == head_revision(url)
        for table, column in NEW_COLUMNS.items():
            assert column in columns(engine, table), (table, column)
        engine.dispose()


if __name__ == "__main__":
    verify()
    verify_unversioned()
    print("PASS 0044 nullable motivation columns preserve study days and tolerate create_all schemas")
