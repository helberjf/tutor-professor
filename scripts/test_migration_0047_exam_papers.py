"""Upgrade legacy attempts without resetting their timer; safe repeated migration."""
from __future__ import annotations

import importlib.util
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from sqlalchemy import MetaData, Table, create_engine, inspect, text
from alembic import command
from alembic.migration import MigrationContext
from alembic.operations import Operations

API = Path(__file__).resolve().parents[1] / "apps" / "api"
sys.path.insert(0, str(API))
from database_bootstrap import _alembic_config


def check():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as directory:
        url = f"sqlite:///{Path(directory).as_posix()}/migration.sqlite"
        config = _alembic_config(url)
        os.environ["DATABASE_URL"] = url
        command.upgrade(config, "0046")
        engine = create_engine(url)
        metadata = MetaData()
        exams = Table("exam", metadata, autoload_with=engine)
        attempts = Table("examattempt", metadata, autoload_with=engine)
        now = datetime(2026, 12, 10, 10)
        with engine.begin() as db:
            db.execute(exams.insert().values(id=1, child_id=1, name="Legado", code="test", question_count=20,
                duration_minutes=40, passing_percent=70, domains=[], created_at=now, updated_at=now))
            db.execute(attempts.insert().values(id=1, exam_id=1, child_id=1, status="in_progress", started_at=now,
                question_count=20, correct_count=0, domain_breakdown={}))
        command.upgrade(config, "head")
        spec = importlib.util.spec_from_file_location("migration0047", API / "alembic" / "versions" / "0047_exam_papers.py")
        migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)
        with engine.begin() as db:
            with Operations.context(MigrationContext.configure(db)):
                migration.upgrade()
            row = db.execute(text("SELECT mode,duration_minutes,paper_id FROM examattempt WHERE id=1")).one()
            assert tuple(row) == ("standard", 40, None), row
            assert "exampaper" in inspect(db).get_table_names()
            assert {"generation_token", "generation_started_at"} <= {c["name"] for c in inspect(db).get_columns("exampaper")}
        command.downgrade(config, "0046")
        assert "exampaper" not in inspect(engine).get_table_names()
        assert "mode" not in {c["name"] for c in inspect(engine).get_columns("examattempt")}
        command.upgrade(config, "head")
        engine.dispose()
    print("PASS 0047 legacy timers, idempotence, downgrade and re-upgrade")


if __name__ == "__main__":
    check()
