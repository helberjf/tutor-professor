"""Infrastructure shared by main.py and the routers in routers/.

Configuration, the database engine and session dependency, the request's
account and child, AI provider settings and credits, and the generation locks.
It lives outside main.py so a router can import it without importing main,
which would be circular. main.py re-exports these names, so `main.engine` and
friends keep working for scripts and tests.
"""

import hashlib
import logging
import os
import threading
from contextlib import contextmanager
from dataclasses import replace
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Iterator
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv
from fastapi import HTTPException, Request
from sqlalchemy import case, or_, text, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm.attributes import set_committed_value
from sqlalchemy.pool import NullPool
from sqlmodel import create_engine, select, Session

from models.database import (
    ChildProfile,
    Subscription,
    UsageRecord,
    User,
    UserAISettings,
    UserSession,
)
from services.audio_store import build_audio_store
from services.billing_service import (
    SUBSCRIPTION_CANCELED,
    effective_status,
    get_plan,
    period_key,
)
from services.key_vault import build_key_vault
from services.phrase_generator_service import (
    AI_PROVIDER_DEFAULT_MODELS,
    AIProviderConfig,
    PhraseGenerationService,
)
from services.tts_service import TTSService

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent


# Named after the module these lines were logged from before the split, so log
# filters and dashboards keyed on "main" keep matching.
logger = logging.getLogger("main")

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./kids_tutor.sqlite")

# SESSION_SECRET hashes session tokens *and* derives the Fernet key that encrypts
# each user's AI API key, so a known value means forgeable sessions and
# decryptable keys. Refuse to boot with a placeholder anywhere that looks like a
# real deployment; local SQLite development keeps working with no configuration.
DEV_SESSION_SECRET = "development-session-secret"
_PLACEHOLDER_SESSION_SECRETS = {
    "",
    DEV_SESSION_SECRET,
    "your-super-secret-session-key",
    "changeme",
    "secret",
}


def _resolve_session_secret() -> str:
    configured = os.getenv("SESSION_SECRET", "").strip()
    if configured and configured.casefold() not in _PLACEHOLDER_SESSION_SECRETS:
        return configured

    app_env = os.getenv("APP_ENV", "").strip().lower()
    looks_local = DATABASE_URL.startswith("sqlite") and app_env not in {"production", "staging"}
    if app_env == "development" or looks_local:
        logger.warning(
            "SESSION_SECRET is unset or a placeholder; using the insecure development "
            "default. Never run a real deployment like this."
        )
        return DEV_SESSION_SECRET

    raise RuntimeError(
        "SESSION_SECRET is unset or still a placeholder. It signs session tokens and "
        "encrypts stored AI API keys, so it must be a unique secret in any real "
        "deployment. Generate one with: python -c \"import secrets; "
        "print(secrets.token_urlsafe(48))\" and set SESSION_SECRET. Set "
        "APP_ENV=development to bypass this check locally."
    )


SESSION_SECRET = _resolve_session_secret()
# Stored AI keys have their own key with its own lifetime, so SESSION_SECRET can
# be rotated after a scare without destroying every key users saved.
key_vault = build_key_vault(session_secret=SESSION_SECRET)
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "").strip().lower()


USER_STATUS_APPROVED = "approved"
USER_STATUS_REJECTED = "rejected"


PENDING_ACCOUNT_DETAIL = (
    "Sua conta ainda está aguardando a aprovação do administrador."
)
REJECTED_ACCOUNT_DETAIL = "Seu acesso foi recusado pelo administrador."
NO_AI_CREDITS_DETAIL = (
    "Seus créditos de IA de hoje acabaram. Eles voltam amanhã. Para usar mais por dia, veja os planos em Conta."
)


# A request with no parent session used to fall back to the shared child row
# (user_id IS NULL). For a single family on a laptop that is convenience; for a
# hosted product it is one bucket every visitor on the internet reads and
# writes. It is opt-in now, and off wherever the app is actually served.
ALLOW_GUEST_ACCESS = os.getenv("ALLOW_GUEST_ACCESS", "false").lower() == "true"
LOGIN_REQUIRED_DETAIL = "Entre na sua conta para continuar."


# Activity dates are user-facing calendar dates, so they must not depend on the
# host/container timezone. Keep timestamps in UTC and bucket activity in the
# configured local timezone (Brazil is the product default).
ACTIVITY_TIMEZONE_NAME = os.getenv("ACTIVITY_TIMEZONE", "America/Sao_Paulo").strip() or "UTC"
try:
    ACTIVITY_TIMEZONE = ZoneInfo(ACTIVITY_TIMEZONE_NAME)
