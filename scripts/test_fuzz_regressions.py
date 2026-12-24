"""Requests that crashed the API when scripts/fuzz_api.py found them.

Foreign keys are switched on here because PostgreSQL always checks them and
SQLite, left alone, never does: deleting an account with a focus session worked
in every test and failed in production.
"""
from __future__ import annotations

import asyncio
import inspect
import os
import sys
import tempfile
from datetime import date, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TMP_DIR = Path(tempfile.mkdtemp(prefix="english-kids-fuzz-regressions-"))
os.environ["DATABASE_URL"] = f"sqlite:///{(TMP_DIR / 'fuzz.sqlite').as_posix()}"
os.environ["APP_ENV"] = "test"
os.environ["SESSION_SECRET"] = "test-session-secret"
os.environ["TTS_PROVIDER"] = "none"
os.environ["AUDIO_CACHE_DIR"] = str(TMP_DIR / "audio")
os.environ["AUTH_RATE_LIMIT"] = "500"
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

import httpx  # noqa: E402
from fastapi import Response  # noqa: E402
from sqlalchemy import event  # noqa: E402
from sqlmodel import Session, SQLModel, select  # noqa: E402

import main  # noqa: E402
from models import database as models  # noqa: E402
from services import account_data  # noqa: E402


@event.listens_for(main.engine, "connect")
def check_foreign_keys(connection, _record) -> None:
    connection.execute("PRAGMA foreign_keys=ON")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def every_personal_table_is_exported_and_erased() -> None:
    """A table added later and forgotten here would keep somebody's data, or block the deletion."""
    # Left out of the copy on purpose: they are credentials, not the person's data.
    not_exported = {"AuthToken", "UserSession"}
    export = inspect.getsource(account_data.export_account)
    erase = inspect.getsource(account_data.delete_account)
    for mapper in SQLModel._sa_registry.mappers:
        model = mapper.class_
        targets = {key.target_fullname for column in mapper.local_table.columns for key in column.foreign_keys}
        if not targets & {"childprofile.id", "user.id"}:
            continue
        name = model.__name__
        require(f"remove({name}," in erase, f"delete_account leaves {name} behind")
        require(name in not_exported or f"{name}." in export, f"export_account leaves {name} out")


def create_student() -> tuple[dict[str, str], int, int]:
    with Session(main.engine) as session:
        user = models.User(
            first_name="Ana", last_name="Teste", email="ana@example.com", cpf_hash="x",
            password_hash=main.hash_password("Senha@Forte123"), status="approved",
            email_verified_at=datetime.utcnow(), onboarding_completed_at=datetime.utcnow(),
            enabled_modules={"coding": True},
        )
        session.add(user)
        session.flush()
        child = models.ChildProfile(name="Ana", user_id=user.id, age_group="18+", birth_date=date(2000, 1, 1))
        session.add(child)
        session.flush()
        session.add(models.FocusSession(child_id=child.id, study_date=date(2026, 12, 23)))
        session.commit()
        token = main.create_parent_session(response=Response(), session=session, user_id=user.id)
        return {"Authorization": f"Bearer {token}", "X-Child-ID": str(child.id)}, user.id, child.id


async def run() -> None:
    headers, user_id, child_id = create_student()
    transport = httpx.ASGITransport(app=main.app, raise_app_exceptions=True)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver", headers=headers) as client:
        # Values no column can hold.
        huge = await client.get(f"/api/coding/topics/{10**30}/flashcards")
        require(huge.status_code == 422 and isinstance(huge.json()["detail"], str), huge.text)
        for text in ("\ud83d", "\ud83d" * 200):
            half = await client.post(
                "/api/general/disciplines",
                content=('{"name": "%s"}' % text.encode("ascii", "backslashreplace").decode()).encode(),
                headers={"Content-Type": "application/json"},
            )
            require(half.status_code == 422, f"half an emoji answered {half.status_code}")

        # What was typed is not repeated back: it can be a password.
        refused = await client.post("/api/auth/login", json={"email": "a@example.com", "password": ["segredo"]})
        require(refused.status_code == 422 and "segredo" not in refused.text, refused.text)

        # Lists that are not lists, read before validation.
        for body in ({"custom_subjects": True}, {"custom_subjects": [{"name": "A", "lessons": 1.5, "topics": 3}]}):
            answer = await client.put("/api/study/diverse/2026-12-23", json=body)
            require(answer.status_code < 500, answer.text)

        # The lesson was deleted while the quiz was open.
        quiz = await client.post("/api/quiz/submit", json={"lesson_id": 999, "score": 2, "total_questions": 3})
        require(quiz.status_code == 200, quiz.text)

        subject = (await client.post("/api/coding/subjects", json={"name": "TypeScript"})).json()
        config = await client.put(
            f"/api/coding/subjects/{subject['id']}/deck/config",
            json={"learning_steps": None, "new_per_day": 7},
        )
        require(config.status_code == 200 and config.json()["new_per_day"] == 7, config.text)
        require(bool(config.json()["learning_steps"]), "null must leave a setting as it was")

        with Session(main.engine) as session:
            exam = models.Exam(child_id=child_id, subject_id=subject["id"], code="X", name="Simulado")
            session.add(exam)
            session.commit()
            exam_id = exam.id
        removed = await client.delete(f"/api/coding/subjects/{subject['id']}")
        require(removed.status_code == 204, removed.text)
        with Session(main.engine) as session:
            kept = session.get(models.Exam, exam_id)
            require(kept is not None and kept.subject_id is None, "the simulado stays, without its subject")

    with Session(main.engine) as session:
        user = session.get(models.User, user_id)
        require(len(account_data.export_account(session, user)["focus_sessions"]) == 1, "focus sessions are exported")
        account_data.delete_account(session, user)
        require(session.exec(select(models.ChildProfile)).first() is None, "the account is gone")


async def leaving_early_is_not_an_error() -> None:
    """Changing screens before the answer arrives used to log a full traceback each time."""

    async def receive() -> dict:
        return {"type": "http.disconnect"}

    async def send(_message: dict) -> None:
        return None

    path = "/api/auth/config"
    await main.app(
        {
            "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "GET",
            "scheme": "http", "path": path, "raw_path": path.encode(), "root_path": "", "query_string": b"",
            "headers": [(b"host", b"test")], "server": ("test", 80), "client": ("127.0.0.1", 1),
        },
        receive,
        send,
    )


if __name__ == "__main__":
    main.on_startup()
    every_personal_table_is_exported_and_erased()
    asyncio.run(leaving_early_is_not_an_error())
    asyncio.run(run())
    print("fuzz regression tests passed")
