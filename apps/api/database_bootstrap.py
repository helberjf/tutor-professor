"""Safely attach known unversioned schemas to Alembic and upgrade to head.

The bootstrap owns the complete inspect/stamp/upgrade critical section. SQLite
file databases use an operating-system file lock and PostgreSQL uses a
session-level advisory lock. Other database backends are refused rather than
running migrations without an interprocess lock.

This module deliberately does not import ``main`` or call ``create_all``.
Importing the model metadata is safe and lets legacy schema checks stay aligned
with the complete SQLModel schema.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import time
import unicodedata
from contextlib import contextmanager
from dataclasses import dataclass, replace
from enum import Enum as PythonEnum
from pathlib import Path
from typing import Iterator

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from dotenv import load_dotenv
from sqlalchemy import CheckConstraint, UniqueConstraint, create_engine, inspect, text
from sqlalchemy.engine import Connection, Engine, make_url
from sqlalchemy.sql import sqltypes
from sqlalchemy.sql.schema import Table
from sqlmodel import SQLModel

import models.database  # noqa: F401  # Register every table in SQLModel.metadata.
from database_security import harden_public_schema


API_DIR = Path(__file__).resolve().parent
# The revision stamped on an unversioned database shaped like the complete
# models, before it is upgraded to head (see _detect_unversioned_revision). It
# is not the head itself: the bootstrap reports the revision alembic_version
# holds once the upgrade is done.
CURRENT_SHAPE_STAMP_REVISION = "0008"
POSTGRES_ADVISORY_LOCK_ID = 4992089506640973647


class UnsafeUnversionedSchema(RuntimeError):
    """Raised when stamping would hide missing migration effects."""


class DatabaseBootstrapError(RuntimeError):
    """A credential-safe bootstrap failure."""


@dataclass(frozen=True)
class NormalizedColumnType:
    family: str
    attributes: tuple[tuple[str, int | bool | str | None], ...] = ()


@dataclass(frozen=True)
class ColumnShape:
    nullable: bool
    type_signatures: frozenset[NormalizedColumnType]
    server_defaults: frozenset[str | None]


@dataclass(frozen=True)
class TableShape:
    columns: dict[str, ColumnShape]
    primary_key: tuple[str, ...]
    foreign_keys: frozenset[tuple[tuple[str, ...], str, tuple[str, ...]]]
    unique_constraints: frozenset[tuple[str, ...]]
    indexes: frozenset[tuple[str, tuple[str, ...], bool]]
    check_constraints: frozenset[str]


_POSTGRES_CAST_RE = re.compile(
    r"::\s*(?:"
    r"double\s+precision|character\s+varying|"
    r"timestamp(?:\s+(?:with|without)\s+time\s+zone)?|"
    r"time(?:\s+(?:with|without)\s+time\s+zone)?|"
    r"[a-z_][\w$]*(?:\.[a-z_][\w$]*)*"
    r")(?:\s*\(\s*\d+(?:\s*,\s*\d+)?\s*\))?(?:\s*\[\s*\])?",
    re.IGNORECASE,
)


def _type_signature(
    family: str, **attributes: int | bool | str | None
) -> NormalizedColumnType:
    return NormalizedColumnType(family, tuple(sorted(attributes.items())))


def _normalize_column_type(column_type: object) -> NormalizedColumnType:
    """Collapse dialect types while retaining attributes that affect DDL."""

    if isinstance(column_type, sqltypes.Boolean):
        return _type_signature("boolean")
    if isinstance(column_type, sqltypes.SmallInteger):
        return _type_signature("small_integer")
    if isinstance(column_type, sqltypes.BigInteger):
        return _type_signature("big_integer")
    if isinstance(column_type, sqltypes.Integer):
        return _type_signature("integer")
    if isinstance(column_type, sqltypes.Float):
        return _type_signature("float", precision=column_type.precision)
    if isinstance(column_type, sqltypes.Numeric):
        return _type_signature(
            "numeric",
            precision=column_type.precision,
            scale=column_type.scale,
        )
    if isinstance(column_type, sqltypes.DateTime):
        return _type_signature("datetime", timezone=bool(column_type.timezone))
    if isinstance(column_type, sqltypes.Date):
        return _type_signature("date")
    if isinstance(column_type, sqltypes.Time):
        return _type_signature("time", timezone=bool(column_type.timezone))
    if isinstance(column_type, sqltypes.Interval):
        return _type_signature(
            "interval",
            day_precision=getattr(column_type, "day_precision", None),
            second_precision=getattr(column_type, "second_precision", None),
        )
    if isinstance(column_type, sqltypes.JSON):
        return _type_signature("json")
    uuid_type = getattr(sqltypes, "Uuid", ())
    if uuid_type and isinstance(column_type, uuid_type):
        return _type_signature("uuid")
    if isinstance(column_type, sqltypes.LargeBinary):
        return _type_signature("binary", length=column_type.length)
    if isinstance(column_type, sqltypes.Text):
        return _type_signature("text", collation=column_type.collation)
    # Native PostgreSQL ENUM and SQLModel Enum columns intentionally match
    # migration-created VARCHAR columns with the same application contract.
    if isinstance(column_type, (sqltypes.Enum, sqltypes.String)):
        return _type_signature(
            "string",
            collation=getattr(column_type, "collation", None),
            length=getattr(column_type, "length", None),
        )

    affinity = getattr(column_type, "_type_affinity", type(column_type))
    if isinstance(affinity, type) and affinity is not type(column_type):
        try:
            return _normalize_column_type(affinity())
        except TypeError:
            pass
    return _type_signature(
        f"other:{affinity.__module__}.{affinity.__qualname__}".casefold()
    )


def _has_balanced_outer_parentheses(value: str) -> bool:
    if not (value.startswith("(") and value.endswith(")")):
        return False
    depth = 0
    quote: str | None = None
    index = 0
    while index < len(value):
        character = value[index]
        if quote is not None:
            if character == quote:
                if index + 1 < len(value) and value[index + 1] == quote:
                    index += 2
                    continue
                quote = None
        elif character in {"'", '"'}:
            quote = character
        elif character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
            if depth == 0 and index != len(value) - 1:
                return False
            if depth < 0:
                return False
        index += 1
    return depth == 0 and quote is None


def _strip_outer_parentheses(value: str) -> str:
    result = value.strip()
    while _has_balanced_outer_parentheses(result):
        result = result[1:-1].strip()
    return result


def _normalize_sql_expression(value: object) -> str:
    expression = str(value).strip()
    expression = _POSTGRES_CAST_RE.sub("", expression)
    expression = _strip_outer_parentheses(expression)
    expression = re.sub(r'"([^"\n]+)"', r"\1", expression)
    expression = re.sub(r"`([^`\n]+)`", r"\1", expression)
    expression = re.sub(r"\[([^\]\n]+)\]", r"\1", expression)

    normalized: list[str] = []
    index = 0
    while index < len(expression):
        character = expression[index]
        if character == "'":
            end = index + 1
            while end < len(expression):
                if expression[end] == "'":
                    if end + 1 < len(expression) and expression[end + 1] == "'":
                        end += 2
                        continue
                    end += 1
                    break
                end += 1
            normalized.append(expression[index:end])
            index = end
            continue
        if not character.isspace():
            normalized.append(character.casefold())
        index += 1

    result = _strip_outer_parentheses("".join(normalized))
    atom = re.compile(r"\(([-+]?\d+(?:\.\d+)?|true|false|null|[a-z_][\w.]*)\)")
    while True:
        simplified = atom.sub(r"\1", result)
        if simplified == result:
            break
        result = simplified
    return _strip_outer_parentheses(result)


def _normalize_server_default(default: object | None) -> str | None:
    if default is None:
        return None
    argument = getattr(default, "arg", default)
    expression = _normalize_sql_expression(argument)
    if expression.startswith("nextval("):
        return "auto_increment"
    if expression in {"now()", "current_timestamp", "current_timestamp()"}:
        return "current_timestamp"
    literal = re.fullmatch(r"'([-+]?\d+(?:\.\d+)?|true|false)'", expression)
    if literal:
        return literal.group(1)
    return expression


def _normalize_check_constraint(expression: object) -> str:
    return _normalize_sql_expression(expression)


_KNOWN_MIGRATION_STRING_LENGTHS = {
    ("user", "first_name"): 80,
    ("user", "last_name"): 80,
    ("user", "email"): 254,
    ("programmingsubject", "name"): 100,
    ("programmingsubject", "description"): 500,
    ("programmingsubject", "icon_emoji"): 10,
    ("programmingtopic", "title"): 200,
    ("programmingtopic", "status"): 20,
    ("programmingtopic", "notes"): 5000,
    ("programmingflashcard", "front"): 500,
    ("programmingflashcard", "back"): 2000,
    ("programmingflashcard", "code_example"): 3000,
    ("programmingquestion", "question"): 1000,
    ("programmingquestion", "question_key"): 64,
    ("programmingquestion", "correct_option"): 500,
    ("programmingquestion", "explanation"): 2000,
    ("programmingquestion", "last_selected_option"): 500,
    ("lessonquestion", "target_language"): 40,
    ("lessonquestion", "question_type"): 40,
    ("lessonquestion", "front"): 500,
    ("lessonquestion", "front_key"): 64,
    ("lessonquestion", "back"): 2000,
    ("lessonquestion", "supporting_example"): 1000,
}


def _signature_with_attribute(
    signature: NormalizedColumnType,
    attribute: str,
    value: int | bool | str | None,
) -> NormalizedColumnType:
    attributes = dict(signature.attributes)
    attributes[attribute] = value
    return _type_signature(signature.family, **attributes)


def _metadata_server_defaults(
    column: object, type_signature: NormalizedColumnType
) -> frozenset[str | None]:
    defaults: set[str | None] = {_normalize_server_default(column.server_default)}
    python_default = column.default
    if python_default is not None and python_default.is_scalar:
        value = python_default.arg
        if isinstance(value, PythonEnum):
            value = value.value
        if isinstance(value, str):
            value = repr(value)
        elif isinstance(value, bool):
            value = "true" if value else "false"
        defaults.add(_normalize_server_default(value))
    if (
        column.primary_key
        and type_signature.family in {"small_integer", "integer", "big_integer"}
        and column.autoincrement in {True, "auto"}
    ):
        defaults.add("auto_increment")
    return frozenset(defaults)


def _metadata_column_shape(table_name: str, column: object) -> ColumnShape:
    signature = _normalize_column_type(column.type)
    signatures = {signature}
    migration_length = _KNOWN_MIGRATION_STRING_LENGTHS.get(
        (table_name, column.name)
    )
    if migration_length is not None and signature.family == "string":
        signatures.add(
            _signature_with_attribute(signature, "length", migration_length)
        )
    return ColumnShape(
        nullable=bool(column.nullable),
        type_signatures=frozenset(signatures),
        server_defaults=_metadata_server_defaults(column, signature),
    )


def _metadata_table_shape(table: Table) -> TableShape:
    return TableShape(
        columns={
            column.name: _metadata_column_shape(table.name, column)
            for column in table.columns
        },
        primary_key=tuple(column.name for column in table.primary_key.columns),
        foreign_keys=frozenset(
            (
                tuple(constraint.column_keys),
                constraint.referred_table.name,
                tuple(element.column.name for element in constraint.elements),
            )
            for constraint in table.foreign_key_constraints
        ),
        unique_constraints=frozenset(
            tuple(column.name for column in constraint.columns)
            for constraint in table.constraints
            if isinstance(constraint, UniqueConstraint)
        ),
        indexes=frozenset(
            (
                str(index.name),
                tuple(column.name for column in index.columns),
                bool(index.unique),
            )
            for index in table.indexes
        ),
        check_constraints=frozenset(
            _normalize_check_constraint(constraint.sqltext)
            for constraint in table.constraints
            if isinstance(constraint, CheckConstraint)
        ),
    )


def _actual_table_shape(bind: Engine | Connection, table_name: str) -> TableShape:
    inspector = inspect(bind)
    columns = inspector.get_columns(table_name)
    indexes = inspector.get_indexes(table_name)
    return TableShape(
        columns={
            column["name"]: ColumnShape(
                nullable=bool(column["nullable"]),
                type_signatures=frozenset(
                    {_normalize_column_type(column["type"])}
                ),
                server_defaults=frozenset(
                    {
                        "auto_increment"
                        if column.get("identity") is not None
                        else _normalize_server_default(column.get("default"))
                    }
                ),
            )
            for column in columns
        },
        primary_key=tuple(
            inspector.get_pk_constraint(table_name).get("constrained_columns") or ()
        ),
        foreign_keys=frozenset(
            (
                tuple(constraint.get("constrained_columns") or ()),
                str(constraint.get("referred_table")),
                tuple(constraint.get("referred_columns") or ()),
            )
            for constraint in inspector.get_foreign_keys(table_name)
        ),
        unique_constraints=frozenset(
            tuple(constraint.get("column_names") or ())
            for constraint in inspector.get_unique_constraints(table_name)
        ),
        indexes=frozenset(
            (
                str(index.get("name")),
                tuple(index.get("column_names") or ()),
                bool(index.get("unique")),
            )
            for index in indexes
            if not index.get("duplicates_constraint")
        ),
        check_constraints=frozenset(
            _normalize_check_constraint(constraint["sqltext"])
            for constraint in inspector.get_check_constraints(table_name)
            if constraint.get("sqltext") is not None
        ),
    )


CURRENT_SHAPE: dict[str, TableShape] = {
    table.name: _metadata_table_shape(table)
    for table in SQLModel.metadata.sorted_tables
}
_head_lesson_shape = CURRENT_SHAPE["lessonquestion"]
CURRENT_SHAPE["lessonquestion"] = replace(
    _head_lesson_shape,
    columns={
        name: (
            replace(
                shape,
                server_defaults=shape.server_defaults | {"current_timestamp"},
            )
            if name in {"next_review", "created_at"}
            else shape
        )
        for name, shape in _head_lesson_shape.columns.items()
    },
)
LEGACY_CREATE_ALL_SHAPE = {
    name: shape for name, shape in CURRENT_SHAPE.items() if name != "lessonquestion"
}
_head_lesson_shape = CURRENT_SHAPE["lessonquestion"]
# Columns added to lessonquestion after migration 0006: front_key (0007) and the
# base-language translation columns (0021). The 0006 shape carries none of them.
_LESSON_QUESTION_COLUMNS_ADDED_AFTER_0006 = {
    "front_key",
    "front_translation",
    "supporting_example_translation",
}
MIGRATION_0006_SHAPE = {
    **LEGACY_CREATE_ALL_SHAPE,
    "lessonquestion": replace(
        _head_lesson_shape,
        columns={
            name: shape
            for name, shape in _head_lesson_shape.columns.items()
            if name not in _LESSON_QUESTION_COLUMNS_ADDED_AFTER_0006
        },
        unique_constraints=frozenset(
            columns
            for columns in _head_lesson_shape.unique_constraints
            if columns != ("child_id", "lesson_id", "front_key")
        ),
    ),
}


def _schema_error(table_name: str, detail: str) -> UnsafeUnversionedSchema:
    return UnsafeUnversionedSchema(
        f"Cannot safely stamp the unversioned database: table {table_name!r} {detail}."
    )


def _validate_table_shape(
    table_name: str, expected: TableShape, actual: TableShape
) -> None:
    expected_names = set(expected.columns)
    actual_names = set(actual.columns)
    if expected_names != actual_names:
        missing = sorted(expected_names - actual_names)
        extra = sorted(actual_names - expected_names)
        detail = f"has different columns (missing={missing}, extra={extra})"
        raise _schema_error(table_name, detail)

    for column_name in sorted(expected_names):
        expected_column = expected.columns[column_name]
        actual_column = actual.columns[column_name]
        if expected_column.nullable != actual_column.nullable:
            raise _schema_error(
                table_name,
                f"column {column_name!r} has incorrect nullable state",
            )
        if not actual_column.type_signatures.issubset(
            expected_column.type_signatures
        ):
            raise _schema_error(
                table_name,
                f"column {column_name!r} has an incorrect type",
            )
        if not actual_column.server_defaults.issubset(
            expected_column.server_defaults
        ):
            raise _schema_error(
                table_name,
                f"column {column_name!r} has an incorrect server default",
            )
    if expected.primary_key != actual.primary_key:
        raise _schema_error(table_name, "has an incorrect primary key")
    if expected.foreign_keys != actual.foreign_keys:
        raise _schema_error(table_name, "has different foreign key constraints")
    if expected.unique_constraints != actual.unique_constraints:
        raise _schema_error(table_name, "has different unique constraints")
    if expected.indexes != actual.indexes:
        raise _schema_error(table_name, "has different indexes")
    if expected.check_constraints != actual.check_constraints:
        raise _schema_error(table_name, "has different check constraints")


_LATER_OPTIONAL_COLUMNS = {
    "objective": {"study_scope", "study_analysis", "analysis_workflow"},
    "programmingtopic": {"reading_progress"},
    "programmingsubject": {"exam_date"},
    "childprofile": {"daily_reading_goal", "daily_reading_goal_unit"},
    "studyday": {"reading_parts"},
    "reviewitem": {"is_hard", "is_custom", "review_state"},
    "lessonquestion": {"review_state"},
    "studyquestion": {"review_state", "next_review"},
    "programmingquestion": {"review_state", "next_review"},
    "examquestion": {"review_state", "next_review"},
}
# Whole tables that arrived after the baseline (focussession in 0045, the shared
# collection in 0049, public disciplines in 0050). A
# create_all schema from before them is still a known shape; the migration that
# owns each table creates it when it is missing.
_LATER_OPTIONAL_TABLES = {
    "focussession", "sharedcourse", "sharedlesson", "disciplinepublication", "contentreport",
}


def _validate_known_shape(
    bind: Engine | Connection, expected_tables: dict[str, TableShape]
) -> None:
    inspector = inspect(bind)
    actual_tables = set(inspector.get_table_names()) - {"alembic_version"}
    missing_tables = set(expected_tables) - actual_tables - _LATER_OPTIONAL_TABLES
    if missing_tables:
        raise UnsafeUnversionedSchema(
            "Cannot safely stamp the unversioned database: missing required tables "
            f"{sorted(missing_tables)}."
        )
    for table_name in sorted(expected_tables):
        if table_name in _LATER_OPTIONAL_TABLES and table_name not in actual_tables:
            continue
        expected = expected_tables[table_name]
        actual = _actual_table_shape(bind, table_name)
        # These optional fields arrived after the baseline (objective in
        # 0040/0041, programmingtopic in 0043). Recognize the exact previous
        # create_all shape (including a partially applied add), while
        # retaining every other strict type/constraint check.
        absent_optional_columns = _LATER_OPTIONAL_COLUMNS.get(table_name, set()) - set(actual.columns)
        if absent_optional_columns:
            expected = replace(expected, columns={name: shape for name, shape in expected.columns.items()
                                                   if name not in absent_optional_columns})
        _validate_table_shape(
            table_name,
            expected,
            actual,
        )


def _canonical_front_key(front: object) -> str:
    # Keep this revision-specific transform frozen to the exact 0007 migration.
    normalized = unicodedata.normalize("NFKD", str(front or "").lower())
    normalized = "".join(
        character
        for character in normalized
        if not unicodedata.combining(character)
    )
    normalized = " ".join(re.sub(r"[\W_]+", " ", normalized).split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _lesson_question_rows(bind: Engine | Connection) -> list[dict[str, object]]:
    query = text(
        "SELECT id, child_id, lesson_id, front, front_key FROM lessonquestion "
        "ORDER BY child_id, lesson_id, id"
    )
    if isinstance(bind, Connection):
        return [dict(row) for row in bind.execute(query).mappings()]
    with bind.connect() as connection:
        return [dict(row) for row in connection.execute(query).mappings()]


def _validate_head_lesson_question_keys(bind: Engine | Connection) -> None:
    """Require the exact deterministic data state produced by migration 0007."""

    seen: set[tuple[object, object, str]] = set()
    for row in _lesson_question_rows(bind):
        expected_key = _canonical_front_key(row["front"])
        identity = (row["child_id"], row["lesson_id"], expected_key)
        if identity in seen:
            expected_key = hashlib.sha256(
                f"{expected_key}\0legacy-{row['id']}".encode("utf-8")
            ).hexdigest()
        seen.add(identity)
        if row["front_key"] != expected_key:
            raise _schema_error(
                "lessonquestion",
                f"row {row['id']!r} has a noncanonical front_key",
            )


def _detect_unversioned_revision(bind: Engine | Connection) -> str | None:
    inspector = inspect(bind)
    tables = set(inspector.get_table_names()) - {"alembic_version"}
    if not tables:
        return None

    if "lessonquestion" not in tables:
        _validate_known_shape(bind, LEGACY_CREATE_ALL_SHAPE)
        return "0005"

    lesson_columns = {
        column["name"] for column in inspector.get_columns("lessonquestion")
    }
    if "front_key" not in lesson_columns:
        _validate_known_shape(bind, MIGRATION_0006_SHAPE)
        return "0006"

    _validate_known_shape(bind, CURRENT_SHAPE)
    _validate_head_lesson_question_keys(bind)
    return CURRENT_SHAPE_STAMP_REVISION


@contextmanager
def _lock_sqlite_file(database_path: str) -> Iterator[None]:
    if database_path in {"", ":memory:"}:
        # In-memory SQLite databases are process-local, so no interprocess lock
        # can coordinate or is needed between their independent schemas.
        yield
        return

    path = Path(database_path)
    if not path.is_absolute():
        path = (Path.cwd() / path).resolve()
    lock_path = Path(f"{path}.alembic.lock")
    with lock_path.open("a+b") as lock_file:
        lock_file.seek(0, os.SEEK_END)
        if lock_file.tell() == 0:
            lock_file.write(b"\0")
            lock_file.flush()
        lock_file.seek(0)
        if os.name == "nt":
            import msvcrt

            while True:
                try:
                    msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    # Windows' blocking mode gives up after a short fixed retry
                    # window. Non-blocking retries keep the critical section
                    # serialized even when a migration takes longer.
                    time.sleep(0.1)
            try:
                yield
            finally:
                lock_file.seek(0)
                msvcrt.locking(lock_file.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


@contextmanager
def _bootstrap_lock(
    engine: Engine, database_url: str
) -> Iterator[Engine | Connection]:
    url = make_url(database_url)
    if engine.dialect.name == "sqlite":
        with _lock_sqlite_file(url.database or ":memory:"):
            yield engine
        return

    if engine.dialect.name == "postgresql":
        with engine.connect() as connection:
            connection.execute(
                text("SELECT pg_advisory_lock(:lock_id)"),
                {"lock_id": POSTGRES_ADVISORY_LOCK_ID},
            )
            try:
                yield connection
            finally:
                connection.execute(
                    text("SELECT pg_advisory_unlock(:lock_id)"),
                    {"lock_id": POSTGRES_ADVISORY_LOCK_ID},
                )
        return

    raise DatabaseBootstrapError(
        "Database bootstrap requires SQLite or PostgreSQL so migrations can be "
        "protected by a cross-process lock."
    )


def _alembic_config(database_url: str) -> Config:
    config = Config(str(API_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(API_DIR / "alembic"))
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    return config


def _release_inspection_transaction(bind: Engine | Connection) -> None:
    """Release PostgreSQL catalog locks while retaining the session advisory lock."""

    if isinstance(bind, Connection):
        bind.commit()


def _harden_public_schema(bind: Engine | Connection) -> None:
    """Re-apply the Data API lockdown so tables from later migrations are covered."""

    # SQLite binds are Engines; only the PostgreSQL path holds a Connection.
    if isinstance(bind, Connection):
        harden_public_schema(bind)
        bind.commit()


def _recorded_revision(bind: Engine | Connection) -> str | None:
    """The revision alembic_version holds, which is what the bootstrap reports."""

    if isinstance(bind, Connection):
        revision = MigrationContext.configure(bind).get_current_revision()
        bind.commit()
        return revision
    with bind.connect() as connection:
        return MigrationContext.configure(connection).get_current_revision()


def _run_bootstrap(database_url: str) -> str | None:
    config = _alembic_config(database_url)
    engine = create_engine(database_url)
    previous_url = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = database_url
    try:
        with _bootstrap_lock(engine, database_url) as inspection_bind:
            tables = set(inspect(inspection_bind).get_table_names())
            has_version_table = "alembic_version" in tables
            detected_revision = (
                None
                if has_version_table
                else _detect_unversioned_revision(inspection_bind)
            )
            _release_inspection_transaction(inspection_bind)
            if not has_version_table and detected_revision is not None:
                command.stamp(config, detected_revision)
            command.upgrade(config, "head")
            _harden_public_schema(inspection_bind)
            revision = _recorded_revision(inspection_bind)
    finally:
        engine.dispose()
        if previous_url is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = previous_url
    return revision


def bootstrap_database(database_url: str | None = None) -> str | None:
    """Verify a known legacy schema, serialize migration, and upgrade to head."""

    load_dotenv(API_DIR / ".env")
    resolved_url = database_url or os.getenv("DATABASE_URL") or "sqlite:///./kids_tutor.sqlite"
    try:
        return _run_bootstrap(resolved_url)
    except (UnsafeUnversionedSchema, DatabaseBootstrapError):
        raise
    except Exception:
        # Never propagate driver/Alembic errors that can contain a full URI or
        # password. Operators get a stable message and can inspect DB-side logs.
        raise DatabaseBootstrapError(
            "Database bootstrap failed; connection details were redacted."
        ) from None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-url", help="Override DATABASE_URL for this run.")
    arguments = parser.parse_args()
    revision = bootstrap_database(arguments.database_url)
    print(f"Database schema is at Alembic revision {revision}.")


if __name__ == "__main__":
    main()