except ZoneInfoNotFoundError:
    logger.warning("Unknown ACTIVITY_TIMEZONE=%s; falling back to UTC", ACTIVITY_TIMEZONE_NAME)
    ACTIVITY_TIMEZONE_NAME = "UTC"
    ACTIVITY_TIMEZONE = timezone.utc


PARENT_SESSION_COOKIE_NAME = "parent_session"


_topic_flashcard_locks_guard = threading.Lock()
_topic_flashcard_locks: dict[int, threading.Lock] = {}
_topic_question_locks_guard = threading.Lock()
_topic_question_locks: dict[int, threading.Lock] = {}
_diverse_question_locks_guard = threading.Lock()
_lesson_question_locks_guard = threading.Lock()
_book_page_locks_guard = threading.Lock()


class _KeyedLockEntry:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.users = 0


_diverse_question_locks: dict[tuple[int, date], _KeyedLockEntry] = {}
_lesson_question_locks: dict[tuple[int, int], _KeyedLockEntry] = {}
_book_page_locks: dict[int, _KeyedLockEntry] = {}


@contextmanager
def _book_page_lock(book_id: int) -> Iterator[None]:
    with _book_page_locks_guard:
        entry = _book_page_locks.setdefault(book_id, _KeyedLockEntry())
        entry.users += 1
    entry.lock.acquire()
    try:
        yield
    finally:
        entry.lock.release()
        with _book_page_locks_guard:
            entry.users -= 1
            if entry.users == 0:
                _book_page_locks.pop(book_id, None)


@contextmanager
def _lesson_question_lock(child_id: int, lesson_id: int) -> Iterator[None]:
    key = (child_id, lesson_id)
    with _lesson_question_locks_guard:
        entry = _lesson_question_locks.get(key)
        if entry is None:
            entry = _KeyedLockEntry()
            _lesson_question_locks[key] = entry
        entry.users += 1
    entry.lock.acquire()
    try:
        yield
    finally:
        entry.lock.release()
        with _lesson_question_locks_guard:
            entry.users -= 1
            if entry.users == 0 and _lesson_question_locks.get(key) is entry:
                _lesson_question_locks.pop(key, None)


# ── Generation locks that survive more than one process ───────────────────────
# The locks above are exact for a single server and worthless for several: two
# requests for the same topic landing on different instances would both pass the
# read-check and both insert. On PostgreSQL the lock therefore lives in the
# database. It is the transaction-scoped form on purpose — it is released by the
# commit that ends the block, so there is no unlock path to forget and nothing
# can be stranded on a pooled connection. (The session-scoped pg_advisory_lock
# that database_bootstrap.py uses would be wrong here for exactly that reason.)
ADVISORY_LOCK_TIMEOUT = os.getenv("ADVISORY_LOCK_TIMEOUT", "20s")

GENERATION_LOCK_BUSY_DETAIL = (
    "Outra geração para este item está em andamento. Tente novamente em instantes."
)


def _advisory_key(namespace: str, *parts: object) -> int:
    """A stable signed bigint for pg_advisory_xact_lock.

    One bigint rather than the two-int form: two ints leave no room for a
    namespace, so lesson 7 and topic 7 would take the same lock. A collision
    between namespaces here only means two unrelated generations wait for each
    other, which is a slowdown rather than a wrong answer.
    """

    raw = "|".join([namespace, *(str(part) for part in parts)]).encode("utf-8")
    return int.from_bytes(hashlib.blake2b(raw, digest_size=8).digest(), "big", signed=True)


@contextmanager
def _topic_question_fallback_lock(topic_id: int) -> Iterator[None]:
    with _get_topic_question_lock(topic_id):
        yield


@contextmanager
def _topic_flashcard_fallback_lock(topic_id: int) -> Iterator[None]:
    with _get_topic_flashcard_lock(topic_id):
        yield


_exam_operation_locks: dict[tuple, threading.Lock] = {}
_exam_operation_locks_guard = threading.Lock()


@contextmanager
def _exam_operation_lock(*parts: object) -> Iterator[None]:
    with _exam_operation_locks_guard:
        lock = _exam_operation_locks.setdefault(tuple(parts), threading.Lock())
    with lock:
        yield


