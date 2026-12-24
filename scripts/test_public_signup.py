"""Signing up as a stranger: Google, consents, notices, and what the app offers.

The Google flow crosses two domains, so what is checked is the hand-over: the
callback gives a one-time code that only the browser that started can spend.
"""
from __future__ import annotations

import asyncio
import hashlib
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

REPO_ROOT = Path(__file__).resolve().parent.parent
TMP_DIR = Path(tempfile.mkdtemp(prefix="english-kids-signup-"))
FRONTEND = "https://site.example"

os.environ["DATABASE_URL"] = f"sqlite:///{(TMP_DIR / 'signup.sqlite').as_posix()}"
os.environ["APP_ENV"] = "test"
os.environ["SESSION_SECRET"] = "test-session-secret"
os.environ["TTS_PROVIDER"] = "none"
os.environ["AUDIO_CACHE_DIR"] = str(TMP_DIR / "audio")
os.environ["ADMIN_EMAIL"] = "admin@example.com"
os.environ["FRONTEND_BASE_URL"] = FRONTEND
os.environ["PARENT_COOKIE_SECURE"] = "false"
os.environ["AUTH_RATE_LIMIT"] = "500"
os.environ["SIGNUP_MODE"] = "manual"
os.environ["GOOGLE_CLIENT_ID"] = "client"
os.environ["GOOGLE_CLIENT_SECRET"] = "secret"
os.environ["GOOGLE_REDIRECT_URI"] = "http://testserver/api/auth/google/callback"

sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

import httpx  # noqa: E402
from sqlmodel import Session, select  # noqa: E402

import main  # noqa: E402
from routers import auth as auth_router  # noqa: E402

PASSWORD = "Senha@Forte123"
VERIFIER = "v" * 43
CHALLENGE = hashlib.sha256(VERIFIER.encode()).hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def client() -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="http://testserver")


class Answer:
    def __init__(self, data: dict) -> None:
        self.data = data

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self.data


async def google_callback(http: httpx.AsyncClient, profile: dict, *, next_path: str = "/study") -> str:
    start = await http.get("/api/auth/google/start", params={"next": next_path, "challenge": CHALLENGE})
    require(start.headers["location"].startswith("https://accounts.google.com/"), f"start: {start.headers}")
    state = http.cookies.get("google_oauth_state")
    with patch.object(auth_router.requests, "post", return_value=Answer({"access_token": "t"})), patch.object(
        auth_router.requests, "get", return_value=Answer(profile)
    ):
        answer = await http.get("/api/auth/google/callback", params={"state": state, "code": "abc"})
    return answer.headers["location"]


def google_profile(email: str, **extra: object) -> dict:
    return {"sub": f"sub-{email}", "email": email, "email_verified": True, "given_name": "Ana", **extra}


async def check_google() -> None:
    async with client() as http:
        landed = urlsplit(await google_callback(http, google_profile("ana@example.com")))
        require(f"{landed.scheme}://{landed.netloc}{landed.path}" == f"{FRONTEND}/login/google", str(landed))
        require(not landed.query, "the code must travel in the fragment, never in the query string")
        fragment = parse_qs(landed.fragment)
        require(fragment["next"] == ["/onboarding"], f"a new account goes to the first run: {fragment}")
        code = fragment["code"][0]

    async with client() as thief:
        stolen = await thief.post("/api/auth/google/exchange", json={"code": code, "verifier": "x" * 43})
        require(stolen.status_code == 400, "the code alone must not open a session")

    async with client() as http:
        body = {"code": code, "verifier": VERIFIER}
        first = await http.post("/api/auth/google/exchange", json=body)
        require(first.status_code == 200, f"exchange: {first.status_code} {first.text}")
        require(first.json()["account_status"] == "pending", "manual signup still waits for approval")
        me = await http.get("/api/auth/me", headers={"Authorization": f"Bearer {first.json()['token']}"})
        require(me.json()["email"] == "ana@example.com", me.text)
        again = await http.post("/api/auth/google/exchange", json=body)
        require(again.status_code == 400, "the code works once")

    async with client() as http:
        for params, reason in (
            ({"next": "/study"}, "falhou"),
            ({"next": "/study", "challenge": "nope"}, "falhou"),
        ):
            answer = await http.get("/api/auth/google/start", params=params)
            require(answer.headers["location"] == f"{FRONTEND}/login?google={reason}", str(answer.headers))
        forged = await http.get("/api/auth/google/callback", params={"state": "é", "code": "abc"})
        require(forged.headers["location"].endswith("google=expirou"), "a forged state is refused politely")
        unverified = await google_callback(http, google_profile("b@example.com", email_verified=False))
        require(unverified.endswith("google=email"), unverified)

    require(main.normalize_oauth_next("//evil.example") == "/parents", "protocol-relative next")
    require(main.normalize_oauth_next("/\\evil.example") == "/parents", "backslash next")


