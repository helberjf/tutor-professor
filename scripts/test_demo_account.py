"""The public demo: each visitor gets sample data of their own and can do very little.

Runs the FastAPI app over a throwaway SQLite database so it never touches local
development data.
"""
from __future__ import annotations

import asyncio
import os
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch


REPO_ROOT = Path(__file__).resolve().parent.parent
API_DIR = REPO_ROOT / "apps" / "api"
TMP_DIR = Path(tempfile.mkdtemp(prefix="tutor-demo-"))
DB_PATH = TMP_DIR / "demo.sqlite"

os.environ["DATABASE_URL"] = f"sqlite:///{DB_PATH.as_posix()}"
os.environ["APP_ENV"] = "test"
os.environ["SESSION_SECRET"] = "test-session-secret"
os.environ["PARENT_COOKIE_SECURE"] = "false"
os.environ["PARENT_COOKIE_SAMESITE"] = "lax"
os.environ["TTS_PROVIDER"] = "none"
os.environ["AUDIO_CACHE_DIR"] = str(TMP_DIR / "audio")
# A real-looking key, so "no paid AI call" is proven by the gate and not by a missing key.
os.environ["GEMINI_API_KEY"] = "test-key-that-must-never-be-used"
os.environ["ADMIN_EMAIL"] = "admin@example.com"
os.environ["FRONTEND_BASE_URL"] = "http://localhost:3000"
os.environ["DEMO_LOGIN_ENABLED"] = "true"
os.environ["ACCESS_LOG"] = "false"
os.environ["AUTH_RATE_LIMIT"] = "500"

sys.path.insert(0, str(API_DIR))

import httpx  # noqa: E402
import requests  # noqa: E402
from fastapi import Response  # noqa: E402
from sqlmodel import Session, select  # noqa: E402

import main  # noqa: E402
from models.database import ChildProfile, User, UserSession  # noqa: E402
from services import demo_account  # noqa: E402

main.create_db_and_tables()
main._run_schema_migrations()

PROVIDER_CALLS: list[str] = []


def _refuse_network(url: str, *args: object, **kwargs: object):
    PROVIDER_CALLS.append(url)
    raise AssertionError(f"unexpected outbound call: {url}")


requests.post = _refuse_network


def assert_status(response: httpx.Response, expected: int, label: str) -> None:
    if response.status_code != expected:
        raise AssertionError(f"{label}: expected {expected}, got {response.status_code}: {response.text}")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def new_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="http://testserver")


def test_disabled_by_default() -> None:
    async def run() -> None:
        async with new_client() as client:
            os.environ["DEMO_LOGIN_ENABLED"] = "false"
            try:
                status = await client.get("/api/auth/demo")
                require(status.json() == {"enabled": False}, "demo must be off when not configured")
                assert_status(await client.post("/api/auth/demo"), 404, "disabled demo login")
            finally:
                os.environ["DEMO_LOGIN_ENABLED"] = "true"

    asyncio.run(run())


def test_demo_has_sample_data_and_no_privileges() -> None:
    async def run() -> None:
        async with new_client() as client:
            require((await client.get("/api/auth/demo")).json() == {"enabled": True}, "demo should be offered")
            login = await client.post("/api/auth/demo")
            assert_status(login, 200, "demo login")
            client.headers["Authorization"] = f"Bearer {login.json()['token']}"

            me = (await client.get("/api/auth/me")).json()
            require(me["is_demo"] is True, "profile should say it is the demo")
            require(me["is_admin"] is False, "demo is never an administrator")
            require(me["status"] == "approved", "demo does not wait for approval")

            review = await client.get("/api/review")
            assert_status(review, 200, "review queue")
            require(len(review.json()["items"]) > 0, "demo should have words to review")

            subjects = await client.get("/api/coding/subjects")
            assert_status(subjects, 200, "subjects")
            require(subjects.json()[0]["name"] == "HTTP and REST APIs", "sample subject should be listed")

            objectives = await client.get("/api/objectives")
            assert_status(objectives, 200, "objectives")
            require(len(objectives.json()) == 1, "sample objective should be listed")

            # Screens the web app loads on the way in must not break for the demo.
            for path in (
                "/api/progress",
                "/api/study/dashboard",
                "/api/study/motivation",
                "/api/study/resume",
                "/api/study/session",
                "/api/child/level",
                "/api/coding/review",
                "/api/activity/week",
                "/api/parent/children",
                "/api/account/modules",
                "/api/ai/credits",
                "/api/onboarding/state",
                "/api/lessons",
                "/api/study-log",
            ):
                assert_status(await client.get(path), 200, path)

    asyncio.run(run())