@contextmanager
def _generation_lock(session: Session, namespace: str, *parts: object) -> Iterator[None]:
    """Serialise a read-check-then-insert section across every instance.

    Binds to the caller's own session deliberately: the lock has to be held by
    the same transaction that does the read, the insert and the commit, or it
    protects nothing. Callers must therefore not roll back inside the block — a
    rollback ends the transaction and silently releases the lock.

    On SQLite (tests, local development) it falls through to the in-process
    locks, which are exact for a single process.
    """

    if session.get_bind().dialect.name != "postgresql":
        # Resolved here rather than in a module-level dict because three of the
        # four fallbacks are defined further down the file.
        fallback = {
            "lesson_question": _lesson_question_lock,
            "diverse_question": _diverse_question_lock,
            "topic_question": _topic_question_fallback_lock,
            "topic_flashcard": _topic_flashcard_fallback_lock,
            "book_page": _book_page_lock,
            "exam_question": _exam_operation_lock,
            "exam_paper": _exam_operation_lock,
            "exam_attempt": _exam_operation_lock,
        }[namespace]
        with fallback(*parts):
            yield
        return

    # SET LOCAL is transaction-scoped, so it is safe under transaction pooling.
    session.execute(text("SET LOCAL lock_timeout = :timeout"), {"timeout": ADVISORY_LOCK_TIMEOUT})
    try:
        session.execute(
            text("SELECT pg_advisory_xact_lock(:key)"),
            {"key": _advisory_key(namespace, *parts)},
        )
    except OperationalError as exc:
        # Waited past lock_timeout: somebody else is generating the same thing.
        session.rollback()
        raise HTTPException(status_code=409, detail=GENERATION_LOCK_BUSY_DETAIL) from exc
    yield


def _engine_kwargs(database_url: str) -> dict:
    """Engine settings for the host this process happens to be running on.

    SQLite keeps exactly the settings it always had, so local development and the
    test scripts are unaffected. Postgres gains the two things a remote database
    needs and a local one does not: TLS, and keepalives — a serverless instance
    that gets frozen mid-connection leaves a half-open socket behind, and without
    keepalives the next request inherits it and waits for the OS to give up.

    The pool is deliberately a QueuePool rather than NullPool, even on
    serverless. One request checks out two connections, one after the other —
    the account lookup the middlewares share, then the route's own session —
    plus one for the rate limiter's counter on a login or an AI call, so
    NullPool would mean that many TLS handshakes on the critical path.
    DB_POOL_MODE=null is the escape hatch if the pooler ever runs out of slots.

    Its size depends on the host. A warm serverless instance serves one request
    at a time, so pool_size=1 with a little overflow is all it can use, and a
    shared pooler has only so many slots for every instance together. A
    long-running server — Docker, the VPS, uvicorn on a laptop — serves many at
    once from one process, up to the threadpool's 40 sync routes, and with a
    pool of three they would take turns for a connection. DB_POOL_SIZE and
    DB_MAX_OVERFLOW override either default.
    """

    if database_url.startswith("sqlite"):
        return {"connect_args": {"check_same_thread": False}}

    connect_args = {
        # "prefer", not "require": a Postgres on the same private network — the
        # compose stack, or one on localhost — has no TLS configured, and
        # requiring it there would refuse to connect at all. prefer still
        # negotiates TLS with any server that offers it, which includes every
        # hosted provider. A deployment reaching a database across the internet
        # should set PGSSLMODE=require so a downgrade is refused rather than
        # silently accepted.
        "sslmode": os.getenv("PGSSLMODE", "prefer"),
        "connect_timeout": int(os.getenv("DB_CONNECT_TIMEOUT_SECONDS", "10")),
        "application_name": os.getenv("DB_APPLICATION_NAME", "tutor-api"),
        "keepalives": 1,
        "keepalives_idle": 30,
        "keepalives_interval": 10,
        "keepalives_count": 3,
    }
    if os.getenv("DB_POOL_MODE", "queue").strip().lower() == "null":
        return {"connect_args": connect_args, "poolclass": NullPool}
    # The platform's own marker, the one _startup_schema_work_enabled reads too.
    serverless = bool(os.getenv("VERCEL"))
    return {
        "connect_args": connect_args,
        "pool_size": int(os.getenv("DB_POOL_SIZE", "1" if serverless else "5")),
        "max_overflow": int(os.getenv("DB_MAX_OVERFLOW", "2" if serverless else "10")),
        # Under the pooler's idle timeout, so a recycled connection is our
        # choice rather than a surprise mid-query disconnect.
        "pool_recycle": int(os.getenv("DB_POOL_RECYCLE_SECONDS", "270")),
        "pool_timeout": int(os.getenv("DB_POOL_TIMEOUT_SECONDS", "10")),
        "pool_pre_ping": True,
    }


