"""The public "Try the demo" account.

One shared account with sample data, so a visitor can look around without
signing up or waiting for approval. It is off unless DEMO_LOGIN_ENABLED=true.

Two independent barriers keep it harmless:

* ``is_request_allowed`` - an allow-list of writes, enforced by a middleware.
  Anything not listed is refused, so a new endpoint is closed to the demo until
  somebody decides otherwise. Billing, admin and account data are closed for
  reads too.
* ``demo_request`` - set while a demo request is being served, and checked right
  before any AI provider is called, so no route can spend money by accident.
"""
from __future__ import annotations

import hashlib
import os
import re
from contextvars import ContextVar
from datetime import datetime, timedelta

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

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
)

# example.com is reserved (RFC 2606): nobody can own this mailbox or sign in to
# it through Google or a password reset.
DEMO_EMAIL = "demo-account@example.com"
DEMO_AUTH_PROVIDER = "demo"
DEMO_SESSION_SECONDS = 2 * 60 * 60

DEMO_BLOCKED_DETAIL = "This action is disabled in the demo account."

demo_request: ContextVar[bool] = ContextVar("demo_request", default=False)


class DemoBlockedError(RuntimeError):
    """A demo request reached a paid provider."""

    def __init__(self) -> None:
        super().__init__(DEMO_BLOCKED_DETAIL)


def demo_login_enabled() -> bool:
    return os.getenv("DEMO_LOGIN_ENABLED", "false").strip().lower() == "true"


def is_demo_email(email: str | None) -> bool:
    return (email or "").strip().lower() == DEMO_EMAIL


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


# The route that marks a topic as read also edits it, and visitors share the
# account: one of them must not rewrite what the next one sees.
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


def ensure_demo_account(session: Session, *, password_hash: str) -> User:
    """The demo user with its sample data, created on first use.

    ``password_hash`` should be the hash of a random secret nobody keeps: the
    account is only entered through the demo endpoint.
    """

    user = session.exec(select(User).where(User.email == DEMO_EMAIL)).first()
    if user is None:
        now = datetime.utcnow()
        user = User(
            first_name="Demo",
            last_name="Visitor",
            email=DEMO_EMAIL,
            cpf_hash="demo:account",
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
        try:
            session.flush()
            _seed_sample_data(session, user_id=user.id or 0)
            session.commit()
        except IntegrityError:
            # Another first visitor got there between the read and the insert.
            session.rollback()
            user = session.exec(select(User).where(User.email == DEMO_EMAIL)).one()
        else:
            session.refresh(user)

    _make_reviews_due(session, user_id=user.id or 0)
    _make_topics_unread(session, user_id=user.id or 0)
    return user


def _make_reviews_due(session: Session, *, user_id: int) -> None:
    """Visitors share the account, so answered cards are put back in the queue."""

    now = datetime.utcnow()
    children = session.exec(select(ChildProfile.id).where(ChildProfile.user_id == user_id)).all()
    for item in session.exec(select(ReviewItem).where(ReviewItem.child_id.in_(children))).all():
        item.next_review = now
        session.add(item)
    session.commit()


def _make_topics_unread(session: Session, *, user_id: int) -> None:
    """Each visitor opens the topics as they were seeded, not where the last one stopped."""

    status_by_title = {spec["title"]: spec["status"] for spec in _TOPICS}
    topics = session.exec(
        select(ProgrammingTopic)
        .join(ProgrammingSubject, ProgrammingSubject.id == ProgrammingTopic.subject_id)
        .join(ChildProfile, ChildProfile.id == ProgrammingSubject.child_id)
        .where(ChildProfile.user_id == user_id)
    ).all()
    for topic in topics:
        topic.status = status_by_title.get(topic.title, topic.status)
        topic.reading_progress = None
        session.add(topic)
    session.commit()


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

    for word_en, word_pt in _WORDS:
        session.add(
            ReviewItem(
                word_en=word_en,
                word_pt=word_pt,
                child_id=child_id,
                attempt_count=3,
                correct_count=2,
                error_count=1,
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
