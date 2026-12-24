"""Send strange requests to every route and report the ones that crash.

    python scripts/fuzz_api.py                       # one minute, SQLite
    python scripts/fuzz_api.py --seconds 300 --seed 7
    FUZZ_DATABASE_URL=postgresql://... python scripts/fuzz_api.py

The cases come from the API's own OpenAPI document, so a new route is covered
the day it is added. A crash is an exception or a 500: a refused value must be a
4xx. The same --seed repeats the same run.

It creates and deletes everything it can reach. That is why it only accepts a
database of its own: a temporary SQLite file, or a local PostgreSQL whose name
starts with "fuzz".
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import random
import re
import sys
import tempfile
import time
import traceback
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote, urlsplit

REPO_ROOT = Path(__file__).resolve().parent.parent
TMP_DIR = Path(tempfile.mkdtemp(prefix="tutor-fuzz-"))


def fuzz_database() -> str:
    url = os.environ.get("FUZZ_DATABASE_URL", "").strip()
    if not url:
        return f"sqlite:///{(TMP_DIR / 'fuzz.sqlite').as_posix()}"
    parsed = urlsplit(url)
    if parsed.hostname not in {"127.0.0.1", "localhost"} or not parsed.path.lstrip("/").startswith("fuzz"):
        raise SystemExit("FUZZ_DATABASE_URL must be a local database whose name starts with 'fuzz'.")
    return url


# Nothing from the developer's own configuration may reach this run: no real
# database, no AI key, no e-mail account.
for name in list(os.environ):
    if re.search(r"DATABASE|SUPABASE|_API_KEY|SMTP|EMAIL|GOOGLE|MERCADOPAGO|BILLING|GEMINI|OPENAI|VERCEL", name):
        if name != "FUZZ_DATABASE_URL":
            del os.environ[name]
os.environ.update({
    "DATABASE_URL": fuzz_database(),
    "APP_ENV": "test",
    "SESSION_SECRET": "fuzz-session-secret",
    "TTS_PROVIDER": "none",
    "AUDIO_CACHE_DIR": str(TMP_DIR / "audio"),
    "AUTH_RATE_LIMIT": "100000000",
    "AI_RATE_LIMIT": "100000000",
    "ADMIN_EMAIL": "admin@fuzz.invalid",
    "SIGNUP_MODE": "open",
})

import dotenv  # noqa: E402

dotenv.load_dotenv = lambda *args, **kwargs: False
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))


def refuse_network(event: str, args: tuple) -> None:
    if event != "socket.getaddrinfo":
        return
    host = args[0].decode() if isinstance(args[0], bytes) else args[0]
    if host not in {"127.0.0.1", "localhost", "::1", None}:
        raise PermissionError(f"fuzz: network refused ({host})")


sys.addaudithook(refuse_network)

import httpx  # noqa: E402
from sqlalchemy import event  # noqa: E402
from sqlmodel import Session, select  # noqa: E402

import main  # noqa: E402
from models.database import ChildProfile, Lesson, LessonItem, User  # noqa: E402

PASSWORD = "Fuzz!Synthetic123"

if main.engine.dialect.name == "sqlite":
    # SQLite only checks foreign keys when asked. PostgreSQL always does, and a
    # delete in the wrong order is exactly what this has to find.
    @event.listens_for(main.engine, "connect")
    def check_foreign_keys(connection, _record) -> None:
        connection.execute("PRAGMA foreign_keys=ON")

# Saying "not configured" or "the provider failed" is an answer, not a crash.
EXPECTED_SERVER_STATUS = {501, 502, 503, 504}
STRINGS = [
    "", " ", "a", "0", "-1", "null", "é" * 40, "👩‍🎓🇧🇷", "a\x00b", "\u202e\u0000", "%00", "../../etc/passwd",
    "' OR 1=1 --", "<script>alert(1)</script>", "x" * 5000, "\n\r\t", "{}", "[]", "2026-02-30", "9999-12-31",
    "0001-01-01", "2026-12-23", "2026-12-23T10:00:00", "NaN", "\ud83d",
]
INTEGERS = [0, 1, -1, 2, 7, 100, 2**31 - 1, 2**31, -(2**31) - 1, 2**63, 10**30]
ODD = [None, True, [], {}, [None], {"a": 1}, 1.5, 1e308, "texto", -1]


class Generator:
    def __init__(self, rng: random.Random, document: dict) -> None:
        self.rng = rng
        self.document = document
        # Identifiers seen in answers, by what they identify: a real one goes
        # much further than a guess.
        self.known: dict[str, list[object]] = {}
        # Half of the requests are well formed, or nothing would ever be created
        # for the strange ones to act on.
        self.wild = True

    def learn(self, value: object, kind: str, depth: int = 0) -> None:
        if depth > 4:
            return
        if isinstance(value, dict):
            for key, item in value.items():
                if key == "id" or key.endswith("_id"):
                    if isinstance(item, (int, str)) and not isinstance(item, bool):
                        seen = self.known.setdefault(kind if key == "id" else singular(key[:-3]), [])
                        if item not in seen:
                            seen.append(item)
                            del seen[:-20]
                else:
                    self.learn(item, singular(key) if isinstance(item, list) else kind, depth + 1)
        elif isinstance(value, list):
            for item in value[:20]:
                self.learn(item, kind, depth + 1)

    def named(self, name: str, schema: dict, depth: int = 0) -> object:
        if "password" in name and not self.wild:
            return PASSWORD
        seen = self.known.get(singular(name[:-3])) if name.endswith("_id") else None
        if seen and self.rng.random() < (0.75 if self.wild else 1):
            return self.rng.choice(seen)
        return self.value(schema, depth)

    def resolve(self, schema: dict) -> dict:
        while "$ref" in schema:
            schema = self.document["components"]["schemas"][schema["$ref"].rsplit("/", 1)[1]]
        return schema

    def text(self, schema: dict) -> str:
        rng = self.rng
        if self.wild and rng.random() < 0.35:
            return rng.choice(STRINGS)
        kind = schema.get("format")
        if kind == "date":
            return f"{rng.randint(1990, 2030)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
        if kind == "date-time":
            return f"2026-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}T10:00:00"
        shortest = schema.get("minLength", 1)
        longest = min(schema.get("maxLength", 40), 400)
        size = rng.randint(min(shortest, longest), max(shortest, longest))
        return "".join(rng.choice("abc áéç 123-_") for _ in range(size))

    def integer(self, schema: dict) -> int:
        rng = self.rng
        if self.wild and rng.random() < 0.3:
            return rng.choice(INTEGERS)
        low = int(schema.get("minimum", schema.get("exclusiveMinimum", 0)))
        high = int(schema.get("maximum", schema.get("exclusiveMaximum", low + 50)))
        return rng.randint(low, max(low, min(high, low + 1000)))

    def value(self, schema: dict, depth: int = 0) -> object:
        rng = self.rng
        schema = self.resolve(schema)
        if self.wild and depth and rng.random() < 0.06:
            return rng.choice(ODD)
        if "enum" in schema:
            return rng.choice(schema["enum"]) if not self.wild or rng.random() < 0.9 else rng.choice(STRINGS)
        if "const" in schema:
            return schema["const"]
        for key in ("anyOf", "oneOf"):
            if key in schema:
                return self.value(rng.choice(schema[key]), depth + 1)
        if "allOf" in schema:
            return self.value(schema["allOf"][0], depth)
        kind = schema.get("type")
        if kind == "object" or "properties" in schema:
            result: dict[str, object] = {}
            required = set(schema.get("required", []))
            for name, item in schema.get("properties", {}).items():
                if rng.random() < ((0.95 if self.wild else 1) if name in required else 0.6):
                    result[name] = self.named(name, item, depth + 1)
            if not schema.get("properties") and depth < 4:
                result[self.text({})] = rng.choice(ODD)
            return result
        if kind == "array":
            if depth > 5:
                return []
            count = rng.choice([0, 1, 1, 2, 3, schema.get("minItems", 1), 30 if rng.random() < 0.05 else 2])
            return [self.value(schema.get("items", {}), depth + 1) for _ in range(count)]
        if kind == "integer":
            return self.integer(schema)
        if kind == "number":
            return rng.choice([0, 1, -1, 0.5, 1e308]) if self.wild else rng.random() * 10
        if kind == "boolean":
            return rng.random() < 0.5
        if kind == "null":
            return None
        return self.text(schema)


def singular(word: str) -> str:
    return word[:-3] + "y" if word.endswith("ies") else word.removesuffix("s")


def kind_of(template: str) -> str:
    """What a route returns: the last fixed part of its path."""
    fixed = [part for part in template.split("/") if part and not part.startswith("{")]
    return singular(fixed[-1]) if fixed else ""


def create_account(email: str) -> tuple[str, int]:
    from fastapi import Response

    with Session(main.engine) as session:
        user = session.exec(select(User).where(User.email == email)).first()
        if user is None:
            user = User(
                first_name="Fuzz", last_name="Fuzz", email=email, cpf_hash=f"fuzz:{email}",
                password_hash=main.hash_password(PASSWORD), status="approved",
                email_verified_at=datetime.utcnow(), onboarding_completed_at=datetime.utcnow(),
                enabled_modules={"coding": True}, ai_credits=10**6,
            )
            session.add(user)
            session.flush()
        user.status = "approved"
        child = session.exec(select(ChildProfile).where(ChildProfile.user_id == user.id)).first()
        if child is None:
            child = ChildProfile(name="Fuzz", user_id=user.id, age_group="18+", birth_date=date(2000, 1, 1))
            session.add(child)
        session.commit()
        if session.exec(select(Lesson.id).where(Lesson.child_id == child.id)).first() is None:
            session.add(child)
            session.flush()
            lesson = Lesson(title="Fuzz", theme="Fuzz", objective="Fuzz", content={}, target_language="English",
                            child_id=child.id)
            session.add(lesson)
            session.flush()
            for word in ("Good morning", "Thank you", "See you later"):
                session.add(LessonItem(lesson_id=lesson.id, word_en=word, word_pt=word, example_sentence_en=word,
                                       example_sentence_pt=word))
            session.commit()
        child_id = child.id
        token = main.create_parent_session(response=Response(), session=session, user_id=user.id)
        return token, child_id or 0


def signature(error: BaseException) -> str:
    """The last line of ours in the traceback: one crash, however many inputs reach it."""
    frames = [f for f in traceback.extract_tb(error.__traceback__) if "site-packages" not in f.filename and "apps" in f.filename]
    where = f"{Path(frames[-1].filename).name}:{frames[-1].lineno} {frames[-1].name}" if frames else "outside the app"
    return f"{type(error).__name__} at {where}"


async def fuzz(seconds: float, seed: int, only: str) -> int:
    rng = random.Random(seed)
    document = main.app.openapi()
    generator = Generator(rng, document)
    operations = [
        (method, path, operation)
        for path, item in document["paths"].items()
        for method, operation in item.items()
        if method in {"get", "post", "put", "patch", "delete"} and only in path
    ]
    statuses: Counter[int] = Counter()
    reached: set[tuple[str, str]] = set()
    crashes: dict[str, dict] = {}
    accounts = {}
    # Exceptions pass through instead of turning into a plain 500, so the report
    # can say where they happened.
    transport = httpx.ASGITransport(app=main.app, raise_app_exceptions=True)
    # Creating comes first in each round, so later routes have something to find.
    order = {"post": 0, "put": 1, "get": 2, "patch": 3, "delete": 4}
    deadline = time.monotonic() + seconds
    total = 0
    async with httpx.AsyncClient(transport=transport, base_url="http://fuzz.invalid", timeout=30) as client:
        round_number = 0
        while time.monotonic() < deadline:
            round_number += 1
            batch = operations[:]
            rng.shuffle(batch)
            batch.sort(key=lambda item: order[item[0]])
            for method, template, operation in batch:
                if time.monotonic() >= deadline:
                    break
                who = rng.choices(["student@fuzz.invalid", "admin@fuzz.invalid", ""], [80, 15, 5])[0]
                if who and who not in accounts:
                    accounts[who] = create_account(who)
                headers = {}
                if who:
                    token, child_id = accounts[who]
                    headers = {"Authorization": f"Bearer {token}", "X-Child-ID": str(child_id)}
                    if rng.random() < 0.04:
                        headers["X-Child-ID"] = str(rng.choice(INTEGERS))
                generator.wild = rng.random() < 0.5
                path, query = template, []
                for parameter in operation.get("parameters", []):
                    value = generator.named(parameter["name"], parameter.get("schema", {}))
                    text = value if isinstance(value, str) else json.dumps(value)
                    text = text.encode("utf-8", "replace").decode("utf-8")
                    if parameter["in"] == "path":
                        path = path.replace("{" + parameter["name"] + "}", quote(text[:300], safe="") or "0")
                    elif parameter["in"] == "query" and (parameter.get("required") or rng.random() < 0.6):
                        query.append((parameter["name"], text[:2000]))
                body = None
                content = operation.get("requestBody", {}).get("content", {}).get("application/json")
                if content:
                    payload = generator.value(content.get("schema", {}))
                    body = json.dumps(payload).encode()
                    if generator.wild and rng.random() < 0.04:
                        body = rng.choice([b"", b"{", b"\xff\xfe", b"[" * 2000, b"null"])
                    headers["Content-Type"] = "application/json"
                total += 1
                problem = None
                try:
                    answer = await client.request(method.upper(), path, params=query, content=body, headers=headers)
                    statuses[answer.status_code] += 1
                    if answer.status_code < 400:
                        reached.add((method, template))
                        if answer.content and "json" in answer.headers.get("content-type", ""):
                            generator.learn(answer.json(), kind_of(template))
                    if answer.status_code >= 500 and answer.status_code not in EXPECTED_SERVER_STATUS:
                        problem = f"status {answer.status_code} at {method.upper()} {template}"
                        detail = answer.text[:300]
                    # A session ends on purpose (logout, revoke, deleted account).
                    if who and answer.status_code == 401:
                        accounts.pop(who, None)
                except Exception as error:  # noqa: BLE001 - finding these is the job
                    problem = signature(error)
                    detail = str(error)[:300]
                    statuses[500] += 1
                if problem:
                    found = crashes.setdefault(problem, {"count": 0, "routes": set(), "detail": detail, "path": path,
                                                         "query": query, "body": (body or b"")[:600]})
                    found["count"] += 1
                    found["routes"].add(f"{method.upper()} {template}")

    print(f"{total} requests, {round_number} rounds, seed {seed}")
    print("answers: " + ", ".join(f"{code}: {count}" for code, count in sorted(statuses.items())))
    never = sorted({f"{m.upper()} {p}" for m, p, _ in operations if (m, p) not in reached})
    if os.environ.get("FUZZ_VERBOSE"):
        print("never succeeded: " + ", ".join(never))
    print(f"routes that answered with success at least once: {len(reached)} of {len(operations)}")
    for name, found in sorted(crashes.items(), key=lambda item: -item[1]["count"]):
        print(f"\nCRASH {name} ({found['count']}x)")
        print(f"  routes: {', '.join(sorted(found['routes'])[:6])}")
        print(f"  {found['detail']!r}")
        print(f"  example: {found['path']} {found['query']} {found['body']!r}")
    print(f"\n{len(crashes)} different crashes")
    return 1 if crashes else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seconds", type=float, default=60)
    parser.add_argument("--seed", type=int, default=20261223)
    parser.add_argument("--only", default="", help="only routes whose path contains this text")
    options = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    logging.disable(logging.CRITICAL)
    main.on_startup()
    # The admin editor writes files, and the fuzzer must not edit the repository.
    import shutil

    shutil.copytree(REPO_ROOT / "apps" / "api" / "content", TMP_DIR / "content")
    main.ADMIN_LEARN_DIR = TMP_DIR / "content" / "admin-learn"
    raise SystemExit(asyncio.run(fuzz(options.seconds, options.seed, options.only)))