engine = create_engine(DATABASE_URL, **_engine_kwargs(DATABASE_URL))


audio_cache_dir = Path(os.getenv("AUDIO_CACHE_DIR", "./audio_cache"))


# None unless the three Supabase settings are all present, in which case every
# audio branch falls back to the local directory.
audio_store = build_audio_store()
tts_service = TTSService(
    provider=os.getenv("TTS_PROVIDER", "kokoro"),
    default_voice=os.getenv("KOKORO_DEFAULT_VOICE", "af_bella"),
    cache_dir=str(audio_cache_dir),
    audio_store=audio_store,
)


# Inside apps/api so it ships with the code. It used to live at the repository
# root, which meant it reached neither a Vercel bundle (rooted at apps/api) nor
# the Docker image (build context is apps/api) — and it failed silently, because
# Path.glob on a missing directory returns nothing and the quiz feature just
# stopped producing quizzes. CONTENT_DIR overrides it for an unusual layout.
CONTENT_DIR = Path(os.getenv("CONTENT_DIR") or (BASE_DIR / "content"))


phrase_generation_service = PhraseGenerationService()


def get_session():
    with Session(engine) as session:
        yield session


def normalize_child_voice_preference(child: ChildProfile, session: Session | None = None) -> ChildProfile:
    normalized_voice = tts_service.normalize_voice(child.voice_preference)
    if child.voice_preference == normalized_voice:
        return child

    child.voice_preference = normalized_voice
    if session is not None:
        session.add(child)
        session.commit()
        session.refresh(child)
    return child


def hash_session_token(token: str) -> str:
    return hashlib.sha256(f"{SESSION_SECRET}:{token}".encode("utf-8")).hexdigest()


def request_session_token(request: Request) -> str | None:
    # Aceita o token por duas vias:
    # 1) header "Authorization: Bearer <token>" — usado por celulares (iOS bloqueia
    #    cookies cross-site entre o front na Vercel e o backend no tunnel);
    # 2) cookie "parent_session" — mantido para o fluxo same-site (desktop/local).
    token = None
    auth_header = request.headers.get("authorization", "")
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
    if not token:
        token = request.cookies.get(PARENT_SESSION_COOKIE_NAME)
    return token or None


def get_request_user_session(request: Request | None, session: Session) -> UserSession | None:
    if request is None:
        return None

    token = request_session_token(request)
    if not token:
        return None

    session_record = session.exec(
        select(UserSession).where(UserSession.session_token_hash == hash_session_token(token))
    ).first()
    if session_record is None:
        return None

    if session_record.expires_at <= datetime.utcnow():
        session.delete(session_record)
        session.commit()
        return None

    # A logout/rejection can delete the row after the SELECT. Use a conditional
    # UPDATE instead of leaving an ORM update pending: flushing that stale object
    # later would raise StaleDataError rather than reject the revoked session.
    now = datetime.utcnow()
    touched = session.exec(
        update(UserSession)
        .where(UserSession.id == session_record.id, UserSession.expires_at > now)
        .values(last_seen_at=now)
        .execution_options(synchronize_session=False)
    )
    if touched.rowcount != 1:
        session.expunge(session_record)
        return None
    set_committed_value(session_record, "last_seen_at", now)
    return session_record


def get_default_child(session: Session, user_id: int | None = None) -> ChildProfile:
    statement = select(ChildProfile).order_by(ChildProfile.id)
    if user_id is None:
        statement = statement.where(ChildProfile.user_id == None)
    else:
        statement = statement.where(ChildProfile.user_id == user_id)

    child = session.exec(statement).first()
    if child is None:
        if user_id is None and not ALLOW_GUEST_ACCESS:
            # Creating an owner-less profile here is how the shared guest bucket
            # used to appear out of nowhere. Refuse instead.
            raise HTTPException(status_code=401, detail=LOGIN_REQUIRED_DETAIL)
        child = ChildProfile(name="Estudante", age_group=DEFAULT_AGE_GROUP, user_id=user_id)
        session.add(child)
        session.commit()
        session.refresh(child)
    return normalize_child_voice_preference(child, session=session)


