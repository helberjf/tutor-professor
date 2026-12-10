"""Create the focus session table exactly as the models describe it."""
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


def head_revision(url):
    return ScriptDirectory.from_config(database_bootstrap._alembic_config(url)).get_current_head()


def verify():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        url = f"sqlite:///{Path(tmp).as_posix()}/test.sqlite"
        os.environ["DATABASE_URL"] = url
        config = database_bootstrap._alembic_config(url)
        command.upgrade(config, "0044")
        engine = create_engine(url)
        assert "focussession" not in inspect(engine).get_table_names()
        command.upgrade(config, "0045")
        expected = database_bootstrap._metadata_table_shape(SQLModel.metadata.tables["focussession"])
        actual = database_bootstrap._actual_table_shape(engine, "focussession")
        assert actual.columns.keys() == expected.columns.keys(), (actual.columns.keys(), expected.columns.keys())
        assert actual.indexes == expected.indexes, (actual.indexes, expected.indexes)
        assert actual.foreign_keys == expected.foreign_keys
        assert database_bootstrap.bootstrap_database(url) == head_revision(url)
        command.downgrade(config, "0044")
        assert "focussession" not in inspect(engine).get_table_names()
        engine.dispose()


def verify_unversioned():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        url = f"sqlite:///{Path(tmp).as_posix()}/unversioned.sqlite"
        os.environ["DATABASE_URL"] = url
        engine = create_engine(url)
        SQLModel.metadata.create_all(engine)
        with engine.begin() as db:
            db.execute(text("DROP TABLE focussession"))
        assert database_bootstrap.bootstrap_database(url) == head_revision(url)
        assert "focussession" in inspect(engine).get_table_names()
        engine.dispose()


if __name__ == "__main__":
    verify()
    verify_unversioned()
    print("PASS 0045 focus session table matches the model and tolerates create_all schemas")
