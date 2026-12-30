"""The public "Try the demo" accounts.

Each visitor gets an account of their own with sample data, to look around
without signing up or waiting for approval, and what one does is never seen by
another. The accounts are erased after their session ends, by the visitors who
come later. Off unless DEMO_LOGIN_ENABLED=true.

Two independent barriers keep them harmless:

* ``is_request_allowed`` - an allow-list of writes, enforced by a middleware.
  Anything not listed is refused, so a new endpoint is closed to the demo until
  somebody decides otherwise. Billing, admin and account data are closed for
  reads too.
* ``demo_request`` - set while a demo request is being served, and checked right
  before any AI provider is called, so no route can spend money by accident.
"""
from __future__ import annotations

import hashlib
import logging
import os
import re
import secrets
from contextvars import ContextVar
from datetime import datetime, timedelta

from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session, func, select

from models.database import (
    ChildProfile,
    DailyActivity,
    Objective,
    ObjectiveItem,
    ProgrammingFlashcard,
    ProgrammingQuestion,
    ProgrammingSubject,
    ProgrammingTopic,
    ReviewItem,
    TopicStatus,
    User,
    UserSession,
)
from services import account_data

logger = logging.getLogger(__name__)

# example.com is reserved (RFC 2606): nobody can own these mailboxes or sign in to
# them through Google or a password reset. "demo-account" is the one account all
# visitors used to share.
_DEMO_EMAIL = re.compile(r"demo-(account|[0-9a-f]{24})@example\.com")
DEMO_AUTH_PROVIDER = "demo"
DEMO_SESSION_SECONDS = 2 * 60 * 60
# A ceiling on what a script calling the endpoint in a loop can write.
DEMO_MAX_ACCOUNTS = 300
# Every visit erases more than the one account it creates, so none pile up.
_ERASED_PER_VISIT = 2

DEMO_BLOCKED_DETAIL = "Esta ação não está disponível na demonstração. Crie uma conta grátis para usar."

demo_request: ContextVar[bool] = ContextVar("demo_request", default=False)


class DemoBlockedError(RuntimeError):
    """A demo request reached a paid provider."""

    def __init__(self) -> None:
        super().__init__(DEMO_BLOCKED_DETAIL)


def demo_login_enabled() -> bool:
    return os.getenv("DEMO_LOGIN_ENABLED", "false").strip().lower() == "true"


def is_demo_email(email: str | None) -> bool:
    return _DEMO_EMAIL.fullmatch((email or "").strip().lower()) is not None


# Sign-in routes act on the credentials in the request, not on the demo account,
# so a visitor holding a demo session can still sign in or sign up for real.
_PUBLIC_AUTH_PREFIX = "/api/auth/"
_CLOSED_PREFIXES = (
    "/api/admin",
    "/api/billing",
    "/api/account/export",
    "/api/ai/settings",
    "/api/user/ai-settings",
)
_ALLOWED_WRITES: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (method, re.compile(pattern))
    for method, pattern in (
        ("POST", r"/api/parent/logout"),
        ("POST", r"/api/client-errors"),
        ("POST", r"/api/review/attempt"),
        ("POST", r"/api/quiz/submit"),
        ("PUT", r"/api/study/resume"),
        ("POST", r"/api/study/session/start"),
        ("POST", r"/api/study/session/\d+/(progress|finish)"),
        ("POST", r"/api/study/questions/\d+/attempt"),
        ("POST", r"/api/coding/review/attempt"),
        ("POST", r"/api/coding/deck/attempt"),
        ("POST", r"/api/coding/questions/\d+/attempt"),
        ("POST", r"/api/coding/subjects/\d+/use"),
        # Reading a topic only: see is_topic_edit_refused.
        ("PUT", r"/api/coding/topics/\d+"),
    )
)


def is_request_allowed(method: str, path: str) -> bool:
    method = method.upper()
    path = path.rstrip("/") or "/"
    if method == "OPTIONS" or path.startswith(_PUBLIC_AUTH_PREFIX):
        return True
    if any(path == prefix or path.startswith(f"{prefix}/") for prefix in _CLOSED_PREFIXES):
        return False
    if method in {"GET", "HEAD"}:
        return True
    return any(method == allowed and pattern.fullmatch(path) for allowed, pattern in _ALLOWED_WRITES)