def child_belongs_to_parent_session(child: ChildProfile, parent_session: UserSession | None) -> bool:
    if parent_session is None:
        return child.user_id is None
    if parent_session.user_id is None:
        return child.user_id is None
    return child.user_id == parent_session.user_id


def get_requested_child(request: Request | None, session: Session) -> ChildProfile:
    parent_session = get_request_user_session(request=request, session=session)
    if parent_session is None and not ALLOW_GUEST_ACCESS:
        raise HTTPException(status_code=401, detail=LOGIN_REQUIRED_DETAIL)
    logged_user_id = parent_session.user_id if parent_session is not None else None

    if request is not None:
        requested_header = request.headers.get("x-child-id")
        if requested_header is not None:
            raw_child_id = requested_header.strip()
            if not raw_child_id.isdigit():
                raise HTTPException(status_code=400, detail="X-Child-ID inválido.")
            requested_child_id = int(raw_child_id)
            selected_child = session.get(ChildProfile, requested_child_id)
            is_accessible = selected_child is not None and child_belongs_to_parent_session(
                selected_child,
                parent_session,
            )
            if not is_accessible or selected_child is None or selected_child.id != requested_child_id:
                raise HTTPException(status_code=404, detail="Estudante não encontrado.")
            return normalize_child_voice_preference(selected_child, session=session)

    return get_default_child(session=session, user_id=logged_user_id)


# The age band a profile starts on when nobody chose one. It tunes the
# vocabulary of generated content; the guided first run asks for it explicitly.
DEFAULT_AGE_GROUP = os.getenv("DEFAULT_AGE_GROUP", "18+")


def activity_date_for(value: datetime | None = None) -> date:
    """Return the local calendar date for a UTC (usually naive) timestamp."""

    current = value or datetime.utcnow()
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    return current.astimezone(ACTIVITY_TIMEZONE).date()


def activity_today() -> date:
    return activity_date_for()


def to_nonnegative_int(value: object) -> int:
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def user_is_admin(user: User | None) -> bool:
    return bool(user and ADMIN_EMAIL and user.email.lower() == ADMIN_EMAIL)


def account_status_detail(status: str) -> str:
    return REJECTED_ACCOUNT_DETAIL if status == USER_STATUS_REJECTED else PENDING_ACCOUNT_DETAIL


def user_can_use_app(user: User | None) -> bool:
    """True once the administrator has approved the account.

    The administrator is the exception: they never wait in their own queue, so a
    fresh deployment cannot lock out the only person able to approve anyone.
    """

    if user is None:
        return False
    return user_is_admin(user) or user.status == USER_STATUS_APPROVED


def require_parent_session(request: Request, session: Session) -> UserSession:
    session_record = get_request_user_session(request=request, session=session)
    if session_record is None:
        raise HTTPException(status_code=401, detail="Login da área de pais obrigatório")
    # A session may belong to the legacy shared parent password, which has no
    # user row and so nothing to approve.
    if session_record.user_id is not None:
        user = session.get(User, session_record.user_id)
        if user is None:
            raise HTTPException(status_code=401, detail="Login da área de pais obrigatório")
        if not user_can_use_app(user):
            raise HTTPException(status_code=403, detail=account_status_detail(user.status))
    return session_record


@contextmanager
def _diverse_question_lock(child_id: int, study_date: date) -> Iterator[None]:
    key = (child_id, study_date)
    with _diverse_question_locks_guard:
        entry = _diverse_question_locks.get(key)
        if entry is None:
            entry = _KeyedLockEntry()
            _diverse_question_locks[key] = entry
        entry.users += 1
    entry.lock.acquire()
    try:
        yield
    finally:
        entry.lock.release()
        with _diverse_question_locks_guard:
            entry.users -= 1
            if entry.users == 0 and _diverse_question_locks.get(key) is entry:
                _diverse_question_locks.pop(key, None)


def decrypt_api_key(encrypted: str) -> str:
    return key_vault.decrypt(encrypted)


def get_user_ai_settings_record(user_id: int, session: Session) -> UserAISettings | None:
    return session.exec(select(UserAISettings).where(UserAISettings.user_id == user_id)).first()