async def open_demo(client: httpx.AsyncClient) -> int:
    """Enter the demo as a new visitor. Returns the account's id."""

    login = await client.post("/api/auth/demo")
    assert_status(login, 200, "demo login")
    client.cookies.clear()
    client.headers["Authorization"] = f"Bearer {login.json()['token']}"
    return (await client.get("/api/auth/me")).json()["id"]


async def sample_topic(client: httpx.AsyncClient) -> dict:
    subject = (await client.get("/api/coding/subjects")).json()[0]
    topics = (await client.get(f"/api/coding/subjects/{subject['id']}/topics")).json()
    return next(item for item in topics if item["title"] == "Idempotency")


def test_visitors_do_not_see_each_other() -> None:
    """They used to share one account: the second to arrive reset the first one's reading."""

    async def run() -> None:
        async with new_client() as first, new_client() as second:
            first_id = await open_demo(first)
            cards = (await first.get("/api/review")).json()["items"]
            answer = await first.post(
                "/api/review/attempt",
                json={"word_en": cards[0]["word_en"], "word_pt": cards[0]["word_pt"], "correct": True},
            )
            assert_status(answer, 200, "answering a card")
            topic = await sample_topic(first)
            read = {"reading_progress": {"step_index": 2, "favorites": [1]}, "status": "studied"}
            assert_status(await first.put(f"/api/coding/topics/{topic['id']}", json=read), 200, "reading")

            second_id = await open_demo(second)
            require(first_id != second_id, "each visitor needs an account of their own")
            require(len((await second.get("/api/review")).json()["items"]) == len(cards), "a full queue")
            untouched = await sample_topic(second)
            require(untouched["status"] == "not_started", "the second visitor starts from the beginning")
            require(not untouched["reading_progress"], "the second visitor has read nothing")

            kept = await sample_topic(first)
            require(kept["status"] == "studied", "a new visitor must not reset the first one's topic")
            require(kept["reading_progress"]["step_index"] == 2, "nor the place where they stopped")

            other = await second.put(f"/api/coding/topics/{topic['id']}", json=read)
            assert_status(other, 404, "writing to another visitor's topic")

    asyncio.run(run())


def age_demo(user_id: int, *, session_open: bool) -> None:
    long_ago = datetime.utcnow() - timedelta(days=1)
    with Session(main.engine) as session:
        user = session.get(User, user_id)
        user.created_at = long_ago
        session.add(user)
        if not session_open:
            for record in session.exec(select(UserSession).where(UserSession.user_id == user_id)).all():
                record.expires_at = long_ago
                session.add(record)
        session.commit()


def test_finished_demos_are_erased_and_nobody_else() -> None:
    async def run() -> None:
        async with new_client() as client:
            finished, still_open = await open_demo(client), await open_demo(client)
            with Session(main.engine) as session:
                person = User(
                    first_name="Real", last_name="Person", email="real@example.org", cpf_hash="real",
                    password_hash="x", status="approved", created_at=datetime.utcnow() - timedelta(days=30),
                )
                session.add(person)
                session.commit()
                person_id = person.id
            age_demo(finished, session_open=False)
            age_demo(still_open, session_open=True)

            newest = await open_demo(client)
            with Session(main.engine) as session:
                require(session.get(User, finished) is None, "a finished demo should be erased")
                left = session.exec(select(ChildProfile).where(ChildProfile.user_id == finished)).all()
                require(left == [], "with everything it had")
                for kept in (still_open, person_id, newest):
                    require(session.get(User, kept) is not None, f"account {kept} must stay")

    asyncio.run(run())