# The route that marks a topic as read also edits it, and the demo edits nothing.
_TOPIC_READING_FIELDS = {"reading_progress", "reading_completed", "status"}


def is_topic_edit_refused(fields: set[str]) -> bool:
    return demo_request.get() and bool(fields - _TOPIC_READING_FIELDS)


# ── Sample data ──────────────────────────────────────────────────────────────

_WORDS = (
    ("apple", "maçã"),
    ("library", "biblioteca"),
    ("window", "janela"),
    ("journey", "viagem"),
    ("bridge", "ponte"),
    ("morning", "manhã"),
    ("question", "pergunta"),
    ("garden", "jardim"),
)

_TOPICS = (
    {
        "title": "HTTP status codes",
        "status": TopicStatus.studied,
        "sections": [
            {
                "title": "Families of status codes",
                "body": "2xx means success, 3xx redirection, 4xx a problem with the request and 5xx a failure on the server.",
            },
            {
                "title": "Choosing the right one",
                "body": "Return 201 when something was created, 401 when the caller is not signed in and 403 when they are not allowed.",
                "code_example": "res.status(201).json({ id: order.id });",
            },
        ],
        "questions": (
            (
                "Which status code means a resource was created?",
                ["200 OK", "201 Created", "204 No Content", "302 Found"],
                "201 Created",
                "201 tells the client that the request created a new resource.",
            ),
            (
                "A signed-in user may not access a page. Which code fits best?",
                ["401 Unauthorized", "403 Forbidden", "404 Not Found", "500 Internal Server Error"],
                "403 Forbidden",
                "The caller is known, but lacks permission.",
            ),
        ),
    },
    {
        "title": "Idempotency",
        "status": TopicStatus.not_started,
        "sections": [
            {
                "title": "Why it matters",
                "body": "Networks fail and clients retry. An idempotent operation has the same effect whether it runs once or several times.",
            },
            {
                "title": "Idempotency keys",
                "body": "The client sends a unique key with a POST. The server stores the result and returns it again for a repeated key.",
                "code_example": "POST /orders\nIdempotency-Key: 7f9c2e",
            },
        ],
        "questions": (
            (
                "Which HTTP method is NOT idempotent by definition?",
                ["GET", "PUT", "DELETE", "POST"],
                "POST",
                "Repeating a POST may create the same thing twice.",
            ),
            (
                "What should a server do with a repeated idempotency key?",
                ["Create a second record", "Return the stored result", "Delete the first record", "Ignore the request forever"],
                "Return the stored result",
                "That makes retries safe for the client.",
            ),
        ),
    },
)


class DemoFullError(RuntimeError):
    """Too many demo accounts are open at once."""


def create_demo_account(session: Session, *, password_hash: str) -> User:
    """A demo account for one visitor, with its sample data.

    ``password_hash`` should be the hash of a random secret nobody keeps: the
    account is only entered through the demo endpoint.
    """

    erase_finished_demos(session, limit=_ERASED_PER_VISIT)
    is_demo = User.auth_provider == DEMO_AUTH_PROVIDER
    if session.exec(select(func.count(User.id)).where(is_demo)).one() >= DEMO_MAX_ACCOUNTS:
        raise DemoFullError

    now = datetime.utcnow()
    visitor = secrets.token_hex(12)
    user = User(
        first_name="Demo",
        last_name="Visitor",
        email=f"demo-{visitor}@example.com",
        cpf_hash=f"demo:{visitor}",
        password_hash=password_hash,
        auth_provider=DEMO_AUTH_PROVIDER,
        status="approved",
        email_verified_at=now,
        onboarding_completed_at=now,
        ai_credits=0,
        ai_daily_credit_limit=0,
        enabled_modules={"coding": True},
    )
    session.add(user)
    session.flush()
    _seed_sample_data(session, user_id=user.id or 0)
    session.commit()
    session.refresh(user)
    return user