async def check_google_takes_an_unproven_account_back() -> None:
    """A stranger registered somebody else's address first."""

    async with client() as http:
        created = await http.post(
            "/api/auth/register",
            json={"first_name": "X", "last_name": "Y", "email": "vitima@example.com", "password": PASSWORD},
        )
        require(created.status_code == 201, created.text)
        login = {"email": "vitima@example.com", "password": PASSWORD}
        require((await http.post("/api/auth/login", json=login)).status_code == 200, "first login")
        await google_callback(http, google_profile("vitima@example.com"))
        require(
            (await http.post("/api/auth/login", json=login)).status_code == 401,
            "the password of whoever never proved the address must stop working",
        )


async def check_register() -> None:
    sent = []
    with patch.object(main.email_service, "send", side_effect=lambda message: sent.append(message) or True):
        async with client() as http:
            base = {
                "first_name": "Lia",
                "last_name": "Teste",
                "email": "lia@example.com",
                "password": PASSWORD,
                "birth_date": "2016-05-10",
            }
            refused = await http.post("/api/auth/register", json={**base, "accept_terms": False})
            require(refused.status_code == 422, "the terms cannot be refused and accepted at once")
            created = await http.post(
                "/api/auth/register", json={**base, "accept_terms": True, "accept_supervision": True}
            )
            require(created.status_code == 201, f"no CPF is needed: {created.text}")
        require(
            [message.to for message in sent] == ["lia@example.com", "admin@example.com"],
            f"the person and the administrator are told, got {[m.to for m in sent]}",
        )
        with Session(main.engine) as session:
            user = session.exec(select(main.User).where(main.User.email == "lia@example.com")).one()
            child = session.exec(select(main.ChildProfile).where(main.ChildProfile.user_id == user.id)).one()
            require(user.terms_accepted_at is not None, "the acceptance must be recorded")
            require(user.terms_version == main.TERMS_VERSION, "and which text it was")
            require(child.supervision_accepted_at is not None, "and the supervision of a minor")
            user_id = user.id

            admin = main.User(
                first_name="Adm", last_name="In", email="admin@example.com", cpf_hash="adm",
                password_hash=main.hash_password(PASSWORD), status="approved",
            )
            session.add(admin)
            session.commit()

        async with client() as http:
            await http.post("/api/auth/login", json={"email": "admin@example.com", "password": PASSWORD})
            for _ in range(2):
                approved = await http.post(f"/api/admin/users/{user_id}/approve")
                require(approved.status_code == 200, approved.text)
            health = (await http.get("/api/admin/health")).json()
            require(health["google_login"] == "ok" and health["payments"] == "off", str(health))
        require(
            [message.to for message in sent][2:] == ["lia@example.com"],
            "the approval is announced, and only once",
        )


async def check_config() -> None:
    async with client() as http:
        config = (await http.get("/api/auth/config")).json()
    require(
        config["google_login"] is True
        and config["payments"] is False
        and config["email"] is False
        and config["signup_mode"] == "manual",
        str(config),
    )


async def run() -> None:
    main.on_startup()
    await check_config()
    await check_google()
    await check_google_takes_an_unproven_account_back()
    await check_register()


if __name__ == "__main__":
    asyncio.run(run())
    print("public signup: ok")