def test_there_is_a_ceiling_on_open_demos() -> None:
    async def run() -> None:
        async with new_client() as client:
            with patch.object(demo_account, "DEMO_MAX_ACCOUNTS", 1):
                await client.post("/api/auth/demo")
                assert_status(await client.post("/api/auth/demo"), 503, "one demo too many")

    asyncio.run(run())


def test_demos_are_not_counted_as_customers() -> None:
    with Session(main.engine) as session:
        admin = User(
            first_name="Admin", last_name="Person", email="admin@example.com", cpf_hash="admin",
            password_hash="x", status="approved",
        )
        session.add(admin)
        session.commit()
        token = main.create_parent_session(response=Response(), session=session, user_id=admin.id)

    async def run() -> None:
        async with new_client() as client:
            demo = await open_demo(client)
            client.headers["Authorization"] = f"Bearer {token}"
            users = await client.get("/api/admin/users")
            assert_status(users, 200, "user list")
            listed = {user["id"] for user in users.json()}
            require(admin_id in listed and demo not in listed, "demo visitors do not belong in the list")
            overview = (await client.get("/api/admin/overview")).json()
            require(overview["total_users"] == len(listed), f"demos counted as people: {overview}")
            require(overview["children"] == 0, f"their profiles too: {overview}")

    with Session(main.engine) as session:
        admin_id = session.exec(select(User.id).where(User.email == "admin@example.com")).one()
    asyncio.run(run())


def test_demo_can_finish_a_topic_but_not_edit_it() -> None:
    """"Concluir" at the end of the reading answered 403, the first thing a visitor tries."""

    async def run() -> None:
        async with new_client() as client:
            client.headers["Authorization"] = f"Bearer {(await client.post('/api/auth/demo')).json()['token']}"
            subject = (await client.get("/api/coding/subjects")).json()[0]
            assert_status(await client.post(f"/api/coding/subjects/{subject['id']}/use"), 200, "opening the subject")
            topics = f"/api/coding/subjects/{subject['id']}/topics"
            topic = next(item for item in (await client.get(topics)).json() if item["title"] == "Idempotency")
            path = f"/api/coding/topics/{topic['id']}"

            page = await client.put(path, json={"reading_progress": {"step_index": 2, "favorites": [1]}})
            assert_status(page, 200, "turning a page")
            done = await client.put(
                path,
                json={
                    "reading_progress": {"step_index": 3, "favorites": []},
                    "reading_completed": True,
                    "status": "studied",
                },
            )
            assert_status(done, 200, "finishing the topic")
            require(done.json()["status"] == "studied", "the topic should be marked as read")

            for edit in ({"title": "x"}, {"notes": "x"}, {"ai_content": {}}, {"order_index": 9}):
                assert_status(await client.put(path, json={**edit, "status": "mastered"}), 403, f"editing {edit}")

    asyncio.run(run())


def test_demo_is_blocked_from_billing_admin_account_and_ai() -> None:
    blocked = (
        ("GET", "/api/admin/users"),
        ("GET", "/api/admin/overview"),
        ("GET", "/api/billing/plans"),
        ("GET", "/api/billing/subscription"),
        ("POST", "/api/billing/checkout"),
        ("GET", "/api/account/export"),
        ("POST", "/api/account/password"),
        ("POST", "/api/account/delete"),
        ("POST", "/api/account/sessions/revoke"),
        ("PUT", "/api/account/modules"),
        ("GET", "/api/ai/settings"),
        ("PUT", "/api/ai/settings"),
        ("POST", "/api/user/ai-settings"),
        ("POST", "/api/chat"),
        ("POST", "/api/audio/speak"),
        ("POST", "/api/parent/generate-lesson"),
        ("POST", "/api/parent/login"),
        ("POST", "/api/parent/children"),
        ("POST", "/api/books/generate"),
        ("POST", "/api/coding/topics/1/generate"),
        ("POST", "/api/study/questions/generate"),
        ("POST", "/api/study-log"),
        ("DELETE", "/api/coding/topics/1"),
        ("POST", "/api/objectives"),
    )

    async def run() -> None:
        async with new_client() as client:
            client.headers["Authorization"] = f"Bearer {(await client.post('/api/auth/demo')).json()['token']}"
            for method, path in blocked:
                response = await client.request(method, path, json={})
                assert_status(response, 403, f"{method} {path}")
                require(response.json().get("demo") is True, f"{method} {path} should be refused by the demo gate")

    asyncio.run(run())