def erase_finished_demos(session: Session, *, limit: int) -> int:
    """Erase demo accounts nobody can be using any more. Returns how many went."""

    now = datetime.utcnow()
    erased = 0
    while erased < limit:
        user = session.exec(
            select(User)
            .where(
                User.auth_provider == DEMO_AUTH_PROVIDER,
                User.created_at < now - timedelta(seconds=DEMO_SESSION_SECONDS),
                ~select(UserSession.id)
                .where(UserSession.user_id == User.id, UserSession.expires_at > now)
                .exists(),
            )
            .order_by(User.id)
            .limit(1)
            # Two visitors arriving together must not erase the same account.
            .with_for_update(skip_locked=True)
        ).first()
        if user is None or not is_demo_email(user.email):
            break
        try:
            account_data.delete_account(session, user)
        except SQLAlchemyError:
            # Tidying up is never a reason to turn a visitor away.
            session.rollback()
            logger.exception("Could not erase a finished demo account")
            break
        erased += 1
    return erased


def _seed_sample_data(session: Session, *, user_id: int) -> None:
    now = datetime.utcnow()
    child = ChildProfile(
        user_id=user_id,
        name="Demo Student",
        age_group="18+",
        current_level=2,
        streak_count=5,
        last_activity=now,
    )
    session.add(child)
    session.flush()
    child_id = child.id or 0

    for position, (word_en, word_pt) in enumerate(_WORDS):
        # The first three are already learned and one is marked as hard, so the
        # word list has something to show.
        learned = position < 3
        session.add(
            ReviewItem(
                word_en=word_en,
                word_pt=word_pt,
                child_id=child_id,
                attempt_count=4 if learned else 3,
                correct_count=3 if learned else 2,
                error_count=1,
                streak=3 if learned else 0,
                is_hard=word_en == "journey",
                next_review=now,
            )
        )

    subject = ProgrammingSubject(
        child_id=child_id,
        name="HTTP and REST APIs",
        description="Sample subject for the demo account.",
        icon_emoji="🌐",
        relevance=5,
        last_used_at=now,
    )
    session.add(subject)
    session.flush()

    for order, spec in enumerate(_TOPICS):
        topic = ProgrammingTopic(
            subject_id=subject.id or 0,
            title=spec["title"],
            order_index=order,
            status=spec["status"],
            ai_content={
                "title": spec["title"],
                "sections": spec["sections"],
                "quiz": [
                    {"question": q, "options": options, "correct_option": correct, "explanation": why}
                    for q, options, correct, why in spec["questions"]
                ],
            },
        )
        session.add(topic)
        session.flush()
        for question, options, correct, explanation in spec["questions"]:
            session.add(
                ProgrammingFlashcard(
                    topic_id=topic.id or 0,
                    subject_id=subject.id or 0,
                    child_id=child_id,
                    front=question,
                    back=f"{correct}\n\n{explanation}",
                )
            )
            session.add(
                ProgrammingQuestion(
                    topic_id=topic.id or 0,
                    subject_id=subject.id or 0,
                    child_id=child_id,
                    question=question,
                    question_key=hashlib.sha256(question.encode("utf-8")).hexdigest(),
                    options=options,
                    correct_option=correct,
                    explanation=explanation,
                )
            )

    objective = Objective(
        child_id=child_id,
        title="Build a REST API",
        description="Sample goal for the demo account.",
        icon_emoji="🎯",
    )
    session.add(objective)
    session.flush()
    for title, done in (
        ("Learn HTTP status codes", True),
        ("Model the resources", True),
        ("Add idempotency keys", False),
        ("Write integration tests", False),
    ):
        session.add(
            ObjectiveItem(
                objective_id=objective.id or 0,
                child_id=child_id,
                title=title,
                area="coding",
                done=done,
                completed_at=now if done else None,
            )
        )

    for days_ago in range(1, 6):
        moment = now - timedelta(days=days_ago)
        session.add(
            DailyActivity(
                child_id=child_id,
                activity_date=moment.date(),
                activity_type="review",
                activity_title="Vocabulary review (sample)",
                result_score=80.0,
                duration_seconds=600,
                created_at=moment,
            )
        )