def _get_global_ai_config(record: UserAISettings | None = None) -> AIProviderConfig | None:
    api_key = (os.getenv("GEMINI_API_KEY") or phrase_generation_service.api_key or "").strip()
    if not api_key:
        return None
    model = (
        (record.model if record else None)
        or os.getenv("GEMINI_MODEL")
        or phrase_generation_service.model
        or AI_PROVIDER_DEFAULT_MODELS["gemini"]
    ).strip()
    base_url = (
        (record.base_url if record else None)
        or os.getenv("GEMINI_API_BASE_URL")
        or phrase_generation_service.api_base_url
        or None
    )
    return AIProviderConfig(
        provider="gemini",
        api_key=api_key,
        model=model or AI_PROVIDER_DEFAULT_MODELS["gemini"],
        base_url=base_url.rstrip("/") if base_url else None,
    )


def user_has_ai_credit(user: User) -> bool:
    return user.ai_unlimited or user_is_admin(user) or user.ai_credits > 0


def daily_ai_credit_limit(session: Session, user: User) -> int:
    """What the account gets per day: its own limit, or its plan's if that is higher.

    Taking the higher of the two keeps a limit the administrator raised by hand,
    and makes paying for a plan worth what the plans page promises.
    """

    limit = max(0, user.ai_daily_credit_limit)
    if user.id is None:
        return limit
    record = session.exec(select(Subscription).where(Subscription.user_id == user.id)).first()
    if record is None:
        return limit
    status = effective_status(
        stored_status=record.status,
        trial_ends_at=record.trial_ends_at,
        current_period_end=record.current_period_end,
    )
    if status == SUBSCRIPTION_CANCELED:
        return limit
    return max(limit, get_plan(record.plan_code).daily_ai_generations)


def raise_ai_credits_to_plan(session: Session, user: User) -> None:
    """Make a plan that just started count today, not only from tomorrow."""

    refresh_daily_ai_credits(session, user)
    available = daily_ai_credit_limit(session, user) - user.ai_credits_used_today
    if available > user.ai_credits:
        user.ai_credits = available
        session.add(user)
        session.commit()


def refresh_daily_ai_credits(session: Session, user: User) -> None:
    """Refill one account once per local calendar day."""

    today = activity_today()
    if user.ai_credits_reset_date == today:
        return
    # Conditional, not a read-modify-write: of two requests that open the day
    # together, the slower one would otherwise hand back what the first spent.
    session.execute(
        update(User)
        .where(
            User.id == user.id,
            or_(User.ai_credits_reset_date.is_(None), User.ai_credits_reset_date != today),
        )
        .values(
            ai_credits=daily_ai_credit_limit(session, user),
            ai_credits_used_today=0,
            ai_credits_reset_date=today,
        )
        .execution_options(synchronize_session=False)
    )
    session.commit()
    session.refresh(user)


def reserve_ai_credit(user_id: int, session: Session) -> date | None:
    """Take one credit before the provider is called, or raise 402.

    Returns the allowance day it came from, which settle and refund need, or
    None for an account that is not metered. One conditional UPDATE decides, so
    however many requests arrive together only as many as there are credits pass.

    Commits, which also ends the caller's transaction before the slow call. That
    is safe because every caller generates first and only then builds its rows.
    """

    user = session.get(User, user_id)
    if user is None or user.ai_unlimited or user_is_admin(user):
        return None
    refresh_daily_ai_credits(session, user)
    reservation_date = user.ai_credits_reset_date
    debit = session.execute(
        update(User)
        .where(
            User.id == user_id,
            User.ai_credits > 0,
            User.ai_credits_reset_date == reservation_date,
        )
        .values(ai_credits=User.ai_credits - 1)
        .execution_options(synchronize_session=False)
    )
    if debit.rowcount != 1:
        session.rollback()
        raise HTTPException(status_code=402, detail=NO_AI_CREDITS_DETAIL)
    session.commit()
    return reservation_date


def refund_ai_credit(user_id: int, session: Session, reservation_date: date) -> None:
    """Return a credit nothing was generated for.

    Only within its own day: a late failure must not enlarge a fresh allowance.
    """

    session.rollback()
    session.execute(
        update(User)
        .where(User.id == user_id, User.ai_credits_reset_date == reservation_date)
        .values(ai_credits=User.ai_credits + 1)
        .execution_options(synchronize_session=False)
    )
    session.commit()