def test_every_write_route_is_closed_unless_listed() -> None:
    """A new endpoint must not be open to the demo just because nobody thought of it."""

    allowed = []
    for route in main.app.routes:
        for method in getattr(route, "methods", set()) & {"POST", "PUT", "PATCH", "DELETE"}:
            path = route.path
            for name in ("{session_id}", "{question_id}", "{subject_id}", "{topic_id}"):
                path = path.replace(name, "1")
            if demo_account.is_request_allowed(method, path) and not path.startswith("/api/auth/"):
                allowed.append(f"{method} {route.path}")

    require(
        sorted(allowed)
        == sorted(
            [
                "POST /api/client-errors",
                "POST /api/parent/logout",
                "POST /api/review/attempt",
                "POST /api/quiz/submit",
                "PUT /api/study/resume",
                "POST /api/study/session/start",
                "POST /api/study/session/{session_id}/progress",
                "POST /api/study/session/{session_id}/finish",
                "POST /api/study/questions/{question_id}/attempt",
                "POST /api/coding/review/attempt",
                "POST /api/coding/deck/attempt",
                "POST /api/coding/questions/{question_id}/attempt",
                "POST /api/coding/subjects/{subject_id}/use",
                "PUT /api/coding/topics/{topic_id}",
            ]
        ),
        f"unexpected writes open to the demo: {sorted(allowed)}",
    )


def test_ai_provider_is_never_called_for_the_demo() -> None:
    marker = demo_account.demo_request.set(True)
    try:
        main.phrase_generation_service.generate_json_text(system_text="s", prompt="p", temperature=0.1)
    except demo_account.DemoBlockedError:
        pass
    else:
        raise AssertionError("a demo request reached the AI provider")
    finally:
        demo_account.demo_request.reset(marker)
    require(PROVIDER_CALLS == [], f"outbound calls were made: {PROVIDER_CALLS}")


def test_demo_email_cannot_be_registered_or_password_logged_in() -> None:
    async def run(email: str) -> None:
        async with new_client() as client:
            register = await client.post(
                "/api/auth/register",
                json={
                    "first_name": "Some",
                    "last_name": "One",
                    "email": email,
                    "password": "Str0ng!Passw0rd#2026",
                    "is_foreign": True,
                },
            )
            assert_status(register, 409, "registering the demo address")
            login = await client.post(
                "/api/auth/login", json={"email": email, "password": "anything-at-all"}
            )
            assert_status(login, 401, "password login to the demo account")

    for email in ("demo-account@example.com", f"demo-{'0a' * 12}@example.com"):
        asyncio.run(run(email))


if __name__ == "__main__":
    test_disabled_by_default()
    test_demo_has_sample_data_and_no_privileges()
    test_visitors_do_not_see_each_other()
    test_finished_demos_are_erased_and_nobody_else()
    test_there_is_a_ceiling_on_open_demos()
    test_demos_are_not_counted_as_customers()
    test_demo_can_finish_a_topic_but_not_edit_it()
    test_demo_is_blocked_from_billing_admin_account_and_ai()
    test_every_write_route_is_closed_unless_listed()
    test_ai_provider_is_never_called_for_the_demo()
    test_demo_email_cannot_be_registered_or_password_logged_in()
    print("Demo account tests passed.")