def settle_ai_credit(
    user_id: int, session: Session, reservation_date: date | None, *, provider: str, model: str
) -> None:
    """Record an answered platform-key generation; its credit was already taken."""

    if reservation_date is not None:
        session.execute(
            update(User)
            .where(User.id == user_id)
            .values(
                ai_credits_used=User.ai_credits_used + 1,
                ai_credits_used_today=case(
                    (User.ai_credits_reset_date == reservation_date, User.ai_credits_used_today + 1),
                    else_=User.ai_credits_used_today,
                ),
            )
            .execution_options(synchronize_session=False)
        )
    record_usage(
        session=session,
        user_id=user_id,
        kind=USAGE_AI_GENERATION,
        provider=provider,
        model=model,
        cost_micros=AI_GENERATION_COST_MICROS,
    )


# ── Entitlements and usage ────────────────────────────────────────────────────
# One AI call costs a fraction of a cent, so the per-call price is stored in
# millionths: rounding each call to a cent would turn a real monthly bill into
# zero. This is an estimate until the provider layer reports token counts — it
# is here so the number exists and can be corrected, rather than not existing.
AI_GENERATION_COST_MICROS = int(os.getenv("AI_GENERATION_COST_MICROS", "3000"))


USAGE_AI_GENERATION = "ai_generation"
USAGE_AI_GENERATION_OWN_KEY = "ai_generation_own_key"


def record_usage(
    *,
    session: Session,
    user_id: int,
    kind: str,
    provider: str = "",
    model: str = "",
    cost_micros: int = 0,
) -> None:
    session.add(
        UsageRecord(
            user_id=user_id,
            kind=kind,
            provider=provider or "",
            model=model or "",
            cost_micros=cost_micros,
            period_key=period_key(),
        )
    )
    session.commit()


def _get_user_ai_config_for_user_id(user_id: int | None, session: Session) -> AIProviderConfig | None:
    if user_id is None:
        return None
    record = get_user_ai_settings_record(user_id, session)
    if record is None:
        return None

    if record.use_global_key:
        # The administrator's key is the metered one, so this is where the
        # balance is enforced. Raising rather than returning None keeps the
        # reason accurate: callers turn a None into "configure a key", which
        # would be the wrong thing to tell someone who simply ran out.
        user = session.get(User, user_id)
        if user is None:
            return None
        refresh_daily_ai_credits(session, user)
        if not user_has_ai_credit(user):
            raise HTTPException(status_code=402, detail=NO_AI_CREDITS_DETAIL)
        config = _get_global_ai_config(record)
        if config is None:
            return None

        # The check above only gives an early, clear answer. The reservation is
        # what enforces the balance, once per provider call.
        reservation_date: date | None = None

        def reserve(billing_session: Session | None = None) -> None:
            nonlocal reservation_date
            reservation_date = reserve_ai_credit(user_id, billing_session or session)

        def refund(billing_session: Session | None = None) -> None:
            nonlocal reservation_date
            if reservation_date is not None:
                refund_ai_credit(user_id, billing_session or session, reservation_date)
                reservation_date = None

        def settle() -> None:
            nonlocal reservation_date
            settle_ai_credit(
                user_id, session, reservation_date, provider=config.provider, model=config.model
            )
            reservation_date = None

        return replace(config, on_start=reserve, on_success=settle, on_failure=refund)

    try:
        api_key = decrypt_api_key(record.api_key_encrypted)
    except Exception:
        return None

    def note_own_key_call() -> None:
        # Costs the platform nothing and is not counted against the plan, but
        # recording it is what makes "how much is this account using" answerable
        # for every account rather than only the metered ones.
        record_usage(
            session=session,
            user_id=user_id,
            kind=USAGE_AI_GENERATION_OWN_KEY,
            provider=record.provider,
            model=record.model,
        )

    return AIProviderConfig(
        provider=record.provider,
        api_key=api_key,
        model=record.model,
        base_url=record.base_url,
        on_success=note_own_key_call,
    )


def _get_user_ai_config(session_record: UserSession | None, session: Session) -> AIProviderConfig | None:
    """Return the stored AIProviderConfig for the current user, or None if not configured."""
    if session_record is None:
        return None
    return _get_user_ai_config_for_user_id(session_record.user_id, session)


def _get_topic_flashcard_lock(topic_id: int) -> threading.Lock:
    with _topic_flashcard_locks_guard:
        return _topic_flashcard_locks.setdefault(topic_id, threading.Lock())


def _get_topic_question_lock(topic_id: int) -> threading.Lock:
    with _topic_question_locks_guard:
        return _topic_question_locks.setdefault(topic_id, threading.Lock())
