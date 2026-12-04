import base64
import hashlib
import uuid
import hmac
import json
import logging
import os
import random
import re
import secrets
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Iterable, Iterator, Literal, Optional, Sequence, TypeVar
from urllib.parse import urlencode
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import requests
from cryptography.fernet import Fernet, InvalidToken

from dotenv import load_dotenv
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.routing import APIRoute
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import BaseHTTPMiddleware
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import case, func, inspect, text, update
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.pool import NullPool
from sqlalchemy.orm.attributes import set_committed_value
from sqlmodel import Session, SQLModel, create_engine, select

from database_bootstrap import bootstrap_database
from services.key_vault import KeyVaultError, build_key_vault, derive_fernet_key
from services import account_data, billing_service
from services.audio_store import AudioStoreError, build_audio_store
from services.billing_service import (
    Entitlement,
    Plan,
    SUBSCRIPTION_ACTIVE,
    SUBSCRIPTION_CANCELED,
    SUBSCRIPTION_PAST_DUE,
    SUBSCRIPTION_TRIALING,
    UNLIMITED,
    effective_status,
    get_plan,
    period_key,
    public_plans,
    upgrade_message,
)
from services.email_service import EmailMessageSpec, EmailService
from services.rate_limit import RateLimitRule, build_rate_limiter
from services.request_logging import (
    RequestLogEntry,
    Stopwatch,
    configure_logging,
    new_request_id,
)
from services.modules import (
    MODULE_DEFINITIONS,
    apply_module_changes,
    is_module_enabled,
    resolve_modules,
)
from models.database import AdminFlashcard, AppConfig, AuthToken, BillingEvent, Book, BookPage, ChildLessonProgress, ChildProfile, CodingDay, CodingDeckConfig, CodingReviewItem, DailyActivity, DiverseDay, LeetCodeMethod, Lesson, LessonItem, LessonQuestion, ProgrammingFlashcard, ProgrammingQuestion, Exam, ExamAttempt, ExamAttemptAnswer, ExamQuestion, FocusSession, Objective, ObjectiveItem, ProgrammingSubject, ProgrammingTopic, QuizAttempt, ReviewItem, StudyDay, StudyDiscipline, StudyLogAnalysis, StudyLogEntry, StudyPlan, StudyQuestion, StudyResume, StudySession, Subscription, UsageRecord, User, UserAISettings, UserSession
from schemas.schemas import (
    AdminAICreditsSchema,
    AdminUserReviewSchema,
    AIProviderSchema,
    BookOutlineSchema,
    BookPageSchema,
    BookSchema,
    BookSummarySchema,
    GenerateBookOutlineRequestSchema,
    GenerateBookPageRequestSchema,
    GeneratedBookPageDraftSchema,
    StartBookFromOutlineRequestSchema,
    ChatRequestSchema,
    ChatResponseSchema,
    ChildProgressSummarySchema,
    ChildProfileSchema,
    CreateChildProfileSchema,
    GenerateBookRequestSchema,
    GenerateFlashcardsRequestSchema,
    GenerateFlashcardsResponseSchema,
    GenerateDiverseQuestionsSchema,
    GenerateLessonQuestionsSchema,
    GeneratedFlashcardSchema,
    GenerateLessonRequestSchema,
    GenerateLessonResponseSchema,
    LevelAnalysisSchema,
    CreateObjectiveItemSchema,
    CreateObjectiveSchema,
    CreatePlanRequestSchema,
    GeneratePlanRequestSchema,
    PlanContextSchema,
    PlanDraftSchema,
    PlanFormSchema,
    PlanItemDraftSchema,
    PlanPriorityDraftSchema,
    PlanTemplateSummarySchema,
    RevisePlanRequestSchema,
    StudyPlanSchema,
    UpdatePlanSchema,
    ObjectiveItemSchema,
    ObjectiveSchema,
    ObjectiveAnalysisJobSchema,
    ObjectiveStudyOptionsSchema,
    ObjectivesSummarySchema,
    UpdateObjectiveItemSchema,
    UpdateObjectiveSchema,
    SetChildLevelSchema,
    LessonItemSchema,
    LessonQuestionSchema,
    LessonSchema,
    LessonSummarySchema,
    ParentLoginSchema,
    AccountDeleteSchema,
    CheckoutRequestSchema,
    CheckoutResponseSchema,
    EmailRequestSchema,
    ModuleSchema,
    ModuleSettingsSchema,
    ModuleSettingsUpdateSchema,
    PasswordChangeSchema,
    PlanSchema,
    PasswordResetRequestSchema,
    ParentSettingsUpdateSchema,
    RuntimeTtsBackendSchema,
    SubscriptionSchema,
    VerifyEmailSchema,
    UserAISettingsSchema,
    UserAISettingsUpdateSchema,
    UserLoginSchema,
    UserRegisterSchema,
    UserResponseSchema,
    ProgressSchema,
    StudyProgressSchema,
    QuizQuestionSchema,
    QuizAnswerSchema,
    QuizSchema,
    QuizSubmitResponseSchema,
    QuizSubmitSchema,
    ReviewAttemptSchema,
    ReviewResultSchema,
    ReviewSessionSchema,
    SpeakRequestSchema,
    SpeakResponseSchema,
    CodingDaySchema,
    CodingDayUpdateSchema,
    CodingTopicSchema,
    CodingReviewAttemptSchema,
    CodingReviewCardSchema,
    CodingReviewResultSchema,
    CodingReviewSessionSchema,
    CreateDeckCardSchema,
    DeepenCodingReadingRequestSchema,
    DeepenCodingReadingResponseSchema,
    DeckAttemptSchema,
    DeckAttemptResultSchema,
    DeckCardSchema,
    DeckConfigSchema,
    DeckOverviewSchema,
    DeckStatsSchema,
    DeckStudyCardSchema,
    DeckStudySessionSchema,
    UpdateDeckConfigSchema,
    CreateProgrammingFlashcardSchema,
    CreateProgrammingSubjectSchema,
    CreateProgrammingTopicSchema,
    GenerateAdditionalFlashcardsSchema,
    GenerateProgrammingQuestionsSchema,
    GenerateProgrammingTopicContentSchema,
    GenerateLeetCodeMethodRequestSchema,
    LeetCodeMethodSchema,
    ProgrammingQuestionAttemptResultSchema,
    ProgrammingQuestionAttemptSchema,
    ProgrammingFlashcardSchema,
    ProgrammingQuestionSchema,
    ProgrammingSubjectPageSchema,
    QuestionSubjectMetricsSchema,
    ProgrammingSubjectSchema,
    CreateStudyDisciplineSchema,
    StudyDisciplineSchema,
    UpdateStudyDisciplineSchema,
    GenerateCourseOutlineSchema,
    SuggestSubjectRequestSchema,
    SuggestedSubjectSchema,
    ProgrammingTopicSchema,
    DiverseLessonBlockSchema,
    TopicAIContentSchema,
    UpdateProgrammingFlashcardSchema,
    UpdateProgrammingSubjectSchema,
    TopicReadingProgressSchema,
    UpdateProgrammingTopicSchema,
    DiverseDaySchema,
    DiverseDayUpdateSchema,
    DiverseSubjectSchema,
    StudyDashboardSchema,
    StudyExamCountdownSchema,
    StudyHeatmapDaySchema,
    StudyMotivationSchema,
    StudyMotivationSubjectSchema,
    StudyReadinessDomainSchema,
    StudyReadinessSchema,
    StudyReadinessTopicSchema,
    StudyWeekSchema,
    FocusSessionSchema,
    CreateFocusSessionSchema,
    UpdateFocusSessionSchema,
    UpdateDailyReadingGoalSchema,
    UpdateSubjectExamDateSchema,
    StudyDaySchema,
    StudyDayUpdateSchema,
    StudyLogAnalysisCreateSchema,
    StudyLogAnalysisListItemSchema,
    StudyLogAnalysisSchema,
    StudyLogDisciplineOptionSchema,
    StudyLogEntryCreateSchema,
    StudyLogEntryListItemSchema,
    StudyLogEntrySchema,
    StudyLogEntryUpdateSchema,
    StudyLogNotebookSchema,
    StudyLogOptionsSchema,
    StudyLogPendingSheetSchema,
    StudyLogPeriodStatsSchema,
    StudyLogRenameDisciplineSchema,
    StudyLogRenameResultSchema,
    StudyLogRenameSubjectSchema,
    StudyLogReviewItemSchema,
    StudyLogReviewQuestionSchema,
    StudyLogReviewResultSchema,
    StudyLogSearchResultSchema,
    StudyLogSubjectOptionSchema,
    SubjectSummaryResponseSchema,
    TopicSummarySchema,
    UpdateTopicSummarySchema,
    PendingSummaryTopicSchema,
    CreateExamFromSubjectSchema,
    CreateExamSchema,
    ExamFromSubjectResultSchema,
    ExamSourceSchema,
    ExamAnswerSchema,
    ExamAttemptAnswerStateSchema,
    ExamAttemptQuestionSchema,
    ExamAttemptResultSchema,
    ExamAttemptReviewItemSchema,
    ExamAttemptSchema,
    ExamAttemptStartSchema,
    ExamDomainSchema,
    ExamOverviewSchema,
    ExamPoolDomainSchema,
    ExamQuestionSchema,
    ExamSchema,
    GenerateStudyQuestionsSchema,
    StudyQuestionAttemptResultSchema,
    StudyQuestionAttemptSchema,
    StudyQuestionSchema,
    DailyActivitySchema,
    DailyActivityCreateSchema,
    DailyActivitySummarySchema,
    ActivityPeriodSummarySchema,
    CompleteOnboardingSchema,
    EnsureStudyQuestionsSchema,
    OnboardingResultSchema,
    OnboardingStateSchema,
    PlacementQuestionSchema,
    PrefetchStudyQuestionsResultSchema,
    PrefetchStudyQuestionsSchema,
    StudyQueueItemSchema,
    StudySessionFinishResultSchema,
    StudySessionFinishSchema,
    StudySessionProgressSchema,
    StudySessionSchema,
    StudySessionStateSchema,
    StudyResumeSchema,
    StudyResumeUpdateSchema,
)
from services.book_service import BookGenerationService
from services.content_service import ContentService
from services.diverse_question_service import (
    has_canonical_subject_identities,
    normalize_subject,
    normalize_subjects,
    normalize_text,
    stable_question_id,
    validate_generated_question_batch,
)
from services.phrase_generator_service import AIProviderConfig, AI_PROVIDER_DEFAULT_MODELS, PhraseGenerationService
from services.exam_service import (
    DEFAULT_DOMAIN,
    EXAM_SOURCE_AREA_LABELS,
    build_domain_breakdown,
    remaining_seconds,
    duration_minutes_for,
    grade_answer,
    has_passed,
    import_exam_questions,
    normalize_domains,
    sample_by_blueprint,
    score_percent,
    study_question_to_exam_record,
    subject_exam_name,
)
from services.study_question_service import (
    QUESTIONS_PER_BATCH,
    build_source_content,
    generate_study_questions,
    validate_study_question_batch,
)
from services.coding_service import (
    GENERAL_TRACK,
    PROGRAMMING_TRACK,
    apply_deck_attempt,
    build_coding_review_cards,
    build_deck_queue,
    build_summary_digest,
    build_topic_history_context,
    compute_deck_stats,
    count_due_coding_items,
    deck_options,
    deepen_coding_reading_step,
    generate_leetcode_method,
    generate_additional_topic_flashcards,
    generate_additional_topic_questions,
    generate_topic_ai_content,
    get_or_create_deck_config,
    join_topic_summaries,
    programming_question_key,
    preview_for_item,
    register_coding_review_attempt,
    reset_daily_counters,
    seed_coding_review_item,
    subject_topics_with_lessons,
    suggest_course_outline,
    suggest_next_subject,
    summarize_topic_essentials,
    validate_additional_topic_flashcards,
    validate_initial_topic_content,
    validate_programming_question_batch,
    VALID_TOPIC_STATUSES,
)
from services.ai_flashcard_service import normalize_front, sanitize_context
from services import objective_analysis_service, objective_analysis_job_service, study_log_service
from services.study_plan_service import (
    CurrentPriority,
    PriorityProgress,
    build_learner_snapshot,
    build_plan_prompts,
    draft_to_payload,
    load_plan_templates,
    parse_plan_response,
    plan_progress,
)
from services.language_question_service import (
    MAX_LESSON_QUESTIONS,
    build_language_questions_prompt,
    front_key_for,
    register_lesson_question_attempt,
    validate_language_question_batch,
)
from services import fsrs_service
from services.review_service import (
    build_review_cards,
    build_mixed_review_cards,
    compute_review_priority,
    count_due_review_items,
    count_due_mixed_review_items,
    register_review_attempt,
    seed_review_items_for_lesson,
)
from services.audience import (
    MAX_SUPPORTED_AGE,
    MIN_SUPPORTED_AGE,
    SUPERVISION_NOTICE,
    age_on,
    requires_adult_supervision,
    resolve_age_group,
)
from services.offline_question_service import (
    build_offline_choice_questions,
    build_offline_lesson_questions,
    build_placement_questions,
    level_from_placement,
)
from services.study_queue_service import (
    DEFAULT_QUEUE_LIMIT,
    build_study_queue,
    count_pending_questions,
    count_queue_sources,
    is_mastered,
    select_pending_questions,
)
from services.password_policy import password_policy_detail, validate_password_strength
from services.tts_service import TTSService
from services.tts_service import language_bcp47 as tts_language_bcp47
from services.tts_service import resolve_language as resolve_tts_language
from services.tutor_service import TutorService

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent.parent

configure_logging()
logger = logging.getLogger(__name__)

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
ADMIN_PASSWORD_HASH = os.getenv("ADMIN_PASSWORD_HASH", "").strip()

# A registered account only reaches the app once the administrator approves it.
USER_STATUS_PENDING = "pending"
USER_STATUS_APPROVED = "approved"
USER_STATUS_REJECTED = "rejected"
USER_STATUSES = (USER_STATUS_PENDING, USER_STATUS_APPROVED, USER_STATUS_REJECTED)
PENDING_ACCOUNT_DETAIL = (
    "Sua conta ainda está aguardando a aprovação do administrador."
)
REJECTED_ACCOUNT_DETAIL = "Seu acesso foi recusado pelo administrador."
NO_AI_CREDITS_DETAIL = (
    "Seus créditos de IA de hoje acabaram. Eles voltam amanhã, ou o administrador pode ajustar o seu limite."
)

# Password guessing brake. The window is short and clears itself: a long or
# permanent lock would hand anyone an easy way to lock a real person out.
MAX_FAILED_LOGINS = int(os.getenv("MAX_FAILED_LOGINS", "5"))
LOGIN_LOCK_MINUTES = int(os.getenv("LOGIN_LOCK_MINUTES", "15"))
# A request with no parent session used to fall back to the shared child row
# (user_id IS NULL). For a single family on a laptop that is convenience; for a
# hosted product it is one bucket every visitor on the internet reads and
# writes. It is opt-in now, and off wherever the app is actually served.
ALLOW_GUEST_ACCESS = os.getenv("ALLOW_GUEST_ACCESS", "false").lower() == "true"
LOGIN_REQUIRED_DETAIL = "Entre na sua conta para continuar."

# "manual" keeps the administrator's approval queue in front of the door;
# "open" lets a verified e-mail in on its own, which is what self-service needs.
SIGNUP_MODE = os.getenv("SIGNUP_MODE", "manual").strip().lower()
SIGNUP_MODE_OPEN = "open"
SIGNUP_MODE_MANUAL = "manual"
if SIGNUP_MODE not in (SIGNUP_MODE_OPEN, SIGNUP_MODE_MANUAL):
    SIGNUP_MODE = SIGNUP_MODE_MANUAL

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
try:
    POMODORO_FOCUS_SECONDS = max(60, int(os.getenv("POMODORO_FOCUS_SECONDS", str(25 * 60))))
except ValueError:
    logger.warning("Invalid POMODORO_FOCUS_SECONDS; falling back to 1500 seconds")
    POMODORO_FOCUS_SECONDS = 25 * 60

PARENT_COOKIE_SECURE = os.getenv("PARENT_COOKIE_SECURE", "false").lower() == "true"
PARENT_COOKIE_SAMESITE = os.getenv("PARENT_COOKIE_SAMESITE", "lax").lower()
PARENT_COOKIE_DOMAIN = os.getenv("PARENT_COOKIE_DOMAIN") or None
PARENT_COOKIE_MAX_AGE = int(os.getenv("PARENT_COOKIE_MAX_AGE", str(60 * 60 * 24 * 7)))
PARENT_SESSION_COOKIE_NAME = "parent_session"
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "").strip()
FRONTEND_BASE_URL = os.getenv("FRONTEND_BASE_URL", "http://localhost:3000").rstrip("/")
GOOGLE_OAUTH_STATE_COOKIE_NAME = "google_oauth_state"
GOOGLE_OAUTH_NEXT_COOKIE_NAME = "google_oauth_next"

AI_PROVIDER_OPTIONS: list[dict[str, str | bool]] = [
    {"id": "gemini", "label": "Gemini", "default_model": AI_PROVIDER_DEFAULT_MODELS["gemini"], "requires_base_url": False, "is_default": True},
    {"id": "openai", "label": "OpenAI", "default_model": AI_PROVIDER_DEFAULT_MODELS["openai"], "requires_base_url": False, "is_default": False},
    {"id": "anthropic", "label": "Anthropic", "default_model": AI_PROVIDER_DEFAULT_MODELS["anthropic"], "requires_base_url": False, "is_default": False},
    {"id": "openrouter", "label": "OpenRouter", "default_model": AI_PROVIDER_DEFAULT_MODELS["openrouter"], "requires_base_url": False, "is_default": False},
    {"id": "groq", "label": "Groq", "default_model": AI_PROVIDER_DEFAULT_MODELS["groq"], "requires_base_url": False, "is_default": False},
    {"id": "mistral", "label": "Mistral", "default_model": AI_PROVIDER_DEFAULT_MODELS["mistral"], "requires_base_url": False, "is_default": False},
]
AI_PROVIDER_IDS = {str(provider["id"]) for provider in AI_PROVIDER_OPTIONS}
LEGACY_FLASHCARDS_SUBJECT_OWNER_EMAIL = "helberjf@gmail.com"
LEGACY_FLASHCARDS_SUBJECT_NAME = "flashcards antigos"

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
app = FastAPI(title="Tutor and Professor API", version="1.0.0")

# ── The account behind a request ──────────────────────────────────────────────
# The access log, the rate limiter and the module gate below all want to know
# whose request it is. They are async middleware, so what they do runs on the
# event loop — the one thread that hands every finished route its response,
# closes its session and returns its connection to the pool. Each used to open a
# session there, and the two gates went through get_request_user_session, which
# stamps last_seen_at: they sent an UPDATE for the caller's session row. When a
# route of the same account held that row, or the pool's last connection, it
# could only let go once the loop was free, and the loop was waiting for it. The
# server stopped answering, /health included.
#
# So the lookup is read-only, runs in the threadpool like a sync route, and
# happens once per request: the first middleware that asks keeps the answer on
# request.state for the others. Routes still resolve the session themselves;
# they need the ORM objects, and keeping last_seen_at current is their job.
_T = TypeVar("_T")


@dataclass(frozen=True)
class RequestAccount:
    # None for a session of the legacy shared parent password, which has no
    # account, and for one whose account no longer exists.
    user_id: int | None
    enabled_modules: dict | None


_ACCOUNT_NOT_LOOKED_UP = object()


def _lookup_request_account(token: str) -> RequestAccount | None:
    """The live session behind a token, read in one query that writes nothing."""

    with Session(engine) as db:
        row = db.exec(
            select(UserSession.expires_at, User.id, User.enabled_modules)
            .select_from(UserSession)
            .join(User, User.id == UserSession.user_id, isouter=True)
            .where(UserSession.session_token_hash == hash_session_token(token))
        ).first()
    if row is None:
        return None
    expires_at, user_id, enabled_modules = row
    if expires_at <= datetime.utcnow():
        # get_request_user_session deletes it the next time a route asks.
        return None
    return RequestAccount(user_id=user_id, enabled_modules=enabled_modules)


async def request_account(request: Request) -> RequestAccount | None:
    """Who is asking, for middleware: looked up once, never on the event loop."""

    known = getattr(request.state, "account", _ACCOUNT_NOT_LOOKED_UP)
    if known is not _ACCOUNT_NOT_LOOKED_UP:
        return known
    token = request_session_token(request)
    account = await run_in_threadpool(_lookup_request_account, token) if token else None
    request.state.account = account
    return account


async def run_then_close(session: Session, work: Callable[[], _T]) -> _T:
    """Run an async route's database work in the threadpool, then end its session.

    The async routes are async only to await something slow, such as speech
    synthesis. FastAPI runs them on the event loop, so their queries go to the
    threadpool, where every sync route runs its own. The session is closed
    before the slow part because its transaction holds a pooled connection and,
    through last_seen_at, a lock on the caller's session row, and every other
    request of that account would queue behind the lock for as long as the
    await takes.
    """

    def run() -> _T:
        try:
            return work()
        finally:
            session.close()

    return await run_in_threadpool(run)


# ── Module gate ───────────────────────────────────────────────────────────────
# Optional modules are switched off by whole route families rather than by a
# check repeated in 30 endpoints, because the check that gets forgotten is the
# one written 30 times. Registered *before* the CORS middleware so CORS ends up
# outermost and a 403 from here still carries the headers the browser needs to
# read it instead of surfacing as an opaque network error.
MODULE_ROUTE_PREFIXES: tuple[tuple[str, str], ...] = (
    ("/api/coding/", "coding"),
    ("/api/study/coding/", "coding"),
    # The general subjects reuse the curriculum handlers under their own prefix,
    # so an account without programming still studies its other subjects.
    ("/api/general/", "diverse"),
    ("/api/study/diverse", "diverse"),
    ("/api/books", "books"),
    ("/api/exams", "exams"),
)
MODULE_DISABLED_DETAIL = "Este módulo está desligado. Ative em Configurações."


def module_for_path(path: str) -> str | None:
    for prefix, module_id in MODULE_ROUTE_PREFIXES:
        if path == prefix.rstrip("/") or path.startswith(prefix):
            return module_id
    return None


async def _module_gate(request: Request, call_next):
    module_id = module_for_path(request.url.path)
    if module_id is None:
        return await call_next(request)
    account = await request_account(request)
    if account is None:
        # No session means no account, and so no module choice to enforce.
        # Answering 403 here would tell a signed-out caller that a module is
        # off when what they need to hear is that they are not signed in;
        # the route's own check says that.
        return await call_next(request)
    if not is_module_enabled(account.enabled_modules, module_id):
        return JSONResponse(
            status_code=403,
            content={"detail": MODULE_DISABLED_DETAIL, "module": module_id},
        )
    return await call_next(request)


app.add_middleware(BaseHTTPMiddleware, dispatch=_module_gate)

# ── Rate limiting ─────────────────────────────────────────────────────────────
# The account lock already slows down guessing at one password. These two rules
# cover the rest: signing up in a loop, and one account spending the whole AI
# budget in an afternoon.
rate_limiter = build_rate_limiter(engine)
AUTH_RATE_RULE = RateLimitRule(
    name="auth",
    limit=int(os.getenv("AUTH_RATE_LIMIT", "20")),
    window_seconds=int(os.getenv("AUTH_RATE_WINDOW_SECONDS", str(15 * 60))),
)
AI_RATE_RULE = RateLimitRule(
    name="ai",
    limit=int(os.getenv("AI_RATE_LIMIT", "60")),
    window_seconds=int(os.getenv("AI_RATE_WINDOW_SECONDS", str(60 * 60))),
)
# Behind Caddy the socket address is the proxy, so the real client only shows up
# in the forwarded header. Trusting it when there is no proxy would let anyone
# set their own address and walk around the limit, hence the switch.
TRUST_PROXY_HEADERS = os.getenv("TRUST_PROXY_HEADERS", "false").lower() == "true"
RATE_LIMITED_AUTH_PATHS = {
    "/api/auth/login",
    "/api/auth/register",
    "/api/auth/password/forgot",
    "/api/auth/password/reset",
    "/api/auth/email/resend",
    "/api/parent/login",
}
RATE_LIMITED_AI_PATHS = {
    "/api/chat",
    "/api/audio/speak",
    "/api/parent/generate-lesson",
    # The analysis of a period of the study log.
    "/api/study-log/analyses",
}


def client_address(request: Request) -> str:
    if TRUST_PROXY_HEADERS:
        forwarded = request.headers.get("x-forwarded-for", "")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _is_ai_request(request: Request) -> bool:
    if request.method != "POST":
        return False
    path = request.url.path
    return (
        path in RATE_LIMITED_AI_PATHS
        or "/generate" in path
        or path.endswith("/reading/deepen")
        or path.endswith("/summary")
        or re.fullmatch(r"/api/objectives/\d+/analyze", path) is not None
    )


async def _rate_limit_gate(request: Request, call_next):
    path = request.url.path
    rule: RateLimitRule | None = None
    key = ""
    if request.method == "POST" and path in RATE_LIMITED_AUTH_PATHS:
        rule, key = AUTH_RATE_RULE, client_address(request)
    elif _is_ai_request(request):
        # Keyed by account, so one noisy household cannot spend a shared budget,
        # and a signed-out caller falls back to their address.
        account = await request_account(request)
        user_id = account.user_id if account else None
        key = f"user:{user_id}" if user_id is not None else f"ip:{client_address(request)}"
        rule = AI_RATE_RULE

    if rule is not None:
        # The shared limiter writes to the database: off the event loop too.
        verdict = await run_in_threadpool(rate_limiter.check, rule, key)
        if not verdict.allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": "Muitas requisições. Tente novamente em instantes."},
                headers={"Retry-After": str(verdict.retry_after_seconds)},
            )
    return await call_next(request)


app.add_middleware(BaseHTTPMiddleware, dispatch=_rate_limit_gate)

# ── Access log ────────────────────────────────────────────────────────────────
# Outermost of the application's own middlewares, so the line covers whatever
# the ones underneath decided — a 429 from the rate limiter and a 403 from the
# module gate both show up here with the account that got them.
SLOW_REQUEST_MS = int(os.getenv("SLOW_REQUEST_MS", "2000"))


async def _access_log(request: Request, call_next):
    stopwatch = Stopwatch()
    request_id = new_request_id()
    request.state.request_id = request_id

    account_id: int | None = None
    # Looked up before the route rather than after it, so the gates underneath
    # reuse the answer instead of querying again, and a logout is still logged
    # against the account that made it. Health checks and audio files are not
    # worth a database round trip just to label a log line.
    path = request.url.path
    if path.startswith("/api") and not path.startswith("/api/audio/file/"):
        try:
            account = await request_account(request)
            account_id = account.user_id if account else None
        except Exception:  # pragma: no cover - logging must never break a response
            account_id = None

    try:
        response = await call_next(request)
    except Exception:
        logger.exception(
            "request failed",
            extra={
                "request": RequestLogEntry(
                    request_id=request_id,
                    method=request.method,
                    path=request.url.path,
                    status=500,
                    duration_ms=stopwatch.elapsed_ms,
                    account_id=account_id,
                    client=client_address(request),
                )
            },
        )
        raise

    entry = RequestLogEntry(
        request_id=request_id,
        method=request.method,
        path=request.url.path,
        status=response.status_code,
        duration_ms=stopwatch.elapsed_ms,
        account_id=account_id,
        client=client_address(request),
    )
    level = logging.WARNING if entry.duration_ms >= SLOW_REQUEST_MS or entry.status >= 500 else logging.INFO
    logger.log(level, "request", extra={"request": entry})
    response.headers["X-Request-ID"] = request_id
    return response


if os.getenv("ACCESS_LOG", "true").lower() == "true":
    app.add_middleware(BaseHTTPMiddleware, dispatch=_access_log)

raw_origins = os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:3000")
origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]

# Local development often flips between localhost and 127.0.0.1, so allow both.
if "http://localhost:3000" in origins and "http://127.0.0.1:3000" not in origins:
    origins.append("http://127.0.0.1:3000")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

audio_cache_dir = Path(os.getenv("AUDIO_CACHE_DIR", "./audio_cache"))
try:
    audio_cache_dir.mkdir(parents=True, exist_ok=True)
except OSError:
    # A read-only filesystem is a real deployment shape, not a failure: a
    # serverless bundle is read-only and only /tmp is writable. Refusing to boot
    # here would take the whole app down before the app object even exists, so
    # the cache degrades to "no local cache" instead.
    logger.warning(
        "Audio cache directory %s is not writable; falling back to no local cache. "
        "Set AUDIO_CACHE_DIR to a writable path (e.g. /tmp/audio_cache).",
        audio_cache_dir,
    )

# Cached speech used to be a plain StaticFiles mount: anybody who guessed or was
# handed a filename could download it. An <audio> element cannot send an
# Authorization header and the frontend is cross-site, so a session check would
# break playback on mobile. A short-lived signature on the URL is the shape that
# fits both: the link works in the tag and stops working soon after.
AUDIO_URL_TTL_SECONDS = int(os.getenv("AUDIO_URL_TTL_SECONDS", str(60 * 60 * 6)))

# None unless the three Supabase settings are all present, in which case every
# audio branch falls back to the local directory.
audio_store = build_audio_store()
tts_service = TTSService(
    provider=os.getenv("TTS_PROVIDER", "kokoro"),
    default_voice=os.getenv("KOKORO_DEFAULT_VOICE", "af_bella"),
    cache_dir=str(audio_cache_dir),
    audio_store=audio_store,
)
email_service = EmailService()
# Inside apps/api so it ships with the code. It used to live at the repository
# root, which meant it reached neither a Vercel bundle (rooted at apps/api) nor
# the Docker image (build context is apps/api) — and it failed silently, because
# Path.glob on a missing directory returns nothing and the quiz feature just
# stopped producing quizzes. CONTENT_DIR overrides it for an unusual layout.
CONTENT_DIR = Path(os.getenv("CONTENT_DIR") or (BASE_DIR / "content"))
content_service = ContentService(CONTENT_DIR / "quizzes")
tutor_service = TutorService(BASE_DIR / "prompts" / "tutor_system_prompt.txt")
phrase_generation_service = PhraseGenerationService()
book_generation_service = BookGenerationService()


def create_db_and_tables() -> None:
    SQLModel.metadata.create_all(engine)


def _run_schema_migrations() -> None:
    """Apply schema changes that SQLModel.create_all cannot handle (add columns, relax constraints)."""
    with engine.connect() as conn:
        # Make book.child_id nullable so books can be shared across all users
        try:
            conn.execute(text("ALTER TABLE book ALTER COLUMN child_id DROP NOT NULL"))
        except Exception:
            pass
        # Add lesson.level column for shared-pool lookup
        try:
            conn.execute(text("ALTER TABLE lesson ADD COLUMN IF NOT EXISTS level INTEGER"))
        except Exception:
            try:
                conn.execute(text("ALTER TABLE lesson ADD COLUMN level INTEGER"))
            except Exception:
                pass
        # Add target_language column to childprofile
        try:
            conn.execute(text("ALTER TABLE childprofile ADD COLUMN IF NOT EXISTS target_language TEXT NOT NULL DEFAULT 'English'"))
        except Exception:
            try:
                conn.execute(text("ALTER TABLE childprofile ADD COLUMN target_language TEXT NOT NULL DEFAULT 'English'"))
            except Exception:
                pass
        # Add childprofile.level_override so a child can pin their own level
        try:
            conn.execute(text("ALTER TABLE childprofile ADD COLUMN IF NOT EXISTS level_override INTEGER"))
        except Exception:
            try:
                conn.execute(text("ALTER TABLE childprofile ADD COLUMN level_override INTEGER"))
            except Exception:
                pass
        # Add target_language column to book
        try:
            conn.execute(text("ALTER TABLE book ADD COLUMN IF NOT EXISTS target_language TEXT NOT NULL DEFAULT 'English'"))
        except Exception:
            try:
                conn.execute(text("ALTER TABLE book ADD COLUMN target_language TEXT NOT NULL DEFAULT 'English'"))
            except Exception:
                pass
        # Add target_language column to lesson
        try:
            conn.execute(text("ALTER TABLE lesson ADD COLUMN IF NOT EXISTS target_language TEXT NOT NULL DEFAULT 'English'"))
        except Exception:
            try:
                conn.execute(text("ALTER TABLE lesson ADD COLUMN target_language TEXT NOT NULL DEFAULT 'English'"))
            except Exception:
                pass
        # Add target_language column to reviewitem
        try:
            conn.execute(text("ALTER TABLE reviewitem ADD COLUMN IF NOT EXISTS target_language TEXT NOT NULL DEFAULT 'English'"))
        except Exception:
            try:
                conn.execute(text("ALTER TABLE reviewitem ADD COLUMN target_language TEXT NOT NULL DEFAULT 'English'"))
            except Exception:
                pass
        # Add Google OAuth fields to user records
        try:
            conn.execute(text('ALTER TABLE "user" ADD COLUMN IF NOT EXISTS google_sub TEXT'))
        except Exception:
            try:
                conn.execute(text('ALTER TABLE "user" ADD COLUMN google_sub TEXT'))
            except Exception:
                pass
        try:
            conn.execute(text('ALTER TABLE "user" ADD COLUMN IF NOT EXISTS auth_provider TEXT NOT NULL DEFAULT \'password\''))
        except Exception:
            try:
                conn.execute(text('ALTER TABLE "user" ADD COLUMN auth_provider TEXT NOT NULL DEFAULT \'password\''))
            except Exception:
                pass
        try:
            conn.execute(text('CREATE UNIQUE INDEX IF NOT EXISTS ix_user_google_sub_unique ON "user" (google_sub)'))
        except Exception:
            pass
        # Add pomodoro_count to studyday
        try:
            conn.execute(text("ALTER TABLE studyday ADD COLUMN IF NOT EXISTS pomodoro_count INTEGER NOT NULL DEFAULT 0"))
        except Exception:
            try:
                conn.execute(text("ALTER TABLE studyday ADD COLUMN pomodoro_count INTEGER NOT NULL DEFAULT 0"))
            except Exception:
                pass
        # Add studyday.auto_completed_at: the day can close by studying now
        try:
            conn.execute(text("ALTER TABLE studyday ADD COLUMN IF NOT EXISTS auto_completed_at TIMESTAMP"))
        except Exception:
            try:
                conn.execute(text("ALTER TABLE studyday ADD COLUMN auto_completed_at TIMESTAMP"))
            except Exception:
                pass
        # Add childprofile.birth_date: the age band is derived from it
        try:
            conn.execute(text("ALTER TABLE childprofile ADD COLUMN IF NOT EXISTS birth_date DATE"))
        except Exception:
            try:
                conn.execute(text("ALTER TABLE childprofile ADD COLUMN birth_date DATE"))
            except Exception:
                pass
        # Add user.onboarding_completed_at for the guided first run
        try:
            conn.execute(text('ALTER TABLE "user" ADD COLUMN IF NOT EXISTS onboarding_completed_at TIMESTAMP'))
        except Exception:
            try:
                conn.execute(text('ALTER TABLE "user" ADD COLUMN onboarding_completed_at TIMESTAMP'))
            except Exception:
                pass
        # Ensure index on lesson.level (column added via ALTER above, so create_all
        # never gets a chance to build the declared index=True for it).
        try:
            conn.execute(text("CREATE INDEX IF NOT EXISTS ix_lesson_level ON lesson (level)"))
        except Exception:
            pass
        # Add FSRS scheduling columns to codingreviewitem
        _fsrs_columns = [
            ("fsrs_state", "TEXT NOT NULL DEFAULT 'new'"),
            ("stability", "DOUBLE PRECISION NOT NULL DEFAULT 0"),
            ("fsrs_difficulty", "DOUBLE PRECISION NOT NULL DEFAULT 0"),
            ("reps", "INTEGER NOT NULL DEFAULT 0"),
            ("lapses", "INTEGER NOT NULL DEFAULT 0"),
            ("learning_step", "INTEGER NOT NULL DEFAULT 0"),
            ("scheduled_days", "INTEGER NOT NULL DEFAULT 0"),
            ("last_rating", "TEXT"),
            ("suspended", "BOOLEAN NOT NULL DEFAULT FALSE"),
            ("is_leech", "BOOLEAN NOT NULL DEFAULT FALSE"),
        ]
        for col, ddl in _fsrs_columns:
            try:
                conn.execute(text(f"ALTER TABLE codingreviewitem ADD COLUMN IF NOT EXISTS {col} {ddl}"))
            except Exception:
                try:
                    conn.execute(text(f"ALTER TABLE codingreviewitem ADD COLUMN {col} {ddl}"))
                except Exception:
                    pass
        # codingdeckconfig table: created by SQLModel.create_all on first run;
        # add later columns for existing installs.
        _deck_columns = [
            ("insertion_order", "TEXT NOT NULL DEFAULT 'sequential'"),
            ("new_cards_ignore_review_limit", "BOOLEAN NOT NULL DEFAULT FALSE"),
            ("leech_threshold", "INTEGER NOT NULL DEFAULT 8"),
            ("leech_action", "TEXT NOT NULL DEFAULT 'tag'"),
            ("fsrs_parameters", "TEXT NOT NULL DEFAULT ''"),
        ]
        for col, ddl in _deck_columns:
            try:
                conn.execute(text(f"ALTER TABLE codingdeckconfig ADD COLUMN IF NOT EXISTS {col} {ddl}"))
            except Exception:
                try:
                    conn.execute(text(f"ALTER TABLE codingdeckconfig ADD COLUMN {col} {ddl}"))
                except Exception:
                    pass
        # Account approval: Alembic 0012 owns the normal path. These idempotent
        # ALTERs keep older create_all-created local databases usable, and the
        # backfill runs only when the column was missing so that accounts that
        # already had access are never locked out by the new gate.
        _inspector = inspect(conn)
        if _inspector.has_table("user"):
            _user_columns = {column["name"] for column in _inspector.get_columns("user")}
            if "status" not in _user_columns:
                for _statement in (
                    'ALTER TABLE "user" ADD COLUMN status VARCHAR(20) NOT NULL DEFAULT \'pending\'',
                    "UPDATE \"user\" SET status = 'approved'",
                ):
                    try:
                        conn.execute(text(_statement))
                    except Exception:
                        pass
            for _col, _ddl in (
                ("reviewed_at", "TIMESTAMP"),
                ("reviewed_by_user_id", "INTEGER"),
                ("review_note", "VARCHAR(300)"),
            ):
                if _col in _user_columns:
                    continue
                try:
                    conn.execute(text(f'ALTER TABLE "user" ADD COLUMN {_col} {_ddl}'))
                except Exception:
                    pass
        # Allow admins to authorize a user to use the server-wide AI key
        # without storing that key on the user record.
        try:
            conn.execute(text("ALTER TABLE useraisettings ADD COLUMN IF NOT EXISTS use_global_key BOOLEAN NOT NULL DEFAULT FALSE"))
        except Exception:
            try:
                conn.execute(text("ALTER TABLE useraisettings ADD COLUMN use_global_key BOOLEAN NOT NULL DEFAULT FALSE"))
            except Exception:
                pass
        # admin_flashcard table: created by SQLModel.create_all on first run
        # Add context column to programmingsubject (guidance for AI content generation)
        try:
            conn.execute(text("ALTER TABLE programmingsubject ADD COLUMN IF NOT EXISTS context TEXT"))
        except Exception:
            try:
                conn.execute(text("ALTER TABLE programmingsubject ADD COLUMN context TEXT"))
            except Exception:
                pass
        # Programming question metrics: Alembic 0008 owns the normal path; these
        # idempotent ALTERs keep older create_all-created local databases safe.
        _programming_question_metric_columns = [
            ("attempt_count", "INTEGER NOT NULL DEFAULT 0"),
            ("correct_count", "INTEGER NOT NULL DEFAULT 0"),
            ("error_count", "INTEGER NOT NULL DEFAULT 0"),
            ("last_selected_option", "VARCHAR(500)"),
            ("last_answered_at", "DATETIME"),
        ]
        for col, ddl in _programming_question_metric_columns:
            try:
                conn.execute(text(f"ALTER TABLE programmingquestion ADD COLUMN IF NOT EXISTS {col} {ddl}"))
            except Exception:
                try:
                    conn.execute(text(f"ALTER TABLE programmingquestion ADD COLUMN {col} {ddl}"))
                except Exception:
                    pass
        # Optional modules per account: Alembic 0015 owns the normal path.
        try:
            conn.execute(text('ALTER TABLE "user" ADD COLUMN IF NOT EXISTS enabled_modules JSON'))
        except Exception:
            try:
                conn.execute(text('ALTER TABLE "user" ADD COLUMN enabled_modules JSON'))
            except Exception:
                pass
        # Plan credit period: Alembic 0017 owns the normal path.
        try:
            conn.execute(text('ALTER TABLE "user" ADD COLUMN IF NOT EXISTS ai_credits_period VARCHAR(7)'))
        except Exception:
            try:
                conn.execute(text('ALTER TABLE "user" ADD COLUMN ai_credits_period VARCHAR(7)'))
            except Exception:
                pass
        for _column, _definition in (
            ("ai_credits_used_today", "INTEGER NOT NULL DEFAULT 0"),
            ("ai_daily_credit_limit", "INTEGER NOT NULL DEFAULT 3"),
            ("ai_credits_reset_date", "DATE"),
        ):
            try:
                conn.execute(text(f'ALTER TABLE "user" ADD COLUMN IF NOT EXISTS {_column} {_definition}'))
            except Exception:
                try:
                    conn.execute(text(f'ALTER TABLE "user" ADD COLUMN {_column} {_definition}'))
                except Exception:
                    pass
        # E-mail verification: Alembic 0016 owns the normal path.
        try:
            conn.execute(text('ALTER TABLE "user" ADD COLUMN IF NOT EXISTS email_verified_at TIMESTAMP'))
        except Exception:
            try:
                conn.execute(text('ALTER TABLE "user" ADD COLUMN email_verified_at TIMESTAMP'))
            except Exception:
                pass
        # Base-language translations for lesson questions: Alembic 0021 owns the normal path.
        for _column, _definition in (
            ("front_translation", "VARCHAR(500)"),
            ("supporting_example_translation", "VARCHAR(1000)"),
        ):
            try:
                conn.execute(text(f"ALTER TABLE lessonquestion ADD COLUMN IF NOT EXISTS {_column} {_definition}"))
            except Exception:
                try:
                    conn.execute(text(f"ALTER TABLE lessonquestion ADD COLUMN {_column} {_definition}"))
                except Exception:
                    pass
        conn.commit()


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


def normalize_existing_child_profiles() -> None:
    with Session(engine) as session:
        children = session.exec(select(ChildProfile)).all()
        updated = False
        for child in children:
            normalized_voice = tts_service.normalize_voice(child.voice_preference)
            if child.voice_preference == normalized_voice:
                continue

            child.voice_preference = normalized_voice
            session.add(child)
            updated = True

        if updated:
            session.commit()


def cleanup_legacy_flashcards_subject() -> None:
    with Session(engine) as session:
        owner = session.exec(
            select(User).where(User.email == LEGACY_FLASHCARDS_SUBJECT_OWNER_EMAIL)
        ).first()
        if owner is None or owner.id is None:
            return

        children = session.exec(
            select(ChildProfile).where(ChildProfile.user_id == owner.id)
        ).all()
        child_ids = [child.id for child in children if child.id is not None]
        if not child_ids:
            return

        records = session.exec(
            select(DiverseDay).where(DiverseDay.child_id.in_(child_ids))
        ).all()

        updated = False
        for record in records:
            subjects = normalize_subjects(record.custom_subjects or [])
            filtered_subjects = [
                subject
                for subject in subjects
                if str(subject.get("name") or "").strip().lower() != LEGACY_FLASHCARDS_SUBJECT_NAME
            ]
            if len(filtered_subjects) == len(subjects):
                continue

            record.custom_subjects = filtered_subjects
            record.updated_at = datetime.utcnow()
            session.add(record)
            updated = True

        if updated:
            session.commit()


def _startup_schema_work_enabled() -> bool:
    """Whether this process should manage the schema when it boots.

    A long-running server (local, Docker, a VPS) is the only place where doing it
    at boot makes sense: it happens once, before traffic. On a serverless host the
    same code would run on every cold start, putting a full migration behind
    somebody's first request while several instances fight over the same advisory
    lock. There the schema is applied out of band instead.

    The default is on, and only an explicit opt-out or the platform's own marker
    turns it off — so no test and no existing deployment can lose its schema by
    forgetting to set something.
    """

    configured = os.getenv("RUN_STARTUP_MIGRATIONS", "").strip().lower()
    if configured in {"true", "1", "yes"}:
        return True
    if configured in {"false", "0", "no"}:
        return False
    return not os.getenv("VERCEL")


@app.on_event("startup")
def on_startup() -> None:
    if not _startup_schema_work_enabled():
        logger.info("Startup schema work is disabled; the schema is managed out of band.")
        return
    bootstrap_database(DATABASE_URL)
    create_db_and_tables()
    _run_schema_migrations()
    normalize_existing_child_profiles()
    cleanup_legacy_flashcards_subject()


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


def sign_audio_filename(filename: str, expires_at: int) -> str:
    payload = f"audio:{filename}:{expires_at}".encode("utf-8")
    return hmac.new(SESSION_SECRET.encode("utf-8"), payload, hashlib.sha256).hexdigest()


def build_audio_url(file_path: str) -> str:
    relative_url = tts_service.get_audio_url(file_path)
    if not relative_url:
        return ""
    filename = relative_url.rsplit("/", 1)[-1]

    # The store is used only when this instance does not have the file. That
    # ordering is what makes a dead link impossible: a local file is known to
    # exist, and the absence of one means the audio came from the store in the
    # first place. Signing a path the store never received would produce a URL
    # that resolves to nothing — and signing succeeds whether or not the object
    # is there, so it cannot be relied on as proof that an upload worked.
    local_file_present = (audio_cache_dir / filename).is_file()
    if audio_store is not None and not local_file_present:
        # An absolute URL straight to the object store. The frontend's
        # getAudioUrl passes any http(s) URL through untouched, so this needs no
        # change on that side. Same TTL as the signed local link, so the two
        # backends expire on the same schedule.
        try:
            return audio_store.signed_url(filename, AUDIO_URL_TTL_SECONDS)
        except AudioStoreError:
            logger.warning("Could not sign %s in the audio store; serving locally", filename)

    expires_at = int(datetime.utcnow().timestamp()) + AUDIO_URL_TTL_SECONDS
    signature = sign_audio_filename(filename, expires_at)
    return f"{relative_url}?expires={expires_at}&signature={signature}"


def get_request_user(request: Request | None, session: Session) -> User | None:
    """The account behind the request, or None for a guest or legacy session."""

    session_record = get_request_user_session(request=request, session=session)
    if session_record is None or session_record.user_id is None:
        return None
    return session.get(User, session_record.user_id)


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


def child_age_group(child: ChildProfile) -> str:
    """The band to write this profile's content for.

    Derived from the birth date when the profile has one, so a profile that was
    "10-12" last week is "13-17" the day after the birthday without anybody
    editing it. A profile saved before the date was asked for keeps its stored
    band until somebody fills the date in.
    """

    return resolve_age_group(getattr(child, "birth_date", None), child.age_group)


def child_needs_supervision(child: ChildProfile) -> bool:
    """Whether the terms' adult-supervision clause applies to this profile."""

    return requires_adult_supervision(getattr(child, "birth_date", None), child.age_group)


def validate_birth_date(value: date | None) -> date | None:
    """Reject a date that cannot belong to a person, and pass the rest through."""

    if value is None:
        return None
    today = activity_today()
    if value > today:
        raise HTTPException(status_code=422, detail="A data de nascimento não pode estar no futuro.")
    age = age_on(value, today) or 0
    if age > MAX_SUPPORTED_AGE:
        raise HTTPException(status_code=422, detail="Confira a data de nascimento informada.")
    return value


def apply_birth_date(child: ChildProfile, birth_date: date | None) -> None:
    """Store the date and keep the band column in step with it."""

    if birth_date is None:
        return
    child.birth_date = birth_date
    child.age_group = resolve_age_group(birth_date, child.age_group)


def child_profile_schema(child: ChildProfile) -> ChildProfileSchema:
    """The profile as the client sees it, with the band resolved from the date."""

    birth_date = getattr(child, "birth_date", None)
    supervised = child_needs_supervision(child)
    return ChildProfileSchema(
        id=child.id or 0,
        user_id=child.user_id,
        name=child.name,
        age_group=child_age_group(child),
        birth_date=birth_date,
        age=age_on(birth_date),
        requires_adult_supervision=supervised,
        supervision_notice=SUPERVISION_NOTICE if supervised else None,
        base_language=child.base_language,
        current_level=child.current_level,
        streak_count=child.streak_count,
        last_activity=child.last_activity,
        voice_preference=child.voice_preference,
        auto_audio=child.auto_audio,
        target_language=child.target_language,
    )


def get_child_id_from_session(request: Request, session: Session = Depends(get_session)) -> int:
    child = get_requested_child(request=request, session=session)
    if child.id is None:
        raise HTTPException(status_code=500, detail="Child profile is missing an id")
    return child.id


def is_generated_lesson(lesson: Lesson) -> bool:
    content = lesson.content or {}
    return bool(str(content.get("generated_by") or "").strip())


def list_accessible_lessons(session: Session, child_id: int, child_level: int | None = None, target_language: str = "English") -> list[Lesson]:
    """Return all lessons accessible to child_id.

    - Any lesson with child_id is private to that child, regardless of generation
      metadata. Language is not checked here: a lesson written before the child
      switched languages stays openable, so its questions keep working. What is
      *offered* — the lesson list and today's lesson — is narrowed by
      lessons_in_language instead.
    - Shared static lessons are visible only when their target_language matches, and — when the
      lesson declares a level (e.g. seed content tied to a CEFR band) — only when it matches the
      child's current level too. Static lessons without a level (e.g. the intro day-1..5 pack)
      stay visible to everyone, as before.
    - Shared generated lessons (child_id=None) are visible when level and target_language match.
    """
    lessons = session.exec(select(Lesson).order_by(Lesson.id)).all()
    result: list[Lesson] = []
    for lesson in lessons:
        if lesson.child_id is not None:
            if lesson.child_id == child_id:
                result.append(lesson)
        elif not is_generated_lesson(lesson):
            # Static content: only show to children learning the same language
            if lesson.target_language != target_language:
                continue
            if lesson.level is not None and child_level is not None and lesson.level != child_level:
                continue
            result.append(lesson)
        else:
            # shared pool: include if language and level match
            if lesson.target_language != target_language:
                continue
            if child_level is None:
                result.append(lesson)
            else:
                lesson_level = lesson.level or (lesson.content or {}).get("generated_level")
                if lesson_level == child_level:
                    result.append(lesson)
    return result


def lessons_in_language(lessons: list[Lesson], target_language: str) -> list[Lesson]:
    """The lessons written in the language the child studies today.

    Access is one question and what to study next is another: a child who moved
    from English to French was still offered — and quizzed on — the English
    lessons of their old self, because nothing between the two narrowed them.
    """

    return [lesson for lesson in lessons if lesson.target_language == target_language]


def get_child_completed_lesson_map(session: Session, child_id: int) -> dict[int, ChildLessonProgress]:
    progress_items = session.exec(
        select(ChildLessonProgress).where(ChildLessonProgress.child_id == child_id)
    ).all()
    return {
        progress.lesson_id: progress
        for progress in progress_items
        if progress.lesson_id is not None
    }


def get_current_lesson(session: Session, child_id: int, child_level: int | None = None, target_language: str = "English") -> Lesson | None:
    lessons = lessons_in_language(
        list_accessible_lessons(
            session=session,
            child_id=child_id,
            child_level=child_level,
            target_language=target_language,
        ),
        target_language,
    )
    progress_map = get_child_completed_lesson_map(session=session, child_id=child_id)

    return next(
        (
            item
            for item in lessons
            if not (progress_map.get(item.id or 0).is_completed if progress_map.get(item.id or 0) else False)
        ),
        None,
    )


def get_lesson_items(session: Session, lesson_id: int) -> list[LessonItem]:
    return session.exec(
        select(LessonItem).where(LessonItem.lesson_id == lesson_id).order_by(LessonItem.id)
    ).all()


# The age band a profile starts on when nobody chose one. It tunes the
# vocabulary of generated content; the guided first run asks for it explicitly.
DEFAULT_AGE_GROUP = os.getenv("DEFAULT_AGE_GROUP", "18+")

MIN_CHILD_LEVEL = 1
MAX_CHILD_LEVEL = 10

# Questions answered needed to reach each level. The ladder is driven by volume:
# every answered question moves the child forward, no matter which screen it came
# from (licao, revisao, quiz or simulado). Accuracy only nudges it by one level.
_QUESTIONS_ANSWERED_LADDER = [
    (1000, 10),
    (750, 9),
    (550, 8),
    (400, 7),
    (275, 6),
    (175, 5),
    (100, 4),
    (50, 3),
    (20, 2),
]

# Below this many answers there is not enough signal to judge accuracy, so the
# accuracy nudge stays off and the child simply climbs on volume.
_ACCURACY_SAMPLE_FLOOR = 20
_ACCURACY_BONUS_AT = 0.85
_ACCURACY_PENALTY_BELOW = 0.50


def count_child_answered_questions(session: Session, child_id: int) -> tuple[int, int]:
    """Total questions answered by a child and how many were correct.

    Counts every surface the child can answer a question on, because from the
    child's point of view they are all "questões":
      - lição mini-activity and revisão  -> ReviewItem attempt counters
      - quiz                             -> QuizAttempt
      - simulado                         -> finished ExamAttempt
      - modo questões (idioma/diversas)  -> StudyQuestion attempt counters
      - modo questões (programação)      -> ProgrammingQuestion attempt counters

    The last two used to be missing, which made one guided session move the
    level for some of its cards and not for others: the review cards counted and
    the question cards did not, even though the child answered both the same
    way. Every surface counts here now, exactly as the ladder above promises.
    """
    answered = 0
    correct = 0

    review_items = session.exec(
        select(ReviewItem).where(ReviewItem.child_id == child_id)
    ).all()
    for item in review_items:
        # attempt_count is the authoritative counter, but fall back to the
        # correct/error split for rows written before it was maintained.
        item_answered = item.attempt_count or (item.correct_count + item.error_count)
        answered += item_answered
        correct += item.correct_count

    quiz_attempts = session.exec(
        select(QuizAttempt).where(QuizAttempt.child_id == child_id)
    ).all()
    for attempt in quiz_attempts:
        answered += attempt.total_questions or 0
        correct += attempt.score or 0

    exam_attempts = session.exec(
        select(ExamAttempt).where(
            ExamAttempt.child_id == child_id,
            ExamAttempt.status == "finished",
        )
    ).all()
    for attempt in exam_attempts:
        answered += attempt.question_count or 0
        correct += attempt.correct_count or 0

    # The two question banks keep their own counters per row, so a sum is enough
    # and there is no need to pull every question the child has ever seen.
    for model in (StudyQuestion, ProgrammingQuestion):
        attempts, hits = session.exec(
            select(
                func.coalesce(func.sum(model.attempt_count), 0),
                func.coalesce(func.sum(model.correct_count), 0),
            ).where(model.child_id == child_id)
        ).one()
        answered += int(attempts or 0)
        correct += int(hits or 0)

    return answered, correct


def compute_automatic_child_level(questions_answered: int, accuracy: float) -> int:
    """Level from the number of questions answered, nudged +-1 by accuracy."""
    level = MIN_CHILD_LEVEL
    for threshold, ladder_level in _QUESTIONS_ANSWERED_LADDER:
        if questions_answered >= threshold:
            level = ladder_level
            break

    if questions_answered >= _ACCURACY_SAMPLE_FLOOR:
        if accuracy >= _ACCURACY_BONUS_AT:
            level += 1
        elif accuracy < _ACCURACY_PENALTY_BELOW:
            level -= 1

    return max(MIN_CHILD_LEVEL, min(MAX_CHILD_LEVEL, level))


def compute_and_update_child_level(session: Session, child: ChildProfile) -> int:
    """Resolve the child's level, persisting it when it changed.

    A manual level (child.level_override) always wins: once the child or the
    parent pins a level, the automatic ladder stops moving it until they switch
    back to automatic. Otherwise the level follows how many questions the child
    has answered — see compute_automatic_child_level.
    """
    if child.level_override is not None:
        level = max(MIN_CHILD_LEVEL, min(MAX_CHILD_LEVEL, child.level_override))
    else:
        questions_answered, correct_answers = count_child_answered_questions(
            session=session, child_id=child.id or 0
        )
        accuracy = (correct_answers / questions_answered) if questions_answered else 0.0
        level = compute_automatic_child_level(questions_answered, accuracy)

    if child.current_level != level:
        child.current_level = level
        session.add(child)
        session.commit()
        session.refresh(child)

    return level


def _persist_generated_language_lesson(
    *,
    session: Session,
    child: ChildProfile,
    draft,
    next_day: int,
    level: int,
    ai_config: AIProviderConfig | None,
    topic: str | None = None,
) -> Lesson:
    """Persist one generated lesson and its child-owned questions in one transaction."""
    validated_questions = validate_language_question_batch(
        [question.model_dump() for question in draft.questions],
        [],
    )
    lesson = Lesson(
        id=next_day,
        title=f"{child.target_language} de hoje - Dia {next_day}",
        theme="Frases do dia",
        objective=f"Aprenda 3 frases úteis em {child.target_language.lower()} hoje.",
        content={
            "daily_goal": "3 frases para hoje",
            "phrase_breakdowns": [
                {
                    "phrase_en": phrase.phrase_en,
                    "phrase_pt": phrase.phrase_pt,
                    "word_by_word": [
                        {"en": pair.en, "pt": pair.pt}
                        for pair in phrase.word_by_word
                    ],
                }
                for phrase in draft.phrases
            ],
            "generated_by": ai_config.provider if ai_config else "gemini",
            "generated_model": ai_config.model if ai_config else phrase_generation_service.model,
            "generated_level": level,
            "generated_topic": topic.strip() if topic else None,
            "generated_at": datetime.utcnow().isoformat(),
        },
        child_id=None,
        level=level,
        target_language=child.target_language,
    )

    try:
        session.add(lesson)
        session.flush()
        created_items: list[LessonItem] = []
        for phrase in draft.phrases:
            lesson_item = LessonItem(
                word_en=phrase.phrase_en,
                word_pt=phrase.phrase_pt,
                example_sentence_en=phrase.example_sentence_en,
                example_sentence_pt=phrase.example_sentence_pt,
                lesson_id=lesson.id,
            )
            session.add(lesson_item)
            created_items.append(lesson_item)
        session.flush()

        quiz_questions = build_generated_quiz_questions(
            session=session,
            lesson_items=created_items,
            target_language=child.target_language,
        )
        lesson.content = {
            **(lesson.content or {}),
            "quiz_questions": [question.model_dump() for question in quiz_questions],
        }
        session.add(lesson)

        for question in validated_questions:
            session.add(
                LessonQuestion(
                    child_id=child.id or 0,
                    lesson_id=lesson.id or 0,
                    target_language=child.target_language,
                    question_type=question.question_type,
                    front=question.front,
                    front_key=front_key_for(question.front),
                    back=question.back,
                    supporting_example=question.supporting_example,
                    front_translation=question.front_translation,
                    supporting_example_translation=question.supporting_example_translation,
                )
            )

        session.commit()
        session.refresh(lesson)
        return lesson
    except Exception:
        session.rollback()
        raise


def _materialize_shared_lesson_questions_for_child(
    *,
    session: Session,
    lesson: Lesson,
    child: ChildProfile,
) -> None:
    """Copy a shared lesson's canonical five-question batch for one child's review state."""
    child_id = child.id or 0
    lesson_id = lesson.id or 0
    existing = session.exec(
        select(LessonQuestion)
        .where(
            LessonQuestion.child_id == child_id,
            LessonQuestion.lesson_id == lesson_id,
        )
        .order_by(LessonQuestion.id)
    ).all()

    questions_by_child: dict[int, list[LessonQuestion]] = {}
    for question in session.exec(
        select(LessonQuestion)
        .where(LessonQuestion.lesson_id == lesson_id)
        .order_by(LessonQuestion.child_id, LessonQuestion.id)
    ).all():
        if question.child_id == child_id:
            continue
        questions_by_child.setdefault(question.child_id, []).append(question)

    source_batch = next(
        (questions[:5] for questions in questions_by_child.values() if len(questions) >= 5),
        [],
    )
    if len(source_batch) != 5:
        return

    existing_keys = {question.front_key for question in existing}
    missing = [question for question in source_batch if question.front_key not in existing_keys]
    if not missing:
        return

    for source in missing:
        session.add(
            LessonQuestion(
                child_id=child_id,
                lesson_id=lesson_id,
                target_language=lesson.target_language,
                question_type=source.question_type,
                front=source.front,
                front_key=source.front_key,
                back=source.back,
                supporting_example=source.supporting_example,
                front_translation=source.front_translation,
                supporting_example_translation=source.supporting_example_translation,
            )
        )

    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        materialized_keys = {
            question.front_key
            for question in session.exec(
                select(LessonQuestion).where(
                    LessonQuestion.child_id == child_id,
                    LessonQuestion.lesson_id == lesson_id,
                )
            ).all()
        }
        if not {question.front_key for question in source_batch}.issubset(materialized_keys):
            raise


def auto_generate_lesson_for_child(session: Session, child: ChildProfile) -> Lesson:
    """Return a shared generated lesson at the child's level, generating one if none exists."""
    level = compute_and_update_child_level(session=session, child=child)

    # ── Reuse from shared pool if a lesson at this level exists ─────────────
    progress_map = get_child_completed_lesson_map(session=session, child_id=child.id or 0)
    shared_at_level = session.exec(
        select(Lesson).where(
            Lesson.child_id == None,
            Lesson.level == level,
            Lesson.target_language == child.target_language,
        ).order_by(Lesson.id)
    ).all()
    for candidate in shared_at_level:
        if not is_generated_lesson(candidate):
            continue
        prog = progress_map.get(candidate.id or 0)
        if prog is None or not prog.is_completed:
            _materialize_shared_lesson_questions_for_child(
                session=session,
                lesson=candidate,
                child=child,
            )
            return candidate  # free reuse — no Gemini call needed

    # ── Generate a new shared lesson ─────────────────────────────────────────
    next_day = get_next_lesson_day(session=session)
    existing_phrases = [
        item.word_en
        for item in session.exec(select(LessonItem).order_by(LessonItem.id)).all()
    ]
    ai_config = _get_user_ai_config_for_user_id(child.user_id, session)
    if child.user_id is not None and ai_config is None:
        raise HTTPException(
            status_code=403,
            detail="Configure uma chave de API de IA na sua conta antes de gerar novas lições.",
        )
    if not phrase_generation_service.is_configured(ai_config):
        raise HTTPException(
            status_code=503,
            detail=(
                "Nenhuma lição foi encontrada e uma chave de API de IA não está configurada. "
                "Configure a chave para gerar lições automaticamente."
            ),
        )

    try:
        draft = phrase_generation_service.generate_lesson_draft(
            next_day=next_day,
            age_group=child_age_group(child),
            existing_phrases=existing_phrases,
            level=level,
            target_language=child.target_language,
            base_language=child.base_language,
            ai_config=ai_config,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Não foi possível gerar a lição com o Gemini. {exc}",
        ) from exc

    return _persist_generated_language_lesson(
        session=session,
        child=child,
        draft=draft,
        next_day=next_day,
        level=level,
        ai_config=ai_config,
    )


def get_next_lesson_day(session: Session) -> int:
    latest_lesson = session.exec(select(Lesson).order_by(Lesson.id.desc())).first()
    if latest_lesson is None or latest_lesson.id is None:
        return 1
    return latest_lesson.id + 1


def build_lesson_response(session: Session, lesson: Lesson, child_id: int) -> LessonSchema:
    lesson_items = get_lesson_items(session=session, lesson_id=lesson.id or 0)
    lesson_questions = session.exec(
        select(LessonQuestion)
        .where(
            LessonQuestion.child_id == child_id,
            LessonQuestion.lesson_id == (lesson.id or 0),
        )
        .order_by(LessonQuestion.id)
    ).all()
    progress_map = get_child_completed_lesson_map(session=session, child_id=child_id)
    lesson_progress = progress_map.get(lesson.id or 0)
    return LessonSchema(
        id=lesson.id or 0,
        title=lesson.title,
        theme=lesson.theme,
        objective=lesson.objective,
        content=lesson.content or {},
        items=[LessonItemSchema.model_validate(item) for item in lesson_items],
        questions=[LessonQuestionSchema.model_validate(question) for question in lesson_questions],
        is_completed=lesson_progress.is_completed if lesson_progress else False,
    )


def build_generated_quiz_questions(session: Session, lesson_items: list[LessonItem], target_language: str = "English") -> list[QuizQuestionSchema]:
    phrase_pool = [
        item.word_en
        for item in session.exec(select(LessonItem).order_by(LessonItem.id)).all()
        if item.word_en not in {lesson_item.word_en for lesson_item in lesson_items}
    ]
    generated_questions: list[QuizQuestionSchema] = []
    lang_lower = target_language.lower()

    for index, lesson_item in enumerate(lesson_items, start=1):
        options = [lesson_item.word_en]

        for sibling_item in lesson_items:
            if sibling_item.word_en == lesson_item.word_en or sibling_item.word_en in options:
                continue
            options.append(sibling_item.word_en)

        for candidate in phrase_pool:
            if candidate in options:
                continue
            options.append(candidate)
            if len(options) >= 4:
                break

        ordered_options = sorted(
            options,
            key=lambda option: ((len(option) + index) * (index + options.index(option) + 1)) % 17,
        )
        generated_questions.append(
            QuizQuestionSchema(
                id=index,
                question=f"Como se diz '{lesson_item.word_pt}' em {lang_lower}?",
                options=ordered_options,
                correct_option=lesson_item.word_en,
                explanation=f"{lesson_item.word_en} significa {lesson_item.word_pt}.",
            )
        )

    return generated_questions


def build_quiz_from_lesson_content(lesson: Lesson) -> QuizSchema | None:
    lesson_id = lesson.id or 0
    content = lesson.content or {}
    questions_payload = content.get("quiz_questions")
    if not isinstance(questions_payload, list) or not questions_payload:
        return None

    try:
        questions = [QuizQuestionSchema.model_validate(question) for question in questions_payload]
    except Exception:
        return None

    return QuizSchema(
        id=lesson_id,
        lesson_id=lesson_id,
        questions=questions,
    )


def update_streak(child: ChildProfile, now: datetime) -> None:
    if child.last_activity is None:
        child.streak_count = max(child.streak_count, 1)
    elif child.last_activity.date() == now.date():
        child.last_activity = now
        return
    elif child.last_activity.date() == (now.date() - timedelta(days=1)):
        child.streak_count += 1
    else:
        child.streak_count = 1

    child.last_activity = now


# The topic statuses worth a line in the day's log, and how to say them. Going
# back to "not_started" is a correction, not study, so it is absent here.
TOPIC_STATUS_PROGRESS_LABELS = {
    "studied": "Tópico estudado",
    "mastered": "Tópico dominado",
}

# Which objective area each kind of activity credits. Studying is supposed to
# move the objectives on its own, and this is the single table that says how.
# "study" (the written day note) and "objective" itself are absent on purpose:
# the first is not tied to any area, and the second would credit the very
# milestone it reports.
ACTIVITY_TYPE_TO_OBJECTIVE_AREA = {
    "lesson": "language",
    "quiz": "language",
    "review": "language",
    "exam": "exam",
    "diverse": "diverse",
    "chat": "language",
    "coding": "coding",
    "coding_review": "coding",
    "flashcard": "coding",
    "leetcode": "coding",
    "coding_topic": "coding",
}
# An entry of the "Controle de estudos". Its area is not fixed by the type: it
# comes from the discipline the learner filed it under, like a question's does.
STUDY_LOG_ACTIVITY_TYPE = "study_log"
# Answering the questions of an entry's sheet in the review mode.
STUDY_LOG_REVIEW_ACTIVITY_TYPE = "study_log_review"
STUDY_LOG_OBJECTIVE_AREAS = frozenset({"language", "coding", "diverse"})


def objective_area_for_activity(activity_type: str, result_details: dict | None) -> str | None:
    """The objective area one logged activity counts towards, if any."""

    if activity_type == "question":
        # A question carries the area it came from, because the same endpoint
        # serves idiomas, matérias gerais and programação.
        details = result_details if isinstance(result_details, dict) else {}
        raw_area = str(details.get("area") or "").strip()
        if raw_area == "coding":
            return "coding"
        return STUDY_QUESTION_AREA_TO_OBJECTIVE.get(raw_area)
    if activity_type in (STUDY_LOG_ACTIVITY_TYPE, STUDY_LOG_REVIEW_ACTIVITY_TYPE):
        # An entry, and a review of it, carry the area of the discipline it was filed under.
        details = result_details if isinstance(result_details, dict) else {}
        raw_area = str(details.get("area") or "").strip()
        return raw_area if raw_area in STUDY_LOG_OBJECTIVE_AREAS else None
    return ACTIVITY_TYPE_TO_OBJECTIVE_AREA.get(activity_type)


def has_activity_on(session: Session, *, child_id: int, activity_type: str, day: date) -> bool:
    """Whether one kind of activity is already recorded for that day."""

    return session.exec(
        select(DailyActivity.id)
        .where(
            DailyActivity.child_id == child_id,
            DailyActivity.activity_type == activity_type,
            DailyActivity.activity_date == day,
        )
        .limit(1)
    ).first() is not None


def add_daily_activity(
    session: Session,
    *,
    child_id: int,
    activity_type: str,
    activity_title: str,
    activity_date: date | None = None,
    activity_id: int | None = None,
    result_score: float | None = None,
    result_details: dict | None = None,
    duration_seconds: int | None = None,
) -> DailyActivity:
    activity = DailyActivity(
        child_id=child_id,
        activity_date=activity_date or activity_today(),
        activity_type=activity_type[:40],
        activity_title=activity_title[:200],
        activity_id=activity_id,
        result_score=result_score,
        result_details=result_details,
        duration_seconds=duration_seconds,
    )
    session.add(activity)

    # Every study event passes through here, so this is the one place that has
    # to know that studying advances the objectives. Doing it at each of the
    # fourteen call sites would mean the next one added forgets.
    credit_objective_area(
        session,
        child_id=child_id,
        area=objective_area_for_activity(activity_type, result_details),
    )
    return activity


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


def summarize_study_activity(record: StudyDay | None) -> dict:
    return {
        "studied_text": ((record.studied_text if record else "") or "").strip(),
        "pomodoro_count": to_nonnegative_int(record.pomodoro_count if record else 0),
    }


def summarize_coding_activity(subjects: dict | None) -> dict:
    subject_names: list[str] = []
    topic_names: list[str] = []
    topic_count = 0
    completed_topic_count = 0
    for raw_name, raw_topics in (subjects or {}).items():
        name = str(raw_name).strip()
        topics = raw_topics if isinstance(raw_topics, list) else []
        subject_has_content = False
        for raw_topic in topics:
            if not isinstance(raw_topic, dict):
                continue
            topic_text = str(raw_topic.get("topic") or "").strip()
            is_done = bool(raw_topic.get("done"))
            if not topic_text and not is_done:
                continue
            subject_has_content = True
            topic_count += 1
            if topic_text:
                topic_names.append(f"{name}: {topic_text}" if name else topic_text)
            if is_done:
                completed_topic_count += 1
        if name and subject_has_content:
            subject_names.append(name)

    return {
        "subject_names": subject_names,
        "topic_names": topic_names,
        "subject_count": len(subject_names),
        "topic_count": topic_count,
        "completed_topic_count": completed_topic_count,
    }


def summarize_diverse_activity(subjects: list | None) -> dict:
    subject_names: list[str] = []
    topic_names: list[str] = []
    topic_count = 0
    completed_topic_count = 0
    answered_topic_count = 0
    reviewed_topic_count = 0
    lesson_count = 0

    def count_topic(raw_topic: dict, subject_name: str = "") -> bool:
        nonlocal topic_count, completed_topic_count, answered_topic_count, reviewed_topic_count
        topic_text = str(raw_topic.get("topic") or "").strip()
        answer_text = str(raw_topic.get("answer") or "").strip()
        is_done = bool(raw_topic.get("done"))
        review_count = to_nonnegative_int(raw_topic.get("review_count"))
        if not topic_text and not answer_text and not is_done and review_count <= 0:
            return False
        topic_count += 1
        if topic_text:
            topic_names.append(f"{subject_name}: {topic_text}" if subject_name else topic_text)
        if is_done:
            completed_topic_count += 1
        if answer_text:
            answered_topic_count += 1
        if review_count > 0 or raw_topic.get("last_rating"):
            reviewed_topic_count += 1
        return True

    for raw_subject in subjects or []:
        if not isinstance(raw_subject, dict):
            continue
        name = str(raw_subject.get("name") or "").strip()
        subject_has_content = False
        for raw_topic in raw_subject.get("topics") or []:
            if isinstance(raw_topic, dict) and count_topic(raw_topic, name):
                subject_has_content = True
        for raw_lesson in raw_subject.get("lessons") or []:
            if not isinstance(raw_lesson, dict):
                continue
            lesson_topics = raw_lesson.get("topics") or []
            has_lesson_content = bool(str(raw_lesson.get("title") or "").strip())
            for raw_topic in lesson_topics:
                if isinstance(raw_topic, dict) and count_topic(raw_topic, name):
                    has_lesson_content = True
            if has_lesson_content:
                lesson_count += 1
                subject_has_content = True
        if name and subject_has_content:
            subject_names.append(name)

    return {
        "subject_names": subject_names,
        "topic_names": topic_names,
        "subject_count": len(subject_names),
        "topic_count": topic_count,
        "completed_topic_count": completed_topic_count,
        "answered_topic_count": answered_topic_count,
        "reviewed_topic_count": reviewed_topic_count,
        "lesson_count": lesson_count,
    }


def review_rating_score(rating: str | None = None, correct: bool | None = None) -> float:
    if rating == "knew":
        return 100.0
    if rating == "partial":
        return 50.0
    if rating == "unknown":
        return 0.0
    if correct is not None:
        return 100.0 if correct else 0.0
    return 0.0


def deck_rating_score(rating: str) -> float:
    return {
        "again": 0.0,
        "hard": 50.0,
        "good": 80.0,
        "easy": 100.0,
    }.get(rating, 0.0)


def build_quiz_encouragement(score: int, total_questions: int) -> str:
    if total_questions <= 0:
        return "Boa tentativa! Vamos continuar aprendendo juntos."

    accuracy = score / total_questions
    if accuracy == 1:
        return "Incrível! Você acertou tudo!"
    if accuracy >= 0.6:
        return "Muito bem! Você está ficando melhor a cada dia."
    return "Bom esforço! Vamos praticar um pouco mais e tentar de novo."


def build_parent_session_token() -> str:
    return secrets.token_urlsafe(48)


def create_parent_session(
    *,
    response: Response,
    session: Session,
    user_id: int | None,
) -> str:
    token = build_parent_session_token()
    now = datetime.utcnow()
    session_record = UserSession(
        session_token_hash=hash_session_token(token),
        user_id=user_id,
        created_at=now,
        last_seen_at=now,
        expires_at=now + timedelta(seconds=PARENT_COOKIE_MAX_AGE),
    )
    session.add(session_record)
    session.commit()

    response.set_cookie(
        key=PARENT_SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=PARENT_COOKIE_SECURE,
        samesite=PARENT_COOKIE_SAMESITE,
        domain=PARENT_COOKIE_DOMAIN,
        max_age=PARENT_COOKIE_MAX_AGE,
    )
    return token


def clear_parent_session(request: Request, response: Response, session: Session) -> None:
    session_record = get_request_user_session(request=request, session=session)
    if session_record is not None:
        session.delete(session_record)
        session.commit()

    response.delete_cookie(
        key=PARENT_SESSION_COOKIE_NAME,
        domain=PARENT_COOKIE_DOMAIN,
        secure=PARENT_COOKIE_SECURE,
        samesite=PARENT_COOKIE_SAMESITE,
    )


def user_is_admin(user: User | None) -> bool:
    return bool(user and ADMIN_EMAIL and user.email.lower() == ADMIN_EMAIL)


def account_status_detail(status: str) -> str:
    return REJECTED_ACCOUNT_DETAIL if status == USER_STATUS_REJECTED else PENDING_ACCOUNT_DETAIL


def effective_user_status(user: User) -> str:
    return USER_STATUS_APPROVED if user_is_admin(user) else user.status


def build_user_response(user: User) -> UserResponseSchema:
    return UserResponseSchema(
        id=user.id or 0,
        first_name=user.first_name,
        last_name=user.last_name,
        email=user.email,
        created_at=user.created_at,
        status=effective_user_status(user),
        is_admin=user_is_admin(user),
        modules=resolve_modules(user.enabled_modules),
    )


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


def get_or_create_lesson_progress(
    session: Session,
    *,
    child_id: int,
    lesson_id: int,
) -> ChildLessonProgress:
    progress = session.exec(
        select(ChildLessonProgress).where(
            ChildLessonProgress.child_id == child_id,
            ChildLessonProgress.lesson_id == lesson_id,
        )
    ).first()
    if progress is None:
        progress = ChildLessonProgress(
            child_id=child_id,
            lesson_id=lesson_id,
        )
        session.add(progress)
        session.flush()
    return progress


@app.get("/health")
def health_check() -> dict[str, datetime | str]:
    return {"status": "ok", "timestamp": datetime.utcnow()}


@app.get("/api/lessons", response_model=list[LessonSummarySchema])
def list_all_lessons(request: Request, session: Session = Depends(get_session)) -> list[LessonSummarySchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    lessons = lessons_in_language(
        list_accessible_lessons(
            session=session,
            child_id=child.id or 0,
            child_level=child.current_level,
            target_language=child.target_language,
        ),
        child.target_language,
    )
    progress_map = get_child_completed_lesson_map(session=session, child_id=child.id or 0)
    return [
        LessonSummarySchema(
            id=lesson.id or 0,
            title=lesson.title,
            theme=lesson.theme,
            objective=lesson.objective,
            is_completed=progress_map.get(lesson.id or 0).is_completed if progress_map.get(lesson.id or 0) else False,
            completed_at=progress_map.get(lesson.id or 0).completed_at if progress_map.get(lesson.id or 0) else None,
        )
        for lesson in lessons
    ]


@app.get("/api/lesson/next", response_model=LessonSchema)
def get_next_lesson(request: Request, session: Session = Depends(get_session)) -> LessonSchema:
    """Returns the next incomplete lesson without generating — 404 if all done."""
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    lesson = get_current_lesson(session=session, child_id=child.id or 0, child_level=child.current_level, target_language=child.target_language)
    if lesson is None:
        raise HTTPException(status_code=404, detail="Nenhuma lição pendente")
    return build_lesson_response(session=session, lesson=lesson, child_id=child.id or 0)


@app.get("/api/lesson/today", response_model=LessonSchema)
def get_today_lesson(request: Request, session: Session = Depends(get_session)) -> LessonSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    lesson = get_current_lesson(session=session, child_id=child.id or 0, child_level=child.current_level, target_language=child.target_language)
    if lesson is None:
        lesson = auto_generate_lesson_for_child(session=session, child=child)
    return build_lesson_response(session=session, lesson=lesson, child_id=child.id or 0)


@app.get("/api/lesson/{lesson_id}", response_model=LessonSchema)
def get_lesson_by_id(lesson_id: int, request: Request, session: Session = Depends(get_session)) -> LessonSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    lesson = session.get(Lesson, lesson_id)
    accessible_lesson_ids = {item.id or 0 for item in list_accessible_lessons(session=session, child_id=child.id or 0, child_level=child.current_level, target_language=child.target_language)}
    if lesson is None or (lesson.id or 0) not in accessible_lesson_ids:
        raise HTTPException(status_code=404, detail="Lição não encontrada")
    return build_lesson_response(session=session, lesson=lesson, child_id=child.id or 0)


def _ensure_lesson_question_capacity(current_count: int) -> None:
    if current_count > MAX_LESSON_QUESTIONS - 5:
        raise HTTPException(
            status_code=409,
            detail="Esta lição atingiu o limite de perguntas geradas.",
        )


@app.post(
    "/api/lessons/{lesson_id}/questions/generate",
    response_model=list[LessonQuestionSchema],
)
def generate_lesson_questions(
    lesson_id: int,
    payload: GenerateLessonQuestionsSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> list[LessonQuestionSchema]:
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    lesson = session.get(Lesson, lesson_id)
    accessible_lesson_ids = {
        item.id or 0
        for item in list_accessible_lessons(
            session=session,
            child_id=child_id,
            child_level=child.current_level,
            target_language=child.target_language,
        )
    }
    if lesson is None or lesson_id not in accessible_lesson_ids:
        raise HTTPException(status_code=404, detail="Lição não encontrada")

    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.",
        )

    lesson_items = get_lesson_items(session=session, lesson_id=lesson_id)
    existing_questions = session.exec(
        select(LessonQuestion)
        .where(
            LessonQuestion.child_id == child_id,
            LessonQuestion.lesson_id == lesson_id,
        )
        .order_by(LessonQuestion.id)
    ).all()
    _ensure_lesson_question_capacity(len(existing_questions))
    existing_fronts = [question.front for question in existing_questions]
    target_language = lesson.target_language
    base_language = child.base_language
    phrase_breakdowns = (lesson.content or {}).get("phrase_breakdowns") or []
    if not isinstance(phrase_breakdowns, list):
        phrase_breakdowns = []
    prompt = build_language_questions_prompt(
        lesson_title=lesson.title,
        theme=lesson.theme,
        objective=lesson.objective,
        target_language=target_language,
        base_language=base_language,
        lesson_items=[item.model_dump(mode="json") for item in lesson_items],
        phrase_breakdowns=[item for item in phrase_breakdowns if isinstance(item, dict)],
        existing_fronts=existing_fronts,
        context=payload.context,
    )

    # Keep the external request outside the persistence transaction.
    session.rollback()
    try:
        raw_text = phrase_generation_service.generate_json_text(
            system_text=(
                "Você cria perguntas para aprender idiomas. Retorne somente JSON válido, "
                "sem markdown nem texto adicional."
            ),
            prompt=prompt,
            temperature=0.4,
            ai_config=ai_config,
        )
        data = _extract_json_object(raw_text)
        raw_questions = data.get("questions")
        if not isinstance(raw_questions, list):
            raise ValueError("Exactly five cards are required")
        validate_language_question_batch(raw_questions, existing_fronts)
    except HTTPException:
        raise
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    created: list[LessonQuestion] = []
    # Outside the lock on purpose: a rollback ends the transaction, and the
    # advisory lock is held by that transaction.
    session.rollback()
    session.expire_all()
    with _generation_lock(session, "lesson_question", child_id, lesson_id):
        try:
            current_child = get_requested_child(request=request, session=session)
            current_lesson = session.get(Lesson, lesson_id)
            current_accessible_ids = {
                item.id or 0
                for item in list_accessible_lessons(
                    session=session,
                    child_id=current_child.id or 0,
                    child_level=current_child.current_level,
                    target_language=current_child.target_language,
                )
            }
            if (
                current_child.id != child_id
                or current_lesson is None
                or lesson_id not in current_accessible_ids
            ):
                raise HTTPException(status_code=404, detail="Lição não encontrada")
            if current_lesson.target_language != target_language:
                raise HTTPException(
                    status_code=409,
                    detail="O idioma da lição mudou durante a geração. Tente novamente.",
                )
            if current_child.base_language != base_language:
                raise HTTPException(
                    status_code=409,
                    detail="O idioma-base do estudante mudou durante a geração. Tente novamente.",
                )

            current_questions = session.exec(
                select(LessonQuestion)
                .where(
                    LessonQuestion.child_id == child_id,
                    LessonQuestion.lesson_id == lesson_id,
                )
                .order_by(LessonQuestion.id)
            ).all()
            _ensure_lesson_question_capacity(len(current_questions))
            validated_questions = validate_language_question_batch(
                raw_questions,
                [question.front for question in current_questions],
            )
            now = datetime.utcnow()
            for question in validated_questions:
                record = LessonQuestion(
                    child_id=child_id,
                    lesson_id=lesson_id,
                    target_language=target_language,
                    question_type=question.question_type,
                    front=question.front,
                    front_key=front_key_for(question.front),
                    back=question.back,
                    supporting_example=question.supporting_example,
                    front_translation=question.front_translation,
                    supporting_example_translation=question.supporting_example_translation,
                    next_review=now,
                    created_at=now,
                )
                session.add(record)
                created.append(record)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise HTTPException(
                status_code=409,
                detail="Uma ou mais perguntas já existem nesta lição.",
            ) from exc
        except ValueError as exc:
            session.rollback()
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        except HTTPException:
            session.rollback()
            raise
        except Exception:
            session.rollback()
            raise

    for question in created:
        session.refresh(question)
    return [LessonQuestionSchema.model_validate(question) for question in created]


@app.post("/api/lesson/complete")
def complete_lesson(lesson_id: int, request: Request, session: Session = Depends(get_session)) -> dict[str, str]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    lesson = session.get(Lesson, lesson_id)
    accessible_lesson_ids = {item.id or 0 for item in list_accessible_lessons(session=session, child_id=child.id or 0, child_level=child.current_level, target_language=child.target_language)}
    if lesson is None or (lesson.id or 0) not in accessible_lesson_ids:
        raise HTTPException(status_code=404, detail="Lição não encontrada")

    lesson_items = get_lesson_items(session=session, lesson_id=lesson.id or 0)
    seed_review_items_for_lesson(
        session=session,
        child_id=child.id or 0,
        lesson_items=lesson_items,
        target_language=lesson.target_language,
    )
    # Free, lesson-derived questions so the review queue has something to ask
    # about this lesson even if no provider is ever called for it.
    ensure_offline_lesson_questions(session, child=child, lesson=lesson, items=lesson_items)
    now = datetime.utcnow()
    lesson_progress = get_or_create_lesson_progress(
        session=session,
        child_id=child.id or 0,
        lesson_id=lesson.id or 0,
    )
    lesson_progress.is_completed = True
    lesson_progress.completed_at = now
    update_streak(child=child, now=now)

    # Registra atividade no histórico diário
    add_daily_activity(
        session,
        child_id=child.id or 0,
        activity_type="lesson",
        activity_title=lesson.title,
        activity_id=lesson.id,
        result_score=100.0,  # Lição completada = 100%
        result_details={
            "subject_name": lesson.theme,
            "topic_name": lesson.title,
        },
    )
    sync_lesson_log_entry(session, child=child, lesson=lesson)

    session.add(child)
    session.add(lesson_progress)
    session.commit()
    return {"status": "success"}


@app.get("/api/quiz/today", response_model=QuizSchema)
def get_today_quiz(
    request: Request,
    lesson_id: int | None = None,
    session: Session = Depends(get_session),
) -> QuizSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    resolved_lesson_id = lesson_id
    lesson: Lesson | None = None
    if resolved_lesson_id is None:
        lesson = get_current_lesson(session=session, child_id=child.id or 0, child_level=child.current_level, target_language=child.target_language)
        if lesson is None:
            raise HTTPException(status_code=404, detail="Nenhuma lição encontrada para o quiz")
        resolved_lesson_id = lesson.id
    elif resolved_lesson_id is not None:
        lesson = session.get(Lesson, resolved_lesson_id)
        accessible_lesson_ids = {item.id or 0 for item in list_accessible_lessons(session=session, child_id=child.id or 0, child_level=child.current_level, target_language=child.target_language)}
        if lesson is None or (lesson.id or 0) not in accessible_lesson_ids:
            raise HTTPException(status_code=404, detail="Lição não encontrada")

    if lesson is not None:
        generated_quiz = build_quiz_from_lesson_content(lesson)
        if generated_quiz is not None:
            return generated_quiz

    quiz = content_service.get_quiz_for_lesson(resolved_lesson_id)
    if quiz is None:
        raise HTTPException(status_code=404, detail="Nenhum quiz encontrado")
    return quiz


@app.post("/api/quiz/submit", response_model=QuizSubmitResponseSchema)
def submit_quiz(
    payload: QuizSubmitSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> QuizSubmitResponseSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    attempt = QuizAttempt(
        lesson_id=payload.lesson_id,
        score=payload.score,
        total_questions=payload.total_questions,
        child_id=child.id,
    )
    update_streak(child=child, now=datetime.utcnow())

    # Calcula a pontuação percentual
    score_percentage = (payload.score / payload.total_questions * 100) if payload.total_questions > 0 else 0
    
    # Obtém o título da lição se disponível
    lesson = session.get(Lesson, payload.lesson_id) if payload.lesson_id else None
    quiz_title = f"Quiz: {lesson.title}" if lesson else "Quiz"

    # Registra atividade no histórico diário
    add_daily_activity(
        session,
        child_id=child.id or 0,
        activity_type="quiz",
        activity_title=quiz_title,
        activity_id=payload.lesson_id,
        result_score=score_percentage,
        result_details={
            "score": payload.score,
            "total": payload.total_questions,
            "percentage": score_percentage,
            "answers": [answer.model_dump() for answer in payload.answers],
            "subject_name": lesson.theme if lesson else None,
            "topic_name": lesson.title if lesson else quiz_title,
        },
    )

    session.add(child)
    session.add(attempt)
    session.commit()

    return QuizSubmitResponseSchema(
        status="success",
        encouragement=build_quiz_encouragement(
            score=payload.score,
            total_questions=payload.total_questions,
        ),
    )


@app.get("/api/review", response_model=ReviewSessionSchema)
def get_review_session(
    request: Request,
    limit: int = 5,
    vocabulary_only: bool = Query(
        default=False,
        description="Return only vocabulary cards for vocabulary-only review clients.",
    ),
    session: Session = Depends(get_session),
) -> ReviewSessionSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    if vocabulary_only:
        return ReviewSessionSchema(
            total_due=count_due_review_items(
                session=session, child_id=child_id, target_language=child.target_language
            ),
            items=build_review_cards(
                session=session,
                child_id=child_id,
                limit=limit,
                target_language=child.target_language,
            ),
        )
    return ReviewSessionSchema(
        total_due=count_due_mixed_review_items(
            session=session, child_id=child_id, target_language=child.target_language
        ),
        items=build_mixed_review_cards(
            session=session,
            child_id=child_id,
            limit=limit,
            target_language=child.target_language,
        ),
    )


@app.post("/api/review/attempt", response_model=ReviewResultSchema)
def submit_review_attempt(
    payload: ReviewAttemptSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ReviewResultSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    if payload.card_type == "lesson_question":
        try:
            reviewed_item = register_lesson_question_attempt(
                session=session,
                child_id=child.id or 0,
                lesson_question_id=payload.lesson_question_id or 0,
                correct=payload.correct,
            )
        except ValueError as exc:
            raise HTTPException(status_code=404, detail="Pergunta da lição não encontrada.") from exc
        card_id = reviewed_item.id or 0
        activity_title = f"Review: {reviewed_item.front}"
        lesson = session.get(Lesson, reviewed_item.lesson_id)
        activity_details = {
            "card_type": "lesson_question",
            "lesson_question_id": card_id,
            "lesson_id": reviewed_item.lesson_id,
            "question": reviewed_item.front,
            "subject_name": lesson.theme if lesson else "Inglês",
            "topic_name": lesson.title if lesson else "Revisão de vocabulário",
            "correct": payload.correct,
        }
    else:
        try:
            reviewed_item = register_review_attempt(
                session=session,
                child_id=child.id or 0,
                word_en=payload.word_en or "",
                word_pt=payload.word_pt or "",
                correct=payload.correct,
                review_item_id=payload.review_item_id,
                target_language=child.target_language,
            )
        except ValueError as exc:
            raise HTTPException(status_code=404, detail="Item de revisão não encontrado.") from exc
        card_id = reviewed_item.id or 0
        activity_title = f"Review: {reviewed_item.word_en}"
        activity_details = {
            "card_type": "vocabulary",
            "review_item_id": card_id,
            "word_en": reviewed_item.word_en,
            "word_pt": reviewed_item.word_pt,
            "subject_name": "Inglês",
            "topic_name": "Vocabulário",
            "correct": payload.correct,
        }
    child.last_activity = datetime.utcnow()

    # Registra atividade de review no histórico diário
    add_daily_activity(
        session,
        child_id=child.id or 0,
        activity_type="review",
        activity_title=activity_title,
        activity_id=None,
        result_score=100.0 if payload.correct else 0.0,
        result_details=activity_details,
    )

    session.add(child)
    session.add(reviewed_item)
    session.commit()
    session.refresh(reviewed_item)

    return ReviewResultSchema(
        card_type=payload.card_type,
        card_id=card_id,
        difficulty_score=reviewed_item.difficulty_score,
        next_review=reviewed_item.next_review,
        error_count=reviewed_item.error_count,
        correct_count=reviewed_item.correct_count,
    )


def build_progress_for_child(session: Session, child: ChildProfile) -> ProgressSchema:
    completed_progress_items = [
        progress
        for progress in get_child_completed_lesson_map(session=session, child_id=child.id or 0).values()
        if progress.is_completed
    ]
    accessible_lesson_ids = {lesson.id or 0 for lesson in list_accessible_lessons(session=session, child_id=child.id or 0, child_level=child.current_level, target_language=child.target_language)}
    completed_lesson_ids = [
        progress.lesson_id
        for progress in completed_progress_items
        if progress.lesson_id in accessible_lesson_ids
    ]

    vocabulary_learned = 0
    for lesson_id in completed_lesson_ids:
        vocabulary_learned += len(get_lesson_items(session=session, lesson_id=lesson_id))

    review_items = session.exec(
        select(ReviewItem).where(
            ReviewItem.child_id == child.id,
            ReviewItem.target_language == child.target_language,
        )
    ).all()
    difficult_words = [
        item.word_en
        for item in sorted(
            review_items,
            key=lambda review_item: compute_review_priority(review_item),
            reverse=True,
        )[:3]
    ]

    return ProgressSchema(
        themes_completed=len(completed_lesson_ids),
        streak_count=child.streak_count,
        vocabulary_learned=vocabulary_learned,
        last_activity=child.last_activity,
        current_level=child.current_level,
        difficult_words=difficult_words,
    )


def sanitize_study_text(value: str | None, max_length: int) -> str:
    return (value or "").strip()[:max_length]


def sanitize_distractions(items: list[str] | None) -> list[str]:
    cleaned: list[str] = []
    seen: set[str] = set()
    for item in items or []:
        label = item.strip()[:80]
        if not label:
            continue
        key = label.casefold()
        if key in seen:
            continue
        seen.add(key)
        cleaned.append(label)
        if len(cleaned) >= 20:
            break
    return cleaned


def get_study_day_record(session: Session, child_id: int, target_date: date) -> StudyDay | None:
    return session.exec(
        select(StudyDay).where(
            StudyDay.child_id == child_id,
            StudyDay.study_date == target_date,
        )
    ).first()


def count_activities_by_date(
    session: Session,
    *,
    child_id: int,
    dates: Iterable[date],
    coding_enabled: bool = True,
) -> dict[date, int]:
    """How many *visible* activities each of `dates` holds, in one query.

    The study day needs this to close itself: a child who answered a queue has
    studied whether or not anybody wrote a line about it.

    Activities the account cannot see are not counted, because the alternative
    is a day the dashboard calls empty and the study day calls closed — the two
    numbers come from the same rows and have to agree on which rows those are.
    """

    wanted = list({value for value in dates if value is not None})
    if not wanted:
        return {}
    rows = session.exec(
        select(
            DailyActivity.activity_date,
            DailyActivity.activity_type,
            DailyActivity.result_details,
        ).where(
            DailyActivity.child_id == child_id,
            DailyActivity.activity_date.in_(wanted),
        )
    ).all()
    counts: dict[date, int] = {}
    for activity_date, activity_type, result_details in rows:
        if normalized_activity_type(activity_type, result_details, coding_enabled=coding_enabled) is None:
            continue
        counts[activity_date] = counts.get(activity_date, 0) + 1
    return counts


def build_study_day_schema(
    record: StudyDay | None,
    target_date: date,
    *,
    activity_count: int = 0,
) -> StudyDaySchema:
    """The day as the client sees it.

    `is_study_day` used to mean "somebody typed something", which put a text box
    between a child and a closed day. It now means "this day was studied": a
    finished session, a logged activity, or the written note — whichever came
    first. The written record stays exactly as optional as it should be.
    """

    auto_closed = bool(record is not None and record.auto_completed_at is not None)
    closed_by_activity = auto_closed or activity_count > 0

    if record is None:
        return StudyDaySchema(
            study_date=target_date,
            is_study_day=closed_by_activity,
            closed_by_activity=closed_by_activity,
            activity_count=activity_count,
        )

    studied_text = record.studied_text or ""
    return StudyDaySchema(
        id=record.id,
        study_date=record.study_date,
        plan_text=record.plan_text or "",
        studied_text=studied_text,
        distractions=record.distractions or [],
        is_study_day=bool(studied_text.strip()) or closed_by_activity,
        closed_by_activity=closed_by_activity,
        activity_count=activity_count,
        pomodoro_count=record.pomodoro_count or 0,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def build_question_subject_metrics(session: Session, child_id: int) -> list[QuestionSubjectMetricsSchema]:
    rows = session.exec(
        select(
            ProgrammingSubject.id,
            ProgrammingSubject.name,
            func.coalesce(func.sum(ProgrammingQuestion.attempt_count), 0),
            func.coalesce(func.sum(ProgrammingQuestion.correct_count), 0),
            func.coalesce(func.sum(ProgrammingQuestion.error_count), 0),
        )
        .join(ProgrammingQuestion, ProgrammingQuestion.subject_id == ProgrammingSubject.id)
        .where(
            ProgrammingSubject.child_id == child_id,
            ProgrammingQuestion.child_id == child_id,
            ProgrammingQuestion.attempt_count > 0,
        )
        .group_by(ProgrammingSubject.id, ProgrammingSubject.name)
        .order_by(func.sum(ProgrammingQuestion.attempt_count).desc(), ProgrammingSubject.name)
    ).all()
    metrics: list[QuestionSubjectMetricsSchema] = []
    for subject_id, subject_name, resolved_count, correct_count, error_count in rows:
        resolved = int(resolved_count or 0)
        correct = int(correct_count or 0)
        errors = int(error_count or 0)
        accuracy_percent = int(round((correct / resolved) * 100)) if resolved else 0
        metrics.append(
            QuestionSubjectMetricsSchema(
                subject_id=int(subject_id or 0),
                subject_name=str(subject_name or ""),
                resolved_count=resolved,
                correct_count=correct,
                error_count=errors,
                accuracy_percent=accuracy_percent,
            )
        )
    return metrics


def studied_dates(
    session: Session,
    child_id: int,
    *,
    coding_enabled: bool = True,
) -> set[date]:
    """Every day the learner studied, by doing rather than writing.

    A day held up only by activities the account cannot see does not count: the
    streak has to be explainable by the same feed the learner is looking at.
    """

    records = session.exec(
        select(StudyDay)
        .where(StudyDay.child_id == child_id)
        .order_by(StudyDay.study_date.desc())
    ).all()
    studied = {
        record.study_date
        for record in records
        if (record.studied_text or "").strip() or record.auto_completed_at is not None
    }
    studied.update(
        activity_date
        for activity_date, activity_type, result_details in session.exec(
            select(
                DailyActivity.activity_date,
                DailyActivity.activity_type,
                DailyActivity.result_details,
            ).where(DailyActivity.child_id == child_id)
        ).all()
        if normalized_activity_type(activity_type, result_details, coding_enabled=coding_enabled) is not None
    )
    return studied


def study_week(day: date) -> tuple[int, int]:
    """The Monday-to-Sunday week a day falls in; one day off is forgiven per week."""

    iso = day.isocalendar()
    return (iso[0], iso[1])


@dataclass
class StudyStreak:
    days: int
    last_study_date: date | None
    # Days missed that did not break the streak, at most one per week.
    frozen_days: list[date]


def walk_study_streak(studied: set[date], today: date) -> StudyStreak:
    """Consecutive studied days ending at the latest one, forgiving one missed day a week.

    Missing a single day is what makes most people give up on a streak, so one
    lone gap per Monday-to-Sunday week is bridged. Two missed days in a row, or
    a second gap in the same week, still end it. A frozen day is not counted as
    studied. Today is never a miss: the day is not over.
    """

    study_dates = sorted((day for day in studied if day <= today), reverse=True)
    if not study_dates:
        return StudyStreak(0, None, [])

    streak = 1
    frozen: list[date] = []
    used_weeks: set[tuple[int, int]] = set()
    cursor = study_dates[0] - timedelta(days=1)
    earliest = study_dates[-1]
    while cursor >= earliest:
        if cursor in studied:
            streak += 1
        elif (cursor - timedelta(days=1)) in studied and study_week(cursor) not in used_weeks:
            used_weeks.add(study_week(cursor))
            frozen.append(cursor)
        else:
            break
        cursor -= timedelta(days=1)
    return StudyStreak(streak, study_dates[0], frozen)


def active_study_streak(studied: set[date], today: date) -> StudyStreak:
    """The streak as it stands today: alive while the last miss can still be forgiven."""

    streak = walk_study_streak(studied, today)
    if streak.last_study_date is None:
        return streak
    gap = (today - streak.last_study_date).days
    if gap <= 1:
        return streak
    yesterday = today - timedelta(days=1)
    used_weeks = {study_week(day) for day in streak.frozen_days}
    if gap == 2 and study_week(yesterday) not in used_weeks:
        return StudyStreak(streak.days, streak.last_study_date, [yesterday, *streak.frozen_days])
    return StudyStreak(0, streak.last_study_date, [])


def compute_study_streak(
    session: Session,
    child_id: int,
    *,
    coding_enabled: bool = True,
) -> tuple[int, date | None]:
    streak = walk_study_streak(
        studied_dates(session, child_id, coding_enabled=coding_enabled), activity_today()
    )
    return streak.days, streak.last_study_date


def compute_active_study_streak(
    session: Session,
    child_id: int,
    *,
    coding_enabled: bool,
) -> tuple[int, date | None]:
    streak = active_study_streak(
        studied_dates(session, child_id, coding_enabled=coding_enabled), activity_today()
    )
    return streak.days, streak.last_study_date


@app.get("/api/progress", response_model=StudyProgressSchema)
def get_progress(request: Request, session: Session = Depends(get_session)) -> StudyProgressSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    streak_days, _ = compute_active_study_streak(
        session, child.id or 0, coding_enabled=account_has_coding_enabled(request, session)
    )
    progress = build_progress_for_child(session=session, child=child)
    return StudyProgressSchema(**progress.model_dump(), study_streak_count=streak_days)


@app.get("/api/study/dashboard", response_model=StudyDashboardSchema)
def get_study_dashboard(request: Request, session: Session = Depends(get_session)) -> StudyDashboardSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    today = activity_today()
    today_record = get_study_day_record(session=session, child_id=child_id, target_date=today)
    recent_records = session.exec(
        select(StudyDay)
        .where(StudyDay.child_id == child_id)
        .order_by(StudyDay.study_date.desc())
        .limit(30)
    ).all()
    coding_enabled = account_has_coding_enabled(request, session)
    streak_count, last_study_date = compute_active_study_streak(
        session=session, child_id=child_id, coding_enabled=coding_enabled
    )
    activity_counts = count_activities_by_date(
        session,
        child_id=child_id,
        dates=[today, *(record.study_date for record in recent_records)],
        coding_enabled=coding_enabled,
    )

    return StudyDashboardSchema(
        today=build_study_day_schema(
            today_record, today, activity_count=activity_counts.get(today, 0)
        ),
        recent_days=[
            build_study_day_schema(
                record,
                record.study_date,
                activity_count=activity_counts.get(record.study_date, 0),
            )
            for record in recent_records
        ],
        study_streak_count=streak_count,
        last_study_date=last_study_date,
        question_metrics=build_question_subject_metrics(session=session, child_id=child_id),
    )


# One "Próximo" press moves one part; a debounced save can carry a few. A jump
# across the whole lesson from the parts list is not reading, so it is capped.
MAX_READING_PARTS_PER_SAVE = 10
STUDY_HEATMAP_DAYS = 371


def record_reading_parts(
    session: Session,
    *,
    child: ChildProfile,
    subject: ProgrammingSubject,
    parts: int,
) -> None:
    """Count lesson parts read for the first time today towards the daily goal.

    Crossing the goal writes one study event, so a day spent only reading keeps
    the streak, the heatmap and the objectives moving like any other study.
    """

    parts = min(parts, MAX_READING_PARTS_PER_SAVE)
    if parts <= 0:
        return
    child_id = child.id or 0
    today = activity_today()
    now = datetime.utcnow()
    day = get_study_day_record(session=session, child_id=child_id, target_date=today)
    if day is None:
        day = StudyDay(child_id=child_id, study_date=today, created_at=now, updated_at=now)
    before = day.reading_parts or 0
    day.reading_parts = before + parts
    day.updated_at = now
    session.add(day)

    goal = child.daily_reading_goal
    if goal and before < goal <= day.reading_parts:
        add_daily_activity(
            session,
            child_id=child_id,
            activity_type=curriculum_activity_type(subject, "coding_topic"),
            activity_title=f"Meta de leitura do dia: {goal} partes",
            result_details={
                "reading_goal": goal,
                "subject_id": subject.id,
                "subject_name": subject.name,
            },
        )


def build_study_heatmap(
    session: Session,
    *,
    child_id: int,
    today: date,
    coding_enabled: bool,
) -> list[StudyHeatmapDaySchema]:
    start = today - timedelta(days=STUDY_HEATMAP_DAYS - 1)
    activities: dict[date, int] = {}
    for activity_date, activity_type, result_details in session.exec(
        select(
            DailyActivity.activity_date,
            DailyActivity.activity_type,
            DailyActivity.result_details,
        ).where(
            DailyActivity.child_id == child_id,
            DailyActivity.activity_date >= start,
            DailyActivity.activity_date <= today,
        )
    ).all():
        if normalized_activity_type(activity_type, result_details, coding_enabled=coding_enabled) is None:
            continue
        activities[activity_date] = activities.get(activity_date, 0) + 1

    parts: dict[date, int] = {}
    for record in session.exec(
        select(StudyDay).where(
            StudyDay.child_id == child_id,
            StudyDay.study_date >= start,
            StudyDay.study_date <= today,
        )
    ).all():
        if record.reading_parts:
            parts[record.study_date] = record.reading_parts
        # A day closed by writing or by a finished session is a studied day
        # even when no event was logged for it, as the streak already says.
        if (record.studied_text or "").strip() or record.auto_completed_at is not None:
            activities[record.study_date] = max(activities.get(record.study_date, 0), 1)

    return [
        StudyHeatmapDaySchema(
            date=day,
            activities=activities.get(day, 0),
            reading_parts=parts.get(day, 0),
        )
        for day in sorted(set(activities) | set(parts))
    ]


def build_exam_countdowns(
    session: Session,
    subjects: list[ProgrammingSubject],
    today: date,
) -> list[StudyExamCountdownSchema]:
    upcoming = [
        subject for subject in subjects
        if subject.exam_date is not None and subject.exam_date >= today and subject.id is not None
    ]
    if not upcoming:
        return []
    totals: dict[int, int] = {}
    done: dict[int, int] = {}
    for subject_id, status in session.exec(
        select(ProgrammingTopic.subject_id, ProgrammingTopic.status).where(
            ProgrammingTopic.subject_id.in_([subject.id for subject in upcoming])
        )
    ).all():
        totals[subject_id] = totals.get(subject_id, 0) + 1
        if str(getattr(status, "value", status)) in {"studied", "mastered"}:
            done[subject_id] = done.get(subject_id, 0) + 1

    countdowns = []
    for subject in sorted(upcoming, key=lambda item: (item.exam_date, item.name)):
        subject_id = subject.id or 0
        days_left = (subject.exam_date - today).days
        total = totals.get(subject_id, 0)
        finished = done.get(subject_id, 0)
        remaining = max(total - finished, 0)
        # On the exam day itself there is one day left to use, not zero.
        study_days = max(days_left, 1)
        countdowns.append(
            StudyExamCountdownSchema(
                subject_id=subject_id,
                subject_name=subject.name,
                exam_date=subject.exam_date,
                days_left=days_left,
                topics_total=total,
                topics_done=finished,
                topics_per_day=-(-remaining // study_days) if remaining else 0,
            )
        )
    return countdowns


READINESS_DEFAULT_PASSING_PERCENT = 72
READINESS_RECENT_EXAM_DAYS = 60


def _percent(part: int, whole: int) -> int:
    return int(round(part * 100 / whole)) if whole else 0


def build_readiness(
    session: Session,
    *,
    child_id: int,
    subjects: list[ProgrammingSubject],
    today: date,
) -> list[StudyReadinessSchema]:
    """How close each exam subject looks to a pass, and what to study next.

    The score blends three honest signals, each measured against the pass mark:
    the recent mock exams (half the weight when there are any), the accuracy on
    practice questions and how much of the subject has been studied at all.
    With no answers yet, coverage alone cannot claim more than half.
    """

    by_id = {subject.id: subject for subject in subjects if subject.id is not None}
    exams = session.exec(
        select(Exam).where(Exam.child_id == child_id, Exam.subject_id.in_(list(by_id)))
    ).all() if by_id else []
    exam_by_subject: dict[int, Exam] = {}
    attempts_by_exam: dict[int, list[ExamAttempt]] = {}
    if exams:
        for attempt in session.exec(
            select(ExamAttempt)
            .where(
                ExamAttempt.child_id == child_id,
                ExamAttempt.exam_id.in_([exam.id for exam in exams]),
                ExamAttempt.status == "finished",
            )
            .order_by(ExamAttempt.finished_at.desc())
        ).all():
            attempts_by_exam.setdefault(attempt.exam_id, []).append(attempt)
        for exam in exams:
            current = exam_by_subject.get(exam.subject_id or 0)
            # The exam the learner actually sat most recently speaks for the subject.
            if current is None or (
                attempts_by_exam.get(exam.id or 0) and not attempts_by_exam.get(current.id or 0)
            ):
                exam_by_subject[exam.subject_id or 0] = exam

    recent_cutoff = datetime.utcnow() - timedelta(days=READINESS_RECENT_EXAM_DAYS)

    def sat_recently(subject: ProgrammingSubject) -> bool:
        exam = exam_by_subject.get(subject.id or 0)
        sittings = attempts_by_exam.get(exam.id or 0, []) if exam else []
        return any((attempt.finished_at or datetime.min) >= recent_cutoff for attempt in sittings)

    # Subjects with an exam ahead, or a mock exam sat in the last two months.
    wanted = [
        subject for subject in subjects
        if (subject.exam_date is not None and subject.exam_date >= today) or sat_recently(subject)
    ]
    if not wanted:
        return []

    subject_ids = [subject.id for subject in wanted]
    topics_by_subject: dict[int, list[ProgrammingTopic]] = {}
    for topic in session.exec(
        select(ProgrammingTopic)
        .where(ProgrammingTopic.subject_id.in_(subject_ids))
        .order_by(ProgrammingTopic.order_index, ProgrammingTopic.id)
    ).all():
        topics_by_subject.setdefault(topic.subject_id, []).append(topic)
    practice: dict[int, tuple[int, int]] = {}
    for topic_id, attempts, correct in session.exec(
        select(
            ProgrammingQuestion.topic_id,
            func.sum(ProgrammingQuestion.attempt_count),
            func.sum(ProgrammingQuestion.correct_count),
        )
        .where(ProgrammingQuestion.subject_id.in_(subject_ids), ProgrammingQuestion.child_id == child_id)
        .group_by(ProgrammingQuestion.topic_id)
    ).all():
        practice[topic_id] = (int(attempts or 0), int(correct or 0))

    results = []
    for subject in sorted(wanted, key=lambda item: (item.exam_date or date.max, item.name)):
        topics = topics_by_subject.get(subject.id or 0, [])
        done = [topic for topic in topics if str(getattr(topic.status, "value", topic.status)) in {"studied", "mastered"}]
        coverage = _percent(len(done), len(topics))
        answers = sum(practice.get(topic.id or 0, (0, 0))[0] for topic in topics)
        correct = sum(practice.get(topic.id or 0, (0, 0))[1] for topic in topics)
        accuracy = _percent(correct, answers) if answers else None

        exam = exam_by_subject.get(subject.id or 0)
        passing = exam.passing_percent if exam else READINESS_DEFAULT_PASSING_PERCENT
        sittings = attempts_by_exam.get(exam.id or 0, []) if exam else []
        recent = [attempt for attempt in sittings[:3] if attempt.score_percent is not None]
        domains: dict[str, list[int]] = {}
        for attempt in recent:
            for name, counts in (attempt.domain_breakdown or {}).items():
                if not isinstance(counts, dict):
                    continue
                bucket = domains.setdefault(str(name), [0, 0])
                bucket[0] += to_nonnegative_int(counts.get("correct"))
                bucket[1] += to_nonnegative_int(counts.get("total"))

        def against_pass(value: int) -> float:
            return min(value / passing, 1.0) if passing else 0.0

        coverage_part = coverage / 100
        if recent:
            exam_avg = sum(attempt.score_percent or 0 for attempt in recent) / len(recent)
            practice_part = against_pass(accuracy) if accuracy is not None else against_pass(int(exam_avg))
            blended = 0.5 * against_pass(int(round(exam_avg))) + 0.3 * practice_part + 0.2 * coverage_part
        elif accuracy is not None:
            blended = 0.6 * against_pass(accuracy) + 0.4 * coverage_part
        else:
            blended = 0.5 * coverage_part

        weak = sorted(
            (
                topic for topic in topics
                if practice.get(topic.id or 0, (0, 0))[0] >= 3
                and _percent(practice[topic.id or 0][1], practice[topic.id or 0][0]) < passing
            ),
            key=lambda topic: _percent(practice[topic.id or 0][1], practice[topic.id or 0][0]),
        )
        skip_ids = {topic.id for topic in done} | {topic.id for topic in weak}
        unstudied = [topic for topic in topics if topic.id not in skip_ids]
        next_topics = []
        for topic in [*weak, *unstudied][:3]:
            attempts_count, correct_count = practice.get(topic.id or 0, (0, 0))
            next_topics.append(
                StudyReadinessTopicSchema(
                    topic_id=topic.id or 0,
                    title=topic.title,
                    status=str(getattr(topic.status, "value", topic.status)),
                    attempts=attempts_count,
                    accuracy_percent=_percent(correct_count, attempts_count) if attempts_count else None,
                )
            )

        results.append(
            StudyReadinessSchema(
                subject_id=subject.id or 0,
                subject_name=subject.name,
                study_tab=curriculum_study_tab(subject),
                score=int(round(blended * 100)),
                coverage_percent=coverage,
                practice_accuracy_percent=accuracy,
                practice_answers=answers,
                exam_name=exam.name if exam else None,
                passing_percent=passing,
                last_exam_score=recent[0].score_percent if recent else None,
                exam_attempts=len(sittings),
                domains=[
                    StudyReadinessDomainSchema(name=name, correct=counts[0], total=counts[1], percent=_percent(*counts))
                    for name, counts in sorted(domains.items(), key=lambda item: _percent(*item[1]))
                    if counts[1]
                ],
                next_topics=next_topics,
            )
        )
    return results


def build_study_week(
    session: Session,
    *,
    child_id: int,
    start: date,
    end: date,
    studied: set[date],
    coding_enabled: bool,
) -> StudyWeekSchema:
    """Totals for one Monday-to-Sunday week, up to `end` (today for the current one)."""

    days = [record for record in session.exec(
        select(StudyDay).where(
            StudyDay.child_id == child_id,
            StudyDay.study_date >= start,
            StudyDay.study_date <= end,
        )
    ).all()]
    activities = sum(
        count_activities_by_date(
            session,
            child_id=child_id,
            dates=[start + timedelta(days=offset) for offset in range((end - start).days + 1)],
            coding_enabled=coding_enabled,
        ).values()
    )
    focus = session.exec(
        select(FocusSession).where(
            FocusSession.child_id == child_id,
            FocusSession.study_date >= start,
            FocusSession.study_date <= end,
            FocusSession.ended_at.is_not(None),
        )
    ).all()
    return StudyWeekSchema(
        start=start,
        study_days=sum(1 for day in studied if start <= day <= end),
        reading_parts=sum(record.reading_parts or 0 for record in days),
        activities=activities,
        pomodoros=sum(record.pomodoro_count or 0 for record in days),
        focus_sessions=len(focus),
        focus_goals_met=sum(1 for item in focus if item.outcome == "done"),
        focus_leaves=sum(item.leave_count for item in focus),
    )


@app.get("/api/study/motivation", response_model=StudyMotivationSchema)
def get_study_motivation(request: Request, session: Session = Depends(get_session)) -> StudyMotivationSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    today = activity_today()
    coding_enabled = account_has_coding_enabled(request, session)
    studied = studied_dates(session, child_id, coding_enabled=coding_enabled)
    streak = active_study_streak(studied, today)
    today_record = get_study_day_record(session=session, child_id=child_id, target_date=today)
    parts_today = (today_record.reading_parts or 0) if today_record else 0
    goal = child.daily_reading_goal
    subjects = list(
        session.exec(
            select(ProgrammingSubject)
            .where(ProgrammingSubject.child_id == child_id)
            .order_by(ProgrammingSubject.name)
        ).all()
    )
    if not coding_enabled:
        subjects = [subject for subject in subjects if subject_track(subject) == GENERAL_TRACK]
    week_start = today - timedelta(days=today.weekday())
    frozen_this_week = any(study_week(day) == study_week(today) for day in streak.frozen_days)

    return StudyMotivationSchema(
        today=today,
        study_streak_count=streak.days,
        streak_frozen_days=sorted(streak.frozen_days, reverse=True),
        freeze_available_this_week=not frozen_this_week,
        studied_today=today in studied,
        reading_parts_today=parts_today,
        daily_reading_goal=goal,
        goal_met_today=bool(goal and parts_today >= goal),
        exams=build_exam_countdowns(session, subjects, today),
        subjects=[
            StudyMotivationSubjectSchema(id=subject.id or 0, name=subject.name, exam_date=subject.exam_date)
            for subject in subjects
        ],
        heatmap=build_study_heatmap(
            session, child_id=child_id, today=today, coding_enabled=coding_enabled
        ),
        this_week=build_study_week(
            session, child_id=child_id, start=week_start, end=today,
            studied=studied, coding_enabled=coding_enabled,
        ),
        last_week=build_study_week(
            session, child_id=child_id, start=week_start - timedelta(days=7),
            end=week_start - timedelta(days=1), studied=studied, coding_enabled=coding_enabled,
        ),
        readiness=build_readiness(session, child_id=child_id, subjects=subjects, today=today),
    )


def _focus_session_schema(record: FocusSession) -> FocusSessionSchema:
    return FocusSessionSchema(
        id=record.id or 0,
        study_date=record.study_date,
        goal=record.goal,
        planned_seconds=record.planned_seconds,
        started_at=record.started_at,
        ended_at=record.ended_at,
        leave_count=record.leave_count,
        away_seconds=record.away_seconds,
        outcome=record.outcome,  # type: ignore[arg-type]
        thoughts=list(record.thoughts or []),
    )


def _owned_focus_session(session: Session, child: ChildProfile, focus_id: int) -> FocusSession:
    record = session.get(FocusSession, focus_id)
    if record is None or record.child_id != child.id:
        raise HTTPException(status_code=404, detail="Sessão de foco não encontrada.")
    return record


@app.get("/api/study/focus-sessions", response_model=list[FocusSessionSchema])
def list_focus_sessions(request: Request, session: Session = Depends(get_session)) -> list[FocusSessionSchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    since = activity_today() - timedelta(days=6)
    records = session.exec(
        select(FocusSession)
        .where(FocusSession.child_id == child.id, FocusSession.study_date >= since)
        .order_by(FocusSession.started_at.desc())
    ).all()
    return [_focus_session_schema(record) for record in records]


@app.post("/api/study/focus-sessions", response_model=FocusSessionSchema, status_code=201)
def create_focus_session(
    payload: CreateFocusSessionSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> FocusSessionSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    record = FocusSession(
        child_id=child.id or 0,
        study_date=activity_today(),
        goal=payload.goal.strip(),
        planned_seconds=payload.planned_seconds,
        thoughts=[],
    )
    session.add(record)
    session.commit()
    session.refresh(record)
    return _focus_session_schema(record)


@app.put("/api/study/focus-sessions/{focus_id}", response_model=FocusSessionSchema)
def update_focus_session(
    focus_id: int,
    payload: UpdateFocusSessionSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> FocusSessionSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    record = _owned_focus_session(session, child, focus_id)
    if payload.leave_count is not None:
        record.leave_count = payload.leave_count
    if payload.away_seconds is not None:
        record.away_seconds = payload.away_seconds
    if payload.thoughts is not None:
        record.thoughts = [thought.strip() for thought in payload.thoughts if thought.strip()]
    if payload.outcome is not None:
        record.outcome = payload.outcome
    newly_ended = bool(payload.ended) and record.ended_at is None
    if newly_ended:
        record.ended_at = datetime.utcnow()
        # A finished pomodoro is study time like any other, so it keeps the
        # streak and the objectives moving; the time away is not counted.
        add_daily_activity(
            session,
            child_id=child.id or 0,
            activity_type="study",
            activity_title=f"Foco: {record.goal}" if record.goal else "Pomodoro de foco",
            activity_id=record.id,
            activity_date=record.study_date,
            duration_seconds=max(record.planned_seconds - record.away_seconds, 0),
            result_details={
                "focus_session_id": record.id,
                "leave_count": record.leave_count,
                "outcome": record.outcome,
            },
        )
    session.add(record)
    session.commit()
    session.refresh(record)
    return _focus_session_schema(record)


@app.put("/api/study/motivation/goal", response_model=StudyMotivationSchema)
def update_daily_reading_goal(
    payload: UpdateDailyReadingGoalSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyMotivationSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child.daily_reading_goal = payload.daily_reading_goal
    session.add(child)
    session.commit()
    return get_study_motivation(request=request, session=session)


@app.put("/api/study/subjects/{subject_id}/exam-date", response_model=StudyMotivationSchema)
def update_subject_exam_date(
    subject_id: int,
    payload: UpdateSubjectExamDateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyMotivationSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = session.get(ProgrammingSubject, subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")
    subject.exam_date = payload.exam_date
    session.add(subject)
    session.commit()
    return get_study_motivation(request=request, session=session)


@app.get("/api/study/day/{study_date}", response_model=StudyDaySchema)
def get_study_day(
    study_date: date,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyDaySchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    record = get_study_day_record(session=session, child_id=child_id, target_date=study_date)
    activity_counts = count_activities_by_date(
        session,
        child_id=child_id,
        dates=[study_date],
        coding_enabled=account_has_coding_enabled(request, session),
    )
    return build_study_day_schema(
        record, study_date, activity_count=activity_counts.get(study_date, 0)
    )


@app.put("/api/study/day/{study_date}", response_model=StudyDaySchema)
def upsert_study_day(
    study_date: date,
    payload: StudyDayUpdateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyDaySchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    now = datetime.utcnow()
    record = get_study_day_record(session=session, child_id=child_id, target_date=study_date)
    old_summary = summarize_study_activity(record)
    if record is None:
        record = StudyDay(
            child_id=child_id,
            study_date=study_date,
            created_at=now,
            updated_at=now,
        )

    if payload.plan_text is not None:
        record.plan_text = sanitize_study_text(payload.plan_text, 2000)
    if payload.studied_text is not None:
        record.studied_text = sanitize_study_text(payload.studied_text, 3000)
    if payload.distractions is not None:
        record.distractions = sanitize_distractions(payload.distractions)
    if payload.pomodoro_count is not None:
        record.pomodoro_count = max(record.pomodoro_count or 0, payload.pomodoro_count)

    new_summary = summarize_study_activity(record)
    if (
        (new_summary["studied_text"] or new_summary["pomodoro_count"] > 0)
        and new_summary != old_summary
    ):
        pomodoro_delta = max(0, new_summary["pomodoro_count"] - old_summary["pomodoro_count"])
        add_daily_activity(
            session,
            child_id=child_id,
            activity_date=study_date,
            activity_type="study",
            activity_title="Estudo registrado",
            result_details=new_summary,
            duration_seconds=pomodoro_delta * POMODORO_FOCUS_SECONDS or None,
        )

    record.updated_at = now
    session.add(record)
    if payload.studied_text is not None:
        # The screen no longer sends this field — the "Controle de estudos" took
        # its place — but a bundle cached before the change still does, and its
        # note must land where the note now lives.
        session.flush()
        sync_day_note_log_entry(session, child=child, record=record)
    session.commit()
    session.refresh(record)
    activity_counts = count_activities_by_date(
        session,
        child_id=child_id,
        dates=[record.study_date],
        coding_enabled=account_has_coding_enabled(request, session),
    )
    return build_study_day_schema(
        record, record.study_date, activity_count=activity_counts.get(record.study_date, 0)
    )


# ── Controle de estudos ───────────────────────────────────────────────────────
# One row per thing studied (see StudyLogEntry). What the learner writes goes
# through add_daily_activity like any other study, so it shows in the log, the
# streak and the objectives. Topics and finished lessons were logged when they
# happened: their entries only add a line once the learner adds time to them.


def _study_log_entry_for_child(session: Session, entry_id: int, child: ChildProfile) -> StudyLogEntry:
    entry = session.get(StudyLogEntry, entry_id)
    if entry is None or entry.child_id != child.id:
        raise HTTPException(status_code=404, detail="Registro não encontrado.")
    return entry


def _study_log_text(value: str | None) -> str:
    """Pasted text with its line breaks kept; NUL is dropped (Postgres refuses it)."""

    text = str(value or "").replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    return text.strip()[: study_log_service.MAX_CONTENT_CHARS]


def _account_module_enabled(request: Request, session: Session, module_id: str) -> bool:
    user = get_request_user(request=request, session=session)
    return is_module_enabled(user.enabled_modules if user else None, module_id)


def _curriculum_discipline_label(session: Session, child: ChildProfile, subject: ProgrammingSubject) -> str:
    """The discipline a curriculum subject sits in, named the way the log names it."""

    if subject_track(subject) == GENERAL_TRACK:
        discipline = session.get(StudyDiscipline, subject.discipline_id) if subject.discipline_id else None
        if discipline is not None and discipline.child_id == child.id:
            return study_log_service.clean_label(discipline.name, study_log_service.MAX_DISCIPLINE_CHARS)
        return study_log_service.clean_label(subject.name, study_log_service.MAX_DISCIPLINE_CHARS)
    return study_log_service.programming_label(child.base_language)


def study_log_subject_options(
    session: Session,
    request: Request,
    child: ChildProfile,
    discipline: str,
) -> list[study_log_service.SubjectOption]:
    """The subjects of one discipline: the curriculum's first, then the ones used in the log.

    Only the curriculum's carry an id — a name used in the log alone may belong
    to a subject deleted since, and an id pointing at nothing is worse than none.
    """

    key = study_log_service.name_key(discipline)
    curriculum: list[study_log_service.SubjectOption] = []
    if study_log_service.is_programming(discipline):
        if _account_module_enabled(request, session, "coding"):
            curriculum = [
                study_log_service.SubjectOption(name=name, subject_id=subject_id)
                for subject_id, name in session.exec(
                    select(ProgrammingSubject.id, ProgrammingSubject.name).where(
                        ProgrammingSubject.child_id == child.id,
                        ProgrammingSubject.track == PROGRAMMING_TRACK,
                    )
                ).all()
            ]
    elif _account_module_enabled(request, session, "diverse"):
        discipline_ids = [
            discipline_id
            for discipline_id, name in session.exec(
                select(StudyDiscipline.id, StudyDiscipline.name).where(StudyDiscipline.child_id == child.id)
            ).all()
            if study_log_service.name_key(name) == key
        ]
        if discipline_ids:
            curriculum = [
                study_log_service.SubjectOption(name=name, subject_id=subject_id)
                for subject_id, name in session.exec(
                    select(ProgrammingSubject.id, ProgrammingSubject.name).where(
                        ProgrammingSubject.child_id == child.id,
                        ProgrammingSubject.track == GENERAL_TRACK,
                        ProgrammingSubject.discipline_id.in_(discipline_ids),
                    )
                ).all()
            ]
    used = [
        study_log_service.SubjectOption(name=subject)
        for entry_discipline, subject in session.exec(
            select(StudyLogEntry.discipline, StudyLogEntry.subject).where(
                StudyLogEntry.child_id == child.id,
                StudyLogEntry.subject.is_not(None),
            )
        ).all()
        if subject and study_log_service.name_key(entry_discipline) == key
    ]
    return study_log_service.merge_subject_options(curriculum, used)


def study_log_discipline_label(session: Session, child: ChildProfile, discipline: str) -> str:
    """Reuse the spelling already in use for the same discipline ("direito" → "Direito")."""

    typed = study_log_service.clean_label(discipline, study_log_service.MAX_DISCIPLINE_CHARS)
    key = study_log_service.name_key(typed)
    known = list(
        session.exec(
            select(StudyLogEntry.discipline)
            .where(StudyLogEntry.child_id == child.id)
            .order_by(StudyLogEntry.updated_at.desc())
            .limit(500)
        ).all()
    )
    known += list(session.exec(select(StudyDiscipline.name).where(StudyDiscipline.child_id == child.id)).all())
    known += [
        study_log_service.programming_label(child.base_language),
        study_log_service.language_label(child.target_language, child.base_language),
    ]
    for name in known:
        if study_log_service.name_key(name) == key:
            return study_log_service.clean_label(name, study_log_service.MAX_DISCIPLINE_CHARS)
    return typed


def resolve_study_log_subject(
    session: Session,
    request: Request,
    child: ChildProfile,
    discipline: str,
    subject: str | None,
) -> tuple[str | None, int | None]:
    """A subject typed or picked by the learner, linked to the curriculum when it is one of its."""

    name = study_log_service.clean_label(subject, study_log_service.MAX_SUBJECT_CHARS)
    if not name:
        return None, None
    match = study_log_service.match_subject(name, study_log_subject_options(session, request, child, discipline))
    if match is not None:
        return match.name, match.subject_id
    return name, None


def _study_log_activity(session: Session, entry: StudyLogEntry) -> DailyActivity | None:
    return session.exec(
        select(DailyActivity).where(
            DailyActivity.child_id == entry.child_id,
            DailyActivity.activity_type == STUDY_LOG_ACTIVITY_TYPE,
            DailyActivity.activity_id == entry.id,
        )
    ).first()


def sync_study_log_activity(session: Session, entry: StudyLogEntry, child: ChildProfile) -> None:
    """Keep the entry's line in the activity log in step with the entry.

    A written entry always has one, so its time counts in the dashboard and the
    day closes. An entry that came from a topic, a lesson or an old note gets one
    only once the learner adds time to it: the study itself was logged when it
    happened, and a second line for it would count it twice.
    """

    activity = _study_log_activity(session, entry)
    wanted = entry.source in study_log_service.LEARNER_SOURCES or bool(entry.duration_minutes)
    if not wanted:
        if activity is not None:
            session.delete(activity)
        return
    duration = entry.duration_minutes * 60 if entry.duration_minutes else None
    title = f"Registro: {entry.title}"
    details = {
        "entry_id": entry.id,
        "discipline": entry.discipline,
        "subject": entry.subject,
        "area": study_log_service.objective_area_for(entry.discipline, target_language=child.target_language),
        # Read by build_activity_metrics, like every other study event's.
        "subject_name": entry.subject or entry.discipline,
        "topic_name": entry.title,
    }
    if activity is None:
        add_daily_activity(
            session,
            child_id=entry.child_id,
            activity_type=STUDY_LOG_ACTIVITY_TYPE,
            activity_title=title,
            activity_date=entry.studied_on,
            activity_id=entry.id,
            result_details=details,
            duration_seconds=duration,
        )
        return
    activity.activity_title = title[:200]
    activity.activity_date = entry.studied_on
    activity.duration_seconds = duration
    activity.result_details = details
    session.add(activity)


def _delete_study_log_entry(session: Session, entry: StudyLogEntry) -> None:
    activity = _study_log_activity(session, entry)
    if activity is not None:
        session.delete(activity)
    session.delete(entry)


def _source_log_entry(session: Session, child_id: int, source: str, source_id: int | None) -> StudyLogEntry | None:
    if source_id is None:
        return None
    return session.exec(
        select(StudyLogEntry).where(
            StudyLogEntry.child_id == child_id,
            StudyLogEntry.source == source,
            StudyLogEntry.source_id == source_id,
        )
    ).first()


def sync_topic_log_entry(
    session: Session,
    *,
    child: ChildProfile,
    subject: ProgrammingSubject,
    topic: ProgrammingTopic,
) -> None:
    """A studied topic has its entry; a topic set back to "not started" loses it.

    Setting it back is a correction, not study, so the entry goes too. A rename
    reaches the entry while nobody edited its title there.
    """

    entry = _source_log_entry(session, child.id or 0, study_log_service.SOURCE_TOPIC, topic.id)
    if topic.status not in TOPIC_STATUS_PROGRESS_LABELS:
        if entry is not None:
            _delete_study_log_entry(session, entry)
        return
    title = study_log_service.clean_label(topic.title, study_log_service.MAX_TITLE_CHARS) or "?"
    if entry is None:
        session.add(
            StudyLogEntry(
                child_id=child.id or 0,
                studied_on=activity_today(),
                title=title,
                title_is_auto=True,
                discipline=_curriculum_discipline_label(session, child, subject),
                subject=study_log_service.clean_label(subject.name, study_log_service.MAX_SUBJECT_CHARS) or None,
                subject_id=subject.id,
                source=study_log_service.SOURCE_TOPIC,
                source_id=topic.id,
            )
        )
        return
    if entry.title_is_auto and entry.title != title:
        entry.title = title
        entry.updated_at = datetime.utcnow()
        session.add(entry)
        sync_study_log_activity(session, entry, child)


def sync_lesson_log_entry(session: Session, *, child: ChildProfile, lesson: Lesson) -> None:
    """A finished lesson has its entry, created the first time; finishing it again adds none."""

    if _source_log_entry(session, child.id or 0, study_log_service.SOURCE_LESSON, lesson.id) is not None:
        return
    session.add(
        StudyLogEntry(
            child_id=child.id or 0,
            studied_on=activity_today(),
            title=study_log_service.clean_label(lesson.title, study_log_service.MAX_TITLE_CHARS) or "?",
            title_is_auto=True,
            discipline=study_log_service.language_label(lesson.target_language, child.base_language),
            subject=study_log_service.clean_label(lesson.theme, study_log_service.MAX_SUBJECT_CHARS) or None,
            source=study_log_service.SOURCE_LESSON,
            source_id=lesson.id,
        )
    )


def sync_day_note_log_entry(session: Session, *, child: ChildProfile, record: StudyDay) -> None:
    """The old "O que estudou" note of a day, mirrored into its entry."""

    text = _study_log_text(record.studied_text)
    entry = _source_log_entry(session, child.id or 0, study_log_service.SOURCE_DAY_NOTE, record.id)
    if not text:
        if entry is not None:
            _delete_study_log_entry(session, entry)
        return
    label = study_log_service.day_note_label(child.base_language)
    title = study_log_service.provisional_title(text, label, base_language=child.base_language)
    if entry is None:
        session.add(
            StudyLogEntry(
                child_id=child.id or 0,
                studied_on=record.study_date,
                title=title,
                title_is_auto=True,
                discipline=label,
                content=text,
                source=study_log_service.SOURCE_DAY_NOTE,
                source_id=record.id,
            )
        )
        return
    entry.content = text
    if entry.title_is_auto:
        entry.title = title
    entry.updated_at = datetime.utcnow()
    session.add(entry)


def _study_log_topic(session: Session, entry: StudyLogEntry, child: ChildProfile) -> tuple[ProgrammingTopic, ProgrammingSubject] | None:
    if entry.source != study_log_service.SOURCE_TOPIC or entry.source_id is None:
        return None
    topic = session.get(ProgrammingTopic, entry.source_id)
    if topic is None:
        return None
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        return None
    return topic, subject


def _study_log_lesson(session: Session, entry: StudyLogEntry) -> Lesson | None:
    if entry.source != study_log_service.SOURCE_LESSON or entry.source_id is None:
        return None
    return session.get(Lesson, entry.source_id)


def _study_log_material(session: Session, entry: StudyLogEntry, child: ChildProfile) -> str:
    """What the sheet is written from: the learner's text, else the topic's or lesson's own content."""

    text = (entry.content or "").strip()
    if text:
        return text
    found = _study_log_topic(session, entry, child)
    if found is not None:
        return build_summary_digest([found[0]])
    lesson = _study_log_lesson(session, entry)
    if lesson is not None:
        return study_log_service.lesson_material(
            title=lesson.title,
            theme=lesson.theme,
            objective=lesson.objective,
            items=[
                (item.word_en, item.word_pt, item.example_sentence_en, item.example_sentence_pt)
                for item in get_lesson_items(session=session, lesson_id=lesson.id or 0)
            ],
        )
    return ""


def _study_log_open_href(session: Session, entry: StudyLogEntry, child: ChildProfile) -> str | None:
    found = _study_log_topic(session, entry, child)
    if found is not None:
        topic, subject = found
        params = {"tab": curriculum_study_tab(subject), "subject_id": subject.id, "topic_id": topic.id}
        if subject_track(subject) == GENERAL_TRACK and subject.discipline_id:
            params["discipline_id"] = subject.discipline_id
        return f"/study?{urlencode(params)}"
    lesson = _study_log_lesson(session, entry)
    if lesson is not None:
        return f"/lesson?{urlencode({'lessonId': lesson.id})}"
    return None


def _study_log_list_item(entry: StudyLogEntry) -> StudyLogEntryListItemSchema:
    return StudyLogEntryListItemSchema(
        id=entry.id or 0,
        studied_on=entry.studied_on,
        title=entry.title,
        title_is_auto=entry.title_is_auto,
        discipline=entry.discipline,
        subject=entry.subject,
        subject_id=entry.subject_id,
        subject_is_auto=entry.subject_is_auto,
        source=entry.source,
        source_id=entry.source_id,
        source_filename=entry.source_filename,
        duration_minutes=entry.duration_minutes,
        has_content=bool((entry.content or "").strip()),
        has_summary=bool((entry.summary or "").strip()),
        last_reviewed_at=entry.last_reviewed_at,
        review_count=entry.review_count or 0,
        last_review_score=entry.last_review_score,
        created_at=entry.created_at,
        updated_at=entry.updated_at,
    )


def _study_log_entry_schema(session: Session, entry: StudyLogEntry, child: ChildProfile) -> StudyLogEntrySchema:
    return StudyLogEntrySchema(
        **_study_log_list_item(entry).model_dump(),
        content=entry.content,
        summary=entry.summary,
        summary_updated_at=entry.summary_updated_at,
        open_href=_study_log_open_href(session, entry, child),
        can_summarize=bool(_study_log_material(session, entry, child)),
    )


def _study_log_date(value: date | None) -> date:
    today = activity_today()
    if value is None:
        return today
    if value > today:
        raise HTTPException(status_code=422, detail="A data do estudo não pode estar no futuro.")
    return value


@app.get("/api/study-log/options", response_model=StudyLogOptionsSchema)
def get_study_log_options(request: Request, session: Session = Depends(get_session)) -> StudyLogOptionsSchema:
    """The disciplines the form offers, each with its subjects.

    The ones already used in the log come first, most recent first, so the usual
    choice is at the top; then programming, the "Outras disciplinas" and the
    language, for the first entry in each.
    """

    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    groups: dict[str, dict] = {}

    def add(name: str, kind: str, subjects: list[study_log_service.SubjectOption]) -> None:
        label = study_log_service.clean_label(name, study_log_service.MAX_DISCIPLINE_CHARS)
        key = study_log_service.name_key(label)
        if not key:
            return
        group = groups.setdefault(key, {"name": label, "kind": kind, "subjects": []})
        if group["kind"] == "log" and kind != "log":
            group["kind"] = kind
        group["subjects"].extend(subjects)

    for discipline, subject in session.exec(
        select(StudyLogEntry.discipline, StudyLogEntry.subject)
        .where(StudyLogEntry.child_id == child.id)
        .order_by(StudyLogEntry.studied_on.desc(), StudyLogEntry.id.desc())
    ).all():
        add(discipline, "log", [study_log_service.SubjectOption(name=subject)] if subject else [])

    if _account_module_enabled(request, session, "coding"):
        add(
            study_log_service.programming_label(child.base_language),
            "programming",
            [
                study_log_service.SubjectOption(name=name, subject_id=subject_id)
                for subject_id, name in session.exec(
                    select(ProgrammingSubject.id, ProgrammingSubject.name).where(
                        ProgrammingSubject.child_id == child.id,
                        ProgrammingSubject.track == PROGRAMMING_TRACK,
                    )
                ).all()
            ],
        )
    if _account_module_enabled(request, session, "diverse"):
        general_subjects: dict[int, list[study_log_service.SubjectOption]] = {}
        for subject_id, name, discipline_id in session.exec(
            select(ProgrammingSubject.id, ProgrammingSubject.name, ProgrammingSubject.discipline_id).where(
                ProgrammingSubject.child_id == child.id,
                ProgrammingSubject.track == GENERAL_TRACK,
            )
        ).all():
            if discipline_id:
                general_subjects.setdefault(discipline_id, []).append(
                    study_log_service.SubjectOption(name=name, subject_id=subject_id)
                )
        for discipline in session.exec(
            select(StudyDiscipline)
            .where(StudyDiscipline.child_id == child.id)
            .order_by(func.lower(StudyDiscipline.name), StudyDiscipline.id)
        ).all():
            add(discipline.name, "discipline", general_subjects.get(discipline.id or 0, []))
    add(study_log_service.language_label(child.target_language, child.base_language), "language", [])

    ai_config, _ = plan_ai_config(user_session, session)
    return StudyLogOptionsSchema(
        disciplines=[
            StudyLogDisciplineOptionSchema(
                name=group["name"],
                kind=group["kind"],
                subjects=[
                    StudyLogSubjectOptionSchema(name=option.name, subject_id=option.subject_id)
                    for option in study_log_service.merge_subject_options(group["subjects"])
                ],
            )
            for group in groups.values()
        ],
        ai_available=ai_config is not None,
    )


@app.get("/api/study-log", response_model=list[StudyLogEntryListItemSchema])
def list_study_log(
    request: Request,
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    session: Session = Depends(get_session),
) -> list[StudyLogEntryListItemSchema]:
    """Every entry, newest first, without the long texts — those come one entry at a time."""

    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    query = select(
        StudyLogEntry.id,
        StudyLogEntry.studied_on,
        StudyLogEntry.title,
        StudyLogEntry.title_is_auto,
        StudyLogEntry.discipline,
        StudyLogEntry.subject,
        StudyLogEntry.subject_id,
        StudyLogEntry.subject_is_auto,
        StudyLogEntry.source,
        StudyLogEntry.source_id,
        StudyLogEntry.source_filename,
        StudyLogEntry.duration_minutes,
        (func.coalesce(func.length(StudyLogEntry.content), 0) > 0).label("has_content"),
        (func.coalesce(func.length(StudyLogEntry.summary), 0) > 0).label("has_summary"),
        StudyLogEntry.last_reviewed_at,
        StudyLogEntry.review_count,
        StudyLogEntry.last_review_score,
        StudyLogEntry.created_at,
        StudyLogEntry.updated_at,
    ).where(StudyLogEntry.child_id == child.id)
    if start is not None:
        query = query.where(StudyLogEntry.studied_on >= start)
    if end is not None:
        query = query.where(StudyLogEntry.studied_on <= end)
    rows = session.exec(
        query.order_by(StudyLogEntry.studied_on.desc(), StudyLogEntry.created_at.desc(), StudyLogEntry.id.desc())
    ).all()
    return [
        StudyLogEntryListItemSchema(
            id=row.id,
            studied_on=row.studied_on,
            title=row.title,
            title_is_auto=bool(row.title_is_auto),
            discipline=row.discipline,
            subject=row.subject,
            subject_id=row.subject_id,
            subject_is_auto=bool(row.subject_is_auto),
            source=row.source,
            source_id=row.source_id,
            source_filename=row.source_filename,
            duration_minutes=row.duration_minutes,
            has_content=bool(row.has_content),
            has_summary=bool(row.has_summary),
            last_reviewed_at=row.last_reviewed_at,
            review_count=row.review_count or 0,
            last_review_score=row.last_review_score,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )
        for row in rows
    ]


def _child_log_entries(session: Session, child: ChildProfile) -> list[StudyLogEntry]:
    return list(
        session.exec(
            select(StudyLogEntry)
            .where(StudyLogEntry.child_id == child.id)
            .order_by(StudyLogEntry.studied_on.desc(), StudyLogEntry.id.desc())
        ).all()
    )


def _entries_in(entries: list[StudyLogEntry], discipline: str, subject: str | None = None) -> list[StudyLogEntry]:
    """The entries of one discipline, and of one of its subjects when given ("" = no subject)."""

    discipline_key = study_log_service.name_key(discipline)
    subject_key = None if subject is None else study_log_service.name_key(subject)
    return [
        entry
        for entry in entries
        if study_log_service.name_key(entry.discipline) == discipline_key
        and (subject_key is None or study_log_service.name_key(entry.subject or "") == subject_key)
    ]


@app.get("/api/study-log/search", response_model=list[StudyLogSearchResultSchema])
def search_study_log(
    request: Request,
    q: str = Query(default="", max_length=200),
    session: Session = Depends(get_session),
) -> list[StudyLogSearchResultSchema]:
    """Entries whose title, discipline, subject, text or sheet hold every word searched.

    Accents and case do not matter. Each result carries the stretch of text
    around the first word found, so the list can show why it matched.
    """

    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    words = study_log_service.search_words(q)
    if not words:
        return []
    results: list[StudyLogSearchResultSchema] = []
    rows = session.exec(
        select(
            StudyLogEntry.id,
            StudyLogEntry.title,
            StudyLogEntry.discipline,
            StudyLogEntry.subject,
            StudyLogEntry.content,
            StudyLogEntry.summary,
        )
        .where(StudyLogEntry.child_id == child.id)
        .order_by(StudyLogEntry.studied_on.desc(), StudyLogEntry.id.desc())
    ).all()
    for row in rows:
        if not study_log_service.matches_search(
            (row.title, row.discipline, row.subject, row.content, row.summary), words
        ):
            continue
        snippet, field = None, "title"
        for field_name, value in (("content", row.content), ("summary", row.summary)):
            found = study_log_service.search_snippet(value, words)
            if found:
                snippet, field = found, field_name
                break
        results.append(StudyLogSearchResultSchema(id=row.id, snippet=snippet, field=field))
        if len(results) >= study_log_service.MAX_SEARCH_RESULTS:
            break
    return results


@app.post("/api/study-log/disciplines/rename", response_model=StudyLogRenameResultSchema)
def rename_study_log_discipline(
    payload: StudyLogRenameDisciplineSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyLogRenameResultSchema:
    """Rename a discipline of the log; a name already in use merges the two groups.

    Only the log changes: a discipline of "Outras disciplinas" keeps its own
    name there. The subjects are linked again to the curriculum of the new name.
    """

    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    target = study_log_service.clean_label(payload.to_name, study_log_service.MAX_DISCIPLINE_CHARS)
    if not target:
        raise HTTPException(status_code=422, detail="Escolha o novo nome da disciplina.")
    entries = _entries_in(_child_log_entries(session, child), payload.from_name)
    if not entries:
        raise HTTPException(status_code=404, detail="Disciplina não encontrada no Controle de estudos.")
    # A new spelling of the same name is taken as typed; any other name reuses
    # the spelling already in use for it, which is what merging two groups means.
    same_name = study_log_service.name_key(target) == study_log_service.name_key(payload.from_name)
    label = target if same_name else study_log_discipline_label(session, child, target)
    options = study_log_subject_options(session, request, child, label)
    now = datetime.utcnow()
    for entry in entries:
        entry.discipline = label
        if entry.subject:
            match = study_log_service.match_subject(entry.subject, options)
            entry.subject = match.name if match else entry.subject
            entry.subject_id = match.subject_id if match else None
        entry.updated_at = now
        session.add(entry)
    session.flush()
    for entry in entries:
        sync_study_log_activity(session, entry, child)
    objective_analysis_service.rename_log_scopes(
        session, child, {module: _account_module_enabled(request, session, module) for module in ("coding", "diverse")},
        old_discipline=payload.from_name, new_discipline=label,
    )
    session.commit()
    return StudyLogRenameResultSchema(updated=len(entries), name=label)


@app.post("/api/study-log/subjects/rename", response_model=StudyLogRenameResultSchema)
def rename_study_log_subject(
    payload: StudyLogRenameSubjectSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyLogRenameResultSchema:
    """Rename a subject inside a discipline, merge it into another one, or file
    the entries still without a subject under one. The choice becomes the learner's."""

    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    entries = _entries_in(_child_log_entries(session, child), payload.discipline, payload.from_name)
    if not entries:
        raise HTTPException(status_code=404, detail="Matéria não encontrada no Controle de estudos.")
    target = study_log_service.clean_label(payload.to_name, study_log_service.MAX_SUBJECT_CHARS)
    label: str | None = None
    subject_id: int | None = None
    if target:
        options = study_log_subject_options(session, request, child, entries[0].discipline)
        match = study_log_service.match_subject(target, options)
        same_name = study_log_service.name_key(target) == study_log_service.name_key(payload.from_name)
        label = target if (same_name or match is None) else match.name
        subject_id = match.subject_id if match else None
    now = datetime.utcnow()
    for entry in entries:
        entry.subject, entry.subject_id, entry.subject_is_auto = label, subject_id, False
        entry.updated_at = now
        session.add(entry)
    session.flush()
    for entry in entries:
        sync_study_log_activity(session, entry, child)
    objective_analysis_service.rename_log_scopes(
        session, child, {module: _account_module_enabled(request, session, module) for module in ("coding", "diverse")},
        old_discipline=payload.discipline, old_subject=payload.from_name, new_subject=label, subject_rename=True,
    )
    session.commit()
    return StudyLogRenameResultSchema(updated=len(entries), name=label)


@app.get("/api/study-log/notebook", response_model=StudyLogNotebookSchema)
def get_study_log_notebook(
    request: Request,
    discipline: str = Query(min_length=1, max_length=100),
    subject: str | None = Query(default=None, max_length=100),
    session: Session = Depends(get_session),
) -> StudyLogNotebookSchema:
    """The sheets of a discipline, or of one of its subjects, joined for reading.

    Nothing is generated here: entries still without a sheet come back in
    `pending`, so the caller writes exactly those, one at a time.
    """

    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    entries = _entries_in(_child_log_entries(session, child), discipline, subject)
    if not entries:
        raise HTTPException(status_code=404, detail="Nada registrado aqui ainda.")
    # The entries come newest first, so the labels take the spelling in use now.
    discipline_label = entries[0].discipline
    subject_label = next((entry.subject for entry in entries if entry.subject), None) if subject else None
    ordered = sorted(
        entries,
        key=lambda entry: (entry.subject is None, (entry.subject or "").casefold(), entry.studied_on, entry.id or 0),
    )
    content = study_log_service.build_notebook(
        discipline=discipline_label,
        subject=subject_label,
        entries=[
            study_log_service.NotebookEntry(
                title=entry.title,
                subject=entry.subject,
                studied_on=entry.studied_on,
                duration_minutes=entry.duration_minutes,
                summary=entry.summary,
            )
            for entry in ordered
        ],
        base_language=child.base_language,
    )
    pending = [
        StudyLogPendingSheetSchema(
            id=entry.id or 0,
            title=entry.title,
            can_summarize=bool(_study_log_material(session, entry, child)),
        )
        for entry in ordered
        if not (entry.summary or "").strip()
    ]
    return StudyLogNotebookSchema(
        title=content.splitlines()[0].lstrip("#").strip(),
        discipline=discipline_label,
        subject=subject_label,
        content=content,
        entry_count=len(entries),
        summarized_count=len(entries) - len(pending),
        pending=pending,
    )


@app.get("/api/study-log/review", response_model=list[StudyLogReviewItemSchema])
def get_study_log_review(
    request: Request,
    discipline: str | None = Query(default=None, max_length=100),
    subject: str | None = Query(default=None, max_length=100),
    entry_id: int | None = Query(default=None),
    limit: int = Query(default=5, ge=1, le=20),
    session: Session = Depends(get_session),
) -> list[StudyLogReviewItemSchema]:
    """A review session: the questions of the sheets that went longest without one.

    Entries never reviewed come first, then the oldest reviews, older studies
    before newer ones. A sheet without questions in the expected format is
    skipped rather than shown with nothing to answer.
    """

    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    entries = [entry for entry in _child_log_entries(session, child) if (entry.summary or "").strip()]
    if entry_id is not None:
        entries = [entry for entry in entries if entry.id == entry_id]
    elif discipline:
        entries = _entries_in(entries, discipline, subject)
    entries.sort(
        key=lambda entry: (
            entry.last_reviewed_at is not None,
            entry.last_reviewed_at or datetime.min,
            entry.studied_on,
            entry.id or 0,
        )
    )
    session_items: list[StudyLogReviewItemSchema] = []
    question_total = 0
    for entry in entries:
        questions = study_log_service.extract_review_questions(entry.summary)
        if not questions:
            continue
        session_items.append(
            StudyLogReviewItemSchema(
                id=entry.id or 0,
                title=entry.title,
                discipline=entry.discipline,
                subject=entry.subject,
                studied_on=entry.studied_on,
                last_reviewed_at=entry.last_reviewed_at,
                review_count=entry.review_count or 0,
                last_review_score=entry.last_review_score,
                questions=[
                    StudyLogReviewQuestionSchema(question=item.question, answer=item.answer)
                    for item in questions
                ],
            )
        )
        question_total += len(questions)
        if len(session_items) >= limit or question_total >= study_log_service.MAX_REVIEW_QUESTIONS_PER_SESSION:
            break
    return session_items


def _study_log_period(start: date, end: date) -> None:
    if end < start:
        raise HTTPException(status_code=422, detail="O fim do período vem antes do começo.")
    if study_log_service.period_days(start, end) > study_log_service.MAX_ANALYSIS_DAYS:
        raise HTTPException(status_code=422, detail="Escolha um período de até um ano.")


def _study_log_period_data(
    session: Session, child: ChildProfile, start: date, end: date
) -> tuple[dict, list[study_log_service.PeriodEntry]]:
    """The numbers of a period, and its entries as the analysis reads them."""

    previous_start, _ = study_log_service.previous_period(start, end)
    rows = session.exec(
        select(
            StudyLogEntry.studied_on,
            StudyLogEntry.title,
            StudyLogEntry.discipline,
            StudyLogEntry.subject,
            StudyLogEntry.duration_minutes,
            StudyLogEntry.summary,
            # The opening is enough for the line saying what an entry was about.
            func.substr(StudyLogEntry.content, 1, 2000).label("opening"),
            StudyLogEntry.last_review_score,
        )
        .where(
            StudyLogEntry.child_id == child.id,
            StudyLogEntry.studied_on >= previous_start,
            StudyLogEntry.studied_on <= end,
        )
        .order_by(StudyLogEntry.studied_on, StudyLogEntry.id)
    ).all()
    entries: list[study_log_service.PeriodEntry] = []
    previous: list[study_log_service.PeriodEntry] = []
    for row in rows:
        in_period = row.studied_on >= start
        item = study_log_service.PeriodEntry(
            studied_on=row.studied_on,
            title=row.title,
            discipline=row.discipline,
            subject=row.subject,
            duration_minutes=row.duration_minutes,
            has_summary=bool((row.summary or "").strip()),
            last_review_score=row.last_review_score,
            excerpt=study_log_service.entry_excerpt(row.summary, row.opening) if in_period else None,
        )
        (entries if in_period else previous).append(item)
    reviews = []
    for activity_date, details in session.exec(
        select(DailyActivity.activity_date, DailyActivity.result_details).where(
            DailyActivity.child_id == child.id,
            DailyActivity.activity_type == STUDY_LOG_REVIEW_ACTIVITY_TYPE,
            DailyActivity.activity_date >= start,
            DailyActivity.activity_date <= end,
        )
    ).all():
        details = details if isinstance(details, dict) else {}
        reviews.append(
            study_log_service.PeriodReview(
                reviewed_on=activity_date,
                known=to_nonnegative_int(details.get("known")),
                total=to_nonnegative_int(details.get("total")),
            )
        )
    stats = study_log_service.period_stats(start=start, end=end, entries=entries, previous=previous, reviews=reviews)
    return stats, entries


def _study_log_analysis_for_child(session: Session, analysis_id: int, child: ChildProfile) -> StudyLogAnalysis:
    analysis = session.get(StudyLogAnalysis, analysis_id)
    if analysis is None or analysis.child_id != child.id:
        raise HTTPException(status_code=404, detail="Análise não encontrada.")
    return analysis


def _study_log_analysis_schema(analysis: StudyLogAnalysis) -> StudyLogAnalysisSchema:
    stats = None
    if isinstance(analysis.stats, dict):
        try:
            stats = StudyLogPeriodStatsSchema.model_validate(analysis.stats)
        except ValueError:
            # Numbers stored in an older shape: the text still reads on its own.
            stats = None
    return StudyLogAnalysisSchema(
        id=analysis.id or 0,
        period_start=analysis.period_start,
        period_end=analysis.period_end,
        title=analysis.title,
        content=analysis.content,
        stats=stats,
        created_at=analysis.created_at,
        updated_at=analysis.updated_at,
    )


@app.get("/api/study-log/period", response_model=StudyLogPeriodStatsSchema)
def get_study_log_period(
    request: Request,
    start: date = Query(),
    end: date = Query(),
    session: Session = Depends(get_session),
) -> StudyLogPeriodStatsSchema:
    """The numbers of a period of the log: time, study days, disciplines, reviews.

    Nothing here calls the AI, so the page can show them for any period at once.
    """

    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    _study_log_period(start, end)
    stats, _ = _study_log_period_data(session, child, start, end)
    return StudyLogPeriodStatsSchema.model_validate(stats)


@app.get("/api/study-log/analyses", response_model=list[StudyLogAnalysisListItemSchema])
def list_study_log_analyses(
    request: Request, session: Session = Depends(get_session)
) -> list[StudyLogAnalysisListItemSchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    analyses = session.exec(
        select(StudyLogAnalysis)
        .where(StudyLogAnalysis.child_id == child.id)
        .order_by(StudyLogAnalysis.updated_at.desc(), StudyLogAnalysis.id.desc())
        .limit(study_log_service.MAX_ANALYSES_LISTED)
    ).all()
    return [
        StudyLogAnalysisListItemSchema(
            id=analysis.id or 0,
            period_start=analysis.period_start,
            period_end=analysis.period_end,
            title=analysis.title,
            created_at=analysis.created_at,
            updated_at=analysis.updated_at,
        )
        for analysis in analyses
    ]


@app.post("/api/study-log/analyses", response_model=StudyLogAnalysisSchema)
def create_study_log_analysis(
    payload: StudyLogAnalysisCreateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyLogAnalysisSchema:
    """The AI's analysis of a period: what was studied, the rhythm, what to review, what next.

    The numbers come from the app and go to the AI as facts; the analysis is
    stored with them. Analysing the same period again replaces the text.
    """

    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    start, end = payload.start, payload.end
    _study_log_period(start, end)
    stats, entries = _study_log_period_data(session, child, start, end)
    if not entries:
        raise HTTPException(status_code=422, detail="Nada registrado nesse período para analisar.")
    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.",
        )
    child_id = child.id or 0
    base_language = child.base_language
    system_text, prompt = study_log_service.build_analysis_prompts(
        stats=stats,
        entries=entries,
        base_language=base_language,
        age_group=child_age_group(child),
    )

    # Close the read transaction before the external provider call.
    session.rollback()
    try:
        raw_text = phrase_generation_service.generate_json_text(
            system_text=system_text,
            prompt=prompt,
            temperature=0.4,
            ai_config=ai_config,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    try:
        result = study_log_service.parse_analysis_response(raw_text)
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    now = datetime.utcnow()
    title = result.title or study_log_service.analysis_fallback_title(start, end, base_language)
    analysis = session.exec(
        select(StudyLogAnalysis).where(
            StudyLogAnalysis.child_id == child_id,
            StudyLogAnalysis.period_start == start,
            StudyLogAnalysis.period_end == end,
        )
    ).first()
    if analysis is None:
        analysis = StudyLogAnalysis(
            child_id=child_id,
            period_start=start,
            period_end=end,
            title=title,
            content=result.analysis,
            stats=stats,
            created_at=now,
            updated_at=now,
        )
    else:
        analysis.title, analysis.content, analysis.stats, analysis.updated_at = title, result.analysis, stats, now
    session.add(analysis)
    session.commit()
    session.refresh(analysis)
    return _study_log_analysis_schema(analysis)


@app.get("/api/study-log/analyses/{analysis_id}", response_model=StudyLogAnalysisSchema)
def get_study_log_analysis(
    analysis_id: int, request: Request, session: Session = Depends(get_session)
) -> StudyLogAnalysisSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    return _study_log_analysis_schema(_study_log_analysis_for_child(session, analysis_id, child))


@app.delete("/api/study-log/analyses/{analysis_id}", status_code=204)
def delete_study_log_analysis(analysis_id: int, request: Request, session: Session = Depends(get_session)) -> None:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    session.delete(_study_log_analysis_for_child(session, analysis_id, child))
    session.commit()


@app.get("/api/study-log/{entry_id}", response_model=StudyLogEntrySchema)
def get_study_log_entry(entry_id: int, request: Request, session: Session = Depends(get_session)) -> StudyLogEntrySchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    entry = _study_log_entry_for_child(session, entry_id, child)
    return _study_log_entry_schema(session, entry, child)


@app.post("/api/study-log", response_model=StudyLogEntrySchema, status_code=201)
def create_study_log_entry(
    payload: StudyLogEntryCreateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyLogEntrySchema:
    """Save what the learner studied. The sheet is asked for separately, so a
    provider that fails or is slow never costs the learner what they typed."""

    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    discipline = study_log_service.clean_label(payload.discipline, study_log_service.MAX_DISCIPLINE_CHARS)
    if not discipline:
        raise HTTPException(status_code=422, detail="Escolha a disciplina do que você estudou.")
    content = _study_log_text(payload.content)
    if not content and not payload.duration_minutes:
        raise HTTPException(status_code=422, detail="Cole o que estudou ou informe quanto tempo estudou.")
    studied_on = _study_log_date(payload.studied_on)
    discipline = study_log_discipline_label(session, child, discipline)
    subject, subject_id = resolve_study_log_subject(session, request, child, discipline, payload.subject)
    title = study_log_service.clean_label(payload.title, study_log_service.MAX_TITLE_CHARS)
    filename = study_log_service.clean_label(payload.source_filename, study_log_service.MAX_FILENAME_CHARS)
    now = datetime.utcnow()
    entry = StudyLogEntry(
        child_id=child.id or 0,
        studied_on=studied_on,
        title=title or study_log_service.provisional_title(content, discipline, base_language=child.base_language),
        title_is_auto=not title,
        discipline=discipline,
        subject=subject,
        subject_id=subject_id,
        subject_is_auto=False,
        content=content or None,
        source=study_log_service.SOURCE_FILE if filename else study_log_service.SOURCE_MANUAL,
        source_filename=filename or None,
        duration_minutes=payload.duration_minutes,
        created_at=now,
        updated_at=now,
    )
    session.add(entry)
    session.flush()
    sync_study_log_activity(session, entry, child)
    session.commit()
    session.refresh(entry)
    return _study_log_entry_schema(session, entry, child)


@app.put("/api/study-log/{entry_id}", response_model=StudyLogEntrySchema)
def update_study_log_entry(
    entry_id: int,
    payload: StudyLogEntryUpdateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyLogEntrySchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    entry = _study_log_entry_for_child(session, entry_id, child)

    if payload.discipline is not None:
        discipline = study_log_service.clean_label(payload.discipline, study_log_service.MAX_DISCIPLINE_CHARS)
        if not discipline:
            raise HTTPException(status_code=422, detail="Escolha a disciplina do que você estudou.")
        discipline = study_log_discipline_label(session, child, discipline)
        if study_log_service.name_key(discipline) != study_log_service.name_key(entry.discipline):
            if payload.subject is None and entry.subject_is_auto:
                # The AI's pick belonged to the old discipline; the next sheet picks again.
                entry.subject, entry.subject_id, entry.subject_is_auto = None, None, False
            elif payload.subject is None and entry.subject:
                entry.subject, entry.subject_id = resolve_study_log_subject(
                    session, request, child, discipline, entry.subject
                )
        entry.discipline = discipline
    if payload.subject is not None:
        subject, subject_id = resolve_study_log_subject(session, request, child, entry.discipline, payload.subject)
        # A subject the learner picked is theirs; clearing the field hands the choice back to the AI.
        entry.subject, entry.subject_id, entry.subject_is_auto = subject, subject_id, False
    if payload.content is not None:
        entry.content = _study_log_text(payload.content) or None
    if payload.duration_minutes is not None:
        entry.duration_minutes = payload.duration_minutes or None
    if (
        entry.source in study_log_service.LEARNER_SOURCES
        and not (entry.content or "").strip()
        and not entry.duration_minutes
    ):
        raise HTTPException(status_code=422, detail="Cole o que estudou ou informe quanto tempo estudou.")
    if payload.title is not None:
        title = study_log_service.clean_label(payload.title, study_log_service.MAX_TITLE_CHARS)
        entry.title = title or study_log_service.provisional_title(
            entry.content, entry.discipline, base_language=child.base_language
        )
        entry.title_is_auto = not title
    if payload.studied_on is not None:
        entry.studied_on = _study_log_date(payload.studied_on)
    now = datetime.utcnow()
    if payload.summary is not None:
        entry.summary = payload.summary.strip() or None
        entry.summary_updated_at = now
    entry.updated_at = now
    session.add(entry)
    sync_study_log_activity(session, entry, child)
    session.commit()
    session.refresh(entry)
    return _study_log_entry_schema(session, entry, child)


@app.delete("/api/study-log/{entry_id}", status_code=204)
def delete_study_log_entry(entry_id: int, request: Request, session: Session = Depends(get_session)) -> None:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    entry = _study_log_entry_for_child(session, entry_id, child)
    _delete_study_log_entry(session, entry)
    session.commit()


@app.post("/api/study-log/{entry_id}/summary", response_model=StudyLogEntrySchema)
def summarize_study_log_entry(
    entry_id: int,
    request: Request,
    regenerate: bool = False,
    session: Session = Depends(get_session),
) -> StudyLogEntrySchema:
    """Write the entry's sheet, and its title and subject where nobody chose them.

    A stored sheet is returned as it is unless a new one is asked for, so opening
    an entry never costs a call and an edited sheet is never overwritten.
    """

    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    entry = _study_log_entry_for_child(session, entry_id, child)
    if (entry.summary or "").strip() and not regenerate:
        return _study_log_entry_schema(session, entry, child)

    material = _study_log_material(session, entry, child)
    if not material:
        raise HTTPException(
            status_code=422,
            detail="Este registro não tem texto para resumir. Cole o que estudou para gerar a ficha.",
        )
    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.",
        )
    choose_subject = not entry.subject or entry.subject_is_auto
    options = study_log_subject_options(session, request, child, entry.discipline) if choose_subject else []
    system_text, prompt = study_log_service.build_sheet_prompts(
        discipline=entry.discipline,
        subject=entry.subject,
        choose_subject=choose_subject,
        subject_options=options,
        title=entry.title,
        title_is_auto=entry.title_is_auto,
        material=material,
        base_language=child.base_language,
        age_group=child_age_group(child),
    )

    # Close the read transaction before the external provider call.
    session.rollback()
    try:
        raw_text = phrase_generation_service.generate_json_text(
            system_text=system_text,
            prompt=prompt,
            # Low: the sheet should recall the material, not improvise around it.
            temperature=0.3,
            ai_config=ai_config,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    try:
        sheet = study_log_service.parse_sheet_response(raw_text)
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    entry = _study_log_entry_for_child(session, entry_id, child)
    now = datetime.utcnow()
    entry.summary = sheet.summary
    entry.summary_updated_at = now
    if entry.title_is_auto and sheet.title:
        entry.title = sheet.title
    if (not entry.subject or entry.subject_is_auto) and sheet.subject:
        match = study_log_service.match_subject(sheet.subject, options)
        entry.subject = match.name if match else sheet.subject
        entry.subject_id = match.subject_id if match else None
        entry.subject_is_auto = True
    entry.updated_at = now
    session.add(entry)
    sync_study_log_activity(session, entry, child)
    session.commit()
    session.refresh(entry)
    return _study_log_entry_schema(session, entry, child)


@app.post("/api/study-log/{entry_id}/review", response_model=StudyLogEntrySchema)
def record_study_log_review(
    entry_id: int,
    payload: StudyLogReviewResultSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyLogEntrySchema:
    """Record one review of an entry's sheet: when, and how much the learner knew.

    Each review is a study event of its own, so it reaches the activity log as a
    review, advances the objective area of the discipline and counts its
    questions in the dashboard.
    """

    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    entry = _study_log_entry_for_child(session, entry_id, child)
    if payload.known > payload.total:
        raise HTTPException(status_code=422, detail="Não dá para saber mais perguntas do que as revisadas.")
    score = round(100 * payload.known / payload.total)
    entry.last_reviewed_at = datetime.utcnow()
    entry.review_count = (entry.review_count or 0) + 1
    entry.last_review_score = score
    session.add(entry)
    add_daily_activity(
        session,
        child_id=child.id or 0,
        activity_type=STUDY_LOG_REVIEW_ACTIVITY_TYPE,
        activity_title=f"Revisão: {entry.title}",
        activity_id=entry.id,
        result_score=float(score),
        result_details={
            "entry_id": entry.id,
            "discipline": entry.discipline,
            "subject": entry.subject,
            "area": study_log_service.objective_area_for(entry.discipline, target_language=child.target_language),
            "known": payload.known,
            "total": payload.total,
            # Read by build_activity_metrics, like every other study event's.
            "subject_name": entry.subject or entry.discipline,
            "topic_name": entry.title,
        },
    )
    session.commit()
    session.refresh(entry)
    return _study_log_entry_schema(session, entry, child)


# ── Study session: one queue, built once, resumable ───────────────────────────
# The child used to choose what to study on three screens before answering
# anything. A session is that choice made once: the queue is assembled, stored,
# and handed back from the stored position, which is what "continuar de onde
# parou" needs in order to be true rather than decorative.

# The subject name English question banks are stored under. It has to match
# what apps/web/.../EnglishQuestionsSection.tsx sends, or one lesson ends up
# with two separate banks that never see each other.
ENGLISH_QUESTION_SUBJECT = "Inglês"

STUDY_SESSION_ACTIVE = "active"
STUDY_SESSION_COMPLETED = "completed"
# Below this, a lesson is treated as having no question bank of its own and the
# free, lesson-derived one is seeded. Above it, whatever exists is enough.
MIN_LESSON_QUESTIONS_PER_LESSON = 5
OFFLINE_DISTRACTOR_ITEM_LIMIT = 60


def get_active_study_session(session: Session, child_id: int) -> StudySession | None:
    return session.exec(
        select(StudySession)
        .where(
            StudySession.child_id == child_id,
            StudySession.status == STUDY_SESSION_ACTIVE,
        )
        .order_by(StudySession.id.desc())
    ).first()


def study_session_items(record: StudySession) -> list[dict]:
    """The stored queue, or nothing at all if it cannot be read back.

    The cards are JSON written by a past release, so a card shape that no longer
    validates is a real possibility. Dropping only the bad ones would shift every
    index after it and land the child on a different card than the one they
    stopped at, so an unreadable queue is discarded whole: `start` then completes
    the session and builds a fresh one in the same request.
    """

    items = record.items if isinstance(record.items, list) else []
    readable: list[dict] = []
    for item in items:
        if not isinstance(item, dict):
            return []
        try:
            StudyQueueItemSchema.model_validate(item)
        except ValidationError:
            logger.warning(
                "Study session %s holds a card this version cannot read; rebuilding it",
                record.id,
            )
            return []
        readable.append(item)
    return readable


def build_study_session_schema(record: StudySession) -> StudySessionSchema:
    items = study_session_items(record)
    return StudySessionSchema(
        id=record.id or 0,
        status=record.status,
        session_date=record.session_date,
        position=max(0, min(record.position, len(items))),
        total=len(items),
        answered_count=record.answered_count,
        correct_count=record.correct_count,
        items=[StudyQueueItemSchema.model_validate(item) for item in items],
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def resolve_pending_lesson(session: Session, child: ChildProfile) -> tuple[Lesson | None, list[LessonItem]]:
    """The lesson still open for this child — never generating a new one.

    Opening a session must not call a provider. A queue that needs AI to start is
    exactly the friction this replaces, so an account with no lesson left simply
    gets a queue made of review and questions.
    """

    lesson = get_current_lesson(
        session=session,
        child_id=child.id or 0,
        child_level=child.current_level,
        target_language=child.target_language,
    )
    if lesson is None:
        return None, []
    return lesson, list(get_lesson_items(session=session, lesson_id=lesson.id or 0))


def collect_offline_distractor_items(
    session: Session,
    *,
    child: ChildProfile,
    exclude_lesson_id: int,
) -> list[LessonItem]:
    """Phrases from the child's other lessons, to use as plausible wrong answers."""

    lessons = list_accessible_lessons(
        session=session,
        child_id=child.id or 0,
        child_level=child.current_level,
        target_language=child.target_language,
    )
    lesson_ids = [lesson.id or 0 for lesson in lessons if (lesson.id or 0) != exclude_lesson_id]
    if not lesson_ids:
        return []
    return list(
        session.exec(
            select(LessonItem)
            .where(LessonItem.lesson_id.in_(lesson_ids))
            .order_by(LessonItem.id.desc())
            .limit(OFFLINE_DISTRACTOR_ITEM_LIMIT)
        ).all()
    )


def ensure_offline_lesson_questions(
    session: Session,
    *,
    child: ChildProfile,
    lesson: Lesson,
    items: list[LessonItem],
) -> int:
    """Give a lesson review questions without asking a provider for them.

    This is the floor, not a replacement: an account with AI keeps generating
    richer batches on top. What it guarantees is that no lesson is ever a dead
    end because the provider is down or the daily credit is spent.
    """

    child_id = child.id or 0
    lesson_id = lesson.id or 0
    if not items or not lesson_id:
        return 0

    existing = session.exec(
        select(LessonQuestion).where(
            LessonQuestion.child_id == child_id,
            LessonQuestion.lesson_id == lesson_id,
        )
    ).all()
    if len(existing) >= MIN_LESSON_QUESTIONS_PER_LESSON:
        return 0

    existing_keys = {question.front_key for question in existing}
    created = 0
    for question in build_offline_lesson_questions(
        items, base_language=child.base_language
    ):
        front_key = front_key_for(question.front)
        if front_key in existing_keys:
            continue
        existing_keys.add(front_key)
        session.add(
            LessonQuestion(
                child_id=child_id,
                lesson_id=lesson_id,
                target_language=lesson.target_language,
                question_type=question.question_type,
                front=question.front,
                front_key=front_key,
                back=question.back,
                supporting_example=question.supporting_example,
                front_translation=question.front_translation,
                supporting_example_translation=question.supporting_example_translation,
            )
        )
        created += 1

    if not created:
        return 0
    try:
        session.commit()
    except IntegrityError:
        # Another request seeded the same lesson first; its rows are as good.
        session.rollback()
        return 0
    return created


def ensure_offline_choice_questions(
    session: Session,
    *,
    child: ChildProfile,
    lesson: Lesson,
    items: list[LessonItem],
    subject_name: str,
    topic_key: str,
    topic_title: str,
) -> int:
    """Seed "modo questões" for one lesson from its own phrases. No AI, no credit."""

    child_id = child.id or 0
    if not items:
        return 0

    existing = session.exec(
        select(StudyQuestion).where(
            StudyQuestion.child_id == child_id,
            StudyQuestion.area == "english",
            StudyQuestion.subject_name == subject_name,
            StudyQuestion.topic_key == topic_key,
        )
    ).all()
    existing_keys = {question.question_key for question in existing}

    distractors = collect_offline_distractor_items(
        session, child=child, exclude_lesson_id=lesson.id or 0
    )
    now = datetime.utcnow()
    created = 0
    for question in build_offline_choice_questions(
        items,
        distractor_items=distractors,
        base_language=child.base_language,
        target_language=lesson.target_language,
    ):
        question_key = programming_question_key(question.question)
        if question_key in existing_keys:
            continue
        existing_keys.add(question_key)
        session.add(
            StudyQuestion(
                child_id=child_id,
                area="english",
                subject_name=subject_name,
                topic_key=topic_key,
                topic_title=topic_title,
                question=question.question,
                question_key=question_key,
                options=list(question.options),
                correct_option=question.correct_option,
                explanation=question.explanation,
                created_at=now,
            )
        )
        created += 1

    if not created:
        return 0
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return 0
    return created


def most_recent_completed_lesson(session: Session, child: ChildProfile) -> Lesson | None:
    """The last lesson this child finished, among the ones they may see."""

    accessible = {
        lesson.id or 0: lesson
        for lesson in list_accessible_lessons(
            session=session,
            child_id=child.id or 0,
            child_level=child.current_level,
            target_language=child.target_language,
        )
    }
    if not accessible:
        return None
    progress_rows = session.exec(
        select(ChildLessonProgress)
        .where(
            ChildLessonProgress.child_id == (child.id or 0),
            ChildLessonProgress.is_completed == True,  # noqa: E712 - SQL truth, not Python
        )
        .order_by(ChildLessonProgress.completed_at.desc(), ChildLessonProgress.id.desc())
    ).all()
    for row in progress_rows:
        lesson = accessible.get(row.lesson_id)
        if lesson is not None:
            return lesson
    return None


def seed_free_content_for_child(session: Session, *, child: ChildProfile) -> None:
    """Make sure there is something to answer, without getting ahead of the lesson.

    Questions are only ever derived from a lesson the child already finished.
    Asking about a phrase before it was taught is how review earns its
    reputation, so an account with nothing finished yet simply gets a queue made
    of today's lesson.
    """

    if count_pending_questions(session, child.id or 0) > 0:
        return
    lesson = most_recent_completed_lesson(session, child)
    if lesson is None:
        return
    items = list(get_lesson_items(session=session, lesson_id=lesson.id or 0))
    if not items:
        return
    ensure_offline_lesson_questions(session, child=child, lesson=lesson, items=items)
    ensure_offline_choice_questions(
        session,
        child=child,
        lesson=lesson,
        items=items,
        subject_name=ENGLISH_QUESTION_SUBJECT,
        topic_key=str(lesson.id or 0),
        topic_title=lesson.title,
    )


def get_study_resume(session: Session, child_id: int) -> StudyResume | None:
    """The child's single cross-device study bookmark, if one was stored."""

    return session.exec(
        select(StudyResume).where(StudyResume.child_id == child_id)
    ).first()


def _resume_result(
    *,
    kind: str,
    href: str,
    label: str,
    updated_at: datetime | None,
) -> StudyResumeSchema:
    return StudyResumeSchema(
        has_resume=True,
        kind=kind,
        href=href,
        label=" ".join(label.split())[:200],
        updated_at=updated_at,
    )


def _active_session_resume(session: Session, child_id: int) -> StudyResumeSchema:
    """Compatibility for accounts that opened a queue before bookmarks existed."""

    record = get_active_study_session(session, child_id)
    if record is None:
        return StudyResumeSchema()
    items = study_session_items(record)
    position = max(0, min(record.position, len(items)))
    if position >= len(items):
        return StudyResumeSchema()
    next_item = items[position]
    label = str(
        next_item.get("topic_title")
        or next_item.get("source_label")
        or "Sessão guiada"
    )
    return _resume_result(
        kind="guided_session",
        href="/session",
        label=label,
        updated_at=record.updated_at,
    )


def _context_int(context: dict, key: str) -> int | None:
    value = context.get(key)
    if isinstance(value, bool):
        return None
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None


def _coding_resume(
    session: Session,
    *,
    child_id: int,
    kind: str,
    context: dict,
    updated_at: datetime | None,
) -> tuple[StudyResumeSchema, str, dict]:
    subject_id = _context_int(context, "subject_id")
    subject = session.get(ProgrammingSubject, subject_id) if subject_id else None
    if subject is None or subject.child_id != child_id:
        subject = session.exec(
            select(ProgrammingSubject)
            .where(
                ProgrammingSubject.child_id == child_id,
                ProgrammingSubject.last_used_at.is_not(None),
            )
            .order_by(
                ProgrammingSubject.last_used_at.desc(),
                ProgrammingSubject.id.desc(),
            )
        ).first()
    if subject is None:
        return (
            _resume_result(
                kind="coding_subject",
                href="/study?tab=coding",
                label="Programação",
                updated_at=updated_at,
            ),
            "coding_subject",
            {},
        )

    mode = str(context.get("mode") or "reading")
    if mode not in {"reading", "flashcards", "questions"}:
        mode = "reading"
    base_pairs = [("tab", curriculum_study_tab(subject)), ("mode", mode), ("subject_id", subject.id or 0)]
    if subject.discipline_id:
        base_pairs.append(("discipline_id", subject.discipline_id))
    subject_context = {"subject_id": subject.id or 0, "mode": mode}

    if kind == "coding_flashcards" or mode == "flashcards":
        return (
            _resume_result(
                kind="coding_flashcards",
                href=f"/study?{urlencode(base_pairs)}",
                label=f"{subject.name} — Flashcards",
                updated_at=updated_at,
            ),
            "coding_flashcards",
            subject_context,
        )

    topic_id = _context_int(context, "topic_id")
    topic = session.get(ProgrammingTopic, topic_id) if topic_id else None
    if kind in {"coding_topic", "coding_questions"} and (
        topic is None or topic.subject_id != subject.id
    ):
        return (
            _resume_result(
                kind="coding_subject",
                href=f"/study?{urlencode(base_pairs)}",
                label=subject.name,
                updated_at=updated_at,
            ),
            "coding_subject",
            subject_context,
        )

    if topic is not None and kind in {"coding_topic", "coding_questions"}:
        resolved_kind = "coding_questions" if kind == "coding_questions" else "coding_topic"
        resolved_mode = "questions" if resolved_kind == "coding_questions" else "reading"
        pairs = [
            ("tab", curriculum_study_tab(subject)),
            ("mode", resolved_mode),
            ("subject_id", subject.id or 0),
            ("topic_id", topic.id or 0),
        ]
        if subject.discipline_id:
            pairs.append(("discipline_id", subject.discipline_id))
        resolved_context = {
            "subject_id": subject.id or 0,
            "topic_id": topic.id or 0,
            "mode": resolved_mode,
        }
        return (
            _resume_result(
                kind=resolved_kind,
                href=f"/study?{urlencode(pairs)}",
                label=f"{subject.name} — {topic.title}",
                updated_at=updated_at,
            ),
            resolved_kind,
            resolved_context,
        )

    return (
        _resume_result(
            kind="coding_subject",
            href=f"/study?{urlencode(base_pairs)}",
            label=subject.name,
            updated_at=updated_at,
        ),
        "coding_subject",
        subject_context,
    )


def _diverse_resume(
    session: Session,
    *,
    child_id: int,
    kind: str,
    context: dict,
    updated_at: datetime | None,
) -> tuple[StudyResumeSchema, str, dict]:
    raw_date = context.get("study_date")
    try:
        study_date = date.fromisoformat(str(raw_date))
    except (TypeError, ValueError):
        study_date = None
    record = (
        session.exec(
            select(DiverseDay).where(
                DiverseDay.child_id == child_id,
                DiverseDay.study_date == study_date,
            )
        ).first()
        if study_date is not None
        else None
    )
    subject_id = str(context.get("subject_id") or "")
    subjects = normalize_subjects(record.custom_subjects or []) if record else []
    subject = next(
        (item for item in subjects if str(item.get("id") or "") == subject_id),
        None,
    )
    if record is None or subject is None:
        return (
            _resume_result(
                kind="diverse_subject",
                href="/study?tab=diverse",
                label="Outras matérias",
                updated_at=updated_at,
            ),
            "diverse_subject",
            {},
        )

    pairs = [
        ("tab", "diverse"),
        ("date", study_date.isoformat()),
        ("subject_id", subject_id),
    ]
    subject_context = {"study_date": study_date.isoformat(), "subject_id": subject_id}
    subject_name = str(subject.get("name") or "Matéria")
    lesson_id = str(context.get("lesson_id") or "")
    lesson = next(
        (
            item
            for item in (subject.get("lessons") or [])
            if isinstance(item, dict) and str(item.get("id") or "") == lesson_id
        ),
        None,
    )
    if kind == "diverse_lesson" and lesson is not None:
        pairs.append(("lesson_id", lesson_id))
        lesson_context = {**subject_context, "lesson_id": lesson_id}
        return (
            _resume_result(
                kind="diverse_lesson",
                href=f"/study?{urlencode(pairs)}",
                label=f"{subject_name} — {str(lesson.get('title') or 'Lição')}",
                updated_at=updated_at,
            ),
            "diverse_lesson",
            lesson_context,
        )

    return (
        _resume_result(
            kind="diverse_subject",
            href=f"/study?{urlencode(pairs)}",
            label=subject_name,
            updated_at=updated_at,
        ),
        "diverse_subject",
        subject_context,
    )


def resolve_study_resume(
    session: Session,
    child: ChildProfile,
    record: StudyResume,
) -> tuple[StudyResumeSchema, str, dict]:
    """Resolve stored identifiers into an owned, canonical internal destination."""

    child_id = child.id or 0
    kind = record.kind
    context = record.context if isinstance(record.context, dict) else {}
    if kind == "guided_session":
        result = _active_session_resume(session, child_id)
        return result, kind, {}
    if kind == "language_review":
        return (
            _resume_result(
                kind=kind,
                href="/review",
                label="Revisão",
                updated_at=record.updated_at,
            ),
            kind,
            {},
        )
    if kind == "language_lesson":
        lesson_id = _context_int(context, "lesson_id")
        accessible = {
            item.id or 0: item
            for item in list_accessible_lessons(
                session=session,
                child_id=child_id,
                child_level=child.current_level,
                target_language=child.target_language,
            )
        }
        lesson = accessible.get(lesson_id or 0)
        if lesson is None:
            return (
                _resume_result(
                    kind=kind,
                    href="/lesson",
                    label="Lição de idioma",
                    updated_at=record.updated_at,
                ),
                kind,
                {},
            )
        return (
            _resume_result(
                kind=kind,
                href=f"/lesson?{urlencode([('lessonId', lesson.id or 0)])}",
                label=lesson.title,
                updated_at=record.updated_at,
            ),
            kind,
            {"lesson_id": lesson.id or 0},
        )
    if kind.startswith("coding_"):
        return _coding_resume(
            session,
            child_id=child_id,
            kind=kind,
            context=context,
            updated_at=record.updated_at,
        )
    if kind.startswith("diverse_"):
        return _diverse_resume(
            session,
            child_id=child_id,
            kind=kind,
            context=context,
            updated_at=record.updated_at,
        )
    return _active_session_resume(session, child_id), kind, {}


def _validated_resume_context(
    session: Session,
    *,
    child: ChildProfile,
    payload: StudyResumeUpdateSchema,
) -> dict:
    child_id = child.id or 0
    if payload.kind == "guided_session":
        active = _active_session_resume(session, child_id)
        if not active.has_resume:
            raise HTTPException(status_code=404, detail="Sessão de estudo não encontrada.")
        return {}
    if payload.kind == "language_review":
        return {}
    if payload.kind == "language_lesson":
        lesson_id = _context_int({"lesson_id": payload.lesson_id}, "lesson_id")
        accessible_ids = {
            item.id or 0
            for item in list_accessible_lessons(
                session=session,
                child_id=child_id,
                child_level=child.current_level,
                target_language=child.target_language,
            )
        }
        if lesson_id is None or lesson_id not in accessible_ids:
            raise HTTPException(status_code=404, detail="Lição não encontrada.")
        return {"lesson_id": lesson_id}
    if payload.kind.startswith("coding_"):
        subject_id = _context_int({"subject_id": payload.subject_id}, "subject_id")
        subject = session.get(ProgrammingSubject, subject_id) if subject_id else None
        if subject is None or subject.child_id != child_id:
            raise HTTPException(status_code=404, detail="Matéria não encontrada.")
        mode = payload.mode or (
            "flashcards"
            if payload.kind == "coding_flashcards"
            else "questions"
            if payload.kind == "coding_questions"
            else "reading"
        )
        context = {"subject_id": subject.id or 0, "mode": mode}
        if payload.kind in {"coding_topic", "coding_questions"}:
            topic_id = _context_int({"topic_id": payload.topic_id}, "topic_id")
            topic = session.get(ProgrammingTopic, topic_id) if topic_id else None
            if topic is None or topic.subject_id != subject.id:
                raise HTTPException(status_code=404, detail="Tópico não encontrado.")
            context["topic_id"] = topic.id or 0
        return context
    if payload.kind.startswith("diverse_"):
        if payload.study_date is None:
            raise HTTPException(status_code=404, detail="Dia de estudo não encontrado.")
        day = session.exec(
            select(DiverseDay).where(
                DiverseDay.child_id == child_id,
                DiverseDay.study_date == payload.study_date,
            )
        ).first()
        subject_id = str(payload.subject_id or "")
        subjects = normalize_subjects(day.custom_subjects or []) if day else []
        subject = next(
            (item for item in subjects if str(item.get("id") or "") == subject_id),
            None,
        )
        if subject is None:
            raise HTTPException(status_code=404, detail="Matéria não encontrada.")
        context = {
            "study_date": payload.study_date.isoformat(),
            "subject_id": subject_id,
        }
        if payload.kind == "diverse_lesson":
            lesson_id = str(payload.lesson_id or "")
            lesson = next(
                (
                    item
                    for item in (subject.get("lessons") or [])
                    if isinstance(item, dict) and str(item.get("id") or "") == lesson_id
                ),
                None,
            )
            if lesson is None:
                raise HTTPException(status_code=404, detail="Lição não encontrada.")
            context["lesson_id"] = lesson_id
        return context
    raise HTTPException(status_code=422, detail="Destino de estudo inválido.")


@app.get("/api/study/resume", response_model=StudyResumeSchema)
def read_study_resume(
    request: Request,
    session: Session = Depends(get_session),
    scope: Literal["curriculum"] | None = Query(default=None),
) -> StudyResumeSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    if scope == "curriculum":
        # Keep the last discipline available even after a language lesson or
        # guided session replaces the global bookmark. This lookup writes nothing.
        tracks = [track for track, module in (("programming", "coding"), ("general", "diverse"))
                  if _account_module_enabled(request, session, module)]
        subject = session.exec(
            select(ProgrammingSubject).where(
                ProgrammingSubject.child_id == child.id,
                ProgrammingSubject.track.in_(tracks),
                ProgrammingSubject.last_used_at.is_not(None),
            ).order_by(ProgrammingSubject.last_used_at.desc(), ProgrammingSubject.id.desc())
        ).first()
        if subject is None:
            return StudyResumeSchema()
        result, _, _ = _coding_resume(
            session, child_id=child.id or 0, kind="coding_subject",
            context={"subject_id": subject.id}, updated_at=subject.last_used_at,
        )
        return result
    record = get_study_resume(session, child.id or 0)
    if record is None:
        return _active_session_resume(session, child.id or 0)
    result, normalized_kind, normalized_context = resolve_study_resume(session, child, record)
    if record.kind != normalized_kind or record.context != normalized_context:
        record.kind = normalized_kind
        record.context = normalized_context
        session.add(record)
        session.commit()
    return result


@app.put("/api/study/resume", response_model=StudyResumeSchema)
def write_study_resume(
    payload: StudyResumeUpdateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyResumeSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    context = _validated_resume_context(session, child=child, payload=payload)
    record = get_study_resume(session, child_id)
    now = datetime.utcnow()
    if record is None:
        record = StudyResume(
            child_id=child_id,
            kind=payload.kind,
            context=context,
            updated_at=now,
        )
    else:
        record.kind = payload.kind
        record.context = context
        record.updated_at = now
    session.add(record)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        record = get_study_resume(session, child_id)
        if record is None:
            raise
        record.kind = payload.kind
        record.context = context
        record.updated_at = now
        session.add(record)
        session.commit()
    session.refresh(record)
    result, _, _ = resolve_study_resume(session, child, record)
    return result


@app.get("/api/study/session", response_model=StudySessionStateSchema)
def get_study_session_state(
    request: Request,
    session: Session = Depends(get_session),
) -> StudySessionStateSchema:
    """What the home screen needs to offer "continuar de onde parou" honestly.

    It never builds or changes anything: a button that quietly started a session
    just by rendering the page would take the decision away from the child.
    """

    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0

    lesson, _ = resolve_pending_lesson(session, child)
    counts = count_queue_sources(
        session,
        child_id=child_id,
        lesson_pending=lesson is not None,
        target_language=child.target_language,
    )
    state = StudySessionStateSchema(
        due_review=int(counts["due_review"]),
        pending_questions=int(counts["pending_questions"]),
        lesson_pending=bool(counts["lesson_pending"]),
    )

    record = get_active_study_session(session, child_id)
    if record is None:
        return state

    items = study_session_items(record)
    position = max(0, min(record.position, len(items)))
    remaining = len(items) - position
    next_item = items[position] if remaining > 0 else {}
    state.has_session = remaining > 0
    state.session_id = record.id
    state.position = position
    state.total = len(items)
    state.remaining = remaining
    state.answered_count = record.answered_count
    state.correct_count = record.correct_count
    state.session_date = record.session_date
    state.updated_at = record.updated_at
    state.next_label = " ".join(
        str(next_item.get("topic_title") or next_item.get("source_label") or "").split()
    )
    return state


@app.post("/api/study/session/start", response_model=StudySessionSchema)
def start_study_session(
    request: Request,
    restart: bool = Query(default=False, description="Discard the open session and build a new queue."),
    limit: int = Query(default=DEFAULT_QUEUE_LIMIT, ge=1, le=30),
    session: Session = Depends(get_session),
) -> StudySessionSchema:
    """Resume the open session, or assemble a new queue and store it."""

    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    now = datetime.utcnow()

    active = get_active_study_session(session, child_id)
    if active is not None:
        items = study_session_items(active)
        if not restart and active.position < len(items):
            return build_study_session_schema(active)
        active.status = STUDY_SESSION_COMPLETED
        active.completed_at = now
        active.updated_at = now
        session.add(active)
        session.commit()

    lesson, lesson_items = resolve_pending_lesson(session, child)
    seed_free_content_for_child(session, child=child)

    queue = build_study_queue(
        session,
        child_id=child_id,
        lesson_id=(lesson.id or 0) if lesson else None,
        lesson_title=lesson.title if lesson else "",
        lesson_items=lesson_items,
        limit=limit,
        target_language=child.target_language,
    )
    if not queue:
        # Nothing owed: say so instead of storing an empty session that would be
        # offered back forever as something to continue.
        return StudySessionSchema(id=0, status="empty", session_date=activity_today())

    record = StudySession(
        child_id=child_id,
        status=STUDY_SESSION_ACTIVE,
        session_date=activity_today(),
        items=queue,
        position=0,
        created_at=now,
        updated_at=now,
    )
    session.add(record)
    session.commit()
    session.refresh(record)
    return build_study_session_schema(record)


def get_owned_study_session(session: Session, *, session_id: int, child_id: int) -> StudySession:
    record = session.get(StudySession, session_id)
    if record is None or record.child_id != child_id:
        raise HTTPException(status_code=404, detail="Sessão de estudo não encontrada.")
    return record


@app.post("/api/study/session/{session_id}/progress", response_model=StudySessionSchema)
def save_study_session_progress(
    session_id: int,
    payload: StudySessionProgressSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudySessionSchema:
    """Move the bookmark. Forward only, so a stale client cannot rewind the child."""

    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    record = get_owned_study_session(session, session_id=session_id, child_id=child.id or 0)

    items = study_session_items(record)
    record.position = max(record.position, min(payload.position, len(items)))
    if payload.answered_count is not None:
        record.answered_count = max(record.answered_count, min(payload.answered_count, len(items)))
    if payload.correct_count is not None:
        record.correct_count = max(record.correct_count, min(payload.correct_count, record.answered_count))
    record.updated_at = datetime.utcnow()
    session.add(record)
    session.commit()
    session.refresh(record)
    return build_study_session_schema(record)


@app.post("/api/study/session/{session_id}/finish", response_model=StudySessionFinishResultSchema)
def finish_study_session(
    session_id: int,
    payload: StudySessionFinishSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudySessionFinishResultSchema:
    """Close the session and, with it, the day — without asking anybody to type."""

    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    record = get_owned_study_session(session, session_id=session_id, child_id=child_id)

    items = study_session_items(record)
    now = datetime.utcnow()
    if payload.answered_count is not None:
        record.answered_count = max(record.answered_count, min(payload.answered_count, len(items)))
    if payload.correct_count is not None:
        record.correct_count = max(record.correct_count, min(payload.correct_count, record.answered_count))
    record.position = len(items)
    record.status = STUDY_SESSION_COMPLETED
    record.completed_at = now
    record.updated_at = now
    session.add(record)

    study_date = activity_today()
    day_closed = False
    if record.answered_count > 0:
        day_record = get_study_day_record(session=session, child_id=child_id, target_date=study_date)
        if day_record is None:
            day_record = StudyDay(
                child_id=child_id,
                study_date=study_date,
                created_at=now,
                updated_at=now,
            )
        if day_record.auto_completed_at is None:
            day_record.auto_completed_at = now
        day_record.updated_at = now
        session.add(day_record)
        day_closed = True

    session.commit()
    return StudySessionFinishResultSchema(
        session_id=record.id or 0,
        answered_count=record.answered_count,
        correct_count=record.correct_count,
        day_closed=day_closed,
        study_date=study_date,
    )


# ── Guided first run ──────────────────────────────────────────────────────────
# Three steps: who is studying, which language, and a five-question placement so
# the first lesson lands at the right level instead of always at level 1.


@app.get("/api/onboarding/state", response_model=OnboardingStateSchema)
def get_onboarding_state(
    request: Request,
    session: Session = Depends(get_session),
) -> OnboardingStateSchema:
    session_record = require_parent_session(request, session)
    user = get_request_user(request=request, session=session)
    children = session.exec(
        select(ChildProfile)
        .where(ChildProfile.user_id == session_record.user_id)
        .order_by(ChildProfile.id)
    ).all()
    first = children[0] if children else None
    target_language = first.target_language if first else "English"
    return OnboardingStateSchema(
        completed=bool(user and user.onboarding_completed_at),
        child_count=len(children),
        child_name=first.name if first else "",
        birth_date=getattr(first, "birth_date", None) if first else None,
        target_language=target_language,
        base_language=first.base_language if first else "Portuguese",
        placement_available=bool(build_placement_questions(target_language)),
    )


@app.get("/api/onboarding/placement", response_model=list[PlacementQuestionSchema])
def get_onboarding_placement(
    request: Request,
    target_language: str = Query(default="English", max_length=40),
    session: Session = Depends(get_session),
) -> list[PlacementQuestionSchema]:
    """The placement test. Answered before the account has any content of its own."""

    require_parent_session(request, session)
    return [
        PlacementQuestionSchema(
            level=question.level,
            question=question.question,
            options=list(question.options),
            correct_option=question.correct_option,
        )
        for question in build_placement_questions(target_language)
    ]


@app.post("/api/onboarding/complete", response_model=OnboardingResultSchema)
def complete_onboarding(
    payload: CompleteOnboardingSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> OnboardingResultSchema:
    """Create (or adopt) the first child and start it at the placed level."""

    session_record = require_parent_session(request, session)
    user = get_request_user(request=request, session=session)
    user_id = session_record.user_id

    children = session.exec(
        select(ChildProfile)
        .where(ChildProfile.user_id == user_id)
        .order_by(ChildProfile.id)
    ).all()
    child = children[0] if children else None

    if child is None:
        entitlement = get_entitlement(session, user)
        if not entitlement.may_add_child():
            raise HTTPException(
                status_code=402,
                detail=upgrade_message(
                    entitlement.plan,
                    "children" if entitlement.is_entitled else "inactive",
                ),
            )
        child = ChildProfile(user_id=user_id)

    child.name = payload.child_name.strip()
    birth_date = validate_birth_date(payload.birth_date)
    child.age_group = resolve_age_group(birth_date, payload.age_group.strip())
    if birth_date is not None:
        child.birth_date = birth_date
    child.target_language = payload.target_language.strip() or "English"
    if payload.base_language:
        child.base_language = payload.base_language.strip()

    level = 1 if payload.skipped_placement else level_from_placement(payload.correct_levels)
    level = max(MIN_CHILD_LEVEL, min(level, MAX_CHILD_LEVEL))
    child.current_level = level
    # The automatic ladder counts questions answered, and a child who just
    # arrived has answered none — it would drag a placed level back to 1 on the
    # next read. So a placement above the floor is pinned, and the parents area
    # can hand it back to the automatic ladder whenever it stops being right.
    child.level_override = level if level > MIN_CHILD_LEVEL else None

    session.add(child)
    if user is not None:
        user.onboarding_completed_at = datetime.utcnow()
        session.add(user)
    session.commit()
    session.refresh(child)

    return OnboardingResultSchema(
        child_id=child.id or 0,
        child_name=child.name,
        level=child.current_level,
        level_pinned=child.level_override is not None,
        target_language=child.target_language,
        age_group=child_age_group(child),
        requires_adult_supervision=child_needs_supervision(child),
    )


_DEFAULT_CODING_SUBJECTS: dict[str, list[dict]] = {
    "react": [
        {"topic": "useState e useEffect", "done": False},
        {"topic": "Componentes e props", "done": False},
        {"topic": "Context API", "done": False},
    ],
    "leetcode": [
        {"topic": "Arrays e sliding window", "done": False},
        {"topic": "Strings e dois ponteiros", "done": False},
        {"topic": "Hash maps", "done": False},
    ],
    "typescript": [
        {"topic": "Types e interfaces", "done": False},
        {"topic": "Generics", "done": False},
        {"topic": "Utility types (Partial, Pick, Omit)", "done": False},
        {"topic": "Narrowing e uniões discriminadas", "done": False},
        {"topic": "Tipos avançados", "done": False},
        {"topic": "Async e tratamento de erros", "done": False},
        {"topic": "Node.js com TypeScript", "done": False},
        {"topic": "Event loop e streams", "done": False},
        {"topic": "API HTTP com Fastify", "done": False},
        {"topic": "Filas em Node.js", "done": False},
        {"topic": "BullMQ e Redis", "done": False},
        {"topic": "Filas avançadas", "done": False},
        {"topic": "Testes com node:test", "done": False},
        {"topic": "Projeto final: API + worker", "done": False},
    ],
    "nextjs": [
        {"topic": "App Router e layouts", "done": False},
        {"topic": "Server Components", "done": False},
        {"topic": "Route handlers e API", "done": False},
    ],
}

_RESTORED_CODING_SUBJECT_DESCRIPTION = "Migrada do modo coding antigo."
_STATIC_CODING_MODULE_BY_TOPIC: dict[tuple[str, str], str] = {
    ("react", "usestateeuseeffect"): "react-hooks",
    ("react", "componenteseprops"): "react-componentes",
    ("leetcode", "arrayseslidingwindow"): "leetcode-arrays-two-pointers",
    ("leetcode", "stringsedoisponteiros"): "leetcode-arrays-two-pointers",
    ("typescript", "typeseinterfaces"): "typescript-tipos-basicos",
    ("typescript", "generics"): "typescript-interfaces-e-tipos",
    ("typescript", "utilitytypespartialpickomit"): "typescript-interfaces-e-tipos",
    ("typescript", "narrowingeuniesdiscriminadas"): "typescript-narrowing-e-unioes",
    ("typescript", "tiposavanados"): "typescript-tipos-avancados",
    ("typescript", "asyncetratamentodeerros"): "typescript-async-e-erros",
    ("typescript", "nodejscomtypescript"): "typescript-node-com-typescript",
    ("typescript", "eventloopestreams"): "typescript-node-event-loop-e-streams",
    ("typescript", "apihttpcomfastify"): "typescript-node-api-http",
    ("typescript", "filasemnodejs"): "typescript-node-filas-fundamentos",
    ("typescript", "bullmqeredis"): "typescript-node-filas-bullmq",
    ("typescript", "filasavanadas"): "typescript-node-filas-avancadas",
    ("typescript", "testescomnodetest"): "typescript-node-testes",
    ("typescript", "projetofinalapiworker"): "typescript-node-projeto-final",
}
_ADMIN_LEARN_MODULE_CACHE: dict[str, Optional[dict]] = {}


def _coding_seed_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value or "").lower())


def _load_admin_learn_module(slug: str) -> Optional[dict]:
    if slug in _ADMIN_LEARN_MODULE_CACHE:
        return _ADMIN_LEARN_MODULE_CACHE[slug]
    learn_dir = CONTENT_DIR / "admin-learn"
    if not learn_dir.exists():
        _ADMIN_LEARN_MODULE_CACHE[slug] = None
        return None
    for module_file in learn_dir.glob("*/*.json"):
        try:
            data = json.loads(module_file.read_text(encoding="utf-8"))
        except Exception:
            continue
        if data.get("slug") == slug or module_file.stem == slug:
            _ADMIN_LEARN_MODULE_CACHE[slug] = data
            return data
    _ADMIN_LEARN_MODULE_CACHE[slug] = None
    return None


def _first_section_code_example(sections: list[dict]) -> Optional[str]:
    for section in sections:
        code_example = str(section.get("code_example") or "").strip()
        if code_example:
            return code_example[:3000]
    return None


def _flashcards_from_seed_content(content: dict) -> list[dict]:
    sections = [section for section in content.get("sections", []) if isinstance(section, dict)]
    code_example = _first_section_code_example(sections)
    flashcards: list[dict] = []
    for question in content.get("quiz", []):
        if not isinstance(question, dict):
            continue
        front = str(question.get("question") or "").strip()
        correct = str(question.get("correct_option") or "").strip()
        explanation = str(question.get("explanation") or "").strip()
        if not front or not correct:
            continue
        back = f"{correct}\n\n{explanation}".strip()
        flashcards.append({
            "front": front[:500],
            "back": back[:2000],
            "code_example": code_example,
        })
    if flashcards:
        return flashcards[:5]
    for section in sections[:5]:
        title = str(section.get("title") or "").strip()
        body = str(section.get("body") or "").strip()
        if title and body:
            flashcards.append({
                "front": title[:500],
                "back": body[:2000],
                "code_example": str(section.get("code_example") or "").strip()[:3000] or None,
            })
    return flashcards


def _topic_content_from_admin_module(subject_name: str, topic_title: str) -> Optional[dict]:
    module_slug = _STATIC_CODING_MODULE_BY_TOPIC.get(
        (_coding_seed_key(subject_name), _coding_seed_key(topic_title))
    )
    if not module_slug:
        return None
    module = _load_admin_learn_module(module_slug)
    if not module:
        return None
    sections = [
        {
            "title": str(section.get("title") or "").strip(),
            "body": str(section.get("body") or "").strip(),
            "code_example": str(section.get("code_example") or "").strip() or None,
        }
        for section in module.get("sections", [])
        if isinstance(section, dict)
    ]
    quiz = [
        {
            "id": int(question.get("id") or index + 1),
            "question": str(question.get("question") or "").strip(),
            "options": [
                str(option).strip()
                for option in question.get("options", [])
                if str(option).strip()
            ],
            "correct_option": str(question.get("correct_option") or "").strip(),
            "explanation": str(question.get("explanation") or "").strip(),
        }
        for index, question in enumerate(module.get("quiz", []))
        if isinstance(question, dict)
    ]
    content = {
        "title": str(module.get("title") or topic_title).strip(),
        "sections": [section for section in sections if section["title"] and section["body"]],
        "quiz": [
            question
            for question in quiz
            if question["question"] and question["options"] and question["correct_option"] in question["options"]
        ],
    }
    content["flashcards"] = _flashcards_from_seed_content(content)
    validated = TopicAIContentSchema.model_validate(content)
    return validated.model_dump(exclude_none=True)


def _fallback_topic_seed_content(subject_name: str, topic_title: str) -> dict:
    title = topic_title.strip() or "Tópico"
    subject = subject_name.strip() or "Programação"
    code_example = (
        "const studyChecklist = [\n"
        f"  'Defina {title}',\n"
        "  'Explique quando usar',\n"
        "  'Pratique com um exemplo pequeno',\n"
        "];"
    )
    content = {
        "title": f"{subject}: {title}",
        "sections": [
            {
                "title": "Visao geral",
                "body": (
                    f"{title} é um tema importante em {subject}. Comece entendendo qual problema "
                    "ele resolve, em quais situações aparece e quais sinais mostram que esta técnica "
                    "deve ser usada."
                ),
                "code_example": code_example,
            },
            {
                "title": "Como praticar",
                "body": (
                    "Estude em três passos: escreva uma definição curta, crie um exemplo mínimo e "
                    "explique em voz alta o que muda no código. Depois compare com um caso real do seu projeto."
                ),
            },
            {
                "title": "Armadilhas comuns",
                "body": (
                    "Não decore apenas a sintaxe. Foque no motivo da técnica existir, nos erros comuns "
                    "e em como testar se a solução realmente funciona."
                ),
            },
        ],
        "quiz": [
            {
                "id": 1,
                "question": f"Qual deve ser o primeiro passo ao estudar {title}?",
                "options": [
                    "Entender qual problema o conceito resolve",
                    "Copiar uma solução sem testar",
                    "Ignorar exemplos pequenos",
                    "Usar apenas decoração de sintaxe",
                ],
                "correct_option": "Entender qual problema o conceito resolve",
                "explanation": "Entender o problema torna mais fácil reconhecer quando aplicar o conceito.",
            },
            {
                "id": 2,
                "question": "Por que criar um exemplo mínimo ajuda?",
                "options": [
                    "Porque revela a ideia central sem distrações",
                    "Porque substitui todos os testes",
                    "Porque evita estudar conceitos relacionados",
                    "Porque sempre tem a mesma resposta",
                ],
                "correct_option": "Porque revela a ideia central sem distrações",
                "explanation": "Um exemplo pequeno deixa o comportamento principal visível antes de ir para casos maiores.",
            },
            {
                "id": 3,
                "question": "O que fazer depois de entender a teoria?",
                "options": [
                    "Praticar, testar e explicar com suas palavras",
                    "Marcar como dominado sem exercício",
                    "Apagar as anotacoes",
                    "Estudar outro tema sem revisar",
                ],
                "correct_option": "Praticar, testar e explicar com suas palavras",
                "explanation": "A combinação de prática, teste e explicação consolida o aprendizado.",
            },
        ],
    }
    content["flashcards"] = _flashcards_from_seed_content(content)
    validated = TopicAIContentSchema.model_validate(content)
    return validated.model_dump(exclude_none=True)


def _seed_content_for_restored_topic(
    session: Session,
    *,
    child_id: int,
    subject: ProgrammingSubject,
    topic: ProgrammingTopic,
) -> bool:
    if topic.ai_content:
        return False

    content = _topic_content_from_admin_module(subject.name, topic.title)
    if content is None:
        content = _fallback_topic_seed_content(subject.name, topic.title)

    topic.ai_content = content
    topic.updated_at = datetime.utcnow()
    session.add(topic)
    session.flush()

    existing_flashcards = session.exec(
        select(ProgrammingFlashcard).where(ProgrammingFlashcard.topic_id == topic.id)
    ).all()
    if not existing_flashcards:
        for draft in content.get("flashcards", []):
            if not isinstance(draft, dict):
                continue
            front = str(draft.get("front") or "").strip()
            back = str(draft.get("back") or "").strip()
            if not front or not back:
                continue
            flashcard = ProgrammingFlashcard(
                topic_id=topic.id or 0,
                subject_id=subject.id or 0,
                child_id=child_id,
                front=front[:500],
                back=back[:2000],
                code_example=str(draft.get("code_example") or "").strip()[:3000] or None,
                created_at=datetime.utcnow(),
            )
            session.add(flashcard)
            session.flush()
            seed_coding_review_item(session, child_id, flashcard.id or 0)

    return True


def _legacy_coding_subject_name(subject_key: str) -> str:
    mapped_names = {
        "react": "React",
        "leetcode": "LeetCode",
        "typescript": "TypeScript",
        "nextjs": "Next.js",
        "python": "Python",
    }
    key = str(subject_key or "").strip()
    if not key:
        return "Programação"
    normalized_key = key.lower().replace(" ", "").replace("-", "")
    return mapped_names.get(normalized_key, key[:100])


def _legacy_coding_topic_title(topic: object) -> str:
    if isinstance(topic, dict):
        value = topic.get("topic") or topic.get("title") or topic.get("name") or ""
    else:
        value = topic
    return str(value or "").strip()[:200]


def _legacy_coding_topic_done(topic: object) -> bool:
    if not isinstance(topic, dict):
        return False
    return bool(topic.get("done") or topic.get("completed") or topic.get("is_completed"))


def _legacy_coding_subjects_for_child(session: Session, child_id: int) -> dict:
    legacy_day = session.exec(
        select(CodingDay)
        .where(CodingDay.child_id == child_id)
        .order_by(CodingDay.study_date.desc(), CodingDay.updated_at.desc())
    ).first()
    if legacy_day is not None and legacy_day.subjects:
        return legacy_day.subjects
    return _DEFAULT_CODING_SUBJECTS


def _materialize_legacy_coding_curriculum(session: Session, child_id: int) -> list[ProgrammingSubject]:
    existing_subjects = session.exec(
        select(ProgrammingSubject).where(ProgrammingSubject.child_id == child_id).order_by(ProgrammingSubject.id)
    ).all()
    if existing_subjects:
        return existing_subjects

    legacy_subjects = _legacy_coding_subjects_for_child(session, child_id)
    if not isinstance(legacy_subjects, dict) or not legacy_subjects:
        return []

    now = datetime.utcnow()
    for subject_key, raw_topics in legacy_subjects.items():
        subject_name = _legacy_coding_subject_name(str(subject_key))
        if not subject_name:
            continue
        subject = ProgrammingSubject(
            child_id=child_id,
            name=subject_name,
            description=_RESTORED_CODING_SUBJECT_DESCRIPTION,
            created_at=now,
        )
        session.add(subject)
        session.flush()

        topics = raw_topics if isinstance(raw_topics, list) else []
        for index, raw_topic in enumerate(topics):
            topic_title = _legacy_coding_topic_title(raw_topic)
            if not topic_title:
                continue
            done = _legacy_coding_topic_done(raw_topic)
            topic = ProgrammingTopic(
                subject_id=subject.id or 0,
                title=topic_title,
                order_index=index,
                status="studied" if done else "not_started",
                created_at=now,
                updated_at=now,
            )
            session.add(topic)
            if done:
                session.flush()
                child = session.get(ChildProfile, child_id)
                if child is not None:
                    sync_topic_log_entry(session, child=child, subject=subject, topic=topic)

    session.commit()
    return session.exec(
        select(ProgrammingSubject).where(ProgrammingSubject.child_id == child_id).order_by(ProgrammingSubject.id)
    ).all()


def _build_coding_schema(record: CodingDay | None, study_date: date) -> CodingDaySchema:
    if record is None:
        return CodingDaySchema(
            study_date=study_date,
            subjects={k: [CodingTopicSchema(**t) for t in v] for k, v in _DEFAULT_CODING_SUBJECTS.items()},
        )
    return CodingDaySchema(
        id=record.id,
        study_date=record.study_date,
        subjects={k: [CodingTopicSchema(**t) for t in v] for k, v in (record.subjects or {}).items()},
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


@app.get("/api/study/coding/{study_date}", response_model=CodingDaySchema)
def get_coding_day(
    study_date: date,
    request: Request,
    session: Session = Depends(get_session),
) -> CodingDaySchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    record = session.exec(
        select(CodingDay).where(CodingDay.child_id == child.id, CodingDay.study_date == study_date)
    ).first()
    return _build_coding_schema(record, study_date)


@app.put("/api/study/coding/{study_date}", response_model=CodingDaySchema)
def upsert_coding_day(
    study_date: date,
    payload: CodingDayUpdateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> CodingDaySchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    now = datetime.utcnow()
    record = session.exec(
        select(CodingDay).where(CodingDay.child_id == child_id, CodingDay.study_date == study_date)
    ).first()
    old_summary = summarize_coding_activity(record.subjects if record is not None else None)
    subjects_data = {
        k: [{"topic": t.topic[:120], "done": t.done} for t in v]
        for k, v in payload.subjects.items()
    }
    new_summary = summarize_coding_activity(subjects_data)
    if record is None:
        record = CodingDay(child_id=child_id, study_date=study_date, subjects=subjects_data, created_at=now, updated_at=now)
    else:
        record.subjects = subjects_data
        record.updated_at = now
    if new_summary["topic_count"] > 0 and new_summary != old_summary:
        subject_names = new_summary["subject_names"]
        add_daily_activity(
            session,
            child_id=child_id,
            activity_date=study_date,
            activity_type="coding",
            activity_title=(
                f"Programação: {', '.join(subject_names)}"
                if subject_names
                else "Programação"
            ),
            result_details=new_summary,
        )
    session.add(record)
    session.commit()
    session.refresh(record)
    return _build_coding_schema(record, record.study_date)


@app.get("/api/study/diverse/catalog")
def get_diverse_catalog(request: Request, session: Session = Depends(get_session)) -> list[dict]:
    """Returns all unique subjects ever created, most recent topics per name."""
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    records = session.exec(
        select(DiverseDay).where(DiverseDay.child_id == child.id).order_by(DiverseDay.study_date.desc()).limit(60)
    ).all()
    seen: dict[str, dict] = {}
    for record in records:
        for subject in normalize_subjects(record.custom_subjects or []):
            name = subject.get("name", "").strip()
            if name and name not in seen:
                seen[name] = {"name": name, "topics": subject.get("topics", [])}
    return list(seen.values())


_VALID_RATINGS = {"knew", "partial", "unknown"}


def _build_diverse_topic_schema(raw_topic: dict) -> CodingTopicSchema:
    raw_rating = str(raw_topic.get("last_rating") or "").strip().lower()
    last_rating = raw_rating if raw_rating in _VALID_RATINGS else None
    try:
        review_count = max(0, int(raw_topic.get("review_count", 0) or 0))
    except (TypeError, ValueError):
        review_count = 0
    last_reviewed = raw_topic.get("last_reviewed")
    return CodingTopicSchema(
        id=str(raw_topic.get("id") or "")[:80],
        topic=str(raw_topic.get("topic", "")).strip()[:120] or "Tópico",
        done=bool(raw_topic.get("done", False)),
        answer=str(raw_topic.get("answer") or "")[:2000],
        code_example=(str(raw_topic.get("code_example"))[:3000] if raw_topic.get("code_example") else None),
        last_rating=last_rating,
        review_count=review_count,
        last_reviewed=(str(last_reviewed)[:40] if last_reviewed else None),
    )


def _build_diverse_lesson_schema(raw_lesson: dict) -> DiverseLessonBlockSchema:
    return DiverseLessonBlockSchema(
        id=str(raw_lesson.get("id") or secrets.token_urlsafe(8))[:80],
        title=str(raw_lesson.get("title") or "Lição")[:80],
        topic_ids=[str(topic_id)[:80] for topic_id in raw_lesson.get("topic_ids", []) if str(topic_id).strip()],
        created_at=(str(raw_lesson.get("created_at"))[:40] if raw_lesson.get("created_at") else None),
    )


def _build_diverse_subject_schema(raw_subject: dict) -> DiverseSubjectSchema:
    return DiverseSubjectSchema(
        id=str(raw_subject.get("id") or "")[:80],
        name=str(raw_subject.get("name", "")).strip()[:60] or "Matéria",
        topics=[_build_diverse_topic_schema(t) for t in raw_subject.get("topics", []) if isinstance(t, dict)],
        lessons=[
            _build_diverse_lesson_schema(lesson)
            for lesson in raw_subject.get("lessons", [])
            if isinstance(lesson, dict)
        ],
    )


def _topic_payload(topic: CodingTopicSchema) -> dict:
    return {
        "id": topic.id[:80],
        "topic": topic.topic[:120],
        "done": topic.done,
        "answer": (topic.answer or "")[:2000],
        "code_example": (topic.code_example or "")[:3000] or None,
        "last_rating": topic.last_rating if topic.last_rating in _VALID_RATINGS else None,
        "review_count": max(0, int(topic.review_count or 0)),
        "last_reviewed": (topic.last_reviewed or None),
    }


def _lesson_payload(lesson: DiverseLessonBlockSchema) -> dict:
    return {
        "id": lesson.id[:80],
        "title": lesson.title[:80],
        "created_at": (lesson.created_at or "")[:40] or None,
        "topic_ids": list(dict.fromkeys(topic_id[:80] for topic_id in lesson.topic_ids if topic_id.strip())),
    }


def _cas_update_diverse_day(
    session: Session,
    *,
    record_id: int,
    expected_updated_at: datetime,
    custom_subjects: list[dict],
    new_updated_at: datetime,
) -> bool:
    result = session.exec(
        update(DiverseDay)
        .where(
            DiverseDay.id == record_id,
            DiverseDay.updated_at == expected_updated_at,
        )
        .values(custom_subjects=custom_subjects, updated_at=new_updated_at)
    )
    return result.rowcount == 1


def _next_diverse_updated_at(previous: datetime) -> datetime:
    return max(datetime.utcnow(), previous + timedelta(microseconds=1))


def _normalize_diverse_subject_input(subject: DiverseSubjectSchema) -> dict:
    """Return validated subject data in the canonical persistence shape."""
    raw = {
        "id": subject.id,
        "name": subject.name,
        "topics": [_topic_payload(topic) for topic in subject.topics],
        "lessons": [
            _lesson_payload(lesson)
            for lesson in subject.lessons
        ],
    }
    return normalize_subject(raw)


def _validate_manual_diverse_subject(subject: dict) -> None:
    """Enforce the complete-study contract independently of the browser."""
    topics = subject.get("topics") or []
    lessons = subject.get("lessons") or []
    if not 1 <= len(lessons) <= 30:
        raise HTTPException(status_code=422, detail="O estudo deve ter entre 1 e 30 aulas.")
    if not 1 <= len(topics) <= 50:
        raise HTTPException(status_code=422, detail="O estudo deve ter entre 1 e 50 questões.")
    if any(not str(topic.get("answer") or "").strip() for topic in topics):
        raise HTTPException(status_code=422, detail="Toda questão precisa ter uma resposta.")

    topic_ids = {str(topic.get("id") or "") for topic in topics}
    referenced_ids: set[str] = set()
    for lesson in lessons:
        lesson_topic_ids = {
            str(topic_id)
            for topic_id in (lesson.get("topic_ids") or [])
            if str(topic_id) in topic_ids
        }
        if not lesson_topic_ids:
            raise HTTPException(status_code=422, detail="Toda aula precisa ter pelo menos uma questão.")
        referenced_ids.update(lesson_topic_ids)
    if referenced_ids != topic_ids:
        raise HTTPException(status_code=422, detail="Toda questão precisa pertencer a uma aula.")


def _raise_diverse_identity_conflict() -> None:
    raise HTTPException(
        status_code=409,
        detail="As identidades das matérias mudaram. Recarregue antes de salvar.",
    )


def _validate_diverse_identity_update(
    stored_subjects: list[dict],
    incoming_subjects: list[dict],
    metadata: dict,
) -> None:
    """Reject identity resets while allowing genuinely new subjects and lessons.

    Once a day is canonical, a retained subject must carry its persisted ID. New
    subjects may omit an ID when at least one existing subject anchors the payload;
    the server assigns their permanent IDs below. The same rule is applied to new
    lessons inside a retained subject.
    """
    if not has_canonical_subject_identities(stored_subjects):
        return

    stored_by_id = {str(subject.get("id")): subject for subject in stored_subjects}
    metadata_subjects = metadata.get("subjects") if isinstance(metadata, dict) else None
    if not isinstance(metadata_subjects, list) or len(metadata_subjects) != len(incoming_subjects):
        _raise_diverse_identity_conflict()

    retained_subject_anchor = False
    has_missing_subject_id = False
    supplied_subject_ids: set[str] = set()

    for incoming, identity in zip(incoming_subjects, metadata_subjects):
        if not isinstance(identity, dict) or identity.get("duplicate"):
            _raise_diverse_identity_conflict()
        supplied_id = str(identity.get("id") or "").strip()
        if supplied_id:
            if supplied_id in supplied_subject_ids:
                _raise_diverse_identity_conflict()
            supplied_subject_ids.add(supplied_id)
        else:
            has_missing_subject_id = True

        stored_subject = stored_by_id.get(supplied_id)
        if stored_subject is None:
            # A unique explicit ID is a valid new subject. A missing ID is also
            # valid when another retained subject anchors the request.
            continue
        retained_subject_anchor = True

        stored_lesson_ids = {
            str(lesson.get("id"))
            for lesson in (stored_subject.get("lessons") or [])
            if isinstance(lesson, dict) and lesson.get("id")
        }
        lesson_metadata = identity.get("lessons")
        incoming_lessons = incoming.get("lessons") or []
        if not isinstance(lesson_metadata, list) or len(lesson_metadata) != len(incoming_lessons):
            _raise_diverse_identity_conflict()

        supplied_lesson_ids: set[str] = set()
        retained_lesson_anchor = False
        has_missing_lesson_id = False
        for lesson_identity in lesson_metadata:
            if not isinstance(lesson_identity, dict) or lesson_identity.get("duplicate"):
                _raise_diverse_identity_conflict()
            lesson_id = str(lesson_identity.get("id") or "").strip()
            if not lesson_id:
                has_missing_lesson_id = True
                continue
            if lesson_id in supplied_lesson_ids:
                _raise_diverse_identity_conflict()
            supplied_lesson_ids.add(lesson_id)
            if lesson_id in stored_lesson_ids:
                retained_lesson_anchor = True

        if has_missing_lesson_id and stored_lesson_ids and not retained_lesson_anchor:
            _raise_diverse_identity_conflict()

    if has_missing_subject_id and stored_by_id and not retained_subject_anchor:
        _raise_diverse_identity_conflict()


def _assign_new_diverse_identities(subjects: list[dict], metadata: dict) -> None:
    """Give missing IDs to new entities without exposing validation metadata."""
    metadata_subjects = metadata.get("subjects") if isinstance(metadata, dict) else []
    used_subject_ids = {str(subject.get("id")) for subject in subjects if subject.get("id")}
    for subject, identity in zip(subjects, metadata_subjects):
        if not identity.get("id"):
            while True:
                candidate = f"subject-{secrets.token_urlsafe(12)}"[:80]
                if candidate not in used_subject_ids:
                    subject["id"] = candidate
                    used_subject_ids.add(candidate)
                    break

        lessons = subject.get("lessons") or []
        lesson_metadata = identity.get("lessons") or []
        used_lesson_ids = {str(lesson.get("id")) for lesson in lessons if lesson.get("id")}
        for lesson, lesson_identity in zip(lessons, lesson_metadata):
            if lesson_identity.get("id"):
                continue
            while True:
                candidate = f"lesson-{secrets.token_urlsafe(12)}"[:80]
                if candidate not in used_lesson_ids:
                    lesson["id"] = candidate
                    used_lesson_ids.add(candidate)
                    break


def _extract_json_object(raw_text: str) -> dict:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else cleaned
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
    try:
        data = json.loads(cleaned.strip())
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=502, detail="IA retornou um formato inválido.") from exc
    if not isinstance(data, dict):
        raise HTTPException(status_code=502, detail="IA retornou um formato inválido.")
    return data


@app.get("/api/study/diverse/{study_date}", response_model=DiverseDaySchema)
def get_diverse_day(
    study_date: date,
    request: Request,
    session: Session = Depends(get_session),
) -> DiverseDaySchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    record = session.exec(
        select(DiverseDay).where(DiverseDay.child_id == child.id, DiverseDay.study_date == study_date)
    ).first()
    if record is None:
        latest_record = session.exec(
            select(DiverseDay)
            .where(DiverseDay.child_id == child.id)
            .order_by(DiverseDay.study_date.desc(), DiverseDay.id.desc())
        ).first()
        latest_subjects = normalize_subjects(latest_record.custom_subjects or []) if latest_record else []
        return DiverseDaySchema(
            study_date=study_date,
            custom_subjects=[
                _build_diverse_subject_schema(subject)
                for subject in latest_subjects
            ],
        )
    return DiverseDaySchema(
        id=record.id,
        study_date=record.study_date,
        custom_subjects=[
            _build_diverse_subject_schema(subject)
            for subject in normalize_subjects(record.custom_subjects or [])
        ],
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


@app.put("/api/study/diverse/{study_date}", response_model=DiverseDaySchema)
def upsert_diverse_day(
    study_date: date,
    payload: DiverseDayUpdateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> DiverseDaySchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    now = datetime.utcnow()
    record = session.exec(
        select(DiverseDay).where(DiverseDay.child_id == child_id, DiverseDay.study_date == study_date)
    ).first()
    stored_identities_are_canonical = record is not None and has_canonical_subject_identities(
        record.custom_subjects
    )
    normalized_old_subjects = normalize_subjects(
        record.custom_subjects if record is not None else []
    )
    old_summary = summarize_diverse_activity(normalized_old_subjects)
    subjects_data = [
        _normalize_diverse_subject_input(subject) for subject in payload.custom_subjects
    ]
    identity_metadata = payload.original_identity_metadata
    if stored_identities_are_canonical:
        _validate_diverse_identity_update(
            normalized_old_subjects,
            subjects_data,
            identity_metadata,
        )
    _assign_new_diverse_identities(subjects_data, identity_metadata)
    subjects_data = normalize_subjects(subjects_data)
    new_summary = summarize_diverse_activity(subjects_data)
    if record is None:
        record = DiverseDay(child_id=child_id, study_date=study_date, custom_subjects=subjects_data, created_at=now, updated_at=now)
    if (new_summary["topic_count"] > 0 or new_summary["lesson_count"] > 0) and new_summary != old_summary:
        subject_names = new_summary["subject_names"]
        add_daily_activity(
            session,
            child_id=child_id,
            activity_date=study_date,
            activity_type="diverse",
            activity_title=(
                f"Outras matérias: {', '.join(subject_names)}"
                if subject_names
                else "Outras matérias"
            ),
            result_details=new_summary,
        )
    if record.id is None:
        session.add(record)
        try:
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise HTTPException(
                status_code=409,
                detail="O dia diverso foi criado simultaneamente. Recarregue e tente novamente.",
            ) from exc
        session.refresh(record)
    else:
        if not _cas_update_diverse_day(
            session,
            record_id=record.id,
            expected_updated_at=record.updated_at,
            custom_subjects=subjects_data,
            new_updated_at=_next_diverse_updated_at(record.updated_at),
        ):
            session.rollback()
            raise HTTPException(
                status_code=409,
                detail="O dia diverso mudou. Recarregue antes de salvar novamente.",
            )
        session.commit()
        session.expire_all()
        refreshed_record = session.get(DiverseDay, record.id)
        if refreshed_record is None:
            raise HTTPException(status_code=404, detail="Dia de estudo diverso não encontrado.")
        record = refreshed_record
    return DiverseDaySchema(
        id=record.id,
        study_date=record.study_date,
        custom_subjects=[
            _build_diverse_subject_schema(subject)
            for subject in normalize_subjects(record.custom_subjects or [])
        ],
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


@app.post(
    "/api/study/diverse/{study_date}/subjects/import",
    response_model=DiverseDaySchema,
)
def import_diverse_subject(
    study_date: date,
    payload: DiverseSubjectSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> DiverseDaySchema:
    """Append one externally prepared subject without replacing a client snapshot."""
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    now = datetime.utcnow()
    record = session.exec(
        select(DiverseDay).where(
            DiverseDay.child_id == child_id,
            DiverseDay.study_date == study_date,
        )
    ).first()

    if record is not None:
        current_subjects = normalize_subjects(record.custom_subjects or [])
    else:
        latest_record = session.exec(
            select(DiverseDay)
            .where(DiverseDay.child_id == child_id)
            .order_by(DiverseDay.study_date.desc(), DiverseDay.id.desc())
        ).first()
        current_subjects = normalize_subjects(latest_record.custom_subjects or []) if latest_record else []

    incoming = _normalize_diverse_subject_input(payload)
    _validate_manual_diverse_subject(incoming)
    incoming_name = normalize_text(incoming.get("name"))
    matching_identity = next(
        (
            subject
            for subject in current_subjects
            if str(subject.get("id")) == str(incoming.get("id"))
        ),
        None,
    )
    if record is not None and matching_identity == incoming:
        return DiverseDaySchema(
            id=record.id,
            study_date=record.study_date,
            custom_subjects=[
                _build_diverse_subject_schema(subject)
                for subject in current_subjects
            ],
            created_at=record.created_at,
            updated_at=record.updated_at,
        )
    if any(normalize_text(subject.get("name")) == incoming_name for subject in current_subjects):
        raise HTTPException(status_code=409, detail="Essa matéria já existe para esta data.")
    if matching_identity is not None:
        raise HTTPException(status_code=409, detail="A identidade dessa matéria já está em uso. Gere o pacote novamente.")

    subjects_data = normalize_subjects([*current_subjects, incoming])
    new_summary = summarize_diverse_activity(subjects_data)
    subject_names = new_summary["subject_names"]
    add_daily_activity(
        session,
        child_id=child_id,
        activity_date=study_date,
        activity_type="diverse",
        activity_title=(
            f"Outras matérias: {', '.join(subject_names)}"
            if subject_names
            else "Outras matérias"
        ),
        result_details=new_summary,
    )

    if record is None:
        record = DiverseDay(
            child_id=child_id,
            study_date=study_date,
            custom_subjects=subjects_data,
            created_at=now,
            updated_at=now,
        )
        session.add(record)
        try:
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise HTTPException(
                status_code=409,
                detail="O dia diverso mudou. Recarregue e importe novamente.",
            ) from exc
        session.refresh(record)
    else:
        if not _cas_update_diverse_day(
            session,
            record_id=record.id or 0,
            expected_updated_at=record.updated_at,
            custom_subjects=subjects_data,
            new_updated_at=_next_diverse_updated_at(record.updated_at),
        ):
            session.rollback()
            raise HTTPException(
                status_code=409,
                detail="O dia diverso mudou. Recarregue e importe novamente.",
            )
        session.commit()
        session.expire_all()
        refreshed_record = session.get(DiverseDay, record.id)
        if refreshed_record is None:
            raise HTTPException(status_code=404, detail="Dia de estudo diverso não encontrado.")
        record = refreshed_record

    return DiverseDaySchema(
        id=record.id,
        study_date=record.study_date,
        custom_subjects=[
            _build_diverse_subject_schema(subject)
            for subject in normalize_subjects(record.custom_subjects or [])
        ],
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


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


def _ensure_diverse_question_capacity(subject: dict, lesson: dict) -> None:
    if len(subject.get("topics") or []) > 1545 or len(lesson.get("topic_ids") or []) > 45:
        raise HTTPException(
            status_code=409,
            detail="A matéria ou lição atingiu o limite para adicionar mais cinco questões.",
        )


@app.post("/api/study/diverse/questions/generate", response_model=list[CodingTopicSchema])
def generate_diverse_questions(
    payload: GenerateDiverseQuestionsSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> list[CodingTopicSchema]:
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    record = session.exec(
        select(DiverseDay).where(
            DiverseDay.child_id == child_id,
            DiverseDay.study_date == payload.study_date,
        )
    ).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Dia de estudo diverso não encontrado.")

    if not has_canonical_subject_identities(record.custom_subjects):
        materialized_subjects = normalize_subjects(record.custom_subjects or [])
        materialized_updated_at = _next_diverse_updated_at(record.updated_at)
        if record.id is None or not _cas_update_diverse_day(
            session,
            record_id=record.id or 0,
            expected_updated_at=record.updated_at,
            custom_subjects=materialized_subjects,
            new_updated_at=materialized_updated_at,
        ):
            session.rollback()
            raise HTTPException(
                status_code=409,
                detail="O dia diverso mudou durante a migração. Recarregue e tente novamente.",
            )
        session.commit()
        session.expire_all()
        materialized_record = session.get(DiverseDay, record.id)
        if materialized_record is None:
            raise HTTPException(status_code=404, detail="Dia de estudo diverso não encontrado.")
        record = materialized_record

    normalized_subjects = normalize_subjects(record.custom_subjects or [])
    if payload.subject_index >= len(normalized_subjects):
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")
    selected_subject = normalized_subjects[payload.subject_index]
    selected_lesson = next(
        (
            lesson
            for lesson in selected_subject.get("lessons", [])
            if lesson.get("id") == payload.lesson_id
        ),
        None,
    )
    if selected_lesson is None:
        raise HTTPException(status_code=404, detail="Lição não encontrada.")
    _ensure_diverse_question_capacity(selected_subject, selected_lesson)

    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.",
        )

    subject_name = str(selected_subject.get("name") or "Matéria")
    lesson_title = str(selected_lesson.get("title") or "Lição")
    selected_subject_id = str(selected_subject.get("id") or "")
    selected_lesson_id = str(selected_lesson.get("id") or "")
    expected_subject_identity = (selected_subject_id, subject_name)
    expected_lesson_identity = (selected_lesson_id, lesson_title)
    existing_topics = selected_subject.get("topics") or []
    existing_fronts = [str(topic.get("topic") or "") for topic in existing_topics]
    topics_by_id = {
        str(topic.get("id") or ""): topic
        for topic in existing_topics
        if isinstance(topic, dict)
    }
    linked_questions = [
        (
            str(topics_by_id[topic_id].get("topic") or ""),
            str(topics_by_id[topic_id].get("answer") or ""),
        )
        for topic_id in selected_lesson.get("topic_ids") or []
        if topic_id in topics_by_id
    ]
    context = sanitize_context(payload.context)
    focus_instruction = (
        "Determine from the subject whether it is technical. If it is technical, "
        "PRIORITIZE technical-interview questions, practical reasoning, and common trade-offs, "
        "and allow a short code_example when useful; otherwise create exam-style questions "
        "that test understanding and application."
    )
    linked_text = (
        "\n".join(
            f"- Pergunta: {front[:120]}\n  Resposta: {answer[:400]}"
            for front, answer in linked_questions[-50:]
        )
        or "- Nenhuma"
    )
    all_fronts_text = (
        "\n".join(f"- {front[:120]}" for front in existing_fronts[-100:]) or "- Nenhuma"
    )
    context_text = context or "Nenhum contexto adicional."
    system_text = (
        "Você cria questões de estudo em JSON. Retorne somente JSON válido, sem markdown. "
        "Cada item deve ter question, answer e pode ter code_example."
    )
    prompt = (
        "Crie exatamente 5 questões únicas e não repetidas.\n"
        f"Matéria: {subject_name}\n"
        f"Lição: {lesson_title}\n"
        f"Orientação: {focus_instruction}\n"
        "Questões já ligadas a esta lição:\n"
        f"{linked_text}\n"
        "Todas as perguntas já existentes na matéria (não repetir):\n"
        f"{all_fronts_text}\n"
        f"Contexto do usuário: {context_text}\n"
        "Formato obrigatório: {\"questions\":[{\"question\":\"...\",\"answer\":\"...\","
        "\"code_example\":null}]}"
    )
    prompt = prompt[:40_000]

    # The AI call and full batch validation happen before the persisted JSON is changed.
    session.rollback()
    try:
        raw_text = phrase_generation_service.generate_json_text(
            system_text=system_text,
            prompt=prompt,
            temperature=0.5,
            ai_config=ai_config,
        )
        data = _extract_json_object(raw_text)
        raw_questions = data.get("questions")
        validated_questions = validate_generated_question_batch(
            raw_questions,
            expected_count=5,
            existing_fronts=existing_fronts,
        )
    except HTTPException:
        raise
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    # Serialize only the persistence phase. AI requests remain concurrent and do not
    # hold this lock while waiting on an external provider.
    created_topics: list[dict] = []
    session.rollback()
    session.expire_all()
    with _generation_lock(session, "diverse_question", child_id, payload.study_date):
        current_record = session.exec(
            select(DiverseDay).where(
                DiverseDay.child_id == child_id,
                DiverseDay.study_date == payload.study_date,
            )
        ).first()
        if current_record is None:
            raise HTTPException(status_code=404, detail="Dia de estudo diverso não encontrado.")
        current_subjects = normalize_subjects(current_record.custom_subjects or [])
        current_subject = next(
            (
                subject
                for subject in current_subjects
                if subject.get("id") == selected_subject_id
            ),
            None,
        )
        if current_subject is None:
            raise HTTPException(status_code=409, detail="A matéria mudou durante a geração.")
        current_subject_identity = (
            str(current_subject.get("id") or ""),
            str(current_subject.get("name") or "Matéria"),
        )
        if current_subject_identity != expected_subject_identity:
            raise HTTPException(status_code=409, detail="A matéria mudou durante a geração.")
        current_lesson = next(
            (
                lesson
                for lesson in current_subject.get("lessons", [])
                if lesson.get("id") == selected_lesson_id
            ),
            None,
        )
        if current_lesson is None:
            raise HTTPException(status_code=404, detail="Lição não encontrada.")
        if (
            str(current_lesson.get("id") or ""),
            str(current_lesson.get("title") or "Lição"),
        ) != expected_lesson_identity:
            raise HTTPException(status_code=409, detail="A lição mudou durante a geração.")
        _ensure_diverse_question_capacity(current_subject, current_lesson)

        current_fronts = [
            str(topic.get("topic") or "") for topic in current_subject.get("topics") or []
        ]
        try:
            validated_questions = validate_generated_question_batch(
                raw_questions,
                expected_count=5,
                existing_fronts=current_fronts,
            )
        except ValueError as exc:
            session.rollback()
            raise HTTPException(status_code=502, detail=str(exc)) from exc

        for question in validated_questions:
            topic = {
                "id": stable_question_id(
                    str(current_subject.get("name") or "Matéria"),
                    question["question"] or "",
                ),
                "topic": question["question"],
                "answer": question["answer"],
                "code_example": question["code_example"],
                "done": False,
                "last_rating": None,
                "review_count": 0,
                "last_reviewed": None,
            }
            created_topics.append(topic)
        current_subject["topics"].extend(created_topics)
        current_lesson["topic_ids"].extend(topic["id"] for topic in created_topics)
        current_lesson["topic_ids"] = list(dict.fromkeys(current_lesson["topic_ids"]))
        new_updated_at = _next_diverse_updated_at(current_record.updated_at)
        if current_record.id is None or not _cas_update_diverse_day(
            session,
            record_id=current_record.id or 0,
            expected_updated_at=current_record.updated_at,
            custom_subjects=current_subjects,
            new_updated_at=new_updated_at,
        ):
            session.rollback()
            raise HTTPException(
                status_code=409,
                detail="O dia diverso mudou durante a geração. Recarregue e tente novamente.",
            )
        try:
            session.commit()
        except Exception:
            session.rollback()
            raise

    return [_build_diverse_topic_schema(topic) for topic in created_topics]


_LEVEL_LABELS = {
    1: "Iniciante",
    2: "Básico",
    3: "Básico+",
    4: "Elementar",
    5: "Elementar+",
    6: "Intermediário",
    7: "Intermediário+",
    8: "Avançado",
    9: "Avançado+",
    10: "Fluente",
}
# Questions answered required to reach the NEXT level, keyed by current level.
_LEVEL_THRESHOLDS = {
    level: threshold
    for threshold, level in ((t, l - 1) for t, l in _QUESTIONS_ANSWERED_LADDER)
}
_LEVEL_THRESHOLDS[MAX_CHILD_LEVEL] = 0  # already at the top


def build_level_analysis(session: Session, child: ChildProfile) -> LevelAnalysisSchema:
    completed = [
        p for p in get_child_completed_lesson_map(session=session, child_id=child.id or 0).values()
        if p.is_completed
    ]
    vocab = sum(len(get_lesson_items(session=session, lesson_id=p.lesson_id)) for p in completed if p.lesson_id)

    questions_answered, correct_answers = count_child_answered_questions(
        session=session, child_id=child.id or 0
    )
    accuracy = round(correct_answers / questions_answered, 3) if questions_answered else 0.0

    # avg review difficulty
    review_items = session.exec(select(ReviewItem).where(ReviewItem.child_id == child.id)).all()
    avg_diff = round(sum(r.difficulty_score for r in review_items) / len(review_items), 2) if review_items else 0.0

    level = compute_and_update_child_level(session=session, child=child)

    return LevelAnalysisSchema(
        level=level,
        label=_LEVEL_LABELS.get(level, "Desconhecido"),
        vocabulary_learned=vocab,
        quiz_accuracy=accuracy,
        avg_review_difficulty=avg_diff,
        next_level_at=_LEVEL_THRESHOLDS.get(level, 0),
        target_language=child.target_language,
        questions_answered=questions_answered,
        is_manual_level=child.level_override is not None,
        min_level=MIN_CHILD_LEVEL,
        max_level=MAX_CHILD_LEVEL,
        level_labels=[
            {"level": value, "label": label}
            for value, label in sorted(_LEVEL_LABELS.items())
        ],
    )


@app.get("/api/child/level", response_model=LevelAnalysisSchema)
def get_child_level(request: Request, session: Session = Depends(get_session)) -> LevelAnalysisSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    return build_level_analysis(session=session, child=child)


@app.put("/api/child/level", response_model=LevelAnalysisSchema)
def set_child_level(
    payload: SetChildLevelSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> LevelAnalysisSchema:
    """Pin the level by hand, or hand it back to the automatic ladder.

    payload.level = None  -> back to automatic (follows questions answered)
    payload.level = 1..10 -> pinned; the automatic ladder stops moving it
    """
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)

    if payload.level is None:
        child.level_override = None
    else:
        if not MIN_CHILD_LEVEL <= payload.level <= MAX_CHILD_LEVEL:
            raise HTTPException(
                status_code=400,
                detail=f"O nível deve estar entre {MIN_CHILD_LEVEL} e {MAX_CHILD_LEVEL}.",
            )
        child.level_override = payload.level

    session.add(child)
    session.commit()
    session.refresh(child)

    return build_level_analysis(session=session, child=child)


def _tutor_reply(
    payload: ChatRequestSchema, request: Request, session: Session
) -> tuple[str, bool, str]:
    """The tutor's answer, with the day's log updated, and whether and how to voice it."""

    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    response_text = tutor_service.build_response(
        message=payload.message,
        history=payload.history,
        session=session,
        child_id=child.id,
        target_language=child.target_language,
        child_level=child.current_level,
    )

    # Talking to the tutor is practice, and it used to leave the day's log
    # empty. One line a day rather than one per message: a conversation is a
    # single study block, and a row per turn would bury everything else in it.
    today = activity_today()
    if not has_activity_on(session, child_id=child.id or 0, activity_type="chat", day=today):
        add_daily_activity(
            session,
            child_id=child.id or 0,
            activity_type="chat",
            activity_title="Conversa com o tutor",
            activity_date=today,
            result_details={"subject_name": child.target_language},
        )
        session.commit()

    return response_text, bool(child.auto_audio), child.voice_preference


@app.post("/api/chat", response_model=ChatResponseSchema)
async def chat_with_tutor(
    payload: ChatRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ChatResponseSchema:
    response_text, auto_audio, voice = await run_then_close(
        session, lambda: _tutor_reply(payload, request, session)
    )

    audio_url = None
    if auto_audio:
        audio_file = await tts_service.generate_speech(
            response_text,
            voice,
            kokoro_url=await run_in_threadpool(resolve_kokoro_url),
        )
        if audio_file:
            audio_url = await run_in_threadpool(build_audio_url, audio_file)

    return ChatResponseSchema(response=response_text, audio_url=audio_url)


@app.get("/api/audio/file/{filename}")
def get_audio_file(filename: str, expires: int = 0, signature: str = "") -> Response:
    # Reject anything with a path separator before touching the filesystem: the
    # name comes straight from the URL.
    if filename != Path(filename).name or filename.startswith("."):
        raise HTTPException(status_code=404, detail="Áudio não encontrado.")
    if expires < int(datetime.utcnow().timestamp()):
        raise HTTPException(status_code=403, detail="Link de áudio expirado.")
    expected = sign_audio_filename(filename, expires)
    if not hmac.compare_digest(expected, signature or ""):
        raise HTTPException(status_code=403, detail="Link de áudio inválido.")

    audio_path = (audio_cache_dir / filename).resolve()
    if audio_cache_dir.resolve() in audio_path.parents and audio_path.is_file():
        return FileResponse(audio_path, media_type="audio/mpeg")

    # Not on this instance's disk. It may still be in shared storage — written by
    # another instance, or by this one before it was recycled.
    if audio_store is not None:
        try:
            return RedirectResponse(audio_store.signed_url(filename, AUDIO_URL_TTL_SECONDS))
        except AudioStoreError:
            logger.warning("Áudio %s is in neither the local cache nor the store", filename)
    raise HTTPException(status_code=404, detail="Áudio não encontrado.")


@app.post("/api/runtime/tts-backend", status_code=204)
def publish_tts_backend(
    payload: RuntimeTtsBackendSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> Response:
    """Record where Kokoro can be reached right now.

    Called by the machine that owns the tunnel, every time the tunnel comes up
    with a new address. Guarded by a shared token rather than a user session:
    the caller is a script, not a person, and it has no account.
    """

    if not RUNTIME_SYNC_TOKEN:
        raise HTTPException(status_code=503, detail="Sincronizacao de TTS não configurada.")
    provided = request.headers.get("authorization", "")
    if not hmac.compare_digest(provided, f"Bearer {RUNTIME_SYNC_TOKEN}"):
        raise HTTPException(status_code=401, detail="Não autorizado.")

    base_url = payload.base_url.strip()
    if not base_url.startswith("https://"):
        # The address crosses the internet and carries the shared secret with it.
        raise HTTPException(status_code=422, detail="A URL do TTS precisa ser https.")

    row = session.get(AppConfig, KOKORO_URL_CONFIG_KEY)
    if row is None:
        row = AppConfig(key=KOKORO_URL_CONFIG_KEY, value=base_url)
    else:
        row.value = base_url
        row.updated_at = datetime.utcnow()
    session.add(row)
    session.commit()
    # Drop this instance's cache so the change is visible immediately here; the
    # other instances pick it up when their own TTL runs out.
    global _kokoro_url_cache
    _kokoro_url_cache = (0.0, "")
    logger.info("Kokoro address updated")
    return Response(status_code=204)


def _speech_settings(
    payload: SpeakRequestSchema, request: Request, session: Session
) -> tuple[str, str]:
    """The voice and language to speak in, for the child making the request."""

    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    voice = payload.voice
    language = payload.language
    if resolve_tts_language(voice):
        # Older clients sent a language code ("pt") in the voice field.
        language = language or voice
        voice = None
    return voice or child.voice_preference, language or child.target_language


@app.post("/api/audio/speak", response_model=SpeakResponseSchema)
async def speak_text(
    payload: SpeakRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> SpeakResponseSchema:
    voice, language = await run_then_close(
        session, lambda: _speech_settings(payload, request, session)
    )
    lang = tts_language_bcp47(language)
    audio_file = await tts_service.generate_speech(
        payload.text,
        voice,
        language=language,
        kokoro_url=await run_in_threadpool(resolve_kokoro_url),
    )
    if not audio_file:
        return SpeakResponseSchema(audio_url=None, fallback_text=payload.text, lang=lang)

    return SpeakResponseSchema(
        audio_url=await run_in_threadpool(build_audio_url, audio_file), lang=lang
    )


@app.post("/api/parent/login")
def parent_login(
    request: ParentLoginSchema,
    response: Response,
    session: Session = Depends(get_session),
) -> dict[str, str]:
    correct_password = os.getenv("PARENT_PASSWORD", "tutor123")
    if request.password != correct_password:
        raise HTTPException(status_code=401, detail="Senha incorreta")

    create_parent_session(response=response, session=session, user_id=None)
    return {"status": "success"}


@app.post("/api/parent/logout")
def parent_logout(
    request: Request,
    response: Response,
    session: Session = Depends(get_session),
) -> dict[str, str]:
    clear_parent_session(request=request, response=response, session=session)
    return {"status": "success"}


# ── Auth helpers ──────────────────────────────────────────────────────────────

def validate_cpf(cpf: str) -> bool:
    digits = re.sub(r"\D", "", cpf)
    if len(digits) != 11:
        return False
    if len(set(digits)) == 1:
        return False
    total = sum(int(d) * (10 - i) for i, d in enumerate(digits[:9]))
    r = total % 11
    d1 = 0 if r < 2 else 11 - r
    if int(digits[9]) != d1:
        return False
    total = sum(int(d) * (11 - i) for i, d in enumerate(digits[:10]))
    r = total % 11
    d2 = 0 if r < 2 else 11 - r
    return int(digits[10]) == d2


def hash_cpf(cpf: str) -> str:
    digits = re.sub(r"\D", "", cpf)
    return hashlib.sha256(digits.encode()).hexdigest()


# PBKDF2-HMAC-SHA256 at OWASP's current floor. A hash carries its own iteration
# count ("pbkdf2_sha256:<iterations>:<salt>:<hash>"), so raising it again only
# changes this constant. The legacy "<salt>:<hash>" shape means 260,000 and keeps
# verifying — including an ADMIN_PASSWORD_HASH pasted into an environment long
# ago. No "$" separators: .env loaders and compose files interpolate them.
PASSWORD_HASH_ALGORITHM = "pbkdf2_sha256"
PASSWORD_HASH_ITERATIONS = 600_000
LEGACY_PASSWORD_HASH_ITERATIONS = 260_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PASSWORD_HASH_ITERATIONS)
    return f"{PASSWORD_HASH_ALGORITHM}:{PASSWORD_HASH_ITERATIONS}:{salt.hex()}:{dk.hex()}"


def _parse_password_hash(hashed: str) -> tuple[int, bytes, str]:
    parts = hashed.split(":")
    if len(parts) == 4 and parts[0] == PASSWORD_HASH_ALGORITHM:
        iterations = int(parts[1])
        if iterations <= 0:
            raise ValueError("invalid iteration count")
        return iterations, bytes.fromhex(parts[2]), parts[3]
    if len(parts) == 2:
        return LEGACY_PASSWORD_HASH_ITERATIONS, bytes.fromhex(parts[0]), parts[1]
    raise ValueError("unknown password hash format")


def verify_password(password: str, hashed: str) -> bool:
    try:
        iterations, salt, dk_hex = _parse_password_hash(hashed)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
        return secrets.compare_digest(dk.hex(), dk_hex)
    except Exception:
        return False


def password_needs_rehash(hashed: str) -> bool:
    """True for a valid hash made with fewer iterations than the current floor."""

    try:
        iterations, _, _ = _parse_password_hash(hashed)
    except Exception:
        return False
    return iterations < PASSWORD_HASH_ITERATIONS


# ── API key encryption (see services/key_vault.py for the envelope format) ───

def account_lock_remaining_seconds(user: User) -> int:
    if user.locked_until is None:
        return 0
    remaining = (user.locked_until - datetime.utcnow()).total_seconds()
    return max(0, int(remaining))


def register_failed_login(user: User, session: Session) -> None:
    """Count a wrong password and lock the account once the count is reached."""

    user.failed_login_attempts += 1
    if user.failed_login_attempts >= MAX_FAILED_LOGINS:
        user.locked_until = datetime.utcnow() + timedelta(minutes=LOGIN_LOCK_MINUTES)
        user.failed_login_attempts = 0
    session.add(user)
    session.commit()


def clear_failed_logins(user: User, session: Session) -> None:
    if user.failed_login_attempts or user.locked_until:
        user.failed_login_attempts = 0
        user.locked_until = None
        session.add(user)
        session.commit()


def verify_admin_password_override(email: str, password: str) -> bool:
    if not ADMIN_EMAIL or not ADMIN_PASSWORD_HASH:
        return False
    if email.lower().strip() != ADMIN_EMAIL:
        return False
    return verify_password(password, ADMIN_PASSWORD_HASH)


def _derive_fernet_key() -> bytes:
    """Kept for the legacy envelope and for tests that assert the old shape."""

    return derive_fernet_key(SESSION_SECRET)


def encrypt_api_key(api_key: str) -> str:
    return key_vault.encrypt(api_key)


def decrypt_api_key(encrypted: str) -> str:
    return key_vault.decrypt(encrypted)


def mask_api_key(api_key: str) -> str:
    clean = api_key.strip()
    if len(clean) >= 8:
        return f"{clean[:4]}...{clean[-4:]}"
    return "****"


def validate_ai_provider(provider: str | None) -> str:
    normalized = (provider or "gemini").strip().lower()
    if normalized not in AI_PROVIDER_IDS:
        raise HTTPException(status_code=422, detail="Provedor de IA não suportado.")
    return normalized


def default_model_for_provider(provider: str) -> str:
    return AI_PROVIDER_DEFAULT_MODELS.get(provider, AI_PROVIDER_DEFAULT_MODELS["gemini"])


def build_ai_settings_schema(record: UserAISettings | None) -> UserAISettingsSchema:
    if record is None:
        return UserAISettingsSchema(
            provider="gemini",
            model=AI_PROVIDER_DEFAULT_MODELS["gemini"],
            has_api_key=False,
            use_global_key=False,
        )
    if record.use_global_key:
        return UserAISettingsSchema(
            provider=record.provider,
            model=record.model,
            base_url=record.base_url,
            has_api_key=False,
            use_global_key=True,
        )
    preview = "****"
    try:
        preview = mask_api_key(decrypt_api_key(record.api_key_encrypted))
    except InvalidToken:
        preview = "****"
    except Exception:
        preview = "****"
    return UserAISettingsSchema(
        provider=record.provider,
        model=record.model,
        base_url=record.base_url,
        has_api_key=True,
        api_key_preview=preview,
        use_global_key=False,
    )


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


def save_ai_settings_for_user(
    *,
    user_id: int,
    payload: UserAISettingsUpdateSchema,
    session: Session,
) -> UserAISettings:
    provider = validate_ai_provider(payload.provider)
    model = (payload.model or "").strip() or default_model_for_provider(provider)
    api_key = (payload.api_key or "").strip()
    use_global_key = bool(payload.use_global_key)
    base_url = (payload.base_url or "").strip() or None
    now = datetime.utcnow()

    record = get_user_ai_settings_record(user_id, session)
    if record is None:
        if not api_key and not use_global_key:
            raise HTTPException(status_code=422, detail="Chave de API obrigatória para salvar as configurações.")
        record = UserAISettings(
            user_id=user_id,
            provider=provider,
            api_key_encrypted=encrypt_api_key(api_key) if api_key else "",
            use_global_key=use_global_key,
            model=model,
            base_url=base_url,
            created_at=now,
            updated_at=now,
        )
    else:
        record.provider = provider
        if use_global_key:
            record.api_key_encrypted = ""
        elif api_key:
            record.api_key_encrypted = encrypt_api_key(api_key)
        elif not record.api_key_encrypted:
            raise HTTPException(status_code=422, detail="Chave de API obrigatória para salvar as configurações.")
        record.use_global_key = use_global_key
        record.model = model
        record.base_url = base_url
        record.updated_at = now

    session.add(record)
    session.commit()
    session.refresh(record)
    return record


def user_has_ai_credit(user: User) -> bool:
    return user.ai_unlimited or user_is_admin(user) or user.ai_credits > 0


DEFAULT_DAILY_AI_CREDITS = 3


def refresh_daily_ai_credits(session: Session, user: User) -> None:
    """Refill one account once per local calendar day."""

    today = activity_today()
    if user.ai_credits_reset_date == today:
        return
    user.ai_credits = max(0, user.ai_daily_credit_limit)
    user.ai_credits_used_today = 0
    user.ai_credits_reset_date = today
    session.add(user)
    session.commit()


def build_ai_credits_schema(user: User | None) -> dict:
    """The credit state as the account itself and the admin list both report it."""

    if user is None:
        return {
            "credits": 0,
            "used": 0,
            "total_used": 0,
            "daily_limit": 0,
            "unlimited": False,
            "metered": False,
        }
    unlimited = user.ai_unlimited or user_is_admin(user)
    return {
        "credits": user.ai_credits,
        "used": user.ai_credits_used_today,
        "total_used": user.ai_credits_used,
        "daily_limit": user.ai_daily_credit_limit,
        "unlimited": unlimited,
        # Only the administrator's own key is metered; an account paying for its
        # own key costs nothing and spends no credits.
        "metered": not unlimited,
    }


def _consume_ai_credit(user_id: int, session: Session) -> None:
    """Charge one credit for a generation the provider actually answered.

    Deliberately on the request session rather than a second one: the request
    already holds an open write transaction (the session row's last_seen_at), so
    a separate connection would just deadlock against it on SQLite.

    Committing here also commits whatever else that session has pending, which is
    safe at this point because every caller generates first and only then builds
    the rows it wants to store.
    """

    user = session.get(User, user_id)
    if user is None or user.ai_unlimited or user_is_admin(user):
        return
    # One UPDATE that adds to the stored values, not a read-modify-write in
    # Python: two generations finishing together each read the same balance and
    # the second write would drop one charge.
    session.exec(
        update(User)
        .where(User.id == user_id)
        .values(
            ai_credits=case((User.ai_credits > 0, User.ai_credits - 1), else_=0),
            ai_credits_used=User.ai_credits_used + 1,
            ai_credits_used_today=User.ai_credits_used_today + 1,
        )
        .execution_options(synchronize_session=False)
    )
    session.commit()
    session.expire(user)


def _reserve_objective_analysis_credit(
    user_id: int | None, session: Session, config: AIProviderConfig,
) -> tuple[AIProviderConfig, Callable[[], None] | None]:
    """Admit one metered objective call atomically, then release the DB lock.

    The normal provider hook charges after an answer. A concurrent objective
    call needs admission before the network call, so replace only its metered
    hook and refund failed calls on the same allowance day.
    """
    if user_id is None:
        return config, None
    settings = get_user_ai_settings_record(user_id, session)
    user = session.get(User, user_id)
    if settings is None or not settings.use_global_key or user is None or user.ai_unlimited or user_is_admin(user):
        session.rollback()
        return config, None
    reservation_date = user.ai_credits_reset_date
    debit = session.execute(update(User).where(User.id == user_id, User.ai_credits > 0,
                             User.ai_credits_reset_date == reservation_date)
                            .values(ai_credits=User.ai_credits - 1)
                            .execution_options(synchronize_session=False))
    if debit.rowcount != 1:
        session.rollback()
        raise HTTPException(status_code=402, detail=NO_AI_CREDITS_DETAIL)
    session.commit()
    answered = False

    def record_answer() -> None:
        nonlocal answered
        if answered:
            return
        answered = True
        session.execute(update(User).where(User.id == user_id).values(
            ai_credits_used=User.ai_credits_used + 1,
            ai_credits_used_today=case((User.ai_credits_reset_date == reservation_date,
                                       User.ai_credits_used_today + 1), else_=User.ai_credits_used_today),
        ).execution_options(synchronize_session=False))
        record_usage(session=session, user_id=user_id, kind=USAGE_AI_GENERATION,
                     provider=config.provider, model=config.model, cost_micros=AI_GENERATION_COST_MICROS)

    def refund_before_answer() -> None:
        if answered:
            return
        session.rollback()
        session.execute(update(User).where(User.id == user_id, User.ai_credits_reset_date == reservation_date)
                        .values(ai_credits=User.ai_credits + 1).execution_options(synchronize_session=False))
        session.commit()

    return replace(config, on_success=record_answer), refund_before_answer


# ── Entitlements and usage ────────────────────────────────────────────────────
# One AI call costs a fraction of a cent, so the per-call price is stored in
# millionths: rounding each call to a cent would turn a real monthly bill into
# zero. This is an estimate until the provider layer reports token counts — it
# is here so the number exists and can be corrected, rather than not existing.
AI_GENERATION_COST_MICROS = int(os.getenv("AI_GENERATION_COST_MICROS", "3000"))

# How much work one request may take on. A long-running server can afford the
# old ceiling of ten sequential AI calls; a host that cuts the request off at 60
# seconds cannot, and a truncated response is worse than a smaller honest one.
# Both are environment variables so the ceiling moves with the host rather than
# with a deploy.
# ── Where Kokoro is right now ─────────────────────────────────────────────────
# A named tunnel has a fixed hostname and KOKORO_URL just works. A quick tunnel
# does not: its address changes every restart, and environment variables are
# fixed for the life of a deployment. So the current address lives in a config
# row that the machine running the tunnel publishes and the server reads, cached
# briefly so this does not become a query per sentence.
KOKORO_URL_CONFIG_KEY = "kokoro_url"
KOKORO_URL_CACHE_TTL_SECONDS = int(os.getenv("KOKORO_URL_CACHE_TTL_SECONDS", "60"))
RUNTIME_SYNC_TOKEN = os.getenv("RUNTIME_SYNC_TOKEN", "").strip()
_kokoro_url_cache: tuple[float, str] = (0.0, "")


def resolve_kokoro_url(*, force_refresh: bool = False) -> str:
    """The address to send synthesis to, or "" to let the service use its own default."""

    static_url = os.getenv("KOKORO_URL", "").strip()
    if static_url:
        # A fixed address short-circuits everything below, which is what makes
        # the named-tunnel and quick-tunnel setups the same code path.
        return static_url

    global _kokoro_url_cache
    cached_at, cached_url = _kokoro_url_cache
    now = time.monotonic()
    if not force_refresh and cached_url and now - cached_at < KOKORO_URL_CACHE_TTL_SECONDS:
        return cached_url
    try:
        with Session(engine) as db:
            row = db.get(AppConfig, KOKORO_URL_CONFIG_KEY)
        resolved = (row.value if row else "").strip()
    except Exception:
        # A database hiccup should not silence audio: keep whatever we had.
        logger.warning("Could not read the Kokoro address; keeping the cached one", exc_info=True)
        return cached_url
    _kokoro_url_cache = (now, resolved)
    return resolved


MAX_LESSONS_PER_REQUEST = int(os.getenv("MAX_LESSONS_PER_REQUEST", "10"))
REQUEST_TIME_BUDGET_SECONDS = int(os.getenv("REQUEST_TIME_BUDGET_SECONDS", "600"))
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


def count_metered_generations(session: Session, user_id: int, *, period: str | None = None) -> int:
    """Generations charged to the platform key in the current period."""

    return int(
        session.exec(
            select(func.count(UsageRecord.id)).where(
                UsageRecord.user_id == user_id,
                UsageRecord.kind == USAGE_AI_GENERATION,
                UsageRecord.period_key == (period or period_key()),
            )
        ).one()
    )


def top_up_plan_credits(session: Session, user: User) -> None:
    """Give the account the credits its plan includes, once per period.

    Idempotent by design: the period the balance was last filled for is stored
    on the account, so calling this on every generation costs one comparison and
    fills nothing twice. Credits the administrator granted by hand are never
    taken away — the top-up raises the balance, it does not overwrite it.
    """

    if user.id is None or user.ai_unlimited:
        return
    entitlement = get_entitlement(session, user)
    allowance = entitlement.plan.monthly_ai_generations
    if allowance <= 0 or not entitlement.is_entitled:
        return
    current_period = period_key()
    if user.ai_credits_period == current_period:
        return
    user.ai_credits = max(user.ai_credits, allowance)
    user.ai_credits_period = current_period
    session.add(user)
    session.commit()


def get_subscription(session: Session, user_id: int) -> Subscription | None:
    return session.exec(select(Subscription).where(Subscription.user_id == user_id)).first()


def get_entitlement(session: Session, user: User | None) -> Entitlement:
    """What this account may do right now.

    An account with no subscription row is on the free plan. That is a valid
    state rather than a missing one, so signup creates nothing and the whole app
    works with billing switched off.
    """

    if user is None or user.id is None:
        return Entitlement(plan=billing_service.DEFAULT_PLAN, status=SUBSCRIPTION_ACTIVE)

    # The administrator is never limited by a plan: they would otherwise be able
    # to lock themselves out of their own instance.
    if user_is_admin(user):
        return Entitlement(plan=get_plan(billing_service.PLAN_STUDY), status=SUBSCRIPTION_ACTIVE)

    record = get_subscription(session, user.id)
    plan = get_plan(record.plan_code if record else None)
    status = effective_status(
        stored_status=record.status if record else SUBSCRIPTION_ACTIVE,
        trial_ends_at=record.trial_ends_at if record else None,
    )
    # A trial that ran out drops the account to the free plan rather than to
    # nothing: they keep reading what they already have.
    if status == SUBSCRIPTION_CANCELED:
        plan = billing_service.DEFAULT_PLAN
        status = SUBSCRIPTION_ACTIVE

    children = int(
        session.exec(
            select(func.count(ChildProfile.id)).where(ChildProfile.user_id == user.id)
        ).one()
    )
    return Entitlement(
        plan=plan,
        status=status,
        trial_ends_at=record.trial_ends_at if record else None,
        current_period_end=record.current_period_end if record else None,
        generations_used=count_metered_generations(session, user.id),
        children_count=children,
    )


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

        def charge_platform_key() -> None:
            _consume_ai_credit(user_id, session)
            record_usage(
                session=session,
                user_id=user_id,
                kind=USAGE_AI_GENERATION,
                provider=config.provider,
                model=config.model,
                cost_micros=AI_GENERATION_COST_MICROS,
            )

        return replace(config, on_success=charge_platform_key)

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


# ── Coding Curriculum endpoints ───────────────────────────────────────────────

def _get_topic_flashcard_lock(topic_id: int) -> threading.Lock:
    with _topic_flashcard_locks_guard:
        return _topic_flashcard_locks.setdefault(topic_id, threading.Lock())


def _get_topic_question_lock(topic_id: int) -> threading.Lock:
    with _topic_question_locks_guard:
        return _topic_question_locks.setdefault(topic_id, threading.Lock())


def _validate_topic_lesson_content(ai_content: object) -> dict:
    if (
        not isinstance(ai_content, dict)
        or not isinstance(ai_content.get("sections"), list)
        or not ai_content["sections"]
    ):
        raise HTTPException(
            status_code=422,
            detail="O tópico precisa ter seções válidas de conteúdo antes de gerar flashcards.",
        )
    try:
        validated = TopicAIContentSchema.model_validate(ai_content)
    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail="O conteúdo da aula está malformado e precisa ser regenerado.",
        ) from exc
    if any(not section.title.strip() or not section.body.strip() for section in validated.sections):
        raise HTTPException(
            status_code=422,
            detail="As seções da aula precisam ter título e conteúdo válidos.",
        )
    return validated.model_dump(exclude_none=True)


def _topic_question_generation_content(topic: ProgrammingTopic) -> dict:
    if isinstance(topic.ai_content, dict):
        try:
            return TopicAIContentSchema.model_validate(topic.ai_content).model_dump(exclude_none=True)
        except ValidationError:
            pass
    fallback_body = " ".join(((topic.notes or "").strip() or topic.title).split())
    return {
        "sections": [
            {
                "title": topic.title,
                "body": fallback_body,
                "code_example": None,
            }
        ]
    }


def _programming_topic_schema(session: Session, topic: ProgrammingTopic) -> ProgrammingTopicSchema:
    status = getattr(topic.status, "value", topic.status)
    flashcard_count = len(
        session.exec(select(ProgrammingFlashcard).where(ProgrammingFlashcard.topic_id == topic.id)).all()
    )
    return ProgrammingTopicSchema(
        id=topic.id or 0,
        subject_id=topic.subject_id,
        title=topic.title,
        order_index=topic.order_index,
        status=str(status),
        ai_content=topic.ai_content,
        notes=topic.notes,
        created_at=topic.created_at,
        updated_at=topic.updated_at,
        flashcard_count=flashcard_count,
        has_summary=bool((topic.summary or "").strip()),
        reading_progress=_topic_reading_progress(topic),
    )


def _topic_reading_progress(topic: ProgrammingTopic) -> Optional[TopicReadingProgressSchema]:
    # A malformed stored value must not break the whole topic response; the
    # reader simply starts over.
    try:
        return TopicReadingProgressSchema.model_validate(topic.reading_progress) if topic.reading_progress else None
    except ValueError:
        return None


def _programming_question_schema(question: ProgrammingQuestion) -> ProgrammingQuestionSchema:
    return ProgrammingQuestionSchema(
        id=question.id or 0,
        topic_id=question.topic_id,
        subject_id=question.subject_id,
        question=question.question,
        options=list(question.options or []),
        correct_option=question.correct_option,
        explanation=question.explanation,
        attempt_count=question.attempt_count,
        correct_count=question.correct_count,
        error_count=question.error_count,
        last_selected_option=question.last_selected_option,
        last_answered_at=question.last_answered_at,
        created_at=question.created_at,
    )


_QUESTION_OPTION_LABEL_ONLY_RE = re.compile(r"^[A-Da-d][\).:\-]?$")


def _programming_question_has_usable_options(question: ProgrammingQuestion) -> bool:
    options = [" ".join(str(option or "").split()) for option in list(question.options or [])]
    if len(options) != 4:
        return False
    if any(not option or _QUESTION_OPTION_LABEL_ONLY_RE.fullmatch(option) for option in options):
        return False
    if len({option.casefold() for option in options}) != 4:
        return False
    return question.correct_option in options


def _persist_programming_questions(
    session: Session,
    *,
    child_id: int,
    subject_id: int,
    topic_id: int,
    raw_questions: list[object],
    existing_questions: list[str],
    expected_count: int = 5,
) -> list[ProgrammingQuestion]:
    validated_questions = validate_programming_question_batch(
        raw_questions,
        expected_count=expected_count,
        existing_questions=existing_questions,
    )
    now = datetime.utcnow()
    created: list[ProgrammingQuestion] = []
    for question in validated_questions:
        record = ProgrammingQuestion(
            topic_id=topic_id,
            subject_id=subject_id,
            child_id=child_id,
            question=question.question,
            question_key=programming_question_key(question.question),
            options=question.options,
            correct_option=question.correct_option,
            explanation=question.explanation,
            created_at=now,
        )
        session.add(record)
        session.flush()
        created.append(record)
    return created


# The same curriculum endpoints serve two lists. Programming lives under
# /api/coding/ (the coding module); "Outras matérias" reaches the very same
# handlers under /api/general/ (the diverse module) — see the route copy at the
# end of this file. The prefix a request came in on says which list it means.
GENERAL_CURRICULUM_PREFIX = "/api/general/"


def request_curriculum_track(request: Request) -> str:
    if request.url.path.startswith(GENERAL_CURRICULUM_PREFIX):
        return GENERAL_TRACK
    return PROGRAMMING_TRACK


def subject_track(subject: ProgrammingSubject | None) -> str:
    if subject is not None and subject.track == GENERAL_TRACK:
        return GENERAL_TRACK
    return PROGRAMMING_TRACK


def curriculum_activity_type(subject: ProgrammingSubject | None, programming_type: str) -> str:
    """Studying a general subject counts for "Outras matérias", not for programming."""
    return "diverse" if subject_track(subject) == GENERAL_TRACK else programming_type


def curriculum_study_tab(subject: ProgrammingSubject | None) -> str:
    return "diverse" if subject_track(subject) == GENERAL_TRACK else "coding"


def request_discipline_id(request: Request, session: Session, child_id: int) -> int | None:
    """The discipline a general-list request is scoped to, checked against the child.

    Programming is a discipline of its own and never carries one. A general
    request without ``discipline_id`` reaches the subjects that have none, which
    only a database that skipped migration 0035 still holds.
    """
    if request_curriculum_track(request) != GENERAL_TRACK:
        return None
    raw = request.query_params.get("discipline_id")
    if raw in (None, ""):
        return None
    try:
        discipline_id = int(raw)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Disciplina inválida.") from exc
    discipline = session.get(StudyDiscipline, discipline_id)
    if discipline is None or discipline.child_id != child_id:
        raise HTTPException(status_code=404, detail="Disciplina não encontrada.")
    return discipline_id


def curriculum_scope(track: str, discipline_id: int | None):
    """The WHERE clauses that pick one list of subjects: programming or one discipline."""
    clauses = [ProgrammingSubject.track == track]
    if track == GENERAL_TRACK:
        clauses.append(
            ProgrammingSubject.discipline_id == discipline_id
            if discipline_id is not None
            else ProgrammingSubject.discipline_id.is_(None)
        )
    return clauses


def curriculum_ai_subject_name(session: Session, subject: ProgrammingSubject) -> str:
    """How a subject is named to the AI: "Francês: Gramática", not just "Gramática".

    A general subject is one part of its discipline; without the discipline the
    model cannot tell French grammar from Portuguese grammar.
    """
    if subject_track(subject) == GENERAL_TRACK and subject.discipline_id:
        discipline = session.get(StudyDiscipline, subject.discipline_id)
        if discipline is not None and discipline.name.casefold() != subject.name.casefold():
            return f"{discipline.name}: {subject.name}"
    return subject.name


CODING_SUBJECT_PAGE_SIZE = 10
CodingSubjectSort = Literal["last_used", "created_at", "alphabetical", "relevance"]


def _coding_subject_metrics(
    session: Session,
    child_id: int,
    subject_ids: list[int],
) -> dict[int, tuple[int, int, int]]:
    """Load card counters in two grouped queries instead of one query per card."""

    if not subject_ids:
        return {}

    topic_rows = session.exec(
        select(
            ProgrammingTopic.subject_id,
            func.count(ProgrammingTopic.id),
            func.coalesce(
                func.sum(
                    case(
                        (ProgrammingTopic.status.in_(("studied", "mastered")), 1),
                        else_=0,
                    )
                ),
                0,
            ),
        )
        .where(ProgrammingTopic.subject_id.in_(subject_ids))
        .group_by(ProgrammingTopic.subject_id)
    ).all()
    due_rows = session.exec(
        select(ProgrammingFlashcard.subject_id, func.count(CodingReviewItem.id))
        .select_from(CodingReviewItem)
        .join(
            ProgrammingFlashcard,
            ProgrammingFlashcard.id == CodingReviewItem.flashcard_id,
        )
        .where(
            CodingReviewItem.child_id == child_id,
            CodingReviewItem.next_review <= datetime.utcnow(),
            ProgrammingFlashcard.subject_id.in_(subject_ids),
        )
        .group_by(ProgrammingFlashcard.subject_id)
    ).all()

    topic_by_subject = {
        int(subject_id): (int(topic_count or 0), int(studied_count or 0))
        for subject_id, topic_count, studied_count in topic_rows
    }
    due_by_subject = {
        int(subject_id): int(due_count or 0)
        for subject_id, due_count in due_rows
    }
    return {
        subject_id: (
            topic_by_subject.get(subject_id, (0, 0))[0],
            topic_by_subject.get(subject_id, (0, 0))[1],
            due_by_subject.get(subject_id, 0),
        )
        for subject_id in subject_ids
    }


def _coding_subject_schema(
    subject: ProgrammingSubject,
    metrics: tuple[int, int, int] = (0, 0, 0),
) -> ProgrammingSubjectSchema:
    topic_count, studied_count, due_review_count = metrics
    return ProgrammingSubjectSchema(
        id=subject.id or 0,
        child_id=subject.child_id,
        name=subject.name,
        description=subject.description,
        context=subject.context,
        icon_emoji=subject.icon_emoji,
        relevance=subject.relevance,
        last_used_at=subject.last_used_at,
        track=subject_track(subject),
        discipline_id=subject.discipline_id,
        created_at=subject.created_at,
        topic_count=topic_count,
        studied_count=studied_count,
        due_review_count=due_review_count,
    )


def _coding_subject_schemas(
    session: Session,
    child_id: int,
    subjects: list[ProgrammingSubject],
) -> list[ProgrammingSubjectSchema]:
    ids = [subject.id or 0 for subject in subjects]
    metrics = _coding_subject_metrics(session, child_id, ids)
    return [
        _coding_subject_schema(subject, metrics.get(subject.id or 0, (0, 0, 0)))
        for subject in subjects
    ]


def _coding_subject_totals(
    session: Session, child_id: int, track: str = PROGRAMMING_TRACK, discipline_id: int | None = None
) -> tuple[int, int, int]:
    topic_count, studied_count = session.exec(
        select(
            func.count(ProgrammingTopic.id),
            func.coalesce(
                func.sum(
                    case(
                        (ProgrammingTopic.status.in_(("studied", "mastered")), 1),
                        else_=0,
                    )
                ),
                0,
            ),
        )
        .select_from(ProgrammingTopic)
        .join(
            ProgrammingSubject,
            ProgrammingSubject.id == ProgrammingTopic.subject_id,
        )
        .where(ProgrammingSubject.child_id == child_id, *curriculum_scope(track, discipline_id))
    ).one()
    due_review_count = session.exec(
        select(func.count(CodingReviewItem.id))
        .select_from(CodingReviewItem)
        .join(
            ProgrammingFlashcard,
            ProgrammingFlashcard.id == CodingReviewItem.flashcard_id,
        )
        .join(
            ProgrammingSubject,
            ProgrammingSubject.id == ProgrammingFlashcard.subject_id,
        )
        .where(
            CodingReviewItem.child_id == child_id,
            CodingReviewItem.next_review <= datetime.utcnow(),
            ProgrammingFlashcard.child_id == child_id,
            *curriculum_scope(track, discipline_id),
        )
    ).one()
    return int(topic_count or 0), int(studied_count or 0), int(due_review_count or 0)


def _ensure_coding_subjects(session: Session, child_id: int, track: str = PROGRAMMING_TRACK) -> None:
    # Only the programming list has a legacy per-date shape to rebuild from.
    if track != PROGRAMMING_TRACK:
        return
    existing = session.exec(
        select(ProgrammingSubject.id).where(
            ProgrammingSubject.child_id == child_id,
            ProgrammingSubject.track == PROGRAMMING_TRACK,
        ).limit(1)
    ).first()
    if existing is None:
        _materialize_legacy_coding_curriculum(session, child_id)


# ── Disciplines of "Outras disciplinas" ───────────────────────────────────────


def _discipline_schema(session: Session, discipline: StudyDiscipline) -> StudyDisciplineSchema:
    subject_count = int(
        session.exec(
            select(func.count(ProgrammingSubject.id)).where(ProgrammingSubject.discipline_id == discipline.id)
        ).one()
        or 0
    )
    return StudyDisciplineSchema(
        id=discipline.id or 0,
        name=discipline.name,
        description=discipline.description,
        icon_emoji=discipline.icon_emoji,
        subject_count=subject_count,
        created_at=discipline.created_at,
    )


def _owned_discipline(session: Session, discipline_id: int, child_id: int) -> StudyDiscipline:
    discipline = session.get(StudyDiscipline, discipline_id)
    if discipline is None or discipline.child_id != child_id:
        raise HTTPException(status_code=404, detail="Disciplina não encontrada.")
    return discipline


@app.get("/api/general/disciplines", response_model=list[StudyDisciplineSchema])
def list_study_disciplines(request: Request, session: Session = Depends(get_session)) -> list[StudyDisciplineSchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    disciplines = session.exec(
        select(StudyDiscipline)
        .where(StudyDiscipline.child_id == child.id)
        .order_by(func.lower(StudyDiscipline.name), StudyDiscipline.id)
    ).all()
    return [_discipline_schema(session, discipline) for discipline in disciplines]


@app.post("/api/general/disciplines", response_model=StudyDisciplineSchema, status_code=201)
def create_study_discipline(
    payload: CreateStudyDisciplineSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyDisciplineSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    name = " ".join(payload.name.split())
    duplicate = session.exec(
        select(StudyDiscipline.id).where(
            StudyDiscipline.child_id == child.id,
            func.lower(StudyDiscipline.name) == name.lower(),
        )
    ).first()
    if duplicate is not None:
        raise HTTPException(status_code=409, detail="Você já tem uma disciplina com esse nome.")
    discipline = StudyDiscipline(
        child_id=child.id or 0,
        name=name,
        description=(payload.description or "").strip() or None,
        icon_emoji=(payload.icon_emoji or "").strip() or None,
    )
    session.add(discipline)
    session.commit()
    session.refresh(discipline)
    return _discipline_schema(session, discipline)


@app.put("/api/general/disciplines/{discipline_id}", response_model=StudyDisciplineSchema)
def update_study_discipline(
    discipline_id: int,
    payload: UpdateStudyDisciplineSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyDisciplineSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    discipline = _owned_discipline(session, discipline_id, child.id or 0)
    if payload.name is not None:
        discipline.name = " ".join(payload.name.split())
    if payload.description is not None:
        discipline.description = payload.description.strip() or None
    if payload.icon_emoji is not None:
        discipline.icon_emoji = payload.icon_emoji.strip() or None
    session.add(discipline)
    session.commit()
    session.refresh(discipline)
    return _discipline_schema(session, discipline)


@app.delete("/api/general/disciplines/{discipline_id}", status_code=204)
def delete_study_discipline(
    discipline_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> None:
    """Remove a discipline with every subject in it, like removing each subject."""
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    discipline = _owned_discipline(session, discipline_id, child.id or 0)
    for subject in session.exec(
        select(ProgrammingSubject).where(ProgrammingSubject.discipline_id == discipline.id)
    ).all():
        _delete_subject_tree(session, subject)
    session.flush()
    session.delete(discipline)
    session.commit()


@app.get("/api/coding/subjects", response_model=list[ProgrammingSubjectSchema])
def list_coding_subjects(request: Request, session: Session = Depends(get_session)) -> list[ProgrammingSubjectSchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    track = request_curriculum_track(request)
    discipline_id = request_discipline_id(request, session, child_id)
    _ensure_coding_subjects(session, child_id, track)
    subjects = session.exec(
        select(ProgrammingSubject)
        .where(ProgrammingSubject.child_id == child_id, *curriculum_scope(track, discipline_id))
        .order_by(ProgrammingSubject.id)
    ).all()
    return _coding_subject_schemas(session, child_id, list(subjects))


@app.get("/api/coding/subjects/page", response_model=ProgrammingSubjectPageSchema)
def page_coding_subjects(
    request: Request,
    page: int = Query(default=1, ge=1),
    sort: CodingSubjectSort = Query(default="last_used"),
    session: Session = Depends(get_session),
) -> ProgrammingSubjectPageSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    track = request_curriculum_track(request)
    discipline_id = request_discipline_id(request, session, child_id)
    _ensure_coding_subjects(session, child_id, track)

    total = int(
        session.exec(
            select(func.count(ProgrammingSubject.id)).where(
                ProgrammingSubject.child_id == child_id,
                *curriculum_scope(track, discipline_id),
            )
        ).one()
        or 0
    )
    total_pages = max(1, (total + CODING_SUBJECT_PAGE_SIZE - 1) // CODING_SUBJECT_PAGE_SIZE)
    page = min(page, total_pages)

    query = select(ProgrammingSubject).where(
        ProgrammingSubject.child_id == child_id,
        *curriculum_scope(track, discipline_id),
    )
    if sort == "alphabetical":
        query = query.order_by(func.lower(ProgrammingSubject.name), ProgrammingSubject.id)
    elif sort == "created_at":
        query = query.order_by(ProgrammingSubject.created_at.desc(), ProgrammingSubject.id.desc())
    elif sort == "relevance":
        query = query.order_by(
            ProgrammingSubject.relevance.desc(),
            ProgrammingSubject.last_used_at.is_(None),
            ProgrammingSubject.last_used_at.desc(),
            func.lower(ProgrammingSubject.name),
        )
    else:
        query = query.order_by(
            ProgrammingSubject.last_used_at.is_(None),
            ProgrammingSubject.last_used_at.desc(),
            ProgrammingSubject.created_at.desc(),
            ProgrammingSubject.id.desc(),
        )

    subjects = session.exec(
        query.offset((page - 1) * CODING_SUBJECT_PAGE_SIZE).limit(CODING_SUBJECT_PAGE_SIZE)
    ).all()
    topic_count, studied_count, due_review_count = _coding_subject_totals(session, child_id, track, discipline_id)
    return ProgrammingSubjectPageSchema(
        items=_coding_subject_schemas(session, child_id, list(subjects)),
        page=page,
        page_size=CODING_SUBJECT_PAGE_SIZE,
        total=total,
        total_pages=total_pages,
        topic_count=topic_count,
        studied_count=studied_count,
        due_review_count=due_review_count,
    )


@app.get("/api/coding/subjects/{subject_id}", response_model=ProgrammingSubjectSchema)
def get_coding_subject(
    subject_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingSubjectSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = session.get(ProgrammingSubject, subject_id)
    # A deep link opens a subject by id; it must not pull one list's subject
    # into the other list's screen.
    if (
        subject is None
        or subject.child_id != child.id
        or subject_track(subject) != request_curriculum_track(request)
    ):
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")
    metrics = _coding_subject_metrics(session, child.id or 0, [subject_id])
    return _coding_subject_schema(subject, metrics.get(subject_id, (0, 0, 0)))


@app.post("/api/coding/subjects", response_model=ProgrammingSubjectSchema, status_code=201)
def create_coding_subject(
    payload: CreateProgrammingSubjectSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingSubjectSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    discipline_id = request_discipline_id(request, session, child.id or 0)
    subject = ProgrammingSubject(
        child_id=child.id or 0,
        discipline_id=discipline_id,
        name=payload.name.strip(),
        description=(payload.description or "").strip() or None,
        context=(payload.context or "").strip() or None,
        icon_emoji=(payload.icon_emoji or "").strip() or None,
        track=request_curriculum_track(request),
        created_at=datetime.utcnow(),
    )
    session.add(subject)
    session.commit()
    session.refresh(subject)
    return ProgrammingSubjectSchema(
        id=subject.id or 0, child_id=subject.child_id, name=subject.name,
        description=subject.description, context=subject.context, icon_emoji=subject.icon_emoji,
        relevance=subject.relevance, last_used_at=subject.last_used_at,
        track=subject_track(subject),
        discipline_id=subject.discipline_id,
        created_at=subject.created_at,
        topic_count=0,
        studied_count=0,
        due_review_count=0,
    )


@app.post("/api/coding/subjects/suggest", response_model=SuggestedSubjectSchema)
def suggest_coding_subject(
    request: Request,
    payload: SuggestSubjectRequestSchema | None = None,
    session: Session = Depends(get_session),
) -> SuggestedSubjectSchema:
    """Propose the next subject in a logical study order. Nothing is saved.

    The reader sees the proposal in the "Nova matéria" form and decides; the AI
    only looks at what is already on this list and how far each subject went.
    """
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    track = request_curriculum_track(request)
    discipline_id = request_discipline_id(request, session, child_id)
    discipline = session.get(StudyDiscipline, discipline_id) if discipline_id else None
    discipline_name = discipline.name if discipline else ""
    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.",
        )
    subjects = list(
        session.exec(
            select(ProgrammingSubject)
            .where(ProgrammingSubject.child_id == child_id, *curriculum_scope(track, discipline_id))
            .order_by(ProgrammingSubject.created_at, ProgrammingSubject.id)
        ).all()
    )
    metrics = _coding_subject_metrics(session, child_id, [subject.id or 0 for subject in subjects])
    existing = []
    for subject in subjects:
        topic_count, studied_count, _ = metrics.get(subject.id or 0, (0, 0, 0))
        existing.append(
            {
                "name": subject.name,
                "progress": f"{studied_count} de {topic_count} tópicos estudados",
            }
        )
    user_context = sanitize_context(payload.context if payload else "")
    session.rollback()
    try:
        suggestion = suggest_next_subject(
            track=track,
            existing_subjects=existing,
            user_context=user_context,
            ai_config=ai_config,
            discipline_name=discipline_name,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return SuggestedSubjectSchema(**suggestion)


@app.put("/api/coding/subjects/{subject_id}", response_model=ProgrammingSubjectSchema)
def update_coding_subject(
    subject_id: int,
    payload: UpdateProgrammingSubjectSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingSubjectSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = session.get(ProgrammingSubject, subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")
    if payload.name is not None:
        subject.name = payload.name.strip()
    if payload.description is not None:
        subject.description = payload.description.strip() or None
    if payload.context is not None:
        subject.context = payload.context.strip() or None
    if payload.icon_emoji is not None:
        subject.icon_emoji = payload.icon_emoji.strip() or None
    if payload.relevance is not None:
        subject.relevance = payload.relevance
    session.add(subject)
    session.commit()
    session.refresh(subject)
    topics = session.exec(select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject.id)).all()
    return ProgrammingSubjectSchema(
        id=subject.id or 0, child_id=subject.child_id, name=subject.name,
        description=subject.description, context=subject.context, icon_emoji=subject.icon_emoji,
        relevance=subject.relevance, last_used_at=subject.last_used_at,
        track=subject_track(subject),
        discipline_id=subject.discipline_id,
        created_at=subject.created_at,
        topic_count=len(topics),
        studied_count=sum(1 for t in topics if t.status in ("studied", "mastered")),
        due_review_count=count_due_coding_items(session, child.id or 0, subject_id=subject.id),
    )


@app.post("/api/coding/subjects/{subject_id}/use", response_model=ProgrammingSubjectSchema)
def mark_coding_subject_used(
    subject_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingSubjectSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = session.get(ProgrammingSubject, subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")
    subject.last_used_at = datetime.utcnow()
    session.add(subject)
    session.commit()
    session.refresh(subject)
    metrics = _coding_subject_metrics(session, child.id or 0, [subject_id])
    return _coding_subject_schema(subject, metrics.get(subject_id, (0, 0, 0)))


@app.delete("/api/coding/subjects/{subject_id}", status_code=204)
def delete_coding_subject(
    subject_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> None:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = session.get(ProgrammingSubject, subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")
    _delete_subject_tree(session, subject)
    session.commit()


def _delete_subject_tree(session: Session, subject: ProgrammingSubject) -> None:
    """Remove a subject with its topics, questions, flashcards and their review state."""
    subject_id = subject.id
    topics = session.exec(select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject_id)).all()
    for topic in topics:
        questions = session.exec(select(ProgrammingQuestion).where(ProgrammingQuestion.topic_id == topic.id)).all()
        for question in questions:
            session.delete(question)
        flashcards = session.exec(select(ProgrammingFlashcard).where(ProgrammingFlashcard.topic_id == topic.id)).all()
        for fc in flashcards:
            for ri in session.exec(select(CodingReviewItem).where(CodingReviewItem.flashcard_id == fc.id)).all():
                session.delete(ri)
            session.delete(fc)
        session.delete(topic)
    for config in session.exec(select(CodingDeckConfig).where(CodingDeckConfig.subject_id == subject_id)).all():
        session.delete(config)
    session.delete(subject)


@app.get("/api/coding/subjects/{subject_id}/topics", response_model=list[ProgrammingTopicSchema])
def list_coding_topics(
    subject_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> list[ProgrammingTopicSchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = session.get(ProgrammingSubject, subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")
    topics = sorted(
        session.exec(select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject_id)).all(),
        key=lambda t: t.order_index,
    )
    if subject.description == _RESTORED_CODING_SUBJECT_DESCRIPTION:
        seeded_any = False
        child_id = child.id or 0
        for topic in topics:
            seeded_any = _seed_content_for_restored_topic(
                session,
                child_id=child_id,
                subject=subject,
                topic=topic,
            ) or seeded_any
        if seeded_any:
            session.commit()
            topics = sorted(
                session.exec(select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject_id)).all(),
                key=lambda t: t.order_index,
            )
    return [_programming_topic_schema(session, t) for t in topics]


@app.post("/api/coding/subjects/{subject_id}/topics/generate", response_model=ProgrammingTopicSchema, status_code=201)
def generate_coding_subject_topic(
    subject_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingTopicSchema:
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = session.get(ProgrammingSubject, subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")

    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.",
        )

    existing_topics = sorted(
        session.exec(select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject_id)).all(),
        key=lambda t: t.order_index,
    )
    history_context = build_topic_history_context(existing_topics)
    try:
        content = generate_topic_ai_content(
            subject_name=curriculum_ai_subject_name(session, subject),
            topic_title="",
            ai_config=ai_config,
            previous_context=(
                history_context
                or "- No topics exist yet; choose the first fundamental topic for this subject"
            ),
            user_context=subject.context or "",
            track=subject_track(subject),
        )
        content = validate_initial_topic_content(
            content,
            require_title=True,
            require_code=subject_track(subject) == PROGRAMMING_TRACK,
        )
        title = content.title or ""
        existing_normalized = {topic.title.casefold().strip() for topic in existing_topics}
        if title.casefold() in existing_normalized:
            raise ValueError("AI suggested a topic title that already exists")
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    now = datetime.utcnow()
    topic = ProgrammingTopic(
        subject_id=subject_id,
        title=title,
        order_index=len(existing_topics),
        status="not_started",
        ai_content=content.model_dump(exclude_none=True),
        created_at=now,
        updated_at=now,
    )
    session.add(topic)
    session.flush()
    for fc_draft in content.flashcards:
        fc = ProgrammingFlashcard(
            topic_id=topic.id or 0,
            subject_id=subject_id,
            child_id=child.id or 0,
            front=fc_draft.front[:500],
            back=fc_draft.back[:2000],
            code_example=(fc_draft.code_example or "")[:3000] or None,
            created_at=now,
        )
        session.add(fc)
        session.flush()
        seed_coding_review_item(session, child.id or 0, fc.id or 0)
    _persist_programming_questions(
        session,
        child_id=child.id or 0,
        subject_id=subject_id,
        topic_id=topic.id or 0,
        raw_questions=list(content.quiz),
        existing_questions=[],
    )
    session.commit()
    session.refresh(topic)
    return _programming_topic_schema(session, topic)


@app.post(
    "/api/coding/subjects/{subject_id}/topics/generate-outline",
    response_model=list[ProgrammingTopicSchema],
    status_code=201,
)
def generate_coding_course_outline(
    subject_id: int,
    request: Request,
    payload: GenerateCourseOutlineSchema | None = None,
    session: Session = Depends(get_session),
) -> list[ProgrammingTopicSchema]:
    """Add the next lessons of the subject as a course, in study order.

    One AI call plans the titles; each lesson's content is written later, when
    the student opens it, so a ten-lesson course does not cost ten generations
    up front and the later lessons can build on what was actually studied.
    """
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = session.get(ProgrammingSubject, subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")
    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.",
        )
    payload = payload or GenerateCourseOutlineSchema()
    existing_topics = sorted(
        session.exec(select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject_id)).all(),
        key=lambda item: item.order_index,
    )
    subject_name = curriculum_ai_subject_name(session, subject)
    subject_context = subject.context or ""
    track = subject_track(subject)
    existing_titles = [topic.title for topic in existing_topics]

    # Close the read transaction before the external provider call.
    session.rollback()
    try:
        titles = suggest_course_outline(
            subject_name=subject_name,
            subject_context=subject_context,
            existing_titles=existing_titles,
            count=payload.count,
            user_context=payload.context or "",
            track=track,
            ai_config=ai_config,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    current = session.exec(select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject_id)).all()
    next_index = max((topic.order_index for topic in current), default=-1) + 1
    known = {topic.title.casefold().strip() for topic in current}
    now = datetime.utcnow()
    created: list[ProgrammingTopic] = []
    for title in titles:
        if title.casefold().strip() in known:
            continue
        topic = ProgrammingTopic(
            subject_id=subject_id,
            title=title,
            order_index=next_index,
            status="not_started",
            created_at=now,
            updated_at=now,
        )
        session.add(topic)
        created.append(topic)
        next_index += 1
    session.commit()
    for topic in created:
        session.refresh(topic)
    return [_programming_topic_schema(session, topic) for topic in created]


@app.post("/api/coding/subjects/{subject_id}/topics", response_model=ProgrammingTopicSchema, status_code=201)
def create_coding_topic(
    subject_id: int,
    payload: CreateProgrammingTopicSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingTopicSchema:
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = session.get(ProgrammingSubject, subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")
    existing_topics = sorted(
        session.exec(
            select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject_id)
        ).all(),
        key=lambda item: item.order_index,
    )
    existing_count = len(existing_topics)
    order_index = payload.order_index if payload.order_index is not None else existing_count
    now = datetime.utcnow()
    content: TopicAIContentSchema | None = None
    if payload.generate_ai:
        ai_config = _get_user_ai_config(user_session, session)
        if ai_config:
            try:
                topic_context = sanitize_context(payload.context)
                context_text = "\n".join(
                    part
                    for part in ((subject.context or "").strip(), topic_context)
                    if part
                )
                content = generate_topic_ai_content(
                    subject_name=curriculum_ai_subject_name(session, subject),
                    topic_title=payload.title.strip(),
                    ai_config=ai_config,
                    previous_context=build_topic_history_context(existing_topics),
                    user_context=context_text,
                    track=subject_track(subject),
                )
                content = validate_initial_topic_content(
                    content,
                    require_code=subject_track(subject) == PROGRAMMING_TRACK,
                )
            except (RuntimeError, ValueError) as exc:
                session.rollback()
                raise HTTPException(status_code=502, detail=str(exc)) from exc

    topic = ProgrammingTopic(
        subject_id=subject_id,
        title=payload.title.strip(),
        order_index=order_index,
        status="not_started",
        ai_content=content.model_dump(exclude_none=True) if content is not None else None,
        created_at=now,
        updated_at=now,
    )
    try:
        session.add(topic)
        session.flush()
        if content is not None:
            for fc_draft in content.flashcards:
                fc = ProgrammingFlashcard(
                    topic_id=topic.id or 0,
                    subject_id=subject_id,
                    child_id=child.id or 0,
                    front=fc_draft.front[:500],
                    back=fc_draft.back[:2000],
                    code_example=(fc_draft.code_example or "")[:3000] or None,
                    created_at=now,
                )
                session.add(fc)
                session.flush()
                seed_coding_review_item(session, child.id or 0, fc.id or 0)
            _persist_programming_questions(
                session,
                child_id=child.id or 0,
                subject_id=subject_id,
                topic_id=topic.id or 0,
                raw_questions=list(content.quiz),
                existing_questions=[],
            )
        session.commit()
        session.refresh(topic)
    except Exception:
        session.rollback()
        raise
    return _programming_topic_schema(session, topic)


@app.put("/api/coding/topics/{topic_id}", response_model=ProgrammingTopicSchema)
def update_coding_topic(
    topic_id: int,
    payload: UpdateProgrammingTopicSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingTopicSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = session.get(ProgrammingTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    if payload.title is not None:
        topic.title = payload.title.strip()
    if payload.order_index is not None:
        topic.order_index = payload.order_index
    previous_status = topic.status
    if payload.status is not None:
        if payload.status not in VALID_TOPIC_STATUSES:
            raise HTTPException(status_code=422, detail="Status inválido. Use: not_started, studied, mastered.")
        topic.status = payload.status
    if payload.notes is not None:
        topic.notes = payload.notes
    if payload.ai_content is not None:
        topic.ai_content = payload.ai_content
    if payload.reading_progress is not None:
        progress = payload.reading_progress
        previous_progress = topic.reading_progress if isinstance(topic.reading_progress, dict) else {}
        previous_max = to_nonnegative_int(
            previous_progress.get("max_step", previous_progress.get("step_index", 0))
        )
        topic.reading_progress = {
            "step_index": progress.step_index,
            "favorites": sorted(set(progress.favorites)),
            # The furthest part ever reached, kept server side so paging back and
            # forth does not count the same parts twice towards the daily goal.
            "max_step": max(previous_max, progress.step_index),
        }
        record_reading_parts(
            session,
            child=child,
            subject=subject,
            parts=progress.step_index - previous_max,
        )
    # Turning a page is not editing the topic, so it must not reorder "recent".
    if payload.model_dump(exclude_unset=True).keys() - {"reading_progress"}:
        topic.updated_at = datetime.utcnow()
    session.add(topic)

    # Saying "já estudei isto" is a deliberate act of studying, and it used to
    # leave no trace at all: the day's log and the heatmap stayed empty for it.
    # Only forward moves are logged, so correcting a status back does not write
    # a second event.
    if topic.status != previous_status and topic.status in TOPIC_STATUS_PROGRESS_LABELS:
        add_daily_activity(
            session,
            child_id=child.id or 0,
            activity_type=curriculum_activity_type(subject, "coding_topic"),
            activity_title=(
                f"{TOPIC_STATUS_PROGRESS_LABELS[topic.status]}: {topic.title}"
            ),
            activity_id=topic.id,
            result_details={
                "subject_id": subject.id,
                "subject_name": subject.name,
                "topic_id": topic.id,
                "topic_name": topic.title,
                "status": topic.status,
                "previous_status": previous_status,
            },
        )
    # The "Controle de estudos" lists every studied topic, so it follows the
    # status (and the title) from here.
    if topic.status != previous_status or payload.title is not None:
        sync_topic_log_entry(session, child=child, subject=subject, topic=topic)
    session.commit()
    session.refresh(topic)
    return _programming_topic_schema(session, topic)


@app.post("/api/coding/topics/{topic_id}/reading/deepen", response_model=DeepenCodingReadingResponseSchema)
def deepen_coding_topic_reading(
    topic_id: int,
    payload: DeepenCodingReadingRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> DeepenCodingReadingResponseSchema:
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = session.get(ProgrammingTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.",
        )

    step_payload = payload.model_dump(exclude_none=True)
    user_question = sanitize_context(payload.user_question)
    subject_name = curriculum_ai_subject_name(session, subject)
    track = subject_track(subject)
    topic_title = topic.title

    # The deepening answer is intentionally ephemeral: close any read
    # transaction before the external provider call and do not write afterward.
    session.rollback()
    try:
        content = deepen_coding_reading_step(
            subject_name=subject_name,
            topic_title=topic_title,
            step_payload=step_payload,
            user_question=user_question,
            ai_config=ai_config,
            track=track,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return DeepenCodingReadingResponseSchema(content=content)


def _topic_for_child(session: Session, topic_id: int, child) -> ProgrammingTopic:
    topic = session.get(ProgrammingTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    return topic


@app.post("/api/coding/topics/{topic_id}/summary", response_model=TopicSummarySchema)
def summarize_coding_topic(
    topic_id: int,
    request: Request,
    regenerate: bool = False,
    session: Session = Depends(get_session),
) -> TopicSummarySchema:
    """The revision sheet of one topic, generated once and then reused.

    The subject sheet is the join of these, so a stored sheet is returned as it
    is: adding a topic later costs one call for that topic instead of redoing
    the whole subject, and an edited sheet is never silently overwritten.
    """
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = _topic_for_child(session, topic_id, child)
    stored = (topic.summary or "").strip()
    if stored and not regenerate:
        return TopicSummarySchema(
            topic_id=topic.id or 0,
            title=topic.title,
            content=stored,
            updated_at=topic.summary_updated_at,
        )

    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.",
        )
    subject = session.get(ProgrammingSubject, topic.subject_id)
    digest = build_summary_digest([topic])
    if not digest:
        raise HTTPException(
            status_code=422,
            detail="Este tópico ainda não tem aula gerada para resumir.",
        )
    subject_name = curriculum_ai_subject_name(session, subject) if subject else ""
    subject_context = (subject.context if subject else "") or ""
    topic_title = topic.title

    # Close the read transaction before the external provider call.
    session.rollback()
    try:
        content = summarize_topic_essentials(
            subject_name=subject_name,
            topic_title=topic_title,
            subject_context=subject_context,
            topic_digest=digest,
            ai_config=ai_config,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    topic = session.get(ProgrammingTopic, topic_id)
    topic.summary = content
    topic.summary_updated_at = datetime.utcnow()
    session.add(topic)
    session.commit()
    session.refresh(topic)
    return TopicSummarySchema(
        topic_id=topic.id or 0,
        title=topic.title,
        content=content,
        updated_at=topic.summary_updated_at,
    )


@app.put("/api/coding/topics/{topic_id}/summary", response_model=TopicSummarySchema)
def update_coding_topic_summary(
    topic_id: int,
    payload: UpdateTopicSummarySchema,
    request: Request,
    session: Session = Depends(get_session),
) -> TopicSummarySchema:
    """Save the reader's own wording. The subject sheet joins whatever is stored."""
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = _topic_for_child(session, topic_id, child)
    content = payload.content.strip()
    if not content:
        raise HTTPException(status_code=422, detail="O resumo não pode ficar vazio.")
    topic.summary = content
    topic.summary_updated_at = datetime.utcnow()
    session.add(topic)
    session.commit()
    session.refresh(topic)
    return TopicSummarySchema(
        topic_id=topic.id or 0,
        title=topic.title,
        content=content,
        updated_at=topic.summary_updated_at,
    )


@app.get("/api/coding/subjects/{subject_id}/summary", response_model=SubjectSummaryResponseSchema)
def get_coding_subject_summary(
    subject_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> SubjectSummaryResponseSchema:
    """The subject sheet: the topic sheets joined in study order.

    Nothing is generated here. Topics still missing a sheet come back in
    `pending`, so the caller can fill exactly those - a newly added topic costs
    one call, not a rewrite of the whole subject.
    """
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = session.get(ProgrammingSubject, subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")

    topics = session.exec(
        select(ProgrammingTopic)
        .where(ProgrammingTopic.subject_id == subject_id)
        .order_by(ProgrammingTopic.order_index, ProgrammingTopic.id)
    ).all()
    summarisable = subject_topics_with_lessons(topics)
    entries = [(topic.title, topic.summary) for topic in summarisable if (topic.summary or "").strip()]
    pending = [
        PendingSummaryTopicSchema(topic_id=topic.id or 0, title=topic.title)
        for topic in summarisable
        if not (topic.summary or "").strip()
    ]
    return SubjectSummaryResponseSchema(
        content=join_topic_summaries(subject.name, entries) if entries else "",
        topic_count=len(summarisable),
        summarized_count=len(entries),
        pending=pending,
        estimated_credits=len(pending),
    )

# ── Exam simulado ─────────────────────────────────────────────────────────────


def _exam_schema(exam: Exam) -> ExamSchema:
    return ExamSchema(
        id=exam.id or 0,
        code=exam.code,
        name=exam.name,
        subject_id=exam.subject_id,
        question_count=exam.question_count,
        duration_minutes=exam.duration_minutes,
        passing_percent=exam.passing_percent,
        domains=[ExamDomainSchema(**domain) for domain in (exam.domains or [])],
        created_at=exam.created_at,
    )


def _exam_question_schema(question: ExamQuestion) -> ExamQuestionSchema:
    return ExamQuestionSchema(
        id=question.id or 0,
        exam_id=question.exam_id,
        domain=question.domain,
        question=question.question,
        options=list(question.options or []),
        correct_options=list(question.correct_options or []),
        response_type=question.response_type,
        explanation=question.explanation,
        reference_url=question.reference_url,
        difficulty=question.difficulty,
        created_at=question.created_at,
    )


def _exam_attempt_schema(attempt: ExamAttempt) -> ExamAttemptSchema:
    return ExamAttemptSchema(
        id=attempt.id or 0,
        exam_id=attempt.exam_id,
        status=attempt.status,
        started_at=attempt.started_at,
        finished_at=attempt.finished_at,
        duration_seconds=attempt.duration_seconds,
        question_count=attempt.question_count,
        correct_count=attempt.correct_count,
        score_percent=attempt.score_percent,
        passed=attempt.passed,
        domain_breakdown=dict(attempt.domain_breakdown or {}),
    )


def _active_exam_attempt(session: Session, exam_id: int, child_id: int) -> Optional[ExamAttempt]:
    """The open sitting to resume, and there must be only one.

    Before sittings could be resumed, every reopen started another attempt, so a
    database can hold several in-progress rows for one exam with the real work
    scattered among them. The one with the most answers wins and the rest are
    abandoned, which recovers the progress and leaves a single open attempt.
    """
    open_attempts = list(
        session.exec(
            select(ExamAttempt)
            .where(
                ExamAttempt.exam_id == exam_id,
                ExamAttempt.child_id == child_id,
                ExamAttempt.status == "in_progress",
            )
            .order_by(ExamAttempt.started_at.desc())
        ).all()
    )
    if not open_attempts:
        return None
    if len(open_attempts) == 1:
        return open_attempts[0]

    def answered(attempt: ExamAttempt) -> int:
        return len(
            [
                answer
                for answer in session.exec(
                    select(ExamAttemptAnswer).where(ExamAttemptAnswer.attempt_id == attempt.id)
                ).all()
                if answer.selected_options
            ]
        )

    # Most progress first; ties go to whichever started last.
    ranked = sorted(open_attempts, key=lambda a: (answered(a), a.started_at), reverse=True)
    keeper = ranked[0]
    for stale in ranked[1:]:
        stale.status = "abandoned"
        session.add(stale)
    session.commit()
    session.refresh(keeper)
    return keeper


def _attempt_payload(
    session: Session, attempt: ExamAttempt, exam: Exam, *, resumed: bool
) -> ExamAttemptStartSchema:
    """The open sitting, in the order it was drawn, with what was already marked."""
    answers = list(
        session.exec(
            select(ExamAttemptAnswer)
            .where(ExamAttemptAnswer.attempt_id == attempt.id)
            .order_by(ExamAttemptAnswer.order_index)
        ).all()
    )
    questions_by_id = {
        question.id: question
        for question in session.exec(
            select(ExamQuestion).where(
                ExamQuestion.id.in_([answer.exam_question_id for answer in answers] or [0])
            )
        ).all()
    }
    return ExamAttemptStartSchema(
        attempt=_exam_attempt_schema(attempt),
        exam=_exam_schema(exam),
        questions=[
            ExamAttemptQuestionSchema(
                id=question.id or 0,
                order_index=answer.order_index,
                domain=question.domain,
                question=question.question,
                options=list(question.options or []),
                response_type=question.response_type,
            )
            for answer in answers
            if (question := questions_by_id.get(answer.exam_question_id)) is not None
        ],
        answers=[
            ExamAttemptAnswerStateSchema(
                exam_question_id=answer.exam_question_id,
                selected_options=list(answer.selected_options or []),
            )
            for answer in answers
            if answer.selected_options
        ],
        seconds_remaining=remaining_seconds(
            attempt.started_at, exam.duration_minutes, datetime.utcnow()
        ),
        resumed=resumed,
    )


def _require_exam(session: Session, exam_id: int, child_id: int) -> Exam:
    exam = session.get(Exam, exam_id)
    if exam is None or exam.child_id != child_id:
        raise HTTPException(status_code=404, detail="Simulado não encontrado.")
    return exam


def _require_attempt(session: Session, attempt_id: int, child_id: int) -> ExamAttempt:
    attempt = session.get(ExamAttempt, attempt_id)
    if attempt is None or attempt.child_id != child_id:
        raise HTTPException(status_code=404, detail="Tentativa não encontrada.")
    return attempt


def _exam_pool(session: Session, exam_id: int) -> list[ExamQuestion]:
    return list(
        session.exec(
            select(ExamQuestion)
            .where(ExamQuestion.exam_id == exam_id)
            .order_by(ExamQuestion.id)
        ).all()
    )


@app.get("/api/exams", response_model=list[ExamOverviewSchema])
def list_exams(
    request: Request,
    session: Session = Depends(get_session),
) -> list[ExamOverviewSchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    exams = session.exec(
        select(Exam).where(Exam.child_id == child.id).order_by(Exam.name)
    ).all()

    overviews: list[ExamOverviewSchema] = []
    for exam in exams:
        pool = _exam_pool(session, exam.id or 0)
        by_domain: dict[str, int] = {}
        for question in pool:
            by_domain[question.domain] = by_domain.get(question.domain, 0) + 1
        domains = [
            ExamPoolDomainSchema(
                name=domain["name"],
                weight=domain["weight"],
                available=by_domain.get(domain["name"], 0),
                target=round(domain["weight"] * exam.question_count),
            )
            for domain in (exam.domains or [])
        ]
        attempts = session.exec(
            select(ExamAttempt).where(
                ExamAttempt.exam_id == exam.id,
                ExamAttempt.child_id == child.id,
                ExamAttempt.status == "finished",
            )
        ).all()
        scores = [attempt.score_percent for attempt in attempts if attempt.score_percent is not None]
        open_attempt = _active_exam_attempt(session, exam.id or 0, child.id or 0)
        overviews.append(
            ExamOverviewSchema(
                exam=_exam_schema(exam),
                pool_size=len(pool),
                pool_by_domain=domains,
                best_score_percent=max(scores) if scores else None,
                attempts_count=len(attempts),
                active_attempt_id=open_attempt.id if open_attempt else None,
                active_seconds_remaining=(
                    remaining_seconds(open_attempt.started_at, exam.duration_minutes, datetime.utcnow())
                    if open_attempt
                    else None
                ),
            )
        )
    return overviews


def _subject_exam_slot(
    session: Session, child_id: int, area: str, subject_name: str
) -> tuple[Exam | None, str]:
    """The simulado a subject maps to, and the name it has or would get.

    The source área is kept in ``code``, so a programming subject and a free
    subject that share a name never pour into the same pool: the second one gets
    the área appended to its name instead.
    """

    candidates = (
        subject_exam_name(subject_name),
        subject_exam_name(f"{subject_name} ({EXAM_SOURCE_AREA_LABELS[area]})"),
    )
    for name in candidates:
        exam = session.exec(select(Exam).where(Exam.child_id == child_id, Exam.name == name)).first()
        if exam is None:
            return None, name
        if exam.code == area:
            return exam, name
    raise HTTPException(status_code=409, detail="Já existe um simulado com o nome desta matéria.")


def _exam_source_records(
    session: Session, child: ChildProfile, payload: CreateExamFromSubjectSchema
) -> tuple[str, int | None, list[dict]]:
    """The subject's multiple-choice questions in the exam shape, topic as domain."""

    if payload.area in ("coding", "general"):
        subject = session.get(ProgrammingSubject, payload.subject_id) if payload.subject_id else None
        expected_track = GENERAL_TRACK if payload.area == "general" else PROGRAMMING_TRACK
        if subject is None or subject.child_id != child.id or subject_track(subject) != expected_track:
            raise HTTPException(status_code=404, detail="Matéria não encontrada.")
        topic_titles = {
            topic.id: topic.title
            for topic in session.exec(
                select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject.id)
            ).all()
        }
        programming_rows = session.exec(
            select(ProgrammingQuestion)
            .where(
                ProgrammingQuestion.subject_id == subject.id,
                ProgrammingQuestion.child_id == child.id,
            )
            .order_by(ProgrammingQuestion.id)
        ).all()
        records = [
            study_question_to_exam_record(
                domain=topic_titles.get(row.topic_id) or DEFAULT_DOMAIN,
                question=row.question,
                options=row.options,
                correct_option=row.correct_option,
                explanation=row.explanation,
            )
            for row in programming_rows
        ]
        return subject.name, subject.id, records

    subject_name = " ".join(payload.subject_name.split())
    study_rows = (
        session.exec(
            select(StudyQuestion)
            .where(
                StudyQuestion.child_id == child.id,
                StudyQuestion.area == payload.area,
                StudyQuestion.subject_name == subject_name,
            )
            .order_by(StudyQuestion.id)
        ).all()
        if subject_name
        else []
    )
    if not study_rows:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")
    records = [
        study_question_to_exam_record(
            domain=row.topic_title,
            question=row.question,
            options=row.options,
            correct_option=row.correct_option,
            explanation=row.explanation,
        )
        for row in study_rows
    ]
    return study_rows[0].subject_name, None, records


@app.get("/api/exams/sources", response_model=list[ExamSourceSchema])
def list_exam_sources(
    request: Request,
    session: Session = Depends(get_session),
) -> list[ExamSourceSchema]:
    """Every subject that already has questions, so any of them can become a simulado."""

    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0

    counted: list[tuple[str, int | None, str, int]] = []
    for area in ("english", "diverse"):
        rows = session.exec(
            select(StudyQuestion.subject_name, func.count(StudyQuestion.id))
            .where(StudyQuestion.child_id == child_id, StudyQuestion.area == area)
            .group_by(StudyQuestion.subject_name)
            .order_by(StudyQuestion.subject_name)
        ).all()
        counted.extend((area, None, name, count) for name, count in rows)
    curriculum_areas = [("general", GENERAL_TRACK)]
    if account_has_coding_enabled(request, session):
        curriculum_areas.append(("coding", PROGRAMMING_TRACK))
    for area, track in curriculum_areas:
        rows = session.exec(
            select(ProgrammingSubject.id, ProgrammingSubject.name, func.count(ProgrammingQuestion.id))
            .join(ProgrammingQuestion, ProgrammingQuestion.subject_id == ProgrammingSubject.id)
            .where(
                ProgrammingSubject.child_id == child_id,
                ProgrammingSubject.track == track,
                ProgrammingQuestion.child_id == child_id,
            )
            .group_by(ProgrammingSubject.id, ProgrammingSubject.name)
            .order_by(ProgrammingSubject.name)
        ).all()
        counted.extend((area, subject_id, name, count) for subject_id, name, count in rows)

    sources: list[ExamSourceSchema] = []
    for area, subject_id, name, count in counted:
        try:
            exam, _ = _subject_exam_slot(session, child_id, area, name)
        except HTTPException:
            exam = None
        sources.append(
            ExamSourceSchema(
                area=area,
                subject_id=subject_id,
                subject_name=name,
                question_count=int(count),
                exam_id=exam.id if exam else None,
            )
        )
    return sources


@app.post("/api/exams/from-subject", response_model=ExamFromSubjectResultSchema)
def create_exam_from_subject(
    payload: CreateExamFromSubjectSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ExamFromSubjectResultSchema:
    """Build — or refresh — the simulado of any subject from the questions it has.

    The questions are copied into the exam pool rather than referenced: an attempt
    keeps pointing at the exact question it drew even if the study question is
    later regenerated. Calling this again only adds what is new, and a legacy
    question that breaks the exam contract is skipped instead of failing the rest.
    """

    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    if payload.area == "coding" and not account_has_coding_enabled(request, session):
        raise HTTPException(status_code=403, detail="Ative o módulo de programação para usar essas questões.")

    subject_name, subject_id, records = _exam_source_records(session, child, payload)
    exam, exam_name = _subject_exam_slot(session, child.id or 0, payload.area, subject_name)
    existing = [question.question for question in _exam_pool(session, exam.id or 0)] if exam else []
    accepted, skipped = import_exam_questions(records, existing_questions=existing)
    if exam is None and not accepted:
        raise HTTPException(
            status_code=422,
            detail="Essa matéria ainda não tem questões de múltipla escolha válidas. Gere questões nela primeiro.",
        )

    if exam is None:
        exam = Exam(
            child_id=child.id or 0,
            subject_id=subject_id,
            code=payload.area,
            name=exam_name,
            question_count=payload.question_count,
            duration_minutes=duration_minutes_for(payload.question_count),
            passing_percent=payload.passing_percent,
            domains=[],
        )
    else:
        exam.question_count = payload.question_count
        exam.duration_minutes = duration_minutes_for(payload.question_count)
        exam.passing_percent = payload.passing_percent
        exam.updated_at = datetime.utcnow()
    session.add(exam)
    session.flush()

    for question in accepted:
        session.add(
            ExamQuestion(
                exam_id=exam.id or 0,
                domain=question.domain,
                question=question.question,
                question_key=question.question_key,
                options=question.options,
                correct_options=question.correct_options,
                response_type=question.response_type,
                explanation=question.explanation,
                reference_url=question.reference_url,
                difficulty=question.difficulty,
            )
        )
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=409, detail="Esse simulado acabou de ser atualizado. Tente de novo."
        ) from exc
    session.refresh(exam)
    return ExamFromSubjectResultSchema(
        exam=_exam_schema(exam),
        imported=len(accepted),
        skipped=skipped,
        pool_size=len(_exam_pool(session, exam.id or 0)),
    )


@app.post("/api/exams", response_model=ExamSchema, status_code=201)
def create_exam(
    payload: CreateExamSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ExamSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    try:
        domains = normalize_domains([domain.model_dump() for domain in payload.domains])
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if payload.subject_id is not None:
        subject = session.get(ProgrammingSubject, payload.subject_id)
        if subject is None or subject.child_id != child.id:
            raise HTTPException(status_code=404, detail="Matéria não encontrada.")

    exam = Exam(
        child_id=child.id or 0,
        subject_id=payload.subject_id,
        code=" ".join(payload.code.split()),
        name=" ".join(payload.name.split()),
        question_count=payload.question_count,
        duration_minutes=duration_minutes_for(payload.question_count),
        passing_percent=payload.passing_percent,
        domains=domains,
    )
    session.add(exam)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="Já existe um simulado com esse nome.") from exc
    session.refresh(exam)
    return _exam_schema(exam)


@app.post("/api/exams/{exam_id}/attempts", response_model=ExamAttemptStartSchema, status_code=201)
def start_exam_attempt(
    exam_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> ExamAttemptStartSchema:
    """Resume the open sitting, or draw a new one by blueprint.

    Closing the exam by accident must not cost the attempt, so an in-progress one
    is handed back as it was: same questions, same order, same answers, and a
    clock counted from when it started rather than from now.

    The questions come back without correct_options or explanation: sending the
    answer key while the sitting is open would defeat the exam.
    """
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    exam = _require_exam(session, exam_id, child.id or 0)

    open_attempt = _active_exam_attempt(session, exam_id, child.id or 0)
    if open_attempt is not None:
        return _attempt_payload(session, open_attempt, exam, resumed=True)

    pool = _exam_pool(session, exam_id)
    if not pool:
        raise HTTPException(
            status_code=422,
            detail="Este simulado ainda não tem questões. Adicione questões antes de começar.",
        )
    try:
        drawn = sample_by_blueprint(pool, exam.domains or [], exam.question_count)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    attempt = ExamAttempt(
        exam_id=exam_id,
        child_id=child.id or 0,
        status="in_progress",
        started_at=datetime.utcnow(),
        question_count=len(drawn),
    )
    session.add(attempt)
    session.flush()
    for order_index, question in enumerate(drawn):
        session.add(
            ExamAttemptAnswer(
                attempt_id=attempt.id or 0,
                exam_question_id=question.id or 0,
                order_index=order_index,
                selected_options=[],
                correct=False,
            )
        )
    session.commit()
    session.refresh(attempt)

    return _attempt_payload(session, attempt, exam, resumed=False)


@app.post("/api/exams/attempts/{attempt_id}/answers", status_code=204)
def record_exam_answer(
    attempt_id: int,
    payload: ExamAnswerSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> None:
    """Store one answer. Deliberately returns nothing: no feedback mid-exam."""
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    attempt = _require_attempt(session, attempt_id, child.id or 0)
    if attempt.status != "in_progress":
        raise HTTPException(status_code=409, detail="Esta tentativa já foi encerrada.")

    answer = session.exec(
        select(ExamAttemptAnswer).where(
            ExamAttemptAnswer.attempt_id == attempt_id,
            ExamAttemptAnswer.exam_question_id == payload.exam_question_id,
        )
    ).first()
    if answer is None:
        raise HTTPException(status_code=404, detail="Questão não faz parte desta tentativa.")

    question = session.get(ExamQuestion, payload.exam_question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Questão não encontrada.")

    valid_options = {option.casefold(): option for option in (question.options or [])}
    selected: list[str] = []
    for option in payload.selected_options:
        match = valid_options.get(" ".join(str(option).split()).casefold())
        if match is None:
            raise HTTPException(status_code=422, detail="Alternativa inválida para esta questão.")
        if match not in selected:
            selected.append(match)

    answer.selected_options = selected
    # Graded here so finishing stays a pure aggregation, but never returned yet.
    answer.correct = grade_answer(selected, question.correct_options or [])
    answer.answered_at = datetime.utcnow()
    session.add(answer)
    session.commit()


@app.post("/api/exams/attempts/{attempt_id}/finish", response_model=ExamAttemptResultSchema)
def finish_exam_attempt(
    attempt_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> ExamAttemptResultSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    attempt = _require_attempt(session, attempt_id, child.id or 0)
    exam = _require_exam(session, attempt.exam_id, child.id or 0)

    answers = list(
        session.exec(
            select(ExamAttemptAnswer)
            .where(ExamAttemptAnswer.attempt_id == attempt_id)
            .order_by(ExamAttemptAnswer.order_index)
        ).all()
    )
    questions_by_id = {
        question.id: question
        for question in session.exec(
            select(ExamQuestion).where(
                ExamQuestion.id.in_([answer.exam_question_id for answer in answers] or [0])
            )
        ).all()
    }

    drawn = [questions_by_id[answer.exam_question_id] for answer in answers if answer.exam_question_id in questions_by_id]
    correct_ids = {
        answer.exam_question_id
        for answer in answers
        if answer.correct and answer.exam_question_id in questions_by_id
    }

    if attempt.status == "in_progress":
        finished_at = datetime.utcnow()
        exam_subject = session.get(ProgrammingSubject, exam.subject_id) if exam.subject_id else None
        percent = score_percent(len(correct_ids), len(answers))
        attempt.status = "finished"
        attempt.finished_at = finished_at
        attempt.duration_seconds = max(0, int((finished_at - attempt.started_at).total_seconds()))
        attempt.correct_count = len(correct_ids)
        attempt.score_percent = percent
        attempt.passed = has_passed(percent, exam.passing_percent)
        attempt.domain_breakdown = build_domain_breakdown(drawn, correct_ids)
        add_daily_activity(
            session,
            child_id=child.id or 0,
            activity_type="exam",
            activity_title=f"Simulado: {exam.name}",
            activity_date=activity_date_for(finished_at),
            activity_id=exam.id,
            result_score=float(percent),
            result_details={
                "exam_id": exam.id,
                "exam_name": exam.name,
                "subject_name": exam_subject.name if exam_subject else None,
                "correct": len(correct_ids),
                "total": len(answers),
                "passed": attempt.passed,
                "passing_percent": exam.passing_percent,
                "questions": [
                    {
                        "question_number": answer.order_index + 1,
                        "question_id": answer.exam_question_id,
                        "question": questions_by_id[answer.exam_question_id].question,
                        "domain": questions_by_id[answer.exam_question_id].domain,
                        "selected_options": list(answer.selected_options or []),
                        "correct": bool(answer.correct),
                    }
                    for answer in answers
                    if answer.exam_question_id in questions_by_id
                ],
            },
            duration_seconds=attempt.duration_seconds,
        )
        session.add(attempt)
        session.commit()
        session.refresh(attempt)

    review = [
        ExamAttemptReviewItemSchema(
            question=_exam_question_schema(questions_by_id[answer.exam_question_id]),
            selected_options=list(answer.selected_options or []),
            correct=answer.correct,
        )
        for answer in answers
        if answer.exam_question_id in questions_by_id
    ]
    return ExamAttemptResultSchema(
        attempt=_exam_attempt_schema(attempt), exam=_exam_schema(exam), review=review
    )


@app.get("/api/exams/{exam_id}/attempts", response_model=list[ExamAttemptSchema])
def list_exam_attempts(
    exam_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> list[ExamAttemptSchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    _require_exam(session, exam_id, child.id or 0)
    attempts = session.exec(
        select(ExamAttempt)
        .where(ExamAttempt.exam_id == exam_id, ExamAttempt.child_id == child.id)
        .order_by(ExamAttempt.started_at.desc())
    ).all()
    return [_exam_attempt_schema(attempt) for attempt in attempts]


@app.get("/api/coding/topics/{topic_id}/questions", response_model=list[ProgrammingQuestionSchema])
def list_topic_questions(
    topic_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> list[ProgrammingQuestionSchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = session.get(ProgrammingTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="TÃ³pico nÃ£o encontrado.")
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="TÃ³pico nÃ£o encontrado.")
    questions = session.exec(
        select(ProgrammingQuestion)
        .where(ProgrammingQuestion.topic_id == topic_id)
        .order_by(ProgrammingQuestion.id)
    ).all()
    questions = [question for question in questions if _programming_question_has_usable_options(question)]
    return [_programming_question_schema(question) for question in questions]


@app.post("/api/coding/questions/{question_id}/attempt", response_model=ProgrammingQuestionAttemptResultSchema)
def submit_topic_question_attempt(
    question_id: int,
    payload: ProgrammingQuestionAttemptSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingQuestionAttemptResultSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    question = session.get(ProgrammingQuestion, question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Questão não encontrada.")
    subject = session.get(ProgrammingSubject, question.subject_id)
    if subject is None or subject.child_id != child.id or question.child_id != child.id:
        raise HTTPException(status_code=404, detail="Questão não encontrada.")
    if not _programming_question_has_usable_options(question):
        raise HTTPException(status_code=422, detail="Questão sem alternativas completas. Gere novas questões para este tópico.")

    selected_option = " ".join(payload.selected_option.split())
    if not selected_option:
        raise HTTPException(status_code=422, detail="Selecione uma alternativa.")
    if selected_option not in list(question.options or []):
        raise HTTPException(status_code=422, detail="Alternativa inválida para esta questão.")

    answered_at = datetime.utcnow()
    correct = selected_option == question.correct_option
    question.attempt_count = (question.attempt_count or 0) + 1
    if correct:
        question.correct_count = (question.correct_count or 0) + 1
    else:
        question.error_count = (question.error_count or 0) + 1
    question.last_selected_option = selected_option
    question.last_answered_at = answered_at
    topic = session.get(ProgrammingTopic, question.topic_id)
    add_daily_activity(
        session,
        child_id=child.id or 0,
        activity_type="question",
        activity_title=f"Questão: {topic.title if topic else subject.name}",
        activity_id=question.id,
        result_score=100.0 if correct else 0.0,
        result_details={
            "area": "diverse" if subject_track(subject) == GENERAL_TRACK else "coding",
            "subject_id": subject.id,
            "subject_name": subject.name,
            "topic_id": question.topic_id,
            "question_id": question.id,
            "question": question.question,
            "selected_option": selected_option,
            "correct": correct,
        },
    )
    session.add(question)
    session.commit()
    session.refresh(question)
    return ProgrammingQuestionAttemptResultSchema(
        question_id=question.id or 0,
        correct=correct,
        attempt_count=question.attempt_count,
        correct_count=question.correct_count,
        error_count=question.error_count,
        last_selected_option=question.last_selected_option or selected_option,
        last_answered_at=question.last_answered_at or answered_at,
    )


@app.post("/api/coding/topics/{topic_id}/questions/generate", response_model=list[ProgrammingQuestionSchema])
def generate_topic_questions(
    topic_id: int,
    payload: GenerateProgrammingQuestionsSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> list[ProgrammingQuestionSchema]:
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = session.get(ProgrammingTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="TÃ³pico nÃ£o encontrado.")
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="TÃ³pico nÃ£o encontrado.")
    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="ConfiguraÃ§Ã£o de IA nÃ£o encontrada. Configure sua chave de API em ConfiguraÃ§Ãµes.",
        )

    existing_questions = session.exec(
        select(ProgrammingQuestion)
        .where(ProgrammingQuestion.topic_id == topic_id)
        .order_by(ProgrammingQuestion.id)
    ).all()
    existing_prompts = [question.question for question in existing_questions]
    user_context = sanitize_context(payload.context)
    child_id = child.id or 0
    subject_id = subject.id or 0
    subject_name = curriculum_ai_subject_name(session, subject)
    track = subject_track(subject)
    topic_title = topic.title
    ai_content = _topic_question_generation_content(topic)

    session.rollback()
    try:
        raw_questions = generate_additional_topic_questions(
            subject_name=subject_name,
            topic_title=topic_title,
            ai_content=ai_content,
            existing_questions=existing_prompts,
            user_context=user_context,
            ai_config=ai_config,
            track=track,
        )
        validate_programming_question_batch(
            raw_questions,
            expected_count=5,
            existing_questions=existing_prompts,
        )
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    created: list[ProgrammingQuestion] = []
    with _generation_lock(session, "topic_question", topic_id):
        try:
            current_topic = session.get(ProgrammingTopic, topic_id)
            if current_topic is None:
                raise HTTPException(status_code=404, detail="TÃ³pico nÃ£o encontrado.")
            current_subject = session.get(ProgrammingSubject, current_topic.subject_id)
            if (
                current_subject is None
                or current_subject.id != subject_id
                or current_subject.child_id != child_id
            ):
                raise HTTPException(status_code=404, detail="TÃ³pico nÃ£o encontrado.")
            current_questions = session.exec(
                select(ProgrammingQuestion)
                .where(ProgrammingQuestion.topic_id == topic_id)
                .order_by(ProgrammingQuestion.id)
            ).all()
            created = _persist_programming_questions(
                session,
                child_id=child_id,
                subject_id=subject_id,
                topic_id=topic_id,
                raw_questions=raw_questions,
                existing_questions=[question.question for question in current_questions],
            )
            session.commit()
        except ValueError as exc:
            session.rollback()
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        except IntegrityError as exc:
            session.rollback()
            raise HTTPException(status_code=409, detail="A IA tentou repetir uma questÃ£o deste tÃ³pico. Tente gerar novamente.") from exc
        except HTTPException:
            session.rollback()
            raise
        except Exception:
            session.rollback()
            raise

    for question in created:
        session.refresh(question)
    return [_programming_question_schema(question) for question in created]


# ── Study questions (diverse subjects and English) ─────────────────────────────


def _study_question_schema(question: StudyQuestion) -> StudyQuestionSchema:
    return StudyQuestionSchema(
        id=question.id or 0,
        area=question.area,  # type: ignore[arg-type]
        subject_name=question.subject_name,
        topic_key=question.topic_key,
        topic_title=question.topic_title,
        question=question.question,
        options=list(question.options or []),
        correct_option=question.correct_option,
        explanation=question.explanation,
        attempt_count=question.attempt_count,
        correct_count=question.correct_count,
        error_count=question.error_count,
        last_selected_option=question.last_selected_option,
        last_answered_at=question.last_answered_at,
        created_at=question.created_at,
    )


def _study_question_has_usable_options(question: StudyQuestion) -> bool:
    options = [" ".join(str(option or "").split()) for option in list(question.options or [])]
    if len(options) != 4:
        return False
    if any(not option or _QUESTION_OPTION_LABEL_ONLY_RE.fullmatch(option) for option in options):
        return False
    if len({option.casefold() for option in options}) != 4:
        return False
    return question.correct_option in options


def _diverse_lesson_source_content(
    session: Session, *, child_id: int, subject_name: str, topic_key: str
) -> str:
    """Study material for a diverse lesson, from the most recent day holding it.

    A diverse subject only exists as a name inside DiverseDay.custom_subjects, so
    the lesson is located by scanning recent days newest first, the same way the
    diverse catalog is built.
    """
    records = session.exec(
        select(DiverseDay)
        .where(DiverseDay.child_id == child_id)
        .order_by(DiverseDay.study_date.desc())
        .limit(60)
    ).all()
    wanted_name = " ".join(subject_name.split()).casefold()
    for record in records:
        for subject in normalize_subjects(record.custom_subjects or []):
            if " ".join(str(subject.get("name") or "").split()).casefold() != wanted_name:
                continue
            topics_by_id = {
                str(topic.get("id") or ""): topic
                for topic in subject.get("topics") or []
                if isinstance(topic, dict)
            }
            for lesson in subject.get("lessons") or []:
                if str(lesson.get("id") or "") != topic_key:
                    continue
                blocks = [str(lesson.get("title") or "")]
                for linked_id in lesson.get("topic_ids") or []:
                    topic = topics_by_id.get(str(linked_id))
                    if not topic:
                        continue
                    blocks.append(str(topic.get("topic") or ""))
                    blocks.append(str(topic.get("answer") or ""))
                return build_source_content(blocks)
    raise HTTPException(status_code=404, detail="Lição não encontrada para esta matéria.")


def resolve_english_lesson_topic_key(topic_key: str) -> int:
    normalized_key = str(topic_key or "").strip()
    if normalized_key.startswith("grammar:"):
        normalized_key = normalized_key.removeprefix("grammar:").strip()
    try:
        return int(normalized_key)
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail="Lição de inglês inválida.") from exc


def _english_lesson_source_content(session: Session, *, child_id: int, topic_key: str) -> str:
    lesson_id = resolve_english_lesson_topic_key(topic_key)
    lesson = session.get(Lesson, lesson_id)
    if lesson is None or (lesson.child_id is not None and lesson.child_id != child_id):
        raise HTTPException(status_code=404, detail="Lição de inglês não encontrada.")
    blocks = [lesson.title, lesson.theme, lesson.objective]
    content = lesson.content if isinstance(lesson.content, dict) else {}
    blocks.append(json.dumps(content, ensure_ascii=False))
    return build_source_content(blocks)


def _study_question_source_content(
    session: Session, *, child_id: int, area: str, subject_name: str, topic_key: str
) -> str:
    if area == "english":
        return _english_lesson_source_content(session, child_id=child_id, topic_key=topic_key)
    return _diverse_lesson_source_content(
        session, child_id=child_id, subject_name=subject_name, topic_key=topic_key
    )


def _list_study_questions(
    session: Session, *, child_id: int, area: str, subject_name: str, topic_key: str
) -> list[StudyQuestion]:
    return list(
        session.exec(
            select(StudyQuestion)
            .where(
                StudyQuestion.child_id == child_id,
                StudyQuestion.area == area,
                StudyQuestion.subject_name == subject_name,
                StudyQuestion.topic_key == topic_key,
            )
            .order_by(StudyQuestion.id)
        ).all()
    )


@app.get("/api/study/questions", response_model=list[StudyQuestionSchema])
def list_study_questions(
    request: Request,
    area: str,
    subject_name: str,
    topic_key: str,
    session: Session = Depends(get_session),
) -> list[StudyQuestionSchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    if area not in {"diverse", "english"}:
        raise HTTPException(status_code=422, detail="Área de estudo inválida.")
    questions = _list_study_questions(
        session,
        child_id=child.id or 0,
        area=area,
        subject_name=" ".join(subject_name.split()),
        topic_key=topic_key.strip(),
    )
    return [
        _study_question_schema(question)
        for question in questions
        if _study_question_has_usable_options(question)
    ]


@app.post("/api/study/questions/{question_id}/attempt", response_model=StudyQuestionAttemptResultSchema)
def submit_study_question_attempt(
    question_id: int,
    payload: StudyQuestionAttemptSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyQuestionAttemptResultSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    question = session.get(StudyQuestion, question_id)
    if question is None or question.child_id != child.id:
        raise HTTPException(status_code=404, detail="Questão não encontrada.")
    if not _study_question_has_usable_options(question):
        raise HTTPException(
            status_code=422,
            detail="Questão sem alternativas completas. Gere novas questões para esta lição.",
        )

    selected_option = " ".join(payload.selected_option.split())
    if not selected_option:
        raise HTTPException(status_code=422, detail="Selecione uma alternativa.")
    if selected_option not in list(question.options or []):
        raise HTTPException(status_code=422, detail="Alternativa inválida para esta questão.")

    answered_at = datetime.utcnow()
    correct = selected_option == question.correct_option
    question.attempt_count = (question.attempt_count or 0) + 1
    if correct:
        question.correct_count = (question.correct_count or 0) + 1
    else:
        question.error_count = (question.error_count or 0) + 1
    question.last_selected_option = selected_option
    question.last_answered_at = answered_at
    add_daily_activity(
        session,
        child_id=child.id or 0,
        activity_type="question",
        activity_title=f"Questão: {question.topic_title}",
        activity_id=question.id,
        result_score=100.0 if correct else 0.0,
        result_details={
            "area": question.area,
            "subject_name": question.subject_name,
            "topic_key": question.topic_key,
            "question_id": question.id,
            "question": question.question,
            "selected_option": selected_option,
            "correct": correct,
        },
    )
    session.add(question)
    session.commit()
    session.refresh(question)
    return StudyQuestionAttemptResultSchema(
        question_id=question.id or 0,
        correct=correct,
        attempt_count=question.attempt_count,
        correct_count=question.correct_count,
        error_count=question.error_count,
        last_selected_option=question.last_selected_option or selected_option,
        last_answered_at=question.last_answered_at or answered_at,
    )


@app.post("/api/study/questions/generate", response_model=list[StudyQuestionSchema])
def generate_study_question_batch(
    payload: GenerateStudyQuestionsSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> list[StudyQuestionSchema]:
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    subject_name = " ".join(payload.subject_name.split())
    topic_title = " ".join(payload.topic_title.split())
    topic_key = payload.topic_key.strip()

    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.",
        )

    source_content = _study_question_source_content(
        session,
        child_id=child_id,
        area=payload.area,
        subject_name=subject_name,
        topic_key=topic_key,
    )
    existing = _list_study_questions(
        session,
        child_id=child_id,
        area=payload.area,
        subject_name=subject_name,
        topic_key=topic_key,
    )
    existing_prompts = [question.question for question in existing]
    user_context = sanitize_context(payload.context)

    session.rollback()
    try:
        raw_questions = generate_study_questions(
            area=payload.area,
            subject_name=subject_name,
            topic_title=topic_title,
            source_content=source_content,
            existing_questions=existing_prompts,
            user_context=user_context,
            ai_config=ai_config,
        )
        validated = validate_study_question_batch(
            raw_questions,
            expected_count=QUESTIONS_PER_BATCH,
            existing_questions=existing_prompts,
        )
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    now = datetime.utcnow()
    created: list[StudyQuestion] = []
    try:
        for question in validated:
            record = StudyQuestion(
                child_id=child_id,
                area=payload.area,
                subject_name=subject_name,
                topic_key=topic_key,
                topic_title=topic_title,
                question=question.question,
                question_key=programming_question_key(question.question),
                options=question.options,
                correct_option=question.correct_option,
                explanation=question.explanation,
                created_at=now,
            )
            session.add(record)
            session.flush()
            created.append(record)
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="Estas questões já foram salvas. Recarregue e tente novamente.",
        ) from exc
    except Exception:
        session.rollback()
        raise

    for record in created:
        session.refresh(record)
    return [_study_question_schema(record) for record in created]


def _offline_bank_applies(area: str, topic_key: str) -> bool:
    """Whether the free, lesson-derived bank is the right thing for this topic.

    English lessons are structured phrase pairs, which make honest four-option
    questions. Two topics are deliberately left to the AI path instead of being
    filled with something worse than nothing:

    * "modo gramática" (`grammar:<lesson id>`), because translation questions
      dressed up as grammar practice would be a lie about what the child drilled;
    * every free-form subject in the `diverse` área, whose material is prose.
    """

    return area == "english" and not topic_key.strip().casefold().startswith("grammar:")


def _english_lesson_for_topic(session: Session, *, child: ChildProfile, topic_key: str) -> Lesson | None:
    """The lesson a question topic points at, when the child may see it."""

    try:
        lesson_id = resolve_english_lesson_topic_key(topic_key)
    except HTTPException:
        return None
    lesson = session.get(Lesson, lesson_id)
    if lesson is None:
        return None
    if lesson.child_id is not None and lesson.child_id != (child.id or 0):
        return None
    return lesson


@app.post("/api/study/questions/ensure", response_model=list[StudyQuestionSchema])
def ensure_study_questions(
    payload: EnsureStudyQuestionsSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> list[StudyQuestionSchema]:
    """Fill a topic's question bank from the lesson itself — no provider, no credit.

    This is what keeps "modo questões" from being an empty screen for an account
    with no AI key, no credit left, or a provider having a bad day. What it does
    and does not cover is decided by `_offline_bank_applies`.
    """

    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    subject_name = " ".join(payload.subject_name.split())
    topic_key = payload.topic_key.strip()
    topic_title = " ".join(payload.topic_title.split())

    if _offline_bank_applies(payload.area, topic_key):
        lesson = _english_lesson_for_topic(session, child=child, topic_key=topic_key)
        if lesson is not None:
            ensure_offline_choice_questions(
                session,
                child=child,
                lesson=lesson,
                items=list(get_lesson_items(session=session, lesson_id=lesson.id or 0)),
                subject_name=subject_name,
                topic_key=topic_key,
                topic_title=topic_title,
            )

    questions = _list_study_questions(
        session,
        child_id=child_id,
        area=payload.area,
        subject_name=subject_name,
        topic_key=topic_key,
    )
    return [
        _study_question_schema(question)
        for question in questions
        if _study_question_has_usable_options(question)
    ]


def _prefetch_study_questions_job(
    *,
    child_id: int,
    user_id: int,
    area: str,
    subject_name: str,
    topic_key: str,
    topic_title: str,
    threshold: int,
) -> None:
    """Generate one batch for a topic running low, after the response was sent.

    Nobody is waiting on this, so it never raises and never reports: a child who
    keeps answering should find the next questions already there, and a child
    whose provider failed should notice nothing at all.
    """

    try:
        with Session(engine) as db:
            existing = _list_study_questions(
                db,
                child_id=child_id,
                area=area,
                subject_name=subject_name,
                topic_key=topic_key,
            )
            if sum(0 if is_mastered(question) else 1 for question in existing) >= threshold:
                return
            try:
                ai_config = _get_user_ai_config_for_user_id(user_id, db)
            except HTTPException:
                # Out of credit or no key: the free bank is the fallback and it
                # has already been filled by the caller.
                return
            if ai_config is None:
                return

            source_content = _study_question_source_content(
                db,
                child_id=child_id,
                area=area,
                subject_name=subject_name,
                topic_key=topic_key,
            )
            existing_prompts = [question.question for question in existing]
            raw_questions = generate_study_questions(
                area=area,
                subject_name=subject_name,
                topic_title=topic_title,
                source_content=source_content,
                existing_questions=existing_prompts,
                user_context="",
                ai_config=ai_config,
            )
            validated = validate_study_question_batch(
                raw_questions,
                expected_count=QUESTIONS_PER_BATCH,
                existing_questions=existing_prompts,
            )

            now = datetime.utcnow()
            for question in validated:
                db.add(
                    StudyQuestion(
                        child_id=child_id,
                        area=area,
                        subject_name=subject_name,
                        topic_key=topic_key,
                        topic_title=topic_title,
                        question=question.question,
                        question_key=programming_question_key(question.question),
                        options=question.options,
                        correct_option=question.correct_option,
                        explanation=question.explanation,
                        created_at=now,
                    )
                )
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
    except Exception:  # noqa: BLE001 - a background top-up must never escape
        logger.warning(
            "Background question top-up failed for %s/%s", subject_name, topic_key, exc_info=True
        )


@app.post("/api/study/questions/prefetch", response_model=PrefetchStudyQuestionsResultSchema)
def prefetch_study_questions(
    payload: PrefetchStudyQuestionsSchema,
    background_tasks: BackgroundTasks,
    request: Request,
    session: Session = Depends(get_session),
) -> PrefetchStudyQuestionsResultSchema:
    """Keep a topic stocked so the child never watches a spinner to get a question.

    Free questions are added right away; a provider call, when one is warranted
    and affordable, happens after this response is already on its way back.
    """

    session_record = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    subject_name = " ".join(payload.subject_name.split())
    topic_key = payload.topic_key.strip()
    topic_title = " ".join(payload.topic_title.split())

    def pending_count() -> int:
        questions = _list_study_questions(
            session,
            child_id=child_id,
            area=payload.area,
            subject_name=subject_name,
            topic_key=topic_key,
        )
        return sum(0 if is_mastered(question) else 1 for question in questions)

    pending = pending_count()
    if pending >= payload.threshold:
        return PrefetchStudyQuestionsResultSchema(scheduled=False, pending=pending, reason="suficiente")

    if _offline_bank_applies(payload.area, topic_key):
        lesson = _english_lesson_for_topic(session, child=child, topic_key=topic_key)
        if lesson is not None:
            ensure_offline_choice_questions(
                session,
                child=child,
                lesson=lesson,
                items=list(get_lesson_items(session=session, lesson_id=lesson.id or 0)),
                subject_name=subject_name,
                topic_key=topic_key,
                topic_title=topic_title,
            )
            pending = pending_count()
            if pending >= payload.threshold:
                return PrefetchStudyQuestionsResultSchema(
                    scheduled=False, pending=pending, reason="banco_proprio"
                )

    user_id = session_record.user_id
    if user_id is None:
        return PrefetchStudyQuestionsResultSchema(scheduled=False, pending=pending, reason="sem_conta")

    ai_settings = get_user_ai_settings_record(user_id, session)
    if ai_settings is None:
        return PrefetchStudyQuestionsResultSchema(scheduled=False, pending=pending, reason="sem_ia")
    if ai_settings.use_global_key:
        user = session.get(User, user_id)
        if user is None:
            return PrefetchStudyQuestionsResultSchema(scheduled=False, pending=pending, reason="sem_conta")
        refresh_daily_ai_credits(session, user)
        if not user_has_ai_credit(user):
            return PrefetchStudyQuestionsResultSchema(
                scheduled=False, pending=pending, reason="sem_credito"
            )

    background_tasks.add_task(
        _prefetch_study_questions_job,
        child_id=child_id,
        user_id=user_id,
        area=payload.area,
        subject_name=subject_name,
        topic_key=topic_key,
        topic_title=topic_title,
        threshold=payload.threshold,
    )
    return PrefetchStudyQuestionsResultSchema(scheduled=True, pending=pending, reason="gerando")


@app.delete("/api/coding/topics/{topic_id}", status_code=204)
def delete_coding_topic(
    topic_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> None:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = session.get(ProgrammingTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    questions = session.exec(select(ProgrammingQuestion).where(ProgrammingQuestion.topic_id == topic_id)).all()
    for question in questions:
        session.delete(question)
    flashcards = session.exec(select(ProgrammingFlashcard).where(ProgrammingFlashcard.topic_id == topic_id)).all()
    for fc in flashcards:
        for ri in session.exec(select(CodingReviewItem).where(CodingReviewItem.flashcard_id == fc.id)).all():
            session.delete(ri)
        session.delete(fc)
    session.delete(topic)
    session.commit()


@app.post("/api/coding/topics/{topic_id}/generate", response_model=ProgrammingTopicSchema)
def generate_coding_topic_content(
    topic_id: int,
    request: Request,
    payload: GenerateProgrammingTopicContentSchema | None = None,
    session: Session = Depends(get_session),
) -> ProgrammingTopicSchema:
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = session.get(ProgrammingTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(status_code=422, detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.")
    try:
        context_text = re.sub(r"\s+", " ", ((payload.context if payload else "") or "").strip())[:1000]
        # The subject-level context always applies; per-request instructions refine it.
        context_text = "\n".join(part for part in ((subject.context or "").strip(), context_text) if part)
        sibling_topics = sorted(
            session.exec(select(ProgrammingTopic).where(ProgrammingTopic.subject_id == topic.subject_id)).all(),
            key=lambda t: t.order_index,
        )
        previous_topics = [t for t in sibling_topics if t.order_index < topic.order_index]
        content = generate_topic_ai_content(
            subject_name=curriculum_ai_subject_name(session, subject),
            topic_title=topic.title,
            ai_config=ai_config,
            previous_context=build_topic_history_context(previous_topics, exclude_topic_id=topic.id),
            user_context=context_text,
            track=subject_track(subject),
        )
        content = validate_initial_topic_content(
            content,
            require_code=subject_track(subject) == PROGRAMMING_TRACK,
        )
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    topic.ai_content = content.model_dump(exclude_none=True)
    # New content means new steps: an old position or star would point elsewhere.
    topic.reading_progress = None
    topic.updated_at = datetime.utcnow()
    session.add(topic)
    existing_fcs = session.exec(select(ProgrammingFlashcard).where(ProgrammingFlashcard.topic_id == topic_id)).all()
    for fc in existing_fcs:
        for ri in session.exec(select(CodingReviewItem).where(CodingReviewItem.flashcard_id == fc.id)).all():
            session.delete(ri)
        session.delete(fc)
    session.flush()
    for fc_draft in content.flashcards:
        fc = ProgrammingFlashcard(
            topic_id=topic_id,
            subject_id=subject.id or 0,
            child_id=child.id or 0,
            front=fc_draft.front[:500],
            back=fc_draft.back[:2000],
            code_example=(fc_draft.code_example or "")[:3000] or None,
            created_at=datetime.utcnow(),
        )
        session.add(fc)
        session.flush()
        seed_coding_review_item(session, child.id or 0, fc.id or 0)
    session.commit()
    session.refresh(topic)
    return _programming_topic_schema(session, topic)


@app.get("/api/coding/topics/{topic_id}/flashcards", response_model=list[ProgrammingFlashcardSchema])
def list_topic_flashcards(
    topic_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> list[ProgrammingFlashcardSchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = session.get(ProgrammingTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    flashcards = session.exec(select(ProgrammingFlashcard).where(ProgrammingFlashcard.topic_id == topic_id)).all()
    return [
        ProgrammingFlashcardSchema(
            id=fc.id or 0, topic_id=fc.topic_id, subject_id=fc.subject_id,
            front=fc.front, back=fc.back, code_example=fc.code_example,
            created_at=fc.created_at,
        )
        for fc in flashcards
    ]


@app.post("/api/coding/topics/{topic_id}/flashcards/generate", response_model=list[ProgrammingFlashcardSchema])
def generate_additional_coding_flashcards(
    topic_id: int,
    payload: GenerateAdditionalFlashcardsSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> list[ProgrammingFlashcardSchema]:
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = session.get(ProgrammingTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    ai_content = _validate_topic_lesson_content(topic.ai_content)

    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.",
        )

    existing_fcs = session.exec(
        select(ProgrammingFlashcard).where(ProgrammingFlashcard.topic_id == topic_id)
    ).all()
    existing_fronts = [flashcard.front for flashcard in existing_fcs]
    user_context = sanitize_context(payload.context)
    child_id = child.id or 0
    subject_id = subject.id or 0
    subject_name = curriculum_ai_subject_name(session, subject)
    track = subject_track(subject)
    topic_title = topic.title

    # Do not keep a database transaction open during the external AI call.
    session.rollback()
    try:
        raw_flashcards = generate_additional_topic_flashcards(
            subject_name=subject_name,
            topic_title=topic_title,
            ai_content=ai_content,
            existing_fronts=existing_fronts,
            user_context=user_context,
            ai_config=ai_config,
            track=track,
        )
        validate_additional_topic_flashcards(
            raw_flashcards,
            existing_fronts=existing_fronts,
            ai_content=ai_content,
            require_code=track == PROGRAMMING_TRACK,
        )
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    created: list[ProgrammingFlashcard] = []
    with _generation_lock(session, "topic_flashcard", topic_id):
        try:
            current_topic = session.get(ProgrammingTopic, topic_id)
            if current_topic is None:
                raise HTTPException(status_code=404, detail="Tópico não encontrado.")
            current_subject = session.get(ProgrammingSubject, current_topic.subject_id)
            if (
                current_subject is None
                or current_subject.id != subject_id
                or current_subject.child_id != child_id
            ):
                raise HTTPException(status_code=404, detail="Tópico não encontrado.")
            current_ai_content = _validate_topic_lesson_content(current_topic.ai_content)
            current_fcs = session.exec(
                select(ProgrammingFlashcard).where(
                    ProgrammingFlashcard.topic_id == topic_id
                )
            ).all()
            current_fronts = [flashcard.front for flashcard in current_fcs]
            validated_flashcards = validate_additional_topic_flashcards(
                raw_flashcards,
                existing_fronts=current_fronts,
                ai_content=current_ai_content,
                require_code=track == PROGRAMMING_TRACK,
            )

            now = datetime.utcnow()
            for card in validated_flashcards:
                flashcard = ProgrammingFlashcard(
                    topic_id=topic_id,
                    subject_id=subject_id,
                    child_id=child_id,
                    front=card.front,
                    back=card.back,
                    code_example=card.code_example,
                    created_at=now,
                )
                session.add(flashcard)
                session.flush()
                seed_coding_review_item(session, child_id, flashcard.id or 0)
                created.append(flashcard)
            session.commit()
        except ValueError as exc:
            session.rollback()
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        except HTTPException:
            session.rollback()
            raise
        except Exception:
            session.rollback()
            raise

    for flashcard in created:
        session.refresh(flashcard)
    return [ProgrammingFlashcardSchema.model_validate(flashcard) for flashcard in created]


@app.post("/api/coding/topics/{topic_id}/flashcards", response_model=ProgrammingFlashcardSchema, status_code=201)
def create_topic_flashcard(
    topic_id: int,
    payload: CreateProgrammingFlashcardSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingFlashcardSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = session.get(ProgrammingTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    fc = ProgrammingFlashcard(
        topic_id=topic_id,
        subject_id=topic.subject_id,
        child_id=child.id or 0,
        front=payload.front.strip(),
        back=payload.back.strip(),
        code_example=(payload.code_example or "").strip() or None,
        created_at=datetime.utcnow(),
    )
    session.add(fc)
    session.flush()
    seed_coding_review_item(session, child.id or 0, fc.id or 0)
    session.commit()
    session.refresh(fc)
    return ProgrammingFlashcardSchema(
        id=fc.id or 0, topic_id=fc.topic_id, subject_id=fc.subject_id,
        front=fc.front, back=fc.back, code_example=fc.code_example,
        created_at=fc.created_at,
    )


@app.put("/api/coding/flashcards/{flashcard_id}", response_model=ProgrammingFlashcardSchema)
def update_coding_flashcard(
    flashcard_id: int,
    payload: UpdateProgrammingFlashcardSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingFlashcardSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    fc = session.get(ProgrammingFlashcard, flashcard_id)
    if fc is None or fc.child_id != child.id:
        raise HTTPException(status_code=404, detail="Flashcard não encontrado.")
    if payload.front is not None:
        fc.front = payload.front.strip()
    if payload.back is not None:
        fc.back = payload.back.strip()
    if payload.code_example is not None:
        fc.code_example = payload.code_example.strip() or None
    session.add(fc)
    session.commit()
    session.refresh(fc)
    return ProgrammingFlashcardSchema(
        id=fc.id or 0, topic_id=fc.topic_id, subject_id=fc.subject_id,
        front=fc.front, back=fc.back, code_example=fc.code_example,
        created_at=fc.created_at,
    )


@app.delete("/api/coding/flashcards/{flashcard_id}", status_code=204)
def delete_coding_flashcard(
    flashcard_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> None:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    fc = session.get(ProgrammingFlashcard, flashcard_id)
    if fc is None or fc.child_id != child.id:
        raise HTTPException(status_code=404, detail="Flashcard não encontrado.")
    for ri in session.exec(select(CodingReviewItem).where(CodingReviewItem.flashcard_id == flashcard_id)).all():
        session.delete(ri)
    session.delete(fc)
    session.commit()


@app.get("/api/coding/review", response_model=CodingReviewSessionSchema)
def get_coding_review(
    request: Request,
    subject_id: Optional[int] = None,
    limit: int = 20,
    session: Session = Depends(get_session),
) -> CodingReviewSessionSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    if subject_id is not None:
        cards = build_coding_review_cards(session, child.id or 0, subject_id=subject_id, limit=limit)
    else:
        track_subject_ids = set(
            session.exec(
                select(ProgrammingSubject.id).where(
                    ProgrammingSubject.child_id == child.id,
                    *curriculum_scope(
                        request_curriculum_track(request),
                        request_discipline_id(request, session, child.id or 0),
                    ),
                )
            ).all()
        )
        cards = [
            card
            for card in build_coding_review_cards(session, child.id or 0, limit=10_000)
            if card.subject_id in track_subject_ids
        ][:limit]
    return CodingReviewSessionSchema(total_due=len(cards), items=cards)


@app.post("/api/coding/review/attempt", response_model=CodingReviewResultSchema)
def submit_coding_review_attempt(
    payload: CodingReviewAttemptSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> CodingReviewResultSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    if payload.rating is None and payload.correct is None:
        raise HTTPException(status_code=422, detail="Informe rating (knew/partial/unknown) ou correct.")
    try:
        item = register_coding_review_attempt(
            session=session,
            child_id=child.id or 0,
            review_item_id=payload.review_item_id,
            correct=bool(payload.correct),
            rating=payload.rating,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    flashcard = session.get(ProgrammingFlashcard, item.flashcard_id)
    topic = session.get(ProgrammingTopic, flashcard.topic_id) if flashcard is not None else None
    subject = session.get(ProgrammingSubject, flashcard.subject_id) if flashcard is not None else None
    resolved_rating = payload.rating or ("knew" if payload.correct else "unknown")
    add_daily_activity(
        session,
        child_id=child.id or 0,
        activity_type=curriculum_activity_type(subject, "coding_review"),
        activity_title=(
            f"Revisão de {subject.name if subject_track(subject) == GENERAL_TRACK else 'programação'}: "
            f"{flashcard.front if flashcard else 'card'}"
        ),
        activity_id=item.id,
        result_score=review_rating_score(resolved_rating, payload.correct),
        result_details={
            "review_item_id": item.id,
            "flashcard_id": flashcard.id if flashcard else None,
            "subject_id": flashcard.subject_id if flashcard else None,
            "subject_name": subject.name if subject else None,
            "topic_id": flashcard.topic_id if flashcard else None,
            "topic_title": topic.title if topic else None,
            "rating": resolved_rating,
            "correct": payload.correct,
        },
    )
    session.commit()
    session.refresh(item)
    return CodingReviewResultSchema(
        review_item_id=item.id or 0,
        difficulty_score=item.difficulty_score,
        next_review=item.next_review,
        error_count=item.error_count,
        correct_count=item.correct_count,
    )


# ── Flashcard deck (Anki-style) endpoints ─────────────────────────────────────

def _require_owned_subject(session: Session, child, subject_id: int) -> ProgrammingSubject:
    subject = session.get(ProgrammingSubject, subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")
    return subject


def _deck_config_schema(config: CodingDeckConfig) -> DeckConfigSchema:
    return DeckConfigSchema(
        new_per_day=config.new_per_day,
        max_reviews_per_day=config.max_reviews_per_day,
        learning_steps=config.learning_steps,
        relearning_steps=config.relearning_steps,
        graduating_interval=config.graduating_interval,
        easy_interval=config.easy_interval,
        desired_retention=config.desired_retention,
        maximum_interval=config.maximum_interval,
        insertion_order=config.insertion_order,
        new_cards_ignore_review_limit=config.new_cards_ignore_review_limit,
        leech_threshold=config.leech_threshold,
        leech_action=config.leech_action,
        # show actual weights in the UI; fall back to defaults when unset
        fsrs_parameters=config.fsrs_parameters or fsrs_service.DEFAULT_W_STR,
    )


@app.get("/api/coding/subjects/{subject_id}/deck", response_model=DeckOverviewSchema)
def get_deck_overview(
    subject_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> DeckOverviewSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = _require_owned_subject(session, child, subject_id)
    config = get_or_create_deck_config(session, child.id or 0, subject_id)
    reset_daily_counters(config)
    now = datetime.utcnow()
    rows = []
    topic_cache: dict[int, ProgrammingTopic | None] = {}
    flashcards = session.exec(
        select(ProgrammingFlashcard).where(
            ProgrammingFlashcard.child_id == child.id,
            ProgrammingFlashcard.subject_id == subject_id,
        )
    ).all()
    for fc in flashcards:
        item = seed_coding_review_item(session, child.id or 0, fc.id or 0)
        if fc.topic_id not in topic_cache:
            topic_cache[fc.topic_id] = session.get(ProgrammingTopic, fc.topic_id)
        rows.append((fc, topic_cache[fc.topic_id], item))
    session.commit()

    stats = compute_deck_stats(rows, config, now)
    cards = [
        DeckCardSchema(
            review_item_id=item.id or 0,
            flashcard_id=fc.id or 0,
            topic_id=fc.topic_id,
            topic_title=(topic.title if topic else "—"),
            front=fc.front,
            back=fc.back,
            code_example=fc.code_example,
            state=item.fsrs_state or "new",
            due=item.next_review,
            interval_label=("novo" if (item.reps or 0) == 0 else fsrs_service.format_interval(
                max((item.next_review - now).total_seconds() / 60.0, 0.0)
            )),
            reps=item.reps or 0,
            lapses=item.lapses or 0,
            suspended=bool(getattr(item, "suspended", False)),
            is_leech=bool(getattr(item, "is_leech", False)),
        )
        for fc, topic, item in rows
    ]
    return DeckOverviewSchema(
        subject_id=subject_id,
        subject_name=subject.name,
        config=_deck_config_schema(config),
        stats=DeckStatsSchema(**stats),
        cards=cards,
    )


@app.put("/api/coding/subjects/{subject_id}/deck/config", response_model=DeckConfigSchema)
def update_deck_config(
    subject_id: int,
    payload: UpdateDeckConfigSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> DeckConfigSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    _require_owned_subject(session, child, subject_id)
    config = get_or_create_deck_config(session, child.id or 0, subject_id)
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(config, key, value)
    config.updated_at = datetime.utcnow()
    session.add(config)
    session.commit()
    session.refresh(config)
    return _deck_config_schema(config)


@app.get("/api/coding/subjects/{subject_id}/deck/study", response_model=DeckStudySessionSchema)
def get_deck_study(
    subject_id: int,
    request: Request,
    limit: int = 50,
    session: Session = Depends(get_session),
) -> DeckStudySessionSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    _require_owned_subject(session, child, subject_id)
    config = get_or_create_deck_config(session, child.id or 0, subject_id)
    reset_daily_counters(config)
    now = datetime.utcnow()
    queue, rows = build_deck_queue(session, child.id or 0, subject_id, config, limit=limit)
    session.commit()
    stats = compute_deck_stats(rows, config, now)
    items = []
    for fc, topic, item in queue:
        items.append(
            DeckStudyCardSchema(
                review_item_id=item.id or 0,
                flashcard_id=fc.id or 0,
                topic_title=(topic.title if topic else "—"),
                front=fc.front,
                back=fc.back,
                code_example=fc.code_example,
                state=item.fsrs_state or "new",
                previews=preview_for_item(item, config, now),
            )
        )
    return DeckStudySessionSchema(stats=DeckStatsSchema(**stats), items=items)


@app.post("/api/coding/deck/attempt", response_model=DeckAttemptResultSchema)
def submit_deck_attempt(
    payload: DeckAttemptSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> DeckAttemptResultSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    item = session.get(CodingReviewItem, payload.review_item_id)
    if item is None or item.child_id != child.id:
        raise HTTPException(status_code=404, detail="Card não encontrado.")
    fc = session.get(ProgrammingFlashcard, item.flashcard_id)
    if fc is None:
        raise HTTPException(status_code=404, detail="Card não encontrado.")
    config = get_or_create_deck_config(session, child.id or 0, fc.subject_id)
    reset_daily_counters(config)
    try:
        item = apply_deck_attempt(session, child.id or 0, payload.review_item_id, payload.rating, config)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    topic = session.get(ProgrammingTopic, fc.topic_id)
    subject = session.get(ProgrammingSubject, fc.subject_id)
    add_daily_activity(
        session,
        child_id=child.id or 0,
        activity_type=curriculum_activity_type(subject, "flashcard"),
        activity_title=f"Flashcard: {fc.front}",
        activity_id=fc.id,
        result_score=deck_rating_score(payload.rating),
        result_details={
            "review_item_id": item.id,
            "flashcard_id": fc.id,
            "subject_id": fc.subject_id,
            "subject_name": subject.name if subject else None,
            "topic_id": fc.topic_id,
            "topic_title": topic.title if topic else None,
            "rating": payload.rating,
            "state": item.fsrs_state,
        },
    )
    session.commit()
    session.refresh(item)
    session.refresh(config)
    now = datetime.utcnow()
    rows = []
    topic_cache: dict[int, ProgrammingTopic | None] = {}
    flashcards = session.exec(
        select(ProgrammingFlashcard).where(
            ProgrammingFlashcard.child_id == child.id,
            ProgrammingFlashcard.subject_id == fc.subject_id,
        )
    ).all()
    for f in flashcards:
        ri = seed_coding_review_item(session, child.id or 0, f.id or 0)
        rows.append((f, None, ri))
    stats = compute_deck_stats(rows, config, now)
    return DeckAttemptResultSchema(
        review_item_id=item.id or 0,
        state=item.fsrs_state or "new",
        next_review=item.next_review,
        interval_label=fsrs_service.format_interval(max((item.next_review - now).total_seconds() / 60.0, 0.0)),
        stats=DeckStatsSchema(**stats),
    )


@app.post("/api/coding/subjects/{subject_id}/deck/cards", response_model=ProgrammingFlashcardSchema, status_code=201)
def create_deck_card(
    subject_id: int,
    payload: CreateDeckCardSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingFlashcardSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    _require_owned_subject(session, child, subject_id)
    topic: ProgrammingTopic | None = None
    if payload.topic_id is not None:
        topic = session.get(ProgrammingTopic, payload.topic_id)
        if topic is None or topic.subject_id != subject_id:
            raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    if topic is None:
        # Attach to (or create) a default "Cards avulsos" topic for this subject.
        topics = session.exec(
            select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject_id)
        ).all()
        topic = next((t for t in topics if t.title == "Cards avulsos"), None)
        if topic is None:
            now = datetime.utcnow()
            topic = ProgrammingTopic(
                subject_id=subject_id,
                title="Cards avulsos",
                order_index=len(topics),
                created_at=now,
                updated_at=now,
            )
            session.add(topic)
            session.flush()
    fc = ProgrammingFlashcard(
        topic_id=topic.id or 0,
        subject_id=subject_id,
        child_id=child.id or 0,
        front=payload.front.strip(),
        back=payload.back.strip(),
        code_example=(payload.code_example or "").strip() or None,
        created_at=datetime.utcnow(),
    )
    session.add(fc)
    session.flush()
    seed_coding_review_item(session, child.id or 0, fc.id or 0)
    session.commit()
    session.refresh(fc)
    return ProgrammingFlashcardSchema(
        id=fc.id or 0, topic_id=fc.topic_id, subject_id=fc.subject_id,
        front=fc.front, back=fc.back, code_example=fc.code_example,
        created_at=fc.created_at,
    )


# ── LeetCode trainer endpoints ────────────────────────────────────────────────

def _build_leetcode_method_schema(m: LeetCodeMethod) -> LeetCodeMethodSchema:
    return LeetCodeMethodSchema(
        id=m.id or 0, name=m.name, category=m.category, language=m.language,
        explanation=m.explanation, code_example=m.code_example,
        example_output=m.example_output, complexity_time=m.complexity_time,
        complexity_space=m.complexity_space, order_index=m.order_index,
        created_at=m.created_at,
    )


@app.get("/api/coding/leetcode", response_model=list[LeetCodeMethodSchema])
def list_leetcode_methods(
    request: Request,
    session: Session = Depends(get_session),
) -> list[LeetCodeMethodSchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    methods = sorted(
        session.exec(select(LeetCodeMethod).where(LeetCodeMethod.child_id == child.id)).all(),
        key=lambda m: m.order_index,
    )
    return [_build_leetcode_method_schema(m) for m in methods]


@app.post("/api/coding/leetcode/generate", response_model=LeetCodeMethodSchema, status_code=201)
def generate_leetcode_method_endpoint(
    payload: GenerateLeetCodeMethodRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> LeetCodeMethodSchema:
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(status_code=422, detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.")
    existing = sorted(
        session.exec(select(LeetCodeMethod).where(LeetCodeMethod.child_id == child.id)).all(),
        key=lambda m: m.order_index,
    )
    try:
        data = generate_leetcode_method(
            existing_names=[m.name for m in existing],
            hint=payload.hint,
            language=payload.language,
            ai_config=ai_config,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    method = LeetCodeMethod(
        child_id=child.id or 0,
        name=data["name"],
        category=data["category"],
        language=payload.language,
        explanation=data["explanation"],
        code_example=data["code_example"],
        example_output=data["example_output"],
        complexity_time=data["complexity_time"],
        complexity_space=data["complexity_space"],
        order_index=len(existing),
        created_at=datetime.utcnow(),
    )
    session.add(method)
    session.flush()
    add_daily_activity(
        session,
        child_id=child.id or 0,
        activity_type="leetcode",
        activity_title=f"LeetCode: {method.name}",
        activity_id=method.id,
        result_details={
            "action": "method_generated",
            "language": method.language,
            "category": method.category,
        },
    )
    session.commit()
    session.refresh(method)
    return _build_leetcode_method_schema(method)


@app.delete("/api/coding/leetcode/{method_id}", status_code=204)
def delete_leetcode_method(
    method_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> None:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    method = session.get(LeetCodeMethod, method_id)
    if method is None or method.child_id != child.id:
        raise HTTPException(status_code=404, detail="Método não encontrado.")
    session.delete(method)
    session.commit()


# ── Auth endpoints ────────────────────────────────────────────────────────────

# ── E-mail verification and password reset ────────────────────────────────────
# Both flows answer the same way whether or not the address exists. Anything
# else turns the endpoint into a way to ask "does this person have an account
# here?", which is not a question a stranger gets to ask.
AUTH_TOKEN_EMAIL_VERIFICATION = "email_verification"
AUTH_TOKEN_PASSWORD_RESET = "password_reset"
EMAIL_VERIFICATION_TTL_HOURS = int(os.getenv("EMAIL_VERIFICATION_TTL_HOURS", "48"))
PASSWORD_RESET_TTL_MINUTES = int(os.getenv("PASSWORD_RESET_TTL_MINUTES", "60"))
GENERIC_EMAIL_SENT_DETAIL = (
    "Se existir uma conta com esse e-mail, enviamos as instruções para ela."
)
INVALID_TOKEN_DETAIL = "Link inválido ou expirado. Peça um novo."


def hash_auth_token(token: str) -> str:
    return hashlib.sha256(f"{SESSION_SECRET}:auth:{token}".encode("utf-8")).hexdigest()


def issue_auth_token(*, user: User, purpose: str, ttl: timedelta, session: Session) -> str:
    """Mint a one-time token, spending any earlier one for the same purpose."""

    if user.id is None:
        raise HTTPException(status_code=500, detail="Usuário sem id.")
    now = datetime.utcnow()
    session.exec(
        update(AuthToken)
        .where(
            AuthToken.user_id == user.id,
            AuthToken.purpose == purpose,
            AuthToken.used_at == None,
        )
        .values(used_at=now)
    )
    raw_token = secrets.token_urlsafe(48)
    session.add(
        AuthToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=hash_auth_token(raw_token),
            expires_at=now + ttl,
            created_at=now,
        )
    )
    session.commit()
    return raw_token


def consume_auth_token(*, raw_token: str, purpose: str, session: Session) -> User:
    record = session.exec(
        select(AuthToken).where(
            AuthToken.token_hash == hash_auth_token(raw_token),
            AuthToken.purpose == purpose,
        )
    ).first()
    now = datetime.utcnow()
    if record is None or record.used_at is not None or record.expires_at <= now:
        raise HTTPException(status_code=400, detail=INVALID_TOKEN_DETAIL)
    user = session.get(User, record.user_id)
    if user is None:
        raise HTTPException(status_code=400, detail=INVALID_TOKEN_DETAIL)
    record.used_at = now
    session.add(record)
    session.commit()
    return user


def send_verification_email(user: User, session: Session) -> None:
    token = issue_auth_token(
        user=user,
        purpose=AUTH_TOKEN_EMAIL_VERIFICATION,
        ttl=timedelta(hours=EMAIL_VERIFICATION_TTL_HOURS),
        session=session,
    )
    link = f"{FRONTEND_BASE_URL}/verify-email?token={token}"
    email_service.send(
        EmailMessageSpec(
            to=user.email,
            subject="Confirme seu e-mail — Tutor and Professor",
            body=(
                f"Olá, {user.first_name}!\n\n"
                "Confirme seu e-mail para ativar sua conta:\n\n"
                f"{link}\n\n"
                f"O link vale por {EMAIL_VERIFICATION_TTL_HOURS} horas. "
                "Se você não criou esta conta, ignore esta mensagem."
            ),
        )
    )


def send_password_reset_email(user: User, session: Session) -> None:
    token = issue_auth_token(
        user=user,
        purpose=AUTH_TOKEN_PASSWORD_RESET,
        ttl=timedelta(minutes=PASSWORD_RESET_TTL_MINUTES),
        session=session,
    )
    link = f"{FRONTEND_BASE_URL}/reset-password?token={token}"
    email_service.send(
        EmailMessageSpec(
            to=user.email,
            subject="Redefinir sua senha — Tutor and Professor",
            body=(
                f"Olá, {user.first_name}!\n\n"
                "Recebemos um pedido para redefinir sua senha:\n\n"
                f"{link}\n\n"
                f"O link vale por {PASSWORD_RESET_TTL_MINUTES} minutos. "
                "Se não foi você, ignore esta mensagem: sua senha continua a mesma."
            ),
        )
    )


def revoke_all_sessions_for_user(user_id: int, session: Session) -> None:
    for record in session.exec(select(UserSession).where(UserSession.user_id == user_id)).all():
        session.delete(record)
    session.commit()


@app.post("/api/auth/email/resend", status_code=202)
def resend_verification_email(
    payload: EmailRequestSchema,
    session: Session = Depends(get_session),
) -> dict[str, str]:
    user = session.exec(select(User).where(User.email == payload.email.lower().strip())).first()
    if user is not None and user.email_verified_at is None:
        send_verification_email(user, session)
    return {"detail": GENERIC_EMAIL_SENT_DETAIL}


@app.post("/api/auth/email/verify", response_model=UserResponseSchema)
def verify_email(
    payload: VerifyEmailSchema,
    session: Session = Depends(get_session),
) -> UserResponseSchema:
    user = consume_auth_token(
        raw_token=payload.token,
        purpose=AUTH_TOKEN_EMAIL_VERIFICATION,
        session=session,
    )
    if user.email_verified_at is None:
        user.email_verified_at = datetime.utcnow()
    # Open signup uses the verified address as the barrier; manual signup still
    # leaves the account in the administrator's queue afterwards.
    if SIGNUP_MODE == SIGNUP_MODE_OPEN and user.status == USER_STATUS_PENDING:
        user.status = USER_STATUS_APPROVED
        user.reviewed_at = datetime.utcnow()
        user.review_note = "Aprovada automaticamente após verificar o e-mail."
    session.add(user)
    session.commit()
    session.refresh(user)
    return build_user_response(user)


@app.post("/api/auth/password/forgot", status_code=202)
def forgot_password(
    payload: EmailRequestSchema,
    session: Session = Depends(get_session),
) -> dict[str, str]:
    user = session.exec(select(User).where(User.email == payload.email.lower().strip())).first()
    if user is not None and user.auth_provider == "password":
        send_password_reset_email(user, session)
    return {"detail": GENERIC_EMAIL_SENT_DETAIL}


@app.post("/api/auth/password/reset", status_code=204)
def reset_password(
    payload: PasswordResetRequestSchema,
    session: Session = Depends(get_session),
) -> Response:
    strength = validate_password_strength(payload.password)
    if not strength.is_valid:
        raise HTTPException(status_code=422, detail=password_policy_detail(strength))

    user = consume_auth_token(
        raw_token=payload.token,
        purpose=AUTH_TOKEN_PASSWORD_RESET,
        session=session,
    )
    user.password_hash = hash_password(payload.password)
    # A reset is what somebody does when they suspect the old password leaked,
    # so every session opened with it goes too.
    user.failed_login_attempts = 0
    user.locked_until = None
    if user.email_verified_at is None:
        # Reaching the inbox proves the address as well as the verification link.
        user.email_verified_at = datetime.utcnow()
    session.add(user)
    session.commit()
    if user.id is not None:
        revoke_all_sessions_for_user(user.id, session)
    return Response(status_code=204)


@app.post("/api/account/password", status_code=204)
def change_own_password(
    request: Request,
    payload: PasswordChangeSchema,
    session: Session = Depends(get_session),
) -> Response:
    require_parent_session(request, session)
    user = get_request_user(request=request, session=session)
    if user is None:
        raise HTTPException(status_code=404, detail="Sessão sem usuário vinculado.")
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=401, detail="Senha atual incorreta.")
    strength = validate_password_strength(payload.new_password)
    if not strength.is_valid:
        raise HTTPException(status_code=422, detail=password_policy_detail(strength))
    user.password_hash = hash_password(payload.new_password)
    session.add(user)
    session.commit()
    if user.id is not None:
        revoke_all_sessions_for_user(user.id, session)
    return Response(status_code=204)


@app.get("/api/account/export")
def export_own_account(
    request: Request,
    session: Session = Depends(get_session),
) -> dict:
    """A copy of everything stored about this account (LGPD art. 18)."""

    require_parent_session(request, session)
    user = get_request_user(request=request, session=session)
    if user is None:
        raise HTTPException(status_code=404, detail="Sessão sem usuário vinculado.")
    return account_data.export_account(session, user)


@app.post("/api/account/delete", status_code=200)
def delete_own_account(
    request: Request,
    payload: AccountDeleteSchema,
    session: Session = Depends(get_session),
) -> dict:
    """Erase the account and every row under it (LGPD art. 18).

    The password is asked for again because this cannot be undone and a stolen
    open session should not be enough to destroy a family's history.
    """

    require_parent_session(request, session)
    user = get_request_user(request=request, session=session)
    if user is None:
        raise HTTPException(status_code=404, detail="Sessão sem usuário vinculado.")
    if user_is_admin(user):
        raise HTTPException(
            status_code=409,
            detail="A conta do administrador não pode ser apagada por aqui.",
        )
    if not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Senha incorreta.")

    email = user.email
    deleted = account_data.delete_account(session, user)
    logger.info("account %s deleted itself: %s", email, deleted)
    return {"status": "deleted", "removed": deleted}


@app.post("/api/account/sessions/revoke", status_code=204)
def revoke_own_sessions(
    request: Request,
    session: Session = Depends(get_session),
) -> Response:
    """Sign this account out everywhere, including here."""

    require_parent_session(request, session)
    user = get_request_user(request=request, session=session)
    if user is None or user.id is None:
        raise HTTPException(status_code=404, detail="Sessão sem usuário vinculado.")
    revoke_all_sessions_for_user(user.id, session)
    return Response(status_code=204)


@app.post("/api/auth/register", response_model=UserResponseSchema, status_code=201)
def user_register(
    payload: UserRegisterSchema,
    session: Session = Depends(get_session),
) -> UserResponseSchema:
    if not payload.is_foreign and not validate_cpf(payload.cpf or ""):
        raise HTTPException(status_code=422, detail="CPF inválido.")

    # The browser shows the same rules while typing, but this is the check that
    # actually holds: a direct HTTP call never runs the client-side meter.
    strength = validate_password_strength(payload.password)
    if not strength.is_valid:
        raise HTTPException(status_code=422, detail=password_policy_detail(strength))

    email = payload.email.lower().strip()
    if session.exec(select(User).where(User.email == email)).first():
        raise HTTPException(status_code=409, detail="Este e-mail já está cadastrado.")

    if payload.is_foreign:
        # The column is unique and not null; a foreigner has no CPF, so the
        # account gets a one-off marker (same idea as the Google sign-up).
        cpf_hash = f"foreign:{uuid.uuid4().hex}"
    else:
        cpf_hash = hash_cpf(payload.cpf or "")
        if session.exec(select(User).where(User.cpf_hash == cpf_hash)).first():
            raise HTTPException(status_code=409, detail="Este CPF já está cadastrado.")

    if payload.ai_api_key:
        validate_ai_provider(payload.ai_provider)

    is_admin_signup = bool(ADMIN_EMAIL and email == ADMIN_EMAIL)
    user = User(
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        email=email,
        cpf_hash=cpf_hash,
        password_hash=hash_password(payload.password),
        status=USER_STATUS_APPROVED if is_admin_signup else USER_STATUS_PENDING,
        email_verified_at=datetime.utcnow() if is_admin_signup else None,
        ai_credits=DEFAULT_DAILY_AI_CREDITS,
        ai_daily_credit_limit=DEFAULT_DAILY_AI_CREDITS,
        ai_credits_reset_date=activity_today(),
    )
    session.add(user)
    session.commit()
    session.refresh(user)

    if not is_admin_signup:
        # In open mode this is the barrier that replaces the approval queue; in
        # manual mode it is still what makes a password reset possible later.
        send_verification_email(user, session)

    child_name = (payload.child_name or payload.first_name).strip() or "Estudante"
    birth_date = validate_birth_date(payload.birth_date)
    child = ChildProfile(
        name=child_name,
        age_group=resolve_age_group(birth_date, DEFAULT_AGE_GROUP),
        birth_date=birth_date,
        target_language=payload.target_language or "English",
        base_language=(payload.base_language or "Portuguese").strip(),
        user_id=user.id,
    )
    session.add(child)
    session.commit()

    if user.id is not None:
        save_ai_settings_for_user(
            user_id=user.id,
            payload=UserAISettingsUpdateSchema(
                provider=payload.ai_provider or "gemini",
                api_key=payload.ai_api_key,
                model=payload.ai_model,
                base_url=payload.ai_base_url,
                use_global_key=not bool(payload.ai_api_key),
            ),
            session=session,
        )

    return build_user_response(user)


@app.post("/api/auth/login")
def user_login(
    payload: UserLoginSchema,
    response: Response,
    session: Session = Depends(get_session),
) -> dict[str, str]:
    user = session.exec(select(User).where(User.email == payload.email.lower().strip())).first()
    if not user:
        raise HTTPException(status_code=401, detail="E-mail ou senha incorretos.")

    locked_for = account_lock_remaining_seconds(user)
    if locked_for > 0:
        raise HTTPException(
            status_code=429,
            detail=(
                "Muitas tentativas de senha. Tente de novo em "
                f"{max(1, locked_for // 60)} minuto(s)."
            ),
            headers={"Retry-After": str(locked_for)},
        )

    password_matches = verify_password(payload.password, user.password_hash)
    admin_password_matches = verify_admin_password_override(user.email, payload.password)
    if not (password_matches or admin_password_matches):
        register_failed_login(user, session)
        raise HTTPException(status_code=401, detail="E-mail ou senha incorretos.")

    clear_failed_logins(user, session)

    if password_matches and password_needs_rehash(user.password_hash):
        # The plaintext is only ever in hand here, so this is where an old hash
        # moves up to the current iteration count — nobody has to reset anything.
        user.password_hash = hash_password(payload.password)
        session.add(user)
        session.commit()

    if not session.exec(select(ChildProfile).where(ChildProfile.user_id == user.id)).first():
        session.add(ChildProfile(name=user.first_name, age_group=DEFAULT_AGE_GROUP, user_id=user.id))
        session.commit()

    token = create_parent_session(response=response, session=session, user_id=user.id)
    # Devolve o token no corpo para clientes que usam Authorization (celular).
    # O cookie continua sendo setado por create_parent_session (desktop/local).
    # A conta pendente entra com sessao valida so para ver a tela de espera; o
    # resto da API continua bloqueado por require_parent_session.
    return {
        "status": "success",
        "name": user.first_name,
        "token": token,
        "account_status": effective_user_status(user),
    }


@app.get("/api/auth/me")
def user_me(
    request: Request,
    session: Session = Depends(get_session),
) -> UserResponseSchema:
    # Deliberately not behind require_parent_session: a pending account must be
    # able to read its own status so the app can explain the wait instead of
    # bouncing the person back to the login screen.
    session_record = get_request_user_session(request=request, session=session)
    if session_record is None:
        raise HTTPException(status_code=401, detail="Login da área de pais obrigatório")
    user_id = session_record.user_id
    if user_id is None:
        raise HTTPException(status_code=404, detail="Sessão sem usuário vinculado.")
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    return build_user_response(user)


@app.post("/api/auth/logout")
def user_logout(
    request: Request,
    response: Response,
    session: Session = Depends(get_session),
) -> dict[str, str]:
    clear_parent_session(request=request, response=response, session=session)
    return {"status": "success"}


def normalize_oauth_next(next_path: str | None) -> str:
    value = (next_path or "/parents").strip()
    if not value.startswith("/") or value.startswith("//"):
        return "/parents"
    return value


def google_oauth_configured() -> bool:
    return bool(GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET and GOOGLE_REDIRECT_URI)


def build_frontend_redirect(next_path: str | None) -> str:
    return f"{FRONTEND_BASE_URL}{normalize_oauth_next(next_path)}"


# Where a Google sign-in lands when nobody asked for a particular page. Signing
# in with Google skips the registration form, which is where an account says
# which language it wants explanations in — so a new account goes through the
# guided first run, where it is asked. Leaving the question alone there keeps
# the default the profile already has, Portuguese.
_DEFAULT_OAUTH_LANDINGS = {"/", "/account", "/parents"}


def oauth_destination(next_path: str | None, user: User) -> str:
    normalized = normalize_oauth_next(next_path)
    if user.onboarding_completed_at is None and normalized in _DEFAULT_OAUTH_LANDINGS:
        return "/onboarding"
    return normalized


def get_or_create_google_user(profile: dict, session: Session) -> User:
    google_sub = str(profile.get("sub") or "").strip()
    email = str(profile.get("email") or "").strip().lower()
    if not google_sub or not email:
        raise HTTPException(status_code=400, detail="Perfil do Google sem e-mail ou identificador.")

    user = session.exec(select(User).where(User.google_sub == google_sub)).first()
    if user is None:
        user = session.exec(select(User).where(User.email == email)).first()

    first_name = str(profile.get("given_name") or "").strip() or email.split("@")[0]
    last_name = str(profile.get("family_name") or "").strip() or "Google"
    if user is None:
        user = User(
            first_name=first_name,
            last_name=last_name,
            email=email,
            cpf_hash=f"google:{hashlib.sha256(google_sub.encode()).hexdigest()}",
            password_hash=hash_password(secrets.token_urlsafe(32)),
            google_sub=google_sub,
            auth_provider="google",
            status=(
                USER_STATUS_APPROVED
                if ADMIN_EMAIL and email == ADMIN_EMAIL
                else USER_STATUS_PENDING
            ),
            ai_credits=DEFAULT_DAILY_AI_CREDITS,
            ai_daily_credit_limit=DEFAULT_DAILY_AI_CREDITS,
            ai_credits_reset_date=activity_today(),
        )
    else:
        user.google_sub = google_sub
        user.auth_provider = "google" if user.auth_provider == "password" else user.auth_provider
        if not user.first_name:
            user.first_name = first_name
        if not user.last_name:
            user.last_name = last_name

    session.add(user)
    session.commit()
    session.refresh(user)

    if not session.exec(select(ChildProfile).where(ChildProfile.user_id == user.id)).first():
        session.add(ChildProfile(name=user.first_name or "Estudante", age_group=DEFAULT_AGE_GROUP, user_id=user.id))
        session.commit()

    if user.id is not None and get_user_ai_settings_record(user.id, session) is None:
        save_ai_settings_for_user(
            user_id=user.id,
            payload=UserAISettingsUpdateSchema(
                provider="gemini",
                model=AI_PROVIDER_DEFAULT_MODELS["gemini"],
                use_global_key=True,
            ),
            session=session,
        )

    return user


@app.get("/api/auth/google/start")
def google_auth_start(next: str = "/parents") -> RedirectResponse:
    if not google_oauth_configured():
        raise HTTPException(status_code=503, detail="OAuth do Google não está configurado no backend.")

    state = secrets.token_urlsafe(32)
    redirect = RedirectResponse(
        "https://accounts.google.com/o/oauth2/v2/auth?"
        + urlencode(
            {
                "client_id": GOOGLE_CLIENT_ID,
                "redirect_uri": GOOGLE_REDIRECT_URI,
                "response_type": "code",
                "scope": "openid email profile",
                "state": state,
                "prompt": "select_account",
            }
        )
    )
    redirect.set_cookie(
        key=GOOGLE_OAUTH_STATE_COOKIE_NAME,
        value=state,
        httponly=True,
        secure=PARENT_COOKIE_SECURE,
        samesite=PARENT_COOKIE_SAMESITE,
        domain=PARENT_COOKIE_DOMAIN,
        max_age=600,
    )
    redirect.set_cookie(
        key=GOOGLE_OAUTH_NEXT_COOKIE_NAME,
        value=normalize_oauth_next(next),
        httponly=True,
        secure=PARENT_COOKIE_SECURE,
        samesite=PARENT_COOKIE_SAMESITE,
        domain=PARENT_COOKIE_DOMAIN,
        max_age=600,
    )
    return redirect


@app.get("/api/auth/google/callback")
def google_auth_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    session: Session = Depends(get_session),
) -> RedirectResponse:
    if not google_oauth_configured():
        raise HTTPException(status_code=503, detail="OAuth do Google não está configurado no backend.")
    expected_state = request.cookies.get(GOOGLE_OAUTH_STATE_COOKIE_NAME)
    if not state or not expected_state or state != expected_state:
        raise HTTPException(status_code=400, detail="State do Google inválido.")
    if not code:
        raise HTTPException(status_code=400, detail="Código do Google ausente.")

    try:
        token_response = requests.post(
            "https://oauth2.googleapis.com/token",
            data={
                "client_id": GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": GOOGLE_REDIRECT_URI,
            },
            timeout=20,
        )
        token_response.raise_for_status()
        tokens = token_response.json()
        access_token = tokens.get("access_token")
        if not access_token:
            raise HTTPException(status_code=400, detail="Google não retornou access_token.")

        profile_response = requests.get(
            "https://openidconnect.googleapis.com/v1/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=20,
        )
        profile_response.raise_for_status()
        profile = profile_response.json()
    except HTTPException:
        raise
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"Falha no login com Google: {exc}") from exc

    if profile.get("email_verified") is False:
        raise HTTPException(status_code=403, detail="E-mail do Google não verificado.")

    user = get_or_create_google_user(profile, session)
    next_path = request.cookies.get(GOOGLE_OAUTH_NEXT_COOKIE_NAME)
    redirect = RedirectResponse(
        build_frontend_redirect(oauth_destination(next_path, user))
    )
    create_parent_session(response=redirect, session=session, user_id=user.id)
    redirect.delete_cookie(
        key=GOOGLE_OAUTH_STATE_COOKIE_NAME,
        domain=PARENT_COOKIE_DOMAIN,
        secure=PARENT_COOKIE_SECURE,
        samesite=PARENT_COOKIE_SAMESITE,
    )
    redirect.delete_cookie(
        key=GOOGLE_OAUTH_NEXT_COOKIE_NAME,
        domain=PARENT_COOKIE_DOMAIN,
        secure=PARENT_COOKIE_SECURE,
        samesite=PARENT_COOKIE_SAMESITE,
    )
    return redirect


def _module_settings_response(user: User | None) -> ModuleSettingsSchema:
    enabled = resolve_modules(user.enabled_modules if user else None)
    return ModuleSettingsSchema(
        modules=[
            ModuleSchema(
                id=definition.id,
                label=definition.label,
                description=definition.description,
                enabled=enabled.get(definition.id, definition.default_enabled),
                locked=definition.locked,
            )
            for definition in MODULE_DEFINITIONS
        ]
    )


@app.get("/api/account/modules", response_model=ModuleSettingsSchema)
def get_account_modules(
    request: Request,
    session: Session = Depends(get_session),
) -> ModuleSettingsSchema:
    require_parent_session(request, session)
    return _module_settings_response(get_request_user(request=request, session=session))


@app.put("/api/account/modules", response_model=ModuleSettingsSchema)
def update_account_modules(
    request: Request,
    payload: ModuleSettingsUpdateSchema,
    session: Session = Depends(get_session),
) -> ModuleSettingsSchema:
    require_parent_session(request, session)
    user = get_request_user(request=request, session=session)
    if user is None:
        raise HTTPException(status_code=404, detail="Sessão sem usuário vinculado.")
    try:
        user.enabled_modules = apply_module_changes(user.enabled_modules, payload.modules)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    session.add(user)
    session.commit()
    session.refresh(user)
    return _module_settings_response(user)


# ── Billing ───────────────────────────────────────────────────────────────────
# The gateway is deliberately not wired in: an app that only works once someone
# has a Stripe account is an app nobody can run. What is here is everything that
# does not depend on one — the catalogue, the account's entitlement, the usage
# it has run up, and the webhook that a gateway will call. Turning a gateway on
# means filling in BILLING_PROVIDER and the checkout call, not rewriting limits.
BILLING_PROVIDER = os.getenv("BILLING_PROVIDER", "none").strip().lower()
BILLING_WEBHOOK_SECRET = os.getenv("BILLING_WEBHOOK_SECRET", "").strip()
BILLING_NOT_CONFIGURED_DETAIL = (
    "O pagamento ainda não está disponível. Fale com o suporte para mudar de plano."
)


def _plan_schema(plan: Plan) -> PlanSchema:
    return PlanSchema(
        code=plan.code,
        name=plan.name,
        description=plan.description,
        price_cents=plan.price_cents,
        currency=plan.currency,
        interval=plan.interval,
        max_children=plan.max_children,
        monthly_ai_generations=plan.monthly_ai_generations,
        trial_days=plan.trial_days,
    )


def month_cost_cents(session: Session, user_id: int) -> int:
    total_micros = session.exec(
        select(func.coalesce(func.sum(UsageRecord.cost_micros), 0)).where(
            UsageRecord.user_id == user_id,
            UsageRecord.period_key == period_key(),
        )
    ).one()
    return int(total_micros or 0) // 10_000


@app.get("/api/billing/plans", response_model=list[PlanSchema])
def list_plans() -> list[PlanSchema]:
    return [_plan_schema(plan) for plan in public_plans()]


@app.get("/api/billing/subscription", response_model=SubscriptionSchema)
def get_my_subscription(
    request: Request,
    session: Session = Depends(get_session),
) -> SubscriptionSchema:
    require_parent_session(request, session)
    user = get_request_user(request=request, session=session)
    entitlement = get_entitlement(session, user)
    record = get_subscription(session, user.id) if user and user.id else None
    return SubscriptionSchema(
        plan=_plan_schema(entitlement.plan),
        status=entitlement.status,
        trial_ends_at=entitlement.trial_ends_at,
        current_period_end=entitlement.current_period_end,
        cancel_at_period_end=bool(record.cancel_at_period_end) if record else False,
        children_used=entitlement.children_count,
        generations_used=entitlement.generations_used,
        generations_remaining=entitlement.generations_remaining,
        month_cost_cents=month_cost_cents(session, user.id) if user and user.id else 0,
        provider=record.provider if record else "none",
    )


@app.post("/api/billing/checkout", response_model=CheckoutResponseSchema)
def start_checkout(
    request: Request,
    payload: CheckoutRequestSchema,
    session: Session = Depends(get_session),
) -> CheckoutResponseSchema:
    require_parent_session(request, session)
    user = get_request_user(request=request, session=session)
    if user is None or user.id is None:
        raise HTTPException(status_code=404, detail="Sessão sem usuário vinculado.")

    plan = get_plan(payload.plan_code)
    if plan.code == billing_service.PLAN_FREE or not plan.is_public:
        raise HTTPException(status_code=422, detail="Este plano não pode ser assinado aqui.")

    # The trial asks for no card, so it needs no gateway. An account gets one:
    # the check is for any previous subscription, not for a previous trial of
    # this plan, or cancelling and re-subscribing would renew it forever.
    if plan.trial_days > 0 and get_subscription(session, user.id) is None:
        now = datetime.utcnow()
        session.add(
            Subscription(
                user_id=user.id,
                plan_code=plan.code,
                status=SUBSCRIPTION_TRIALING,
                provider=BILLING_PROVIDER,
                trial_ends_at=now + timedelta(days=plan.trial_days),
                current_period_start=now,
                current_period_end=now + timedelta(days=plan.trial_days),
            )
        )
        session.commit()
        return CheckoutResponseSchema(
            detail=(
                f"Teste do plano {plan.name} liberado por {plan.trial_days} dias. "
                "O pagamento será pedido quando o teste terminar."
            )
        )

    # Paying is where a gateway becomes unavoidable. Until one is configured this
    # says so plainly instead of pretending to have taken the money.
    raise HTTPException(status_code=503, detail=BILLING_NOT_CONFIGURED_DETAIL)


def _webhook_signature_is_valid(raw_body: bytes, signature: str) -> bool:
    """Constant-time check of the gateway's signature over the raw body.

    The body must be the bytes as received: re-serializing the parsed JSON
    changes whitespace and key order, and the signature stops matching for
    reasons that look like an attack and are not.
    """

    expected = hmac.new(
        BILLING_WEBHOOK_SECRET.encode("utf-8"), raw_body, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, (signature or "").strip())


async def _raw_body(request: Request) -> bytes:
    """The body exactly as sent, which is what the signature covers.

    A dependency so the webhook itself can be a sync route: reading the body is
    the only part that has to be awaited, and the rest is database work, which
    belongs in the threadpool rather than on the event loop.
    """

    return await request.body()


@app.post("/api/billing/webhook", status_code=202)
def billing_webhook(
    request: Request,
    raw_body: bytes = Depends(_raw_body),
    session: Session = Depends(get_session),
) -> dict[str, str]:
    if not BILLING_WEBHOOK_SECRET:
        raise HTTPException(status_code=503, detail=BILLING_NOT_CONFIGURED_DETAIL)

    signature = request.headers.get("x-webhook-signature", "")
    if not _webhook_signature_is_valid(raw_body, signature):
        raise HTTPException(status_code=401, detail="Assinatura inválida.")

    try:
        event = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail="Corpo inválido.") from exc

    event_id = str(event.get("id") or "").strip()
    event_type = str(event.get("type") or "").strip()
    if not event_id or not event_type:
        raise HTTPException(status_code=400, detail="Evento sem id ou tipo.")

    provider = BILLING_PROVIDER or "unknown"
    # Gateways retry. A repeated "payment succeeded" that extends the period
    # twice is a free month nobody paid for, so the id is the guard.
    already_seen = session.exec(
        select(BillingEvent).where(
            BillingEvent.provider == provider,
            BillingEvent.provider_event_id == event_id,
        )
    ).first()
    if already_seen is not None:
        return {"status": "duplicate"}

    session.add(
        BillingEvent(provider=provider, provider_event_id=event_id, event_type=event_type)
    )
    session.commit()

    applied = _apply_billing_event(event=event, event_type=event_type, session=session)
    return {"status": "applied" if applied else "ignored"}


def _apply_billing_event(*, event: dict, event_type: str, session: Session) -> bool:
    """Move an account's subscription to match what the gateway says.

    The webhook is the source of truth, not the browser coming back from
    checkout: the browser can close, and a card can fail an hour later.
    """

    data = event.get("data") or {}
    email = str(data.get("customer_email") or "").lower().strip()
    user = (
        session.exec(select(User).where(User.email == email)).first() if email else None
    )
    if user is None or user.id is None:
        logger.warning("Billing event %s for an unknown account", event_type)
        return False

    record = get_subscription(session, user.id)
    if record is None:
        record = Subscription(user_id=user.id, plan_code=billing_service.PLAN_FREE)

    status_by_event = {
        "subscription.created": SUBSCRIPTION_ACTIVE,
        "subscription.updated": SUBSCRIPTION_ACTIVE,
        "payment.succeeded": SUBSCRIPTION_ACTIVE,
        "payment.failed": SUBSCRIPTION_PAST_DUE,
        "subscription.canceled": SUBSCRIPTION_CANCELED,
        "trial.started": SUBSCRIPTION_TRIALING,
    }
    if event_type not in status_by_event:
        return False

    record.status = status_by_event[event_type]
    record.provider = BILLING_PROVIDER or record.provider
    if data.get("plan_code"):
        record.plan_code = get_plan(str(data["plan_code"])).code
    if data.get("customer_id"):
        record.provider_customer_id = str(data["customer_id"])
    if data.get("subscription_id"):
        record.provider_subscription_id = str(data["subscription_id"])
    if data.get("current_period_end"):
        try:
            record.current_period_end = datetime.fromisoformat(
                str(data["current_period_end"]).replace("Z", "+00:00")
            ).replace(tzinfo=None)
        except ValueError:
            logger.warning("Billing event %s carried an unreadable period end", event_type)
    record.cancel_at_period_end = bool(data.get("cancel_at_period_end", False))
    record.updated_at = datetime.utcnow()
    session.add(record)
    session.commit()
    return True


@app.get("/api/parent/settings", response_model=ChildProfileSchema)
def get_parent_settings(
    request: Request,
    session: Session = Depends(get_session),
) -> ChildProfileSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    return child_profile_schema(child)


@app.get("/api/parent/children", response_model=list[ChildProfileSchema])
def list_parent_children(
    request: Request,
    session: Session = Depends(get_session),
) -> list[ChildProfileSchema]:
    session_record = require_parent_session(request, session)
    user_id = session_record.user_id
    if user_id is not None:
        children = session.exec(
            select(ChildProfile)
            .where(ChildProfile.user_id == user_id)
            .order_by(ChildProfile.created_at, ChildProfile.id)
        ).all()
    else:
        children = session.exec(
            select(ChildProfile)
            .where(ChildProfile.user_id == None)
            .order_by(ChildProfile.created_at, ChildProfile.id)
        ).all()
    return [
        child_profile_schema(normalize_child_voice_preference(child, session=session))
        for child in children
    ]


@app.get("/api/parent/progress", response_model=list[ChildProgressSummarySchema])
def list_parent_progress(
    request: Request,
    session: Session = Depends(get_session),
) -> list[ChildProgressSummarySchema]:
    children = list_parent_children(request=request, session=session)
    summaries: list[ChildProgressSummarySchema] = []
    for child_schema in children:
        child = session.get(ChildProfile, child_schema.id)
        if child is None:
            continue
        normalized_child = normalize_child_voice_preference(child, session=session)
        summaries.append(
            ChildProgressSummarySchema(
                child=child_profile_schema(normalized_child),
                progress=build_progress_for_child(session=session, child=normalized_child),
            )
        )
    return summaries


@app.post("/api/parent/children", response_model=ChildProfileSchema)
def create_parent_child(
    request: Request,
    payload: CreateChildProfileSchema,
    session: Session = Depends(get_session),
) -> ChildProfileSchema:
    session_record = require_parent_session(request, session)
    user_id = session_record.user_id
    entitlement = get_entitlement(session, get_request_user(request=request, session=session))
    if not entitlement.may_add_child():
        raise HTTPException(
            status_code=402,
            detail=upgrade_message(
                entitlement.plan,
                "children" if entitlement.is_entitled else "inactive",
            ),
        )
    birth_date = validate_birth_date(payload.birth_date)
    child = ChildProfile(
        name=payload.name.strip(),
        age_group=resolve_age_group(birth_date, payload.age_group.strip()),
        birth_date=birth_date,
        voice_preference=tts_service.normalize_voice(payload.voice_preference),
        auto_audio=True if payload.auto_audio is None else payload.auto_audio,
        target_language=payload.target_language or "English",
        base_language=(payload.base_language or "Portuguese").strip(),
        user_id=user_id,
    )
    session.add(child)
    session.commit()
    session.refresh(child)
    return child_profile_schema(child)

@app.post("/api/parent/settings", response_model=ChildProfileSchema)
def update_parent_settings(
    request: Request,
    payload: ParentSettingsUpdateSchema,
    session: Session = Depends(get_session),
) -> ChildProfileSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)

    if payload.child_name:
        child.name = payload.child_name
    if payload.age_group:
        child.age_group = payload.age_group
    # The date wins over any band sent alongside it: it is the fact, the band is
    # the conclusion drawn from it.
    apply_birth_date(child, validate_birth_date(payload.birth_date))
    if payload.voice_preference:
        child.voice_preference = tts_service.normalize_voice(payload.voice_preference)
    if payload.auto_audio is not None:
        child.auto_audio = payload.auto_audio
    if payload.target_language:
        child.target_language = payload.target_language
    if payload.base_language:
        child.base_language = payload.base_language

    session.add(child)
    session.commit()
    session.refresh(child)
    return child_profile_schema(child)


@app.post("/api/parent/generate-lesson", response_model=GenerateLessonResponseSchema)
def generate_parent_lesson(
    request: Request,
    payload: GenerateLessonRequestSchema,
    session: Session = Depends(get_session),
) -> GenerateLessonResponseSchema:
    session_record = require_parent_session(request, session)
    ai_config = _get_user_ai_config(session_record, session)

    if not phrase_generation_service.is_configured(ai_config):
        raise HTTPException(
            status_code=503,
            detail="Chave de API de IA não está configurada.",
        )

    child = get_requested_child(request=request, session=session)
    level = compute_and_update_child_level(session=session, child=child)
    quantity = max(1, min(MAX_LESSONS_PER_REQUEST, payload.quantity or 1))

    generated_lessons: list[LessonSchema] = []
    deadline = time.monotonic() + REQUEST_TIME_BUDGET_SECONDS

    for i in range(quantity):
        # Do not start a call that cannot finish inside the host's request limit.
        # The loop below already returns what it has when a later call fails, so
        # this reuses that exit rather than inventing a second one. The first
        # iteration is always attempted: callers rely on the 502 it raises.
        if i > 0 and deadline - time.monotonic() < phrase_generation_service.timeout_seconds + 10:
            break
        next_day = get_next_lesson_day(session=session)
        existing_phrases = [
            item.word_en
            for item in session.exec(select(LessonItem).order_by(LessonItem.id)).all()
        ]

        try:
            draft = phrase_generation_service.generate_lesson_draft(
                next_day=next_day,
                age_group=child_age_group(child),
                existing_phrases=existing_phrases,
                topic=payload.topic,
                level=level,
                target_language=child.target_language,
                base_language=child.base_language,
                ai_config=ai_config,
            )
        except Exception as exc:
            if i == 0:
                raise HTTPException(
                    status_code=502,
                    detail=f"Não foi possível gerar novas frases com o Gemini. {exc}",
                ) from exc
            break  # partial success — return what was already generated

        lesson = _persist_generated_language_lesson(
            session=session,
            child=child,
            draft=draft,
            next_day=next_day,
            level=level,
            ai_config=ai_config,
            topic=payload.topic,
        )

        generated_lessons.append(build_lesson_response(session=session, lesson=lesson, child_id=child.id or 0))

    count = len(generated_lessons)
    msg = (
        f"{count} {'lição foi gerada' if count == 1 else 'lições foram geradas'} e salva{'s' if count > 1 else ''} no banco de dados."
    )
    return GenerateLessonResponseSchema(
        status="success",
        lesson=generated_lessons[-1],
        lessons=generated_lessons,
        message=msg,
    )


# ══════════════════════════════════════════════════════════════════════════════
# USER AI SETTINGS
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/api/ai/providers", response_model=list[AIProviderSchema])
def list_ai_providers() -> list[AIProviderSchema]:
    return [AIProviderSchema(**provider) for provider in AI_PROVIDER_OPTIONS]


@app.get("/api/ai/credits")
def get_my_ai_credits(
    request: Request,
    session: Session = Depends(get_session),
) -> dict:
    session_record = require_parent_session(request, session)
    if session_record.user_id is None:
        return build_ai_credits_schema(None)
    user = session.get(User, session_record.user_id)
    if user is not None:
        refresh_daily_ai_credits(session, user)
    return build_ai_credits_schema(user)


@app.get("/api/ai/settings", response_model=UserAISettingsSchema)
@app.get("/api/user/ai-settings", response_model=UserAISettingsSchema)
def get_user_ai_settings(
    request: Request,
    session: Session = Depends(get_session),
) -> UserAISettingsSchema:
    session_record = require_parent_session(request, session)
    if session_record.user_id is None:
        raise HTTPException(status_code=403, detail="Configurações de IA requerem login de usuário.")
    return build_ai_settings_schema(get_user_ai_settings_record(session_record.user_id, session))


@app.put("/api/ai/settings", response_model=UserAISettingsSchema)
@app.post("/api/user/ai-settings", response_model=UserAISettingsSchema)
def save_user_ai_settings(
    payload: UserAISettingsUpdateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> UserAISettingsSchema:
    session_record = require_parent_session(request, session)
    if session_record.user_id is None:
        raise HTTPException(status_code=403, detail="Configurações de IA requerem login de usuário.")
    record = save_ai_settings_for_user(user_id=session_record.user_id, payload=payload, session=session)
    return build_ai_settings_schema(record)


# ══════════════════════════════════════════════════════════════════════════════
# AI FLASHCARD GENERATION (Diverse Tab)
# ══════════════════════════════════════════════════════════════════════════════

@app.post("/api/study/diverse/generate-flashcards", response_model=GenerateFlashcardsResponseSchema)
def generate_diverse_flashcards(
    payload: GenerateFlashcardsRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> GenerateFlashcardsResponseSchema:
    require_parent_session(request, session)
    session_record = get_request_user_session(request=request, session=session)

    # Inline api_key in payload takes priority; otherwise fall back to saved
    # user settings, then the server-wide GEMINI_API_KEY env var.
    if payload.api_key and payload.api_key.strip():
        from services.phrase_generator_service import AIProviderConfig  # noqa: PLC0415
        provider = getattr(payload, "provider", "gemini") or "gemini"
        ai_config = AIProviderConfig(
            provider=provider,
            api_key=payload.api_key.strip(),
            model=AI_PROVIDER_DEFAULT_MODELS.get(provider, "gemini-3.1-flash-lite"),
        )
    else:
        ai_config = _get_user_ai_config(session_record, session)
        if session_record is not None and session_record.user_id is not None and ai_config is None:
            raise HTTPException(
                status_code=403,
                detail=(
                    "Configure uma chave de API de IA na sua conta antes de criar aulas "
                    "para matérias diversas."
                ),
            )

    if not phrase_generation_service.is_configured(ai_config):
        raise HTTPException(
            status_code=503,
            detail=(
                "Nenhuma chave de API de IA configurada. "
                "Informe sua chave Gemini no campo abaixo ou salve-a nas Configurações de IA."
            ),
        )

    subject = payload.subject.strip()
    suggest_subject = payload.suggest_subject
    if not subject and not suggest_subject:
        raise HTTPException(status_code=400, detail="Informe uma matéria ou peça para a IA sugerir uma.")

    count = payload.count
    if payload.generation_mode == "lesson" and count != 5:
        raise HTTPException(status_code=422, detail="A criação de lição requer exatamente 5 questões.")
    avoid_topics = [
        str(item).strip()[:120]
        for item in payload.avoid_topics[:100]
        if str(item).strip()
    ]
    avoid_topics_text = "\n".join(f"- {item}" for item in avoid_topics)
    avoid_instruction = (
        "Tópicos já criados nesta matéria. Não repita nem gere variações muito parecidas:\n"
        f"{avoid_topics_text}\n"
        if avoid_topics_text
        else ""
    )
    context_text = re.sub(r"\s+", " ", (payload.context or "").strip())[:1000]
    context_instruction = (
        "Contexto informado pelo usuário para orientar esta geração:\n"
        f"{context_text}\n"
        "Use esse contexto para escolher subtópicos, exemplos e nível de profundidade, sem fugir da matéria.\n"
        if context_text
        else ""
    )

    focus_instruction = (
        "Determine from the subject whether it is technical. If it is technical, "
        "PRIORITIZE technical-interview questions, practical reasoning, and common trade-offs, "
        "and allow/return a short code_example when useful; otherwise create exam-style questions "
        "that test understanding and application."
    )
    system_text = (
        "Você cria flashcards educativos em formato JSON. "
        "Gere perguntas claras e respostas concisas. "
        "Retorne apenas JSON válido, sem markdown ou comentários extras."
    )
    if suggest_subject:
        subject_hint = f"Use esta ideia como pista se fizer sentido: '{subject}'." if subject else (
            "Escolha uma matéria útil para estudo hoje."
        )
        prompt = (
            f"Sugira uma matéria de estudo e crie {count} flashcards iniciais para ela.\n"
            f"{subject_hint}\n"
            f"{avoid_instruction}"
            f"{context_instruction}"
            f"Política obrigatória: {focus_instruction}\n"
            "Regras:\n"
            "- A matéria deve ser curta, clara e adequada para uma aba de estudo.\n"
            "- Cada flashcard deve ter uma 'question' escrita como pergunta e uma 'answer' objetiva.\n"
            "- Cada flashcard deve ser novo em relacao aos tópicos já criados.\n"
            "- As perguntas devem ser claras, diretas e educativas.\n"
            "- Use code_example apenas quando ajudar; caso contrario, retorne null.\n"
            "- As respostas devem ser concisas (até 2 frases).\n"
            "- Escreva em português brasileiro.\n"
            "Retorne exatamente neste formato JSON:\n"
            "{\n"
            '  "subject": "string",\n'
            '  "flashcards": [\n'
            "    {\n"
            '      "question": "string",\n'
            '      "answer": "string",\n'
            '      "code_example": null\n'
            "    }\n"
            "  ]\n"
            "}\n"
        )
    else:
        prompt = (
            f"Crie {count} flashcards de estudo sobre o assunto: '{subject}'.\n"
            f"{avoid_instruction}"
            f"{context_instruction}"
            f"Política obrigatória: {focus_instruction}\n"
            "Regras:\n"
            "- Cada flashcard deve ter uma 'question' escrita como pergunta e uma 'answer' objetiva.\n"
            "- As perguntas devem ser claras, diretas e educativas.\n"
            "- As respostas devem ser concisas (até 2 frases).\n"
            "- Cubra os conceitos mais importantes do assunto.\n"
            "- Não repita tópicos já criados; avance para subtópicos novos, aplicações, exemplos ou erros comuns.\n"
            "- Escreva em português brasileiro.\n"
            "- Use code_example apenas quando ajudar; caso contrario, retorne null.\n"
            "Retorne exatamente neste formato JSON:\n"
            "{\n"
            f'  "subject": "{subject}",\n'
            '  "flashcards": [\n'
            "    {\n"
            '      "question": "string",\n'
            '      "answer": "string",\n'
            '      "code_example": null\n'
            "    }\n"
            "  ]\n"
            "}\n"
        )
    prompt = prompt[:40_000]

    try:
        response_text = phrase_generation_service.generate_json_text(
            system_text=system_text,
            prompt=prompt,
            temperature=0.7,
            ai_config=ai_config,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    data = _extract_json_object(response_text)

    raw_cards = data.get("flashcards")
    try:
        validated_cards = validate_generated_question_batch(
            raw_cards,
            expected_count=count,
            existing_fronts=avoid_topics,
        )
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    flashcards = [
        GeneratedFlashcardSchema(
            topic=card["question"] or "",
            answer=card["answer"] or "",
            code_example=card["code_example"],
        )
        for card in validated_cards
    ]

    generated_subject = str(data.get("subject") or subject).strip()[:60]
    if not generated_subject:
        generated_subject = "Matéria sugerida"

    return GenerateFlashcardsResponseSchema(subject=generated_subject, flashcards=flashcards)


# ─────────────────────────────────────────────────────────────────────────────
# DAILY ACTIVITY TRACKING
# ─────────────────────────────────────────────────────────────────────────────


FEYNMAN_ACTIVITY_TYPES = {
    "lesson": "lesson",
    "study": "lesson",
    "diverse": "lesson",
    "quiz": "question",
    "question": "question",
    "review": "review",
    "exam": "exam",
    # Practising with the tutor. Logged once a day, so this is a study block
    # like the others rather than a row per message.
    "chat": "chat",
    # Reaching an objective is a milestone, not a study block: it carries no
    # duration, but the day it happened belongs in the feed.
    "objective": "objective",
    # An entry written in the "Controle de estudos": a study block like a lesson.
    "study_log": "lesson",
    # Its sheet's questions answered in the review mode.
    "study_log_review": "review",
}
CODING_ACTIVITY_TYPES = {"coding", "coding_review", "flashcard", "coding_topic"}


def normalized_activity_type(
    activity_type: str,
    result_details: object,
    *,
    coding_enabled: bool,
) -> str | None:
    """Project one stored event into the small set of dashboard categories.

    Takes the two raw columns rather than the row so the streak and the study
    day can apply the same visibility rule without loading whole objects.
    """

    details = result_details if isinstance(result_details, dict) else {}
    is_coding_question = activity_type == "question" and details.get("area") == "coding"
    if activity_type == "leetcode":
        return "leetcode" if coding_enabled else None
    if activity_type in CODING_ACTIVITY_TYPES or is_coding_question:
        return "coding" if coding_enabled else None
    return FEYNMAN_ACTIVITY_TYPES.get(activity_type)


def activity_view_type(activity: DailyActivity, *, coding_enabled: bool) -> str | None:
    return normalized_activity_type(
        activity.activity_type,
        activity.result_details,
        coding_enabled=coding_enabled,
    )


def activity_view_title(activity: DailyActivity) -> str:
    if activity.activity_type != "quiz":
        return activity.activity_title
    prefix, separator, lesson_title = activity.activity_title.partition(":")
    if separator and prefix.strip().casefold() == "quiz":
        return f"Questões da lição: {lesson_title.strip()}"
    if activity.activity_title.strip().casefold() == "quiz":
        return "Questões da lição"
    return activity.activity_title


def build_activity_metrics(activities: list[DailyActivity]) -> dict:
    """Count granular work while keeping the feed itself compact.

    A quiz and a simulado are one timeline event, but their saved answer lists
    still count every question. Topic and subject names come from the metadata
    attached by the write endpoints, so the dashboard never has to infer them
    from translated display labels.
    """

    questions_answered = 0
    explicit_topics: set[str] = set()
    anonymous_topics = 0
    subjects: set[str] = set()
    topic_names: dict[str, str] = {}

    def add_subject(value: object) -> None:
        if isinstance(value, str) and value.strip():
            subjects.add(value.strip())

    def add_topic(value: object) -> None:
        if not isinstance(value, str) or not value.strip():
            return
        normalized = " ".join(value.split()).strip()
        key = normalized.casefold()
        explicit_topics.add(key)
        topic_names[key] = normalized

    for activity in activities:
        details = activity.result_details if isinstance(activity.result_details, dict) else {}
        raw_type = activity.activity_type
        if raw_type == "question":
            questions_answered += 1
        elif raw_type == "quiz":
            answers = details.get("answers")
            questions_answered += len(answers) if isinstance(answers, list) else max(1, to_nonnegative_int(details.get("total")))
        elif raw_type == "exam":
            exam_questions = details.get("questions")
            questions_answered += len(exam_questions) if isinstance(exam_questions, list) else max(1, to_nonnegative_int(details.get("total")))
        elif raw_type == STUDY_LOG_REVIEW_ACTIVITY_TYPE:
            questions_answered += max(1, to_nonnegative_int(details.get("total")))

        add_subject(details.get("subject_name"))
        raw_subjects = details.get("subject_names")
        if isinstance(raw_subjects, list):
            for subject_name in raw_subjects:
                add_subject(subject_name)

        add_topic(details.get("topic_name"))
        add_topic(details.get("topic_title"))
        add_topic(details.get("topic_key"))
        raw_topics = details.get("topic_names")
        if isinstance(raw_topics, list):
            for topic_name in raw_topics:
                add_topic(topic_name)

        # Coding/Diverse saves already contain an exact topic count, but older
        # rows do not have individual names. Preserve that count without
        # pretending we know names that were never stored.
        if raw_type in {"coding", "diverse"}:
            try:
                aggregate_count = max(0, int(details.get("topic_count", 0) or 0))
            except (TypeError, ValueError):
                aggregate_count = 0
            named_count = len(raw_topics) if isinstance(raw_topics, list) else 0
            anonymous_topics += max(0, aggregate_count - named_count)

    return {
        "questions_answered": questions_answered,
        "topics_studied": len(explicit_topics) + anonymous_topics,
        "subjects_studied": len(subjects),
        "subject_names": sorted(subjects, key=str.casefold),
        "topic_names": sorted(topic_names.values(), key=str.casefold),
    }


def account_has_coding_enabled(request: Request, session: Session) -> bool:
    user = get_request_user(request=request, session=session)
    return is_module_enabled(user.enabled_modules if user else None, "coding")


def build_daily_activity_summary(
    activity_date: date,
    activities: list[DailyActivity],
    *,
    coding_enabled: bool = False,
    include_activities: bool = True,
    pomodoro_count: int = 0,
) -> DailyActivitySummarySchema:
    visible_activities: list[DailyActivitySchema] = []
    visible_raw_activities: list[DailyActivity] = []
    for activity in activities:
        normalized_type = activity_view_type(activity, coding_enabled=coding_enabled)
        if normalized_type is None:
            continue
        visible_raw_activities.append(activity)
        visible_activities.append(
            DailyActivitySchema.model_validate(activity).model_copy(
                update={
                    "activity_type": normalized_type,
                    "activity_title": activity_view_title(activity),
                }
            )
        )

    activities_by_type: dict[str, int] = {}
    scored_values: list[float] = []
    total_duration_seconds = 0
    for activity in visible_activities:
        activities_by_type[activity.activity_type] = activities_by_type.get(activity.activity_type, 0) + 1
        if activity.result_score is not None:
            scored_values.append(float(activity.result_score))
        total_duration_seconds += max(0, int(activity.duration_seconds or 0))

    activity_metrics = build_activity_metrics(visible_raw_activities)

    return DailyActivitySummarySchema(
        activity_date=activity_date,
        total_activities=len(visible_activities),
        activities_by_type=activities_by_type,
        activities=visible_activities if include_activities else [],
        total_duration_seconds=total_duration_seconds,
        average_score=(sum(scored_values) / len(scored_values)) if scored_values else None,
        first_activity_at=visible_activities[0].created_at if visible_activities else None,
        last_activity_at=visible_activities[-1].created_at if visible_activities else None,
        pomodoro_count=pomodoro_count,
        **activity_metrics,
    )

@app.post("/api/activity/log", response_model=DailyActivitySchema)
def log_daily_activity(
    activity: DailyActivityCreateSchema,
    child_id: int = Depends(get_child_id_from_session),
    session: Session = Depends(get_session),
):
    """Registra uma atividade estudada no dia."""
    today = activity_today()
    
    new_activity = DailyActivity(
        child_id=child_id,
        activity_date=today,
        activity_type=activity.activity_type,
        activity_title=activity.activity_title,
        activity_id=activity.activity_id,
        result_score=activity.result_score,
        result_details=activity.result_details,
        duration_seconds=activity.duration_seconds,
    )
    
    session.add(new_activity)
    session.commit()
    session.refresh(new_activity)
    
    return new_activity


@app.get("/api/activity/day/{activity_date}", response_model=DailyActivitySummarySchema)
def get_daily_activities(
    activity_date: date,
    request: Request,
    child_id: int = Depends(get_child_id_from_session),
    session: Session = Depends(get_session),
):
    """Retorna o resumo de atividades estudadas no dia especificado."""
    activities = session.exec(
        select(DailyActivity)
        .where(
            (DailyActivity.child_id == child_id)
            & (DailyActivity.activity_date == activity_date)
        )
        .order_by(DailyActivity.created_at.asc())
    ).all()
    
    return build_daily_activity_summary(
        activity_date,
        list(activities),
        coding_enabled=account_has_coding_enabled(request, session),
    )


@app.get("/api/activity/today", response_model=DailyActivitySummarySchema)
def get_today_activities(
    request: Request,
    child_id: int = Depends(get_child_id_from_session),
    session: Session = Depends(get_session),
):
    """Retorna as atividades de hoje."""
    today = activity_today()
    return get_daily_activities(today, request, child_id, session)


@app.get("/api/activity/week", response_model=list[DailyActivitySummarySchema])
def get_week_activities(
    request: Request,
    child_id: int = Depends(get_child_id_from_session),
    session: Session = Depends(get_session),
):
    """Retorna as atividades dos últimos 7 dias."""
    today = activity_today()
    start_date = today - timedelta(days=6)
    
    coding_enabled = account_has_coding_enabled(request, session)
    summaries = []
    for i in range(7):
        current_date = start_date + timedelta(days=i)
        activities = session.exec(
            select(DailyActivity)
            .where(
                (DailyActivity.child_id == child_id)
                & (DailyActivity.activity_date == current_date)
            )
            .order_by(DailyActivity.created_at.asc())
        ).all()
        
        summaries.append(
            build_daily_activity_summary(
                current_date,
                list(activities),
                coding_enabled=coding_enabled,
            )
        )
    
    return summaries


@app.get("/api/activity/month", response_model=list[DailyActivitySummarySchema])
def get_month_activities(
    request: Request,
    end_date: date | None = Query(
        default=None,
        description="Last day of the 30-day window. Defaults to today; earlier dates walk the history back.",
    ),
    child_id: int = Depends(get_child_id_from_session),
    session: Session = Depends(get_session),
) -> list[DailyActivitySummarySchema]:
    """Return one complete activity summary for each of 30 local days.

    The window ends today unless the caller asks for an earlier day, which is
    what lets the history be walked back a month at a time instead of stopping
    dead 30 days ago. A future end date is clamped to today: there is nothing
    to report for a day that has not happened.
    """

    today = min(end_date or activity_today(), activity_today())
    start_date = today - timedelta(days=29)
    activities = session.exec(
        select(DailyActivity)
        .where(
            (DailyActivity.child_id == child_id)
            & (DailyActivity.activity_date >= start_date)
            & (DailyActivity.activity_date <= today)
        )
        .order_by(DailyActivity.activity_date.asc(), DailyActivity.created_at.asc())
    ).all()
    by_date: dict[date, list[DailyActivity]] = {}
    for activity in activities:
        by_date.setdefault(activity.activity_date, []).append(activity)
    pomodoros_by_date = {
        study_date: int(count or 0)
        for study_date, count in session.exec(
            select(StudyDay.study_date, StudyDay.pomodoro_count).where(
                StudyDay.child_id == child_id,
                StudyDay.study_date >= start_date,
                StudyDay.study_date <= today,
            )
        ).all()
    }
    coding_enabled = account_has_coding_enabled(request, session)
    return [
        build_daily_activity_summary(
            current_date,
            by_date.get(current_date, []),
            coding_enabled=coding_enabled,
            include_activities=False,
            pomodoro_count=pomodoros_by_date.get(current_date, 0),
        )
        for current_date in (start_date + timedelta(days=offset) for offset in range(30))
    ]


@app.get("/api/activity/summary", response_model=ActivityPeriodSummarySchema)
def get_activity_period_summary(
    request: Request,
    period: str = Query(default="year"),
    child_id: int = Depends(get_child_id_from_session),
    session: Session = Depends(get_session),
) -> ActivityPeriodSummarySchema:
    """Return counters for day, month, year, or the complete history.

    DailyActivity remains the source of truth and is already persisted with a
    local calendar date. This endpoint only aggregates those immutable events,
    so changing the selected period cannot create a second or stale counter.
    """

    normalized_period = period.strip().lower()
    if normalized_period not in {"day", "month", "year", "all"}:
        raise HTTPException(status_code=422, detail="Período inválido. Use day, month, year ou all.")

    today = activity_today()
    if normalized_period == "day":
        start_date = today
    elif normalized_period == "month":
        start_date = today.replace(day=1)
    elif normalized_period == "year":
        start_date = today.replace(month=1, day=1)
    else:
        start_date = None

    statement = select(DailyActivity).where(DailyActivity.child_id == child_id)
    if start_date is not None:
        statement = statement.where(DailyActivity.activity_date >= start_date)
    activities = session.exec(
        statement.where(DailyActivity.activity_date <= today).order_by(DailyActivity.created_at.asc())
    ).all()
    coding_enabled = account_has_coding_enabled(request, session)
    visible = [
        activity
        for activity in activities
        if activity_view_type(activity, coding_enabled=coding_enabled) is not None
    ]
    normalized_types: dict[str, int] = {}
    total_duration_seconds = 0
    for activity in visible:
        activity_type = activity_view_type(activity, coding_enabled=coding_enabled)
        if activity_type is not None:
            normalized_types[activity_type] = normalized_types.get(activity_type, 0) + 1
        total_duration_seconds += max(0, int(activity.duration_seconds or 0))
    metrics = build_activity_metrics(visible)
    return ActivityPeriodSummarySchema(
        period=normalized_period,
        start_date=start_date or (min((activity.activity_date for activity in visible), default=None)),
        end_date=today,
        total_activities=len(visible),
        activities_by_type=normalized_types,
        total_duration_seconds=total_duration_seconds,
        **metrics,
    )


# ══════════════════════════════════════════════════════════════════════════════
# OBJETIVOS
#
# An objective is a goal plus the study it takes to get there. The learner adds
# the items ("ler o capítulo 3", "fazer um simulado"), checks them off, and the
# percentage is simply how much of that weighted list is done — nothing is
# inferred from activity elsewhere, so the number always matches the list on
# screen.
# ══════════════════════════════════════════════════════════════════════════════

OBJECTIVE_ACTIVE = "active"
OBJECTIVE_ARCHIVED = "archived"
OBJECTIVE_NOT_FOUND = "Objetivo não encontrado."
OBJECTIVE_ITEM_NOT_FOUND = "Item do objetivo não encontrado."
# One account cannot be allowed to grow the table without bound; these are far
# above any real plan and only exist to stop a script.
MAX_OBJECTIVES_PER_CHILD = 60
MAX_ITEMS_PER_OBJECTIVE = 200


def objective_items_for(session: Session, objective_id: int) -> list[ObjectiveItem]:
    items = session.exec(
        select(ObjectiveItem).where(ObjectiveItem.objective_id == objective_id)
    ).all()
    return sorted(items, key=lambda item: (item.order_index, item.id or 0))


def objective_progress(items: list[ObjectiveItem]) -> tuple[int, int, int]:
    """(done_weight, total_weight, percent) for one objective's items.

    An objective with no items yet is 0% rather than 100%: nothing was studied,
    and reporting a finished goal for an empty list is the one answer that would
    make the number useless.
    """

    total_weight = sum(max(1, item.weight) for item in items)
    done_weight = sum(max(1, item.weight) for item in items if item.done)
    if total_weight <= 0:
        return 0, 0, 0
    return done_weight, total_weight, round(done_weight * 100 / total_weight)


def objective_study_options_for(session: Session, child: ChildProfile) -> list[dict]:
    user = session.get(User, child.user_id) if child.user_id is not None else None
    return objective_analysis_service.study_options(session, child, resolve_modules(user.enabled_modules if user else None))


def build_objective_schema(objective: Objective, items: list[ObjectiveItem], *, session: Session | None = None) -> ObjectiveSchema:
    done_weight, total_weight, percent = objective_progress(items)
    days_remaining = (objective.target_date - activity_today()).days if objective.target_date else None
    study_scope = objective.study_scope
    if study_scope is not None and session is not None:
        child = session.get(ChildProfile, objective.child_id)
        if child:
            study_scope = objective_analysis_service.current_scope(study_scope, objective_study_options_for(session, child))
    return ObjectiveSchema(
        id=objective.id or 0,
        child_id=objective.child_id,
        title=objective.title,
        description=objective.description,
        icon_emoji=objective.icon_emoji,
        target_date=objective.target_date,
        status=objective.status,
        achieved_at=objective.achieved_at,
        order_index=objective.order_index,
        plan_id=objective.plan_id,
        plan_order=objective.plan_order,
        study_scope=study_scope,
        study_analysis=objective_analysis_service.analysis_view(objective, study_scope),
        study_analysis_pending=bool(objective.analysis_workflow and objective.analysis_workflow.get("status") != "complete"),
        created_at=objective.created_at,
        updated_at=objective.updated_at,
        items=[ObjectiveItemSchema.model_validate(item) for item in items],
        item_count=len(items),
        done_count=sum(1 for item in items if item.done),
        total_weight=total_weight,
        done_weight=done_weight,
        progress_percent=percent,
        days_remaining=days_remaining,
    )


def sync_objective_achievement(
    session: Session,
    objective: Objective,
    items: list[ObjectiveItem],
) -> None:
    """Keep ``achieved_at`` honest, and log the day the objective was reached.

    Unchecking an item after the celebration clears the flag again: the badge
    describes the current list, not the best moment it ever had.
    """

    _, _, percent = objective_progress(items)
    reached = bool(items) and percent >= 100
    if reached and objective.achieved_at is None:
        objective.achieved_at = datetime.utcnow()
        add_daily_activity(
            session,
            child_id=objective.child_id,
            activity_type="objective",
            activity_title=f"Objetivo concluído: {objective.title}",
            activity_id=objective.id,
            result_score=100.0,
            result_details={"items": len(items)},
        )
    elif not reached and objective.achieved_at is not None:
        objective.achieved_at = None


# Which objective area each kind of study credits. `free` is deliberately
# absent: an item the learner wrote as "ler o capítulo 3" has no event in the
# app that could stand for it, and guessing would check off the wrong line.
STUDY_QUESTION_AREA_TO_OBJECTIVE = {"english": "language", "diverse": "diverse"}
AUTO_CREDITABLE_OBJECTIVE_AREAS = {"language", "coding", "diverse", "exam"}


def credit_objective_area(
    session: Session,
    *,
    child_id: int,
    area: str | None,
) -> ObjectiveItem | None:
    """Check off the next open item of ``area``, so studying moves the goal.

    The learner still writes the checklist; this only decides *when* its next
    line is done. Two rules keep the percentage honest:

    * one item per area per day. Any finer and a single quiz would tick off a
      whole objective in one sitting — twenty answers are one study block, not
      twenty milestones. Any coarser and the list would never move on its own,
      which is the complaint this answers.
    * always the first item still open, in the order the learner arranged, so
      the objective advances down the list instead of sideways.

    Returns the item it credited, or None when nothing was owed today.
    """

    if area not in AUTO_CREDITABLE_OBJECTIVE_AREAS:
        return None

    today = activity_today()
    # Only the newest few matter: the question is whether *any* item of this
    # area was already credited today, not how many ever were.
    recently_credited = session.exec(
        select(ObjectiveItem)
        .where(
            ObjectiveItem.child_id == child_id,
            ObjectiveItem.area == area,
            ObjectiveItem.auto_completed == True,  # noqa: E712 - SQL, not Python
            ObjectiveItem.completed_at != None,  # noqa: E711 - SQL, not Python
        )
        .order_by(ObjectiveItem.completed_at.desc())
        .limit(5)
    ).all()
    if any(activity_date_for(item.completed_at) == today for item in recently_credited):
        return None

    hidden_plans = archived_plan_ids(session, child_id)
    objectives = [
        objective
        for objective in sorted_objectives(
            session.exec(
                select(Objective).where(
                    Objective.child_id == child_id,
                    Objective.status == OBJECTIVE_ACTIVE,
                )
            ).all()
        )
        if objective.plan_id not in hidden_plans
    ]
    if not objectives:
        return None

    for objective in objectives:
        pending = [
            item
            for item in objective_items_for(session, objective.id or 0)
            if item.area == area and not item.done
        ]
        if not pending:
            continue

        item = pending[0]
        item.done = True
        item.completed_at = datetime.utcnow()
        item.auto_completed = True
        objective.updated_at = item.completed_at
        session.add(item)
        session.add(objective)
        session.flush()
        sync_objective_achievement(
            session, objective, objective_items_for(session, objective.id or 0)
        )
        return item

    return None


def require_owned_objective(session: Session, *, objective_id: int, child_id: int) -> Objective:
    objective = session.get(Objective, objective_id)
    if objective is None or objective.child_id != child_id:
        raise HTTPException(status_code=404, detail=OBJECTIVE_NOT_FOUND)
    return objective


def require_owned_objective_item(session: Session, *, item_id: int, child_id: int) -> ObjectiveItem:
    item = session.get(ObjectiveItem, item_id)
    if item is None or item.child_id != child_id:
        raise HTTPException(status_code=404, detail=OBJECTIVE_ITEM_NOT_FOUND)
    return item


def next_objective_item_order(session: Session, objective_id: int) -> int:
    highest = session.exec(
        select(func.max(ObjectiveItem.order_index)).where(
            ObjectiveItem.objective_id == objective_id
        )
    ).one()
    return int(highest or 0) + 1


def sorted_objectives(objectives: Iterable[Objective]) -> list[Objective]:
    """Nearest deadline first, then the order the learner arranged them in.

    A dated objective outranks an undated one because that is the one with a
    clock on it; everything else falls back to creation order.
    """

    return sorted(
        objectives,
        key=lambda objective: (
            objective.target_date is None,
            objective.target_date or date.max,
            objective.order_index,
            objective.id or 0,
        ),
    )


def create_objective_items(
    session: Session,
    *,
    objective: Objective,
    child_id: int,
    payloads: Sequence[CreateObjectiveItemSchema | PlanItemDraftSchema],
    start_order: int,
) -> None:
    now = datetime.utcnow()
    for offset, payload in enumerate(payloads):
        title = payload.title.strip()
        if not title:
            continue
        session.add(
            ObjectiveItem(
                objective_id=objective.id or 0,
                child_id=child_id,
                title=title,
                notes=(payload.notes or "").strip() or None,
                area=payload.area,
                weight=payload.weight,
                order_index=start_order + offset,
                created_at=now,
            )
        )


def archived_plan_ids(session: Session, child_id: int) -> set[int]:
    """Plans put away by the learner. Their priorities leave the active views with them."""

    return {
        plan_id
        for plan_id in session.exec(
            select(StudyPlan.id).where(
                StudyPlan.child_id == child_id,
                StudyPlan.status == OBJECTIVE_ARCHIVED,
            )
        ).all()
        if plan_id is not None
    }


@app.get("/api/objectives/study-options", response_model=ObjectiveStudyOptionsSchema)
def get_objective_study_options(request: Request, session: Session = Depends(get_session)) -> ObjectiveStudyOptionsSchema:
    session_record = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    config, reason = plan_ai_config(session_record, session)
    return ObjectiveStudyOptionsSchema(disciplines=objective_study_options_for(session, child),
                                       ai_available=config is not None, ai_unavailable_reason=reason)


@app.post("/api/objectives/{objective_id}/analyze", response_model=ObjectiveSchema)
def analyze_objective(objective_id: int, request: Request, session: Session = Depends(get_session)) -> ObjectiveSchema:
    started_at = time.monotonic()
    session_record = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    user_id = session_record.user_id
    objective = require_owned_objective(session, objective_id=objective_id, child_id=child_id)
    scope = objective_analysis_service.current_scope(objective.study_scope, objective_study_options_for(session, child))
    if scope is None or not scope["available"]:
        raise HTTPException(status_code=422, detail="Escolha uma disciplina e tópicos disponíveis antes de analisar o objetivo.")
    config, reason = plan_ai_config(session_record, session)
    if config is None:
        if reason == "no_credits":
            raise HTTPException(status_code=402, detail=NO_AI_CREDITS_DETAIL)
        raise HTTPException(status_code=403, detail="Configure sua chave de API em Configurações para analisar o objetivo.")
    signature = objective_analysis_service.input_signature(objective)
    scope_signature = objective_analysis_service.scope_signature(scope)
    curriculum_signature = objective_analysis_service.curriculum_signature(session, child_id, scope)
    evaluated_scope = scope
    evaluated_objective = dict(title=objective.title, description=objective.description)
    context = objective_analysis_service.collect_evidence(session, child, scope)
    base_language, age_group = child.base_language, child_age_group(child)
    # Do not retain a read transaction or row lock during the external call.
    session.rollback()
    config, refund = _reserve_objective_analysis_credit(user_id, session, config)
    provider_answered = False
    original_success = config.on_success

    def record_operation_answer() -> None:
        nonlocal provider_answered
        if provider_answered:
            return
        provider_answered = True
        if original_success is not None:
            original_success()
        # Own-key callbacks can reopen a read transaction while loading their
        # configuration. Release it before the next batch's external call.
        session.rollback()

    config = replace(config, on_success=record_operation_answer)
    try:
        result = objective_analysis_service.analyze_history(
            **evaluated_objective, scope=scope, context=context, base_language=base_language,
            age_group=age_group, generate=phrase_generation_service.generate_json_text,
            ai_config=config, timeout_seconds=PLAN_GENERATION_TIMEOUT_SECONDS, started_at=started_at,
        )
    except Exception as exc:
        if refund is not None and not provider_answered:
            refund()
        if isinstance(exc, ValueError):
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        if isinstance(exc, RuntimeError):
            detail = (str(exc) if str(exc) == objective_analysis_service.INCOMPLETE_HISTORY_DETAIL else
                      "Não foi possível concluir a análise de todo o histórico agora. A análise anterior foi mantida. Tente novamente.")
            raise HTTPException(status_code=502, detail=detail) from exc
        raise

    # Credit/usage callbacks can reload rows; expire everything before the check.
    session.rollback()
    if session.get_bind().dialect.name == "sqlite":
        # SQLite ignores SELECT FOR UPDATE. Acquire its write lock only after
        # the provider, covering the final reload/check/write as one operation.
        session.execute(text("BEGIN IMMEDIATE"))
    session.expire_all()
    objective = session.exec(select(Objective).where(Objective.id == objective_id,
                              Objective.child_id == child_id).with_for_update()).first()
    if objective is None:
        raise HTTPException(status_code=404, detail="Objetivo não encontrado.")
    if objective_analysis_service.input_signature(objective) != signature:
        raise HTTPException(status_code=409, detail="O objetivo mudou durante a análise. Atualize a página e peça a análise de novo.")
    child = session.get(ChildProfile, child_id)
    if child is None:
        raise HTTPException(status_code=404, detail="Perfil não encontrado.")
    scope = objective_analysis_service.current_scope(objective.study_scope, objective_study_options_for(session, child))
    if (scope is None or not scope["available"] or objective_analysis_service.scope_signature(scope) != scope_signature
            or objective_analysis_service.curriculum_signature(session, child_id, scope) != curriculum_signature):
        raise HTTPException(status_code=409, detail="Os tópicos mudaram durante a análise. Revise o escopo e tente novamente.")
    now = datetime.utcnow()
    objective.study_analysis = dict(result, evidence_count=context["learning_count"],
                                    evidence_refs=context["evidence_refs"], context_truncated=context["context_truncated"],
                                    generated_at=now.isoformat(), input_signature=signature,
                                    evaluated_scope=evaluated_scope, evaluated_objective=evaluated_objective)
    objective.updated_at = now
    session.add(objective)
    session.commit()
    session.refresh(objective)
    return build_objective_schema(objective, objective_items_for(session, objective_id), session=session)


OBJECTIVE_ANALYSIS_CLAIM_SECONDS = 90
OBJECTIVE_ANALYSIS_STEP_TIMEOUT_SECONDS = 45


def _begin_analysis_transaction(session: Session) -> None:
    """Discard authentication reads before taking a short fresh write lock."""
    session.rollback()
    if session.get_bind().dialect.name == "sqlite":
        session.execute(text("BEGIN IMMEDIATE"))
    session.expire_all()


def _locked_analysis_objective(session: Session, objective_id: int, child_id: int) -> Objective:
    """Only the claim/checkpoint transaction holds this lock, never the network."""
    _begin_analysis_transaction(session)
    objective = session.exec(select(Objective).where(Objective.id == objective_id,
                             Objective.child_id == child_id).with_for_update()).first()
    if objective is None:
        raise HTTPException(status_code=404, detail="Objetivo não encontrado.")
    return objective


def _analysis_job_provider(session: Session, user_id: int) -> tuple[AIProviderConfig, str, str]:
    """Resolve current keys without a second admission or success callback.

    A signature detects settings/key rotation. The persisted value is a digest;
    neither cleartext nor encrypted API keys are stored in workflow JSON.
    """
    settings = get_user_ai_settings_record(user_id, session)
    config = None
    if settings is not None:
        if settings.use_global_key:
            config = _get_global_ai_config(settings)
        else:
            try:
                config = AIProviderConfig(provider=settings.provider, api_key=decrypt_api_key(settings.api_key_encrypted),
                                          model=settings.model, base_url=settings.base_url)
            except Exception:
                pass
    if config is None or not config.api_key.strip():
        raise HTTPException(status_code=403, detail="Configure sua chave de API em Configurações para analisar o objetivo.")
    mode = "platform" if settings.use_global_key else "own"
    fingerprint = objective_analysis_job_service.signature(dict(provider=config.provider, model=config.model,
        base_url=config.base_url, mode=mode, credential=config.api_key, updated_at=settings.updated_at.isoformat()))
    return config, fingerprint, mode


def _analysis_job_signatures(session: Session, objective: Objective, child: ChildProfile) -> tuple[dict, dict]:
    scope = objective_analysis_service.current_scope(objective.study_scope, objective_study_options_for(session, child))
    if scope is None or not scope["available"]:
        raise HTTPException(status_code=422, detail="Escolha uma disciplina e tópicos disponíveis antes de analisar o objetivo.")
    signatures = dict(input=objective_analysis_service.input_signature(objective),
                      scope=objective_analysis_service.scope_signature(scope),
                      curriculum=objective_analysis_service.curriculum_signature(session, child.id or 0, scope),
                      audience=objective_analysis_job_service.signature(dict(base_language=child.base_language,
                                                                            age_group=child_age_group(child))))
    return scope, signatures


def _require_analysis_job_current(session: Session, objective: Objective, child: ChildProfile,
                                  workflow: dict, provider_signature: str) -> None:
    try:
        _, signatures = _analysis_job_signatures(session, objective, child)
    except HTTPException as exc:
        if exc.status_code == 422:
            raise HTTPException(status_code=409, detail="Os tópicos mudaram. Revise o escopo e inicie uma nova análise.") from exc
        raise
    if signatures != workflow["signatures"]:
        raise HTTPException(status_code=409, detail="O objetivo ou os tópicos mudaram. Inicie uma nova análise.")
    if provider_signature != workflow["provider_signature"]:
        raise HTTPException(status_code=409, detail="As configurações de IA mudaram. Inicie uma nova análise.")


def _analysis_job_envelope(session: Session, objective: Objective) -> ObjectiveAnalysisJobSchema:
    workflow = objective.analysis_workflow
    complete = workflow["status"] == "complete"
    claim = workflow.get("claim")
    running = bool(claim and datetime.fromisoformat(claim["expires_at"]) > datetime.utcnow())
    return ObjectiveAnalysisJobSchema(job_id=workflow["job_id"], status="complete" if complete else "running" if running else "pending",
        completed_steps=workflow["completed_steps"], total_steps=workflow["total_steps"],
        objective=build_objective_schema(objective, objective_items_for(session, objective.id or 0), session=session) if complete else None)


def _refund_analysis_job(session: Session, workflow: dict) -> None:
    billing = workflow["billing"]
    if billing["reserved"] and not billing["answered"]:
        session.execute(update(User).where(User.id == billing["user_id"],
            User.ai_credits_reset_date == date.fromisoformat(billing["reservation_date"]))
            .values(ai_credits=User.ai_credits + 1).execution_options(synchronize_session=False))
    if not billing["answered"]:
        billing.update(admitted=False, reserved=False, reservation_date=None)


def _admit_analysis_job(session: Session, workflow: dict) -> None:
    billing = workflow["billing"]
    if billing["admitted"]:
        return
    user = session.exec(select(User).where(User.id == billing["user_id"]).with_for_update()).first()
    if user is None:
        raise HTTPException(status_code=404, detail="Conta não encontrada.")
    metered = billing["mode"] == "platform" and not user.ai_unlimited and not user_is_admin(user)
    if metered:
        today = activity_today()
        if user.ai_credits_reset_date != today:
            user.ai_credits = max(0, user.ai_daily_credit_limit)
            user.ai_credits_used_today = 0
            user.ai_credits_reset_date = today
            session.add(user)
            session.flush()
        debit = session.execute(update(User).where(User.id == user.id, User.ai_credits > 0)
            .values(ai_credits=User.ai_credits - 1).execution_options(synchronize_session=False))
        if debit.rowcount != 1:
            raise HTTPException(status_code=402, detail=NO_AI_CREDITS_DETAIL)
        billing.update(reserved=True, reservation_date=today.isoformat())
    # A job is one AI operation regardless of its number of lossless batches.
    # Counting each HTTP step would reject a 60-topic job at the default rate
    # limit before its final request. Failed admission rolls back the debit.
    if not billing.get("rate_admitted"):
        verdict = rate_limiter.check(AI_RATE_RULE, f"user:{billing['user_id']}")
        if not verdict.allowed:
            raise HTTPException(status_code=429, detail="Muitas requisições. Tente novamente em instantes.",
                                headers={"Retry-After": str(verdict.retry_after_seconds)})
        billing["rate_admitted"] = True
    billing["admitted"] = True


def _require_analysis_claim(objective: Objective, job_id: str, token: str) -> dict:
    workflow = objective.analysis_workflow
    claim = workflow.get("claim") if workflow else None
    if (not workflow or workflow["job_id"] != job_id or not claim or claim["token"] != token
            or datetime.fromisoformat(claim["expires_at"]) <= datetime.utcnow()):
        raise HTTPException(status_code=409, detail="Esta etapa expirou ou foi retomada. Retome a análise atual.")
    return json.loads(json.dumps(workflow))


def _record_analysis_job_answer(session: Session, objective_id: int, child_id: int, job_id: str,
                                token: str, config: AIProviderConfig) -> None:
    objective = _locked_analysis_objective(session, objective_id, child_id)
    workflow = _require_analysis_claim(objective, job_id, token)
    billing = workflow["billing"]
    if not billing["answered"]:
        billing["answered"] = True
        if billing["reserved"]:
            reservation_date = date.fromisoformat(billing["reservation_date"])
            session.execute(update(User).where(User.id == billing["user_id"]).values(
                ai_credits_used=User.ai_credits_used + 1,
                ai_credits_used_today=case((User.ai_credits_reset_date == reservation_date,
                                           User.ai_credits_used_today + 1), else_=User.ai_credits_used_today)
            ).execution_options(synchronize_session=False))
        platform = billing["mode"] == "platform"
        session.add(UsageRecord(user_id=billing["user_id"], kind=USAGE_AI_GENERATION if platform else USAGE_AI_GENERATION_OWN_KEY,
                               provider=config.provider, model=config.model,
                               cost_micros=AI_GENERATION_COST_MICROS if platform else 0, period_key=period_key()))
        objective.analysis_workflow = workflow
        session.add(objective)
    session.commit()


def _release_analysis_job_claim(session: Session, objective_id: int, child_id: int, job_id: str, token: str) -> None:
    """A failed or expired worker must never release its replacement's lease."""
    try:
        objective = _locked_analysis_objective(session, objective_id, child_id)
    except HTTPException:
        session.rollback()
        return
    saved = objective.analysis_workflow
    if not saved or saved["job_id"] != job_id or not saved.get("claim") or saved["claim"]["token"] != token:
        session.rollback()
        return
    workflow = json.loads(json.dumps(saved))
    _refund_analysis_job(session, workflow)
    workflow.update(claim=None, status="pending")
    objective.analysis_workflow = workflow
    session.add(objective)
    session.commit()


@app.post("/api/objectives/{objective_id}/analysis-job", response_model=ObjectiveAnalysisJobSchema)
def start_objective_analysis_job(objective_id: int, request: Request, session: Session = Depends(get_session)) -> ObjectiveAnalysisJobSchema:
    session_record = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id, user_id = child.id or 0, session_record.user_id
    objective = _locked_analysis_objective(session, objective_id, child_id)
    child = session.get(ChildProfile, child_id)
    scope, signatures = _analysis_job_signatures(session, objective, child)
    _, provider_signature, mode = _analysis_job_provider(session, user_id)
    context = objective_analysis_service.collect_evidence(session, child, scope)
    evidence_signature = objective_analysis_job_service.signature(context)
    saved = objective.analysis_workflow
    if (saved and saved["status"] != "complete" and saved["signatures"] == signatures
            and saved["evidence_signature"] == evidence_signature and saved["provider_signature"] == provider_signature):
        result = _analysis_job_envelope(session, objective)
        session.rollback()
        return result
    if saved:
        old = json.loads(json.dumps(saved))
        _refund_analysis_job(session, old)
    workflow = objective_analysis_job_service.new_workflow(title=objective.title, description=objective.description,
        scope=scope, context=context, base_language=child.base_language, age_group=child_age_group(child))
    workflow.update(job_id=str(uuid.uuid4()), signatures=signatures, evidence_signature=evidence_signature,
                    provider_signature=provider_signature,
                    billing=dict(user_id=user_id, mode=mode, admitted=False, reserved=False, answered=False, reservation_date=None))
    objective.analysis_workflow = workflow
    session.add(objective)
    session.commit()
    return _analysis_job_envelope(session, objective)


@app.post("/api/objectives/{objective_id}/analysis-job/{job_id}/step", response_model=ObjectiveAnalysisJobSchema)
def step_objective_analysis_job(objective_id: int, job_id: str, request: Request,
                                session: Session = Depends(get_session)) -> ObjectiveAnalysisJobSchema:
    session_record = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id, user_id = child.id or 0, session_record.user_id
    objective = _locked_analysis_objective(session, objective_id, child_id)
    saved = objective.analysis_workflow
    if not saved or saved["job_id"] != job_id:
        raise HTTPException(status_code=404, detail="Análise não encontrada. Inicie ou retome a análise atual.")
    if saved["status"] == "complete":
        result = _analysis_job_envelope(session, objective)
        session.rollback()
        return result
    child = session.get(ChildProfile, child_id)
    config, provider_signature, _ = _analysis_job_provider(session, user_id)
    _require_analysis_job_current(session, objective, child, saved, provider_signature)
    claim = saved.get("claim")
    if claim and datetime.fromisoformat(claim["expires_at"]) > datetime.utcnow():
        result = _analysis_job_envelope(session, objective)
        session.rollback()
        return result
    workflow = json.loads(json.dumps(saved))
    system, prompt = objective_analysis_job_service.step_prompts(workflow)
    _admit_analysis_job(session, workflow)
    token = str(uuid.uuid4())
    workflow.update(status="running", claim=dict(token=token,
        expires_at=(datetime.utcnow() + timedelta(seconds=OBJECTIVE_ANALYSIS_CLAIM_SECONDS)).isoformat()))
    objective.analysis_workflow = workflow
    session.add(objective)
    session.commit()
    answered = False

    def record_answer() -> None:
        nonlocal answered
        if not answered:
            _record_analysis_job_answer(session, objective_id, child_id, job_id, token, config)
            answered = True

    try:
        raw = phrase_generation_service.generate_json_text(system_text=system, prompt=prompt, temperature=0.3,
            ai_config=replace(config, on_success=record_answer), timeout_seconds=OBJECTIVE_ANALYSIS_STEP_TIMEOUT_SECONDS)
        # A provider adapter that returns an answer without its hook still counts.
        record_answer()
        objective = _locked_analysis_objective(session, objective_id, child_id)
        workflow = _require_analysis_claim(objective, job_id, token)
        child = session.get(ChildProfile, child_id)
        _, current_provider_signature, _ = _analysis_job_provider(session, user_id)
        _require_analysis_job_current(session, objective, child, workflow, current_provider_signature)
        advanced, result = objective_analysis_job_service.checkpoint(workflow, raw)
        if result is not None:
            context = advanced["context"]
            now = datetime.utcnow()
            objective.study_analysis = dict(result, evidence_count=context["learning_count"], evidence_refs=context["evidence_refs"],
                context_truncated=False, generated_at=now.isoformat(), input_signature=advanced["signatures"]["input"],
                evaluated_scope=advanced["inputs"]["scope"], evaluated_objective=dict(
                    title=advanced["inputs"]["title"], description=advanced["inputs"]["description"]))
            objective.updated_at = now
            # Retain the receipt for idempotent final retries; release large private evidence.
            advanced.update(context=None, groups=[], summaries=[])
        objective.analysis_workflow = advanced
        session.add(objective)
        session.commit()
        return _analysis_job_envelope(session, objective)
    except Exception as exc:
        _release_analysis_job_claim(session, objective_id, child_id, job_id, token)
        if isinstance(exc, HTTPException):
            raise
        detail = str(exc) if isinstance(exc, ValueError) else "Não foi possível concluir esta etapa agora. A análise anterior foi mantida. Tente novamente."
        raise HTTPException(status_code=502, detail=detail) from exc


@app.get("/api/objectives", response_model=list[ObjectiveSchema])
def list_objectives(
    request: Request,
    include_archived: bool = False,
    session: Session = Depends(get_session),
) -> list[ObjectiveSchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    query = select(Objective).where(Objective.child_id == child_id)
    if not include_archived:
        query = query.where(Objective.status == OBJECTIVE_ACTIVE)
    objectives = sorted_objectives(session.exec(query).all())
    if not include_archived:
        hidden_plans = archived_plan_ids(session, child_id)
        objectives = [objective for objective in objectives if objective.plan_id not in hidden_plans]
    return [
        build_objective_schema(objective, objective_items_for(session, objective.id or 0), session=session)
        for objective in objectives
    ]


@app.get("/api/objectives/summary", response_model=ObjectivesSummarySchema)
def get_objectives_summary(
    request: Request,
    session: Session = Depends(get_session),
) -> ObjectivesSummarySchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    objectives = sorted_objectives(
        session.exec(select(Objective).where(Objective.child_id == child_id)).all()
    )
    hidden_plans = archived_plan_ids(session, child_id)
    active = [
        objective
        for objective in objectives
        if objective.status == OBJECTIVE_ACTIVE and objective.plan_id not in hidden_plans
    ]
    schemas = [
        build_objective_schema(objective, objective_items_for(session, objective.id or 0), session=session)
        for objective in active
    ]
    average = round(sum(schema.progress_percent for schema in schemas) / len(schemas)) if schemas else 0
    return ObjectivesSummarySchema(
        active_count=len(active),
        achieved_count=sum(1 for schema in schemas if schema.progress_percent >= 100),
        archived_count=sum(1 for objective in objectives if objective.status == OBJECTIVE_ARCHIVED),
        total_items=sum(schema.item_count for schema in schemas),
        done_items=sum(schema.done_count for schema in schemas),
        average_progress_percent=average,
        objectives=schemas,
    )


@app.post("/api/objectives", response_model=ObjectiveSchema, status_code=201)
def create_objective(
    payload: CreateObjectiveSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ObjectiveSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    existing = session.exec(
        select(func.count()).select_from(Objective).where(Objective.child_id == child_id)
    ).one()
    if int(existing or 0) >= MAX_OBJECTIVES_PER_CHILD:
        raise HTTPException(
            status_code=422,
            detail=f"Limite de {MAX_OBJECTIVES_PER_CHILD} objetivos atingido. Arquive ou exclua algum antes de criar outro.",
        )
    now = datetime.utcnow()
    try:
        study_scope = objective_analysis_service.resolve_scope(
            payload.study_scope.model_dump() if payload.study_scope else None,
            objective_study_options_for(session, child) if payload.study_scope else [],
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    objective = Objective(
        child_id=child_id,
        title=payload.title.strip(),
        description=(payload.description or "").strip() or None,
        icon_emoji=(payload.icon_emoji or "").strip() or None,
        target_date=payload.target_date,
        order_index=int(existing or 0) + 1,
        study_scope=study_scope,
        created_at=now,
        updated_at=now,
    )
    session.add(objective)
    session.flush()
    create_objective_items(
        session,
        objective=objective,
        child_id=child_id,
        payloads=payload.items[:MAX_ITEMS_PER_OBJECTIVE],
        start_order=1,
    )
    session.commit()
    session.refresh(objective)
    return build_objective_schema(objective, objective_items_for(session, objective.id or 0), session=session)


@app.put("/api/objectives/{objective_id}", response_model=ObjectiveSchema)
def update_objective(
    objective_id: int,
    payload: UpdateObjectiveSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ObjectiveSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    objective = require_owned_objective(session, objective_id=objective_id, child_id=child.id or 0)
    if "study_scope" in payload.model_fields_set:
        try:
            objective.study_scope = objective_analysis_service.resolve_scope(
                payload.study_scope.model_dump() if payload.study_scope else None,
                objective_study_options_for(session, child) if payload.study_scope else [],
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    if payload.title is not None:
        objective.title = payload.title.strip() or objective.title
    if payload.description is not None:
        objective.description = payload.description.strip() or None
    if payload.icon_emoji is not None:
        objective.icon_emoji = payload.icon_emoji.strip() or None
    if payload.clear_target_date:
        objective.target_date = None
    elif payload.target_date is not None:
        objective.target_date = payload.target_date
    if payload.status is not None:
        objective.status = payload.status
    objective.updated_at = datetime.utcnow()
    session.add(objective)
    session.commit()
    session.refresh(objective)
    return build_objective_schema(objective, objective_items_for(session, objective.id or 0), session=session)


@app.delete("/api/objectives/{objective_id}", status_code=204)
def delete_objective(
    objective_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> None:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    objective = _locked_analysis_objective(session, objective_id, child.id or 0)
    if objective.analysis_workflow:
        _refund_analysis_job(session, json.loads(json.dumps(objective.analysis_workflow)))
    # The items first: the schema has no cascade, so deleting the objective on
    # its own would leave rows nobody can reach.
    for item in objective_items_for(session, objective.id or 0):
        session.delete(item)
    # Without ORM relationships, the unit of work does not order these deletes.
    session.flush()
    session.delete(objective)
    session.commit()


@app.post("/api/objectives/{objective_id}/items", response_model=ObjectiveSchema, status_code=201)
def add_objective_item(
    objective_id: int,
    payload: CreateObjectiveItemSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ObjectiveSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    objective = require_owned_objective(session, objective_id=objective_id, child_id=child_id)
    items = objective_items_for(session, objective.id or 0)
    if len(items) >= MAX_ITEMS_PER_OBJECTIVE:
        raise HTTPException(
            status_code=422,
            detail=f"Limite de {MAX_ITEMS_PER_OBJECTIVE} itens por objetivo atingido.",
        )
    create_objective_items(
        session,
        objective=objective,
        child_id=child_id,
        payloads=[payload],
        start_order=next_objective_item_order(session, objective.id or 0),
    )
    objective.updated_at = datetime.utcnow()
    session.add(objective)
    session.flush()
    # A new unchecked item can pull a finished objective back below 100%.
    sync_objective_achievement(session, objective, objective_items_for(session, objective.id or 0))
    session.commit()
    session.refresh(objective)
    return build_objective_schema(objective, objective_items_for(session, objective.id or 0), session=session)


@app.put("/api/objectives/items/{item_id}", response_model=ObjectiveSchema)
def update_objective_item(
    item_id: int,
    payload: UpdateObjectiveItemSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ObjectiveSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    item = require_owned_objective_item(session, item_id=item_id, child_id=child_id)
    objective = require_owned_objective(session, objective_id=item.objective_id, child_id=child_id)
    if payload.title is not None:
        item.title = payload.title.strip() or item.title
    if payload.notes is not None:
        item.notes = payload.notes.strip() or None
    if payload.area is not None:
        item.area = payload.area
    if payload.weight is not None:
        item.weight = payload.weight
    if payload.done is not None and payload.done != item.done:
        item.done = payload.done
        item.completed_at = datetime.utcnow() if payload.done else None
        # Touching the checkbox by hand makes it the learner's call either way,
        # so the "concluído estudando" badge stops applying.
        item.auto_completed = False
    session.add(item)
    objective.updated_at = datetime.utcnow()
    session.add(objective)
    session.flush()
    sync_objective_achievement(session, objective, objective_items_for(session, objective.id or 0))
    session.commit()
    session.refresh(objective)
    return build_objective_schema(objective, objective_items_for(session, objective.id or 0), session=session)


@app.delete("/api/objectives/items/{item_id}", response_model=ObjectiveSchema)
def delete_objective_item(
    item_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> ObjectiveSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    item = require_owned_objective_item(session, item_id=item_id, child_id=child_id)
    objective = require_owned_objective(session, objective_id=item.objective_id, child_id=child_id)
    session.delete(item)
    objective.updated_at = datetime.utcnow()
    session.add(objective)
    session.flush()
    # Removing the last unchecked item can complete the objective.
    sync_objective_achievement(session, objective, objective_items_for(session, objective.id or 0))
    session.commit()
    session.refresh(objective)
    return build_objective_schema(objective, objective_items_for(session, objective.id or 0), session=session)


# ── Planos de estudo ──────────────────────────────────────────────────────────
# "Criar plano" drafts a strategy for one goal — by the AI, or from a ready-made
# model when there is no AI — and nothing is stored until the learner reviews
# it. Each accepted priority becomes an ordinary objective linked to the plan,
# so the percentages come from the same checklists as everywhere else.

PLAN_NOT_FOUND = "Plano não encontrado."
PLAN_TEMPLATE_NOT_FOUND = "Modelo de plano não encontrado."
PLAN_AI_NOT_CONFIGURED = (
    "Configure uma chave de API de IA na sua conta para montar o plano com IA, "
    "ou comece por um modelo pronto."
)
PLAN_AI_UNUSABLE = (
    "A IA respondeu, mas não montou um plano utilizável. Tente de novo em instantes "
    "ou comece por um modelo pronto."
)
PLAN_PRIORITY_WITHOUT_ITEMS = "Cada prioridade nova precisa de pelo menos um item."
PLAN_REVISION_MISMATCH = "A revisão não corresponde às prioridades atuais deste plano. Gere a revisão de novo."
# One generation has to fit the 60 seconds a Vercel function gets.
PLAN_GENERATION_TIMEOUT_SECONDS = int(os.getenv("PLAN_GENERATION_TIMEOUT_SECONDS", "45"))
MAX_PLANS_PER_CHILD = 20
MAX_REVISION_ITEMS_SHOWN = 20


def require_owned_plan(session: Session, *, plan_id: int, child_id: int) -> StudyPlan:
    plan = session.get(StudyPlan, plan_id)
    if plan is None or plan.child_id != child_id:
        raise HTTPException(status_code=404, detail=PLAN_NOT_FOUND)
    return plan


def plan_objectives_for(session: Session, plan: StudyPlan) -> list[Objective]:
    """The plan's priorities: active ones in plan order, then the archived ones."""

    objectives = session.exec(
        select(Objective).where(
            Objective.plan_id == plan.id,
            Objective.child_id == plan.child_id,
        )
    ).all()
    return sorted(
        objectives,
        key=lambda objective: (
            objective.status != OBJECTIVE_ACTIVE,
            objective.plan_order is None,
            objective.plan_order or 0,
            objective.id or 0,
        ),
    )


def build_study_plan_schema(session: Session, plan: StudyPlan) -> StudyPlanSchema:
    objectives = plan_objectives_for(session, plan)
    schemas = [
        build_objective_schema(objective, objective_items_for(session, objective.id or 0), session=session)
        for objective in objectives
    ]
    overall, next_objective_id, achieved = plan_progress(
        [
            PriorityProgress(
                objective_id=schema.id,
                plan_order=schema.plan_order,
                percent=schema.progress_percent,
                item_count=schema.item_count,
                active=schema.status == OBJECTIVE_ACTIVE,
            )
            for schema in schemas
        ]
    )
    return StudyPlanSchema(
        id=plan.id or 0,
        child_id=plan.child_id,
        title=plan.title,
        goal=plan.goal,
        profile=plan.profile,
        weekly_hours=plan.weekly_hours,
        target_date=plan.target_date,
        diagnosis=plan.diagnosis,
        focus=plan.focus,
        avoid=[entry for entry in (plan.avoid or []) if isinstance(entry, dict) and entry.get("title")],
        shortest_path=[str(step) for step in (plan.shortest_path or []) if str(step).strip()],
        source=plan.source,
        status=plan.status,
        revision=plan.revision,
        created_at=plan.created_at,
        updated_at=plan.updated_at,
        revised_at=plan.revised_at,
        objectives=schemas,
        progress_percent=overall,
        active_count=sum(1 for schema in schemas if schema.status == OBJECTIVE_ACTIVE),
        achieved_count=achieved,
        next_objective_id=next_objective_id,
    )


def plan_ai_config(
    session_record: UserSession | None,
    session: Session,
) -> tuple[AIProviderConfig | None, str | None]:
    """The account's AI config, or why the AI path is closed right now."""

    try:
        config = _get_user_ai_config(session_record, session)
    except HTTPException as exc:
        if exc.status_code == 402:
            return None, "no_credits"
        raise
    if config is None or not (config.api_key or "").strip():
        return None, "no_config"
    return config, None


def learner_snapshot_for(
    session: Session,
    request: Request,
    child: ChildProfile,
    *,
    exclude_plan_id: int | None = None,
) -> list[str]:
    """What the app has recorded about the learner, respecting the module switches."""

    user = get_request_user(request=request, session=session)
    modules = resolve_modules(user.enabled_modules if user else None)
    child_id = child.id or 0

    streak, last_study_date = compute_study_streak(
        session, child_id, coding_enabled=modules["coding"]
    )
    since = activity_today() - timedelta(days=29)
    recent = session.exec(
        select(DailyActivity).where(
            DailyActivity.child_id == child_id,
            DailyActivity.activity_date >= since,
        )
    ).all()
    visible = [
        activity
        for activity in recent
        if activity_view_type(activity, coding_enabled=modules["coding"]) is not None
    ]

    question_subjects: list[tuple[str, int, int]] = []
    if modules["coding"]:
        question_subjects.extend(
            (metric.subject_name, metric.correct_count, metric.error_count)
            for metric in build_question_subject_metrics(session, child_id)
        )
    study_rows = session.exec(
        select(
            StudyQuestion.area,
            StudyQuestion.subject_name,
            func.coalesce(func.sum(StudyQuestion.correct_count), 0),
            func.coalesce(func.sum(StudyQuestion.error_count), 0),
        )
        .where(StudyQuestion.child_id == child_id, StudyQuestion.attempt_count > 0)
        .group_by(StudyQuestion.area, StudyQuestion.subject_name)
    ).all()
    for area, subject_name, correct, errors in study_rows:
        if area == "diverse" and not modules["diverse"]:
            continue
        question_subjects.append((str(subject_name), int(correct or 0), int(errors or 0)))
    question_subjects.sort(key=lambda row: row[1] + row[2], reverse=True)

    coding_subjects: list[tuple[str, int, int]] = []
    leetcode_categories: list[tuple[str, int]] = []
    if modules["coding"]:
        subjects = sorted(
            session.exec(select(ProgrammingSubject).where(ProgrammingSubject.child_id == child_id)).all(),
            key=lambda subject: (
                subject.last_used_at is None,
                -(subject.last_used_at.timestamp() if subject.last_used_at else 0),
                -subject.relevance,
                subject.name,
            ),
        )
        for subject in subjects[:8]:
            statuses = session.exec(
                select(ProgrammingTopic.status).where(ProgrammingTopic.subject_id == subject.id)
            ).all()
            studied = sum(1 for status in statuses if str(getattr(status, "value", status)) in ("studied", "mastered"))
            coding_subjects.append((subject.name, studied, len(statuses)))
        leetcode_rows = session.exec(
            select(LeetCodeMethod.category, func.count())
            .where(LeetCodeMethod.child_id == child_id)
            .group_by(LeetCodeMethod.category)
        ).all()
        leetcode_categories = sorted(
            ((str(category or "Geral"), int(count or 0)) for category, count in leetcode_rows),
            key=lambda row: row[1],
            reverse=True,
        )

    exams: list[tuple[str, int | None, int]] = []
    if modules["exams"]:
        for exam in session.exec(select(Exam).where(Exam.child_id == child_id).order_by(Exam.name)).all()[:5]:
            scores = session.exec(
                select(ExamAttempt.score_percent).where(
                    ExamAttempt.exam_id == exam.id,
                    ExamAttempt.child_id == child_id,
                    ExamAttempt.status == "finished",
                )
            ).all()
            valid = [score for score in scores if score is not None]
            exams.append((exam.name, max(valid) if valid else None, len(scores)))

    objectives: list[tuple[str, int]] = []
    hidden_plans = archived_plan_ids(session, child_id)
    for objective in sorted_objectives(
        session.exec(
            select(Objective).where(
                Objective.child_id == child_id,
                Objective.status == OBJECTIVE_ACTIVE,
            )
        ).all()
    ):
        if objective.plan_id in hidden_plans or (
            exclude_plan_id is not None and objective.plan_id == exclude_plan_id
        ):
            continue
        _, _, percent = objective_progress(objective_items_for(session, objective.id or 0))
        objectives.append((objective.title, percent))

    return build_learner_snapshot(
        target_language=child.target_language,
        language_level=child.level_override or child.current_level,
        streak_days=streak,
        last_study_date=last_study_date,
        active_days_30=len({activity.activity_date for activity in visible}),
        activities_30=len(visible),
        question_subjects=question_subjects,
        coding_subjects=coding_subjects,
        exams=exams,
        leetcode_categories=leetcode_categories,
        objectives=objectives,
    )


def count_child_objectives(session: Session, child_id: int) -> int:
    return int(
        session.exec(
            select(func.count()).select_from(Objective).where(Objective.child_id == child_id)
        ).one()
        or 0
    )


def ensure_objective_capacity(session: Session, child_id: int, new_objectives: int) -> int:
    existing = count_child_objectives(session, child_id)
    if existing + new_objectives > MAX_OBJECTIVES_PER_CHILD:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Este plano criaria {new_objectives} objetivos e você já tem {existing} "
                f"de {MAX_OBJECTIVES_PER_CHILD}. Desmarque algumas prioridades ou exclua "
                "objetivos antigos."
            ),
        )
    return existing


def add_plan_objective(
    session: Session,
    *,
    plan: StudyPlan,
    priority: PlanPriorityDraftSchema,
    plan_order: int,
    order_index: int,
    now: datetime,
) -> Objective:
    objective = Objective(
        child_id=plan.child_id,
        title=priority.title.strip(),
        description=(priority.why or "").strip() or None,
        icon_emoji=(priority.icon_emoji or "").strip() or None,
        order_index=order_index,
        plan_id=plan.id,
        plan_order=plan_order,
        created_at=now,
        updated_at=now,
    )
    session.add(objective)
    session.flush()
    create_objective_items(
        session,
        objective=objective,
        child_id=plan.child_id,
        payloads=priority.items[:MAX_ITEMS_PER_OBJECTIVE],
        start_order=1,
    )
    return objective


def plan_source_for(draft: PlanDraftSchema) -> str:
    """Only "ai" or a model that really exists: the value is shown back later."""

    source = (draft.source or "").strip()
    if source.startswith("template:") and source.split(":", 1)[1] in load_plan_templates():
        return source
    return "ai"


def apply_plan_form(plan: StudyPlan, form: PlanFormSchema) -> None:
    plan.goal = form.goal.strip()
    plan.profile = (form.profile or "").strip()[:4000] or None
    plan.weekly_hours = form.weekly_hours
    plan.target_date = form.target_date


@app.get("/api/objectives/plan/context", response_model=PlanContextSchema)
def get_study_plan_context(
    request: Request,
    session: Session = Depends(get_session),
) -> PlanContextSchema:
    session_record = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    config, reason = plan_ai_config(session_record, session)
    last_plan = session.exec(
        select(StudyPlan)
        .where(StudyPlan.child_id == (child.id or 0))
        .order_by(StudyPlan.updated_at.desc(), StudyPlan.id.desc())
    ).first()
    return PlanContextSchema(
        ai_available=config is not None,
        ai_unavailable_reason=reason,
        snapshot=learner_snapshot_for(session, request, child),
        last_form=(
            PlanFormSchema(
                goal=last_plan.goal,
                profile=last_plan.profile,
                weekly_hours=last_plan.weekly_hours,
                target_date=last_plan.target_date,
            )
            if last_plan is not None
            else None
        ),
    )


@app.get("/api/objectives/plan/templates", response_model=list[PlanTemplateSummarySchema])
def list_study_plan_templates(
    request: Request,
    session: Session = Depends(get_session),
) -> list[PlanTemplateSummarySchema]:
    require_parent_session(request, session)
    return [
        PlanTemplateSummarySchema(
            slug=template.slug,
            title=template.title,
            summary=template.summary,
            priority_count=len(template.draft.priorities),
        )
        for template in load_plan_templates().values()
    ]


@app.get("/api/objectives/plan/templates/{slug}", response_model=PlanDraftSchema)
def get_study_plan_template(
    slug: str,
    request: Request,
    session: Session = Depends(get_session),
) -> PlanDraftSchema:
    require_parent_session(request, session)
    template = load_plan_templates().get(slug)
    if template is None:
        raise HTTPException(status_code=404, detail=PLAN_TEMPLATE_NOT_FOUND)
    return PlanDraftSchema.model_validate(
        draft_to_payload(template.draft, source=f"template:{template.slug}")
    )


@app.post("/api/objectives/plan/generate", response_model=PlanDraftSchema)
def generate_study_plan_draft(
    payload: GeneratePlanRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> PlanDraftSchema:
    session_record = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0

    revising: StudyPlan | None = None
    labels: dict[str, int] = {}
    current_plan = None
    if payload.plan_id is not None:
        revising = require_owned_plan(session, plan_id=payload.plan_id, child_id=child_id)
        priorities: list[CurrentPriority] = []
        active = [
            objective
            for objective in plan_objectives_for(session, revising)
            if objective.status == OBJECTIVE_ACTIVE
        ]
        for position, objective in enumerate(active, start=1):
            items = objective_items_for(session, objective.id or 0)
            _, _, percent = objective_progress(items)
            label = f"P{position}"
            labels[label] = objective.id or 0
            priorities.append(
                CurrentPriority(
                    label=label,
                    objective_id=objective.id or 0,
                    title=objective.title,
                    percent=percent,
                    items=tuple((item.title, item.done) for item in items[:MAX_REVISION_ITEMS_SHOWN]),
                )
            )
        current_plan = (revising.diagnosis, priorities)

    config, reason = plan_ai_config(session_record, session)
    if config is None:
        if reason == "no_credits":
            raise HTTPException(status_code=402, detail=NO_AI_CREDITS_DETAIL)
        raise HTTPException(status_code=403, detail=PLAN_AI_NOT_CONFIGURED)

    snapshot = (
        learner_snapshot_for(
            session,
            request,
            child,
            exclude_plan_id=revising.id if revising is not None else None,
        )
        if payload.include_app_history
        else []
    )
    system_text, prompt = build_plan_prompts(
        goal=payload.goal,
        profile=payload.profile,
        weekly_hours=payload.weekly_hours,
        target_date=payload.target_date,
        snapshot=snapshot,
        base_language=child.base_language,
        age_group=child_age_group(child),
        today=activity_today(),
        current_plan=current_plan,
    )
    try:
        response_text = phrase_generation_service.generate_json_text(
            system_text=system_text,
            prompt=prompt,
            temperature=0.4,
            ai_config=config,
            timeout_seconds=PLAN_GENERATION_TIMEOUT_SECONDS,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    try:
        draft = parse_plan_response(response_text, allowed_continues=labels.keys())
    except ValueError as exc:
        logger.warning("study plan draft rejected: %s", exc)
        raise HTTPException(status_code=502, detail=PLAN_AI_UNUSABLE) from exc

    body = draft_to_payload(draft, source="ai")
    if revising is not None:
        continued: set[int] = set()
        for priority_body, priority in zip(body["priorities"], draft.priorities):
            if priority.continues:
                objective_id = labels[priority.continues]
                priority_body["objective_id"] = objective_id
                continued.add(objective_id)
                # Models repeat existing items despite being told not to. Saving
                # would skip them anyway; dropping them here keeps the review
                # screen from announcing them as new.
                existing = {
                    normalize_front(item.title)
                    for item in objective_items_for(session, objective_id)
                }
                priority_body["items"] = [
                    item
                    for item in priority_body["items"]
                    if normalize_front(item["title"]) not in existing
                ]
        body["plan_id"] = revising.id
        body["dropped_objective_ids"] = [
            objective_id for objective_id in labels.values() if objective_id not in continued
        ]
    return PlanDraftSchema.model_validate(body)


@app.get("/api/objectives/plans", response_model=list[StudyPlanSchema])
def list_study_plans(
    request: Request,
    include_archived: bool = False,
    session: Session = Depends(get_session),
) -> list[StudyPlanSchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    query = select(StudyPlan).where(StudyPlan.child_id == (child.id or 0))
    if not include_archived:
        query = query.where(StudyPlan.status == OBJECTIVE_ACTIVE)
    plans = session.exec(query.order_by(StudyPlan.created_at.desc(), StudyPlan.id.desc())).all()
    return [build_study_plan_schema(session, plan) for plan in plans]


@app.post("/api/objectives/plans", response_model=StudyPlanSchema, status_code=201)
def create_study_plan(
    payload: CreatePlanRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyPlanSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    draft = payload.draft
    if any(not priority.items for priority in draft.priorities):
        raise HTTPException(status_code=422, detail=PLAN_PRIORITY_WITHOUT_ITEMS)
    plans = int(
        session.exec(
            select(func.count()).select_from(StudyPlan).where(StudyPlan.child_id == child_id)
        ).one()
        or 0
    )
    if plans >= MAX_PLANS_PER_CHILD:
        raise HTTPException(
            status_code=422,
            detail=f"Limite de {MAX_PLANS_PER_CHILD} planos atingido. Exclua um plano antigo antes de criar outro.",
        )
    existing = ensure_objective_capacity(session, child_id, len(draft.priorities))

    now = datetime.utcnow()
    plan = StudyPlan(
        child_id=child_id,
        title=draft.title.strip(),
        goal=payload.goal.strip(),
        diagnosis=draft.diagnosis.strip(),
        focus=(draft.focus or "").strip() or None,
        avoid=[entry.model_dump() for entry in draft.avoid],
        shortest_path=[step.strip() for step in draft.shortest_path if step.strip()],
        source=plan_source_for(draft),
        created_at=now,
        updated_at=now,
    )
    apply_plan_form(plan, payload)
    session.add(plan)
    session.flush()
    for position, priority in enumerate(draft.priorities, start=1):
        add_plan_objective(
            session,
            plan=plan,
            priority=priority,
            plan_order=position,
            order_index=existing + position,
            now=now,
        )
    session.commit()
    session.refresh(plan)
    return build_study_plan_schema(session, plan)


@app.put("/api/objectives/plans/{plan_id}", response_model=StudyPlanSchema)
def update_study_plan(
    plan_id: int,
    payload: UpdatePlanSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyPlanSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    plan = require_owned_plan(session, plan_id=plan_id, child_id=child.id or 0)
    if payload.title is not None:
        plan.title = payload.title.strip() or plan.title
    if payload.status is not None:
        plan.status = payload.status
    plan.updated_at = datetime.utcnow()
    session.add(plan)
    session.commit()
    session.refresh(plan)
    return build_study_plan_schema(session, plan)


@app.delete("/api/objectives/plans/{plan_id}", status_code=204)
def delete_study_plan(
    plan_id: int,
    request: Request,
    delete_objectives: bool = False,
    session: Session = Depends(get_session),
) -> None:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    _begin_analysis_transaction(session)
    plan = session.exec(select(StudyPlan).where(StudyPlan.id == plan_id, StudyPlan.child_id == child_id).with_for_update()).first()
    if plan is None:
        raise HTTPException(status_code=404, detail="Plano não encontrado.")
    objectives = session.exec(select(Objective).where(Objective.plan_id == plan_id,
                              Objective.child_id == child_id).order_by(Objective.id).with_for_update()).all()
    for objective in objectives:
        if delete_objectives:
            if objective.analysis_workflow:
                _refund_analysis_job(session, json.loads(json.dumps(objective.analysis_workflow)))
            for item in objective_items_for(session, objective.id or 0):
                session.delete(item)
            # Persist child deletes before a later query can autoflush the parent.
            session.flush()
            session.delete(objective)
        else:
            # The progress belongs to the learner, not to the plan: without the
            # plan these simply become standalone objectives.
            objective.plan_id = None
            objective.plan_order = None
            objective.updated_at = datetime.utcnow()
            session.add(objective)
    session.flush()
    session.delete(plan)
    session.commit()


@app.post("/api/objectives/plans/{plan_id}/revise", response_model=StudyPlanSchema)
def revise_study_plan(
    plan_id: int,
    payload: RevisePlanRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyPlanSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    plan = require_owned_plan(session, plan_id=plan_id, child_id=child_id)
    by_id = {objective.id: objective for objective in plan_objectives_for(session, plan)}
    draft = payload.draft

    continued_ids = [priority.objective_id for priority in draft.priorities if priority.objective_id is not None]
    archive_ids = set(payload.archive_objective_ids)
    if (
        any(objective_id not in by_id for objective_id in continued_ids)
        or len(set(continued_ids)) != len(continued_ids)
        or any(objective_id not in by_id for objective_id in archive_ids)
        or archive_ids & set(continued_ids)
    ):
        raise HTTPException(status_code=422, detail=PLAN_REVISION_MISMATCH)
    new_priorities = [priority for priority in draft.priorities if priority.objective_id is None]
    if any(not priority.items for priority in new_priorities):
        raise HTTPException(status_code=422, detail=PLAN_PRIORITY_WITHOUT_ITEMS)
    existing = ensure_objective_capacity(session, child_id, len(new_priorities))

    now = datetime.utcnow()
    touched: list[Objective] = []
    position = 0
    created = 0
    for priority in draft.priorities:
        position += 1
        if priority.objective_id is None:
            created += 1
            add_plan_objective(
                session,
                plan=plan,
                priority=priority,
                plan_order=position,
                order_index=existing + created,
                now=now,
            )
            continue
        objective = by_id[priority.objective_id]
        objective.plan_order = position
        objective.status = OBJECTIVE_ACTIVE
        if priority.why and priority.why.strip():
            objective.description = priority.why.strip()
        # Existing items are never removed or rewritten, done or not: the
        # revision only adds what is new.
        items = objective_items_for(session, objective.id or 0)
        known = {normalize_front(item.title) for item in items}
        fresh = []
        for item in priority.items:
            key = normalize_front(item.title)
            if key and key not in known:
                known.add(key)
                fresh.append(item)
        create_objective_items(
            session,
            objective=objective,
            child_id=child_id,
            payloads=fresh[: max(0, MAX_ITEMS_PER_OBJECTIVE - len(items))],
            start_order=next_objective_item_order(session, objective.id or 0),
        )
        objective.updated_at = now
        session.add(objective)
        touched.append(objective)

    # Priorities the revision neither kept nor archived carry on, after the rest.
    continued_set = set(continued_ids)
    for objective in by_id.values():
        if objective.status != OBJECTIVE_ACTIVE or objective.id in continued_set or objective.id in archive_ids:
            continue
        position += 1
        objective.plan_order = position
        session.add(objective)
    for objective_id in archive_ids:
        objective = by_id[objective_id]
        objective.status = OBJECTIVE_ARCHIVED
        objective.updated_at = now
        session.add(objective)

    plan.title = draft.title.strip()
    plan.diagnosis = draft.diagnosis.strip()
    plan.focus = (draft.focus or "").strip() or None
    plan.avoid = [entry.model_dump() for entry in draft.avoid]
    plan.shortest_path = [step.strip() for step in draft.shortest_path if step.strip()]
    if payload.form is not None:
        apply_plan_form(plan, payload.form)
    plan.revision = (plan.revision or 1) + 1
    plan.revised_at = now
    plan.updated_at = now
    session.add(plan)
    session.flush()
    # New unchecked items can pull a finished priority back below 100%.
    for objective in touched:
        sync_objective_achievement(session, objective, objective_items_for(session, objective.id or 0))
    session.commit()
    session.refresh(plan)
    return build_study_plan_schema(session, plan)


# ══════════════════════════════════════════════════════════════════════════════
# BOOKS
# ══════════════════════════════════════════════════════════════════════════════

def _build_book_page_schema(page: BookPage) -> BookPageSchema:
    try:
        vocabulary = json.loads(page.vocabulary_json) if page.vocabulary_json else []
    except Exception:
        vocabulary = []
    return BookPageSchema(
        id=page.id or 0,
        page_number=page.page_number,
        text_en=page.text_en,
        text_pt=page.text_pt,
        vocabulary=vocabulary,
    )


def _build_book_schema(book: Book, pages: list[BookPage]) -> BookSchema:
    sorted_pages = sorted(pages, key=lambda p: p.page_number)
    return BookSchema(
        id=book.id or 0,
        title=book.title,
        theme=book.theme,
        level=book.level,
        num_pages=book.num_pages,
        created_at=book.created_at.isoformat(),
        pages=[_build_book_page_schema(p) for p in sorted_pages],
    )


@app.get("/api/books", response_model=list[BookSummarySchema])
def list_books(
    request: Request,
    session: Session = Depends(get_session),
) -> list[BookSummarySchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    # Return shared books at the child's current level (visible to everyone at that level)
    books = session.exec(
        select(Book)
        .where(Book.child_id == None, Book.level == child.current_level)
        .order_by(Book.created_at.desc())
    ).all()
    return [
        BookSummarySchema(
            id=b.id or 0,
            title=b.title,
            theme=b.theme,
            level=b.level,
            num_pages=b.num_pages,
            created_at=b.created_at.isoformat(),
        )
        for b in books
    ]


@app.get("/api/books/{book_id}", response_model=BookSchema)
def get_book(
    book_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> BookSchema:
    require_parent_session(request, session)
    book = session.get(Book, book_id)
    # Shared books (child_id=None) are readable by any authenticated user
    if book is None:
        raise HTTPException(status_code=404, detail="Livro não encontrado.")
    pages = session.exec(select(BookPage).where(BookPage.book_id == book_id)).all()
    return _build_book_schema(book, list(pages))


@app.post("/api/books/generate", response_model=BookSchema)
def generate_book(
    payload: GenerateBookRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> BookSchema:
    session_record = require_parent_session(request, session)
    ai_config = _get_user_ai_config(session_record, session)
    if session_record.user_id is not None and ai_config is None:
        raise HTTPException(
            status_code=403,
            detail="Configure uma chave de API de IA na sua conta antes de gerar livros.",
        )
    if not book_generation_service.is_configured(ai_config):
        raise HTTPException(
            status_code=503,
            detail="Chave de API de IA não está configurada.",
        )

    child = get_requested_child(request=request, session=session)

    # Resolve level: 0 means use child's current level
    level = payload.level if payload.level > 0 else compute_and_update_child_level(
        session=session, child=child
    )

    # ── Check shared pool before generating ──────────────────────────────────
    theme_lower = (payload.theme or "").strip().lower()
    requested_pages = payload.num_pages
    shared_at_level = session.exec(
        select(Book)
        .where(
            Book.child_id == None,
            Book.level == level,
            Book.num_pages == requested_pages,
            Book.target_language == child.target_language,
        )
        .order_by(Book.created_at.desc())
    ).all()

    if shared_at_level:
        if not theme_lower:
            # No theme specified: return a random book from the pool with exact page count
            candidate = shared_at_level[0]
            pages = session.exec(select(BookPage).where(BookPage.book_id == candidate.id)).all()
            return _build_book_schema(candidate, list(pages))
        else:
            # Theme specified: return a book with a matching theme if one exists
            match = next((b for b in shared_at_level if b.theme.lower() == theme_lower), None)
            if match:
                pages = session.exec(select(BookPage).where(BookPage.book_id == match.id)).all()
                return _build_book_schema(match, list(pages))

    if payload.num_pages > 1:
        raise HTTPException(status_code=400, detail="Crie o roteiro e gere uma página por vez para limitar o uso de IA.")

    # ── Generate a new shared book ────────────────────────────────────────────
    try:
        draft = book_generation_service.generate_book(
            level=level,
            num_pages=payload.num_pages,
            theme=payload.theme or None,
            age_group=child_age_group(child),
            target_language=child.target_language,
            ai_config=ai_config,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    book = Book(
        child_id=None,  # shared — visible to all users at this level
        title=draft.title,
        theme=draft.theme,
        level=level,
        num_pages=len(draft.pages),
        target_language=child.target_language,
    )
    session.add(book)
    session.commit()
    session.refresh(book)

    pages: list[BookPage] = []
    for page_draft in draft.pages:
        vocab_json = json.dumps(page_draft.vocabulary, ensure_ascii=False)
        page = BookPage(
            book_id=book.id or 0,
            page_number=page_draft.page_number,
            text_en=page_draft.text_en,
            text_pt=page_draft.text_pt,
            vocabulary_json=vocab_json,
        )
        session.add(page)
        pages.append(page)

    session.commit()
    for page in pages:
        session.refresh(page)

    return _build_book_schema(book, pages)


@app.post("/api/books/outline", response_model=BookOutlineSchema)
def generate_book_outline(
    payload: GenerateBookOutlineRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> BookOutlineSchema:
    session_record = require_parent_session(request, session)
    ai_config = _get_user_ai_config(session_record, session)
    if session_record.user_id is not None and ai_config is None:
        raise HTTPException(status_code=403, detail="Configure uma chave de API de IA na sua conta antes de gerar livros.")
    if not book_generation_service.is_configured(ai_config):
        raise HTTPException(status_code=503, detail="Chave de API de IA não está configurada.")

    child = get_requested_child(request=request, session=session)
    level = payload.level if payload.level > 0 else compute_and_update_child_level(session=session, child=child)
    try:
        return book_generation_service.generate_outline(
            level=level,
            num_pages=payload.num_pages,
            theme=payload.theme or None,
            target_language=child.target_language,
            ai_config=ai_config,
            age_group=child_age_group(child),
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/books/start", response_model=BookSchema, status_code=201)
def start_book_from_outline(
    payload: StartBookFromOutlineRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> BookSchema:
    require_parent_session(request, session)
    now = datetime.utcnow()
    book = Book(
        child_id=None,
        title=payload.title.strip()[:200],
        theme=payload.theme.strip()[:80],
        level=payload.level,
        num_pages=payload.num_pages,
        target_language=payload.target_language,
        created_at=now,
    )
    session.add(book)
    session.commit()
    session.refresh(book)
    return _build_book_schema(book, [])


@app.post("/api/books/{book_id}/pages", response_model=BookPageSchema, status_code=201)
def generate_and_add_book_page(
    book_id: int,
    payload: GenerateBookPageRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> BookPageSchema:
    session_record = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id, age_group = child.id, child_age_group(child)
    book = session.get(Book, book_id)
    if book is None or (book.child_id is not None and book.child_id != child_id):
        raise HTTPException(status_code=404, detail="Livro não encontrado.")
    saved = session.exec(select(BookPage).where(
        BookPage.book_id == book_id, BookPage.page_number == payload.page_number,
    )).first()
    if saved is not None:
        return _build_book_page_schema(saved)
    # Resolving daily credits can commit, so it must precede the advisory lock.
    ai_config = _get_user_ai_config(session_record, session)
    if session_record.user_id is not None and ai_config is None:
        raise HTTPException(status_code=403, detail="Configure uma chave de API de IA na sua conta.")
    if not book_generation_service.is_configured(ai_config):
        raise HTTPException(status_code=503, detail="Chave de API de IA não está configurada.")
    # Release the authentication write before waiting for another generator.
    session.commit()
    with _generation_lock(session, "book_page", book_id):
        book = session.get(Book, book_id)
        if book is None or (book.child_id is not None and book.child_id != child_id):
            raise HTTPException(status_code=404, detail="Livro não encontrado.")
        if payload.page_number > book.num_pages:
            raise HTTPException(status_code=400, detail="Este livro já atingiu o limite de páginas.")
        existing_pages = list(session.exec(
            select(BookPage).where(BookPage.book_id == book_id).order_by(BookPage.page_number)
        ).all())
        saved = next((page for page in existing_pages if page.page_number == payload.page_number), None)
        if saved is not None:
            return _build_book_page_schema(saved)
        if len(existing_pages) >= book.num_pages:
            raise HTTPException(status_code=400, detail="Este livro já está completo.")
        if book.num_pages > 5 or payload.page_number != len(existing_pages) + 1:
            raise HTTPException(status_code=409, detail="Gere uma página por vez, na ordem, até o limite de 5 páginas.")
        if any(getattr(payload.outline, key) != getattr(book, key)
               for key in ("title", "theme", "level", "num_pages", "target_language")):
            raise HTTPException(status_code=400, detail="O roteiro não corresponde ao livro salvo.")

        context_pages = [GeneratedBookPageDraftSchema(
            page_number=page.page_number, text_en=page.text_en[:800], text_pt=page.text_pt[:800],
            vocabulary=[str(word)[:40] for word in _build_book_page_schema(page).vocabulary[:5]],
        ) for page in existing_pages[-3:]]
        # A provider hook may commit. Defer it until the page is flushed so that
        # releasing the advisory lock always exposes the cached page to waiters.
        on_success = ai_config.on_success if ai_config else None
        provider_answered = False
        def note_provider_answer() -> None:
            nonlocal provider_answered
            provider_answered = True
        generation_config = replace(ai_config, on_success=note_provider_answer) if ai_config else None
        try:
            page_draft = book_generation_service.generate_page(
                level=book.level, outline=payload.outline, page_number=payload.page_number,
                context_pages=context_pages, target_language=book.target_language,
                ai_config=generation_config, age_group=age_group,
            )
        except RuntimeError as exc:
            # Invalid JSON still used provider tokens. Preserve existing credit
            # and usage semantics, while a failed provider call costs no credit.
            if provider_answered and on_success is not None:
                on_success()
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        page = BookPage(
            book_id=book.id or 0, page_number=page_draft.page_number,
            text_en=page_draft.text_en, text_pt=page_draft.text_pt,
            vocabulary_json=json.dumps(page_draft.vocabulary, ensure_ascii=False),
        )
        session.add(page)
        session.flush()
        if provider_answered and on_success is not None:
            on_success()
        session.commit()
        session.refresh(page)
        return _build_book_page_schema(page)


# ─────────────────────────────────────────────────────────────────────────────
# Admin Learn endpoints
# ─────────────────────────────────────────────────────────────────────────────

ADMIN_LEARN_DIR = CONTENT_DIR / "admin-learn"


def _require_admin(request: Request, session: Session) -> User:
    """Returns the logged-in user if their email matches ADMIN_EMAIL, else 403."""
    session_record = require_parent_session(request, session)
    if session_record.user_id is None:
        raise HTTPException(status_code=403, detail="Acesso restrito ao administrador.")
    user = session.get(User, session_record.user_id)
    if user is None or not user_is_admin(user):
        raise HTTPException(status_code=403, detail="Acesso restrito ao administrador.")
    return user


@app.get("/api/admin/check")
def admin_check(
    request: Request,
    session: Session = Depends(get_session),
) -> dict[str, bool | str]:
    session_record = get_request_user_session(request=request, session=session)
    if session_record is None or session_record.user_id is None:
        return {"is_admin": False}
    user = session.get(User, session_record.user_id)
    if user is None:
        return {"is_admin": False}
    is_admin = user_is_admin(user)
    return {"is_admin": is_admin, "email": user.email if is_admin else ""}


@app.get("/api/admin/health")
def admin_system_health(
    request: Request,
    session: Session = Depends(get_session),
) -> dict[str, str]:
    """Operational health exposed to the administrator UI."""

    _require_admin(request, session)
    session.exec(select(func.count(User.id))).one()
    return {
        "status": "ok",
        "database": "ok",
        "timestamp": datetime.utcnow().isoformat(),
    }


def _admin_generation_totals(session: Session) -> dict[int, int]:
    """Every generation each account ran on the platform key, from the usage log.

    The log rather than the credit counter: an account made unlimited is never
    charged a credit, so the counter would show zero for its whole history.
    """

    rows = session.exec(
        select(UsageRecord.user_id, func.count(UsageRecord.id))
        .where(UsageRecord.kind == USAGE_AI_GENERATION)
        .group_by(UsageRecord.user_id)
    ).all()
    return {int(user_id): int(total) for user_id, total in rows}


def _build_admin_user_schema(
    user: User,
    ai_settings: UserAISettings | None,
    total_generations: int = 0,
) -> dict:
    return {
        "id": user.id,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "email": user.email,
        "auth_provider": user.auth_provider,
        "created_at": user.created_at.isoformat(),
        "status": effective_user_status(user),
        "is_admin": user_is_admin(user),
        "reviewed_at": user.reviewed_at.isoformat() if user.reviewed_at else None,
        "review_note": user.review_note,
        "ai_settings": build_ai_settings_schema(ai_settings).model_dump(mode="json"),
        "ai_credits": {**build_ai_credits_schema(user), "total_used": total_generations},
    }


def _review_user_account(
    *,
    user_id: int,
    status: str,
    note: str | None,
    request: Request,
    session: Session,
) -> dict:
    admin = _require_admin(request, session)
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    if user_is_admin(user):
        raise HTTPException(
            status_code=400,
            detail="A conta do administrador não passa pela fila de aprovação.",
        )

    user.status = status
    user.reviewed_at = datetime.utcnow()
    user.reviewed_by_user_id = admin.id
    user.review_note = (note or "").strip() or None
    session.add(user)

    if status != USER_STATUS_APPROVED:
        # Drop every open session so a refused account stops working right away
        # instead of keeping its cookie until the week-long expiry.
        for open_session in session.exec(
            select(UserSession).where(UserSession.user_id == user_id)
        ).all():
            session.delete(open_session)

    session.commit()
    session.refresh(user)

    ai_settings = session.exec(
        select(UserAISettings).where(UserAISettings.user_id == user_id)
    ).first()
    return _build_admin_user_schema(
        user, ai_settings, _admin_generation_totals(session).get(user.id or 0, 0)
    )


@app.get("/api/admin/users")
def admin_list_users(
    request: Request,
    status: str | None = None,
    session: Session = Depends(get_session),
) -> list[dict]:
    _require_admin(request, session)
    if status is not None and status not in USER_STATUSES:
        raise HTTPException(status_code=422, detail="Status inválido.")

    users = session.exec(select(User).order_by(User.created_at.desc(), User.id.desc())).all()
    for user in users:
        refresh_daily_ai_credits(session, user)
    settings_by_user_id = {
        settings.user_id: settings
        for settings in session.exec(select(UserAISettings)).all()
    }
    totals = _admin_generation_totals(session)
    rows = [
        _build_admin_user_schema(
            user, settings_by_user_id.get(user.id or 0), totals.get(user.id or 0, 0)
        )
        for user in users
    ]
    if status is None:
        return rows
    return [row for row in rows if row["status"] == status]


class AdminStudyStreak(BaseModel):
    profile_id: int
    profile_name: str
    streak_days: int
    last_study_date: date | None


@app.get("/api/admin/users/{user_id}/study-streaks", response_model=list[AdminStudyStreak])
def admin_list_user_study_streaks(
    user_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> list[AdminStudyStreak]:
    _require_admin(request, session)
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")

    profiles = session.exec(
        select(ChildProfile.id, ChildProfile.name)
        .where(ChildProfile.user_id == user_id)
        .order_by(ChildProfile.name, ChildProfile.id)
    ).all()
    coding_enabled = is_module_enabled(user.enabled_modules, "coding")
    streaks = []
    for profile_id, profile_name in profiles:
        streak_days, last_study_date = compute_active_study_streak(
            session, profile_id, coding_enabled=coding_enabled
        )
        streaks.append(
            AdminStudyStreak(
                profile_id=profile_id,
                profile_name=profile_name,
                streak_days=streak_days,
                last_study_date=last_study_date,
            )
        )
    return streaks


def _build_admin_recent_notifications(users: list[User], limit: int = 5) -> list[dict]:
    """Build the admin feed from account state already stored on each user."""

    notifications: list[tuple[datetime, dict]] = []
    for user in users:
        if user_is_admin(user) or user.id is None:
            continue

        status = effective_user_status(user)
        if status == USER_STATUS_PENDING:
            notification_type = "account_approval_requested"
            occurred_at = user.created_at
        elif user.reviewed_at and status == USER_STATUS_APPROVED:
            notification_type = "account_approved"
            occurred_at = user.reviewed_at
        elif user.reviewed_at and status == USER_STATUS_REJECTED:
            notification_type = "account_rejected"
            occurred_at = user.reviewed_at
        else:
            continue

        notifications.append(
            (
                occurred_at,
                {
                    "id": f"user-{user.id}-{notification_type}-{occurred_at.isoformat()}",
                    "type": notification_type,
                    "user_id": user.id,
                    "user_name": f"{user.first_name} {user.last_name}".strip(),
                    "user_email": user.email,
                    "status": status,
                    "occurred_at": occurred_at.isoformat(),
                },
            )
        )

    notifications.sort(key=lambda item: item[0], reverse=True)
    return [notification for _, notification in notifications[:limit]]


@app.get("/api/admin/overview")
def admin_overview(
    request: Request,
    session: Session = Depends(get_session),
) -> dict:
    """Counters for the admin dashboard, so the pending queue is visible up front."""

    _require_admin(request, session)
    users = session.exec(select(User)).all()
    for user in users:
        refresh_daily_ai_credits(session, user)
    counts = {status: 0 for status in USER_STATUSES}
    for user in users:
        status = effective_user_status(user)
        counts[status] = counts.get(status, 0) + 1

    week_ago = datetime.utcnow() - timedelta(days=7)
    return {
        "total_users": len(users),
        "pending_users": counts[USER_STATUS_PENDING],
        "approved_users": counts[USER_STATUS_APPROVED],
        "rejected_users": counts[USER_STATUS_REJECTED],
        "signups_last_7_days": sum(1 for user in users if user.created_at >= week_ago),
        "children": len(session.exec(select(ChildProfile)).all()),
        "ai_authorized_users": len(session.exec(select(UserAISettings)).all()),
        "out_of_credit_users": sum(
            1
            for user in users
            if not user.ai_unlimited and not user_is_admin(user) and user.ai_credits <= 0
        ),
        "ai_credits_spent": sum(user.ai_credits_used for user in users),
        "recent_notifications": _build_admin_recent_notifications(users),
    }


@app.post("/api/admin/users/{user_id}/approve")
def admin_approve_user(
    user_id: int,
    request: Request,
    payload: AdminUserReviewSchema | None = None,
    session: Session = Depends(get_session),
) -> dict:
    return _review_user_account(
        user_id=user_id,
        status=USER_STATUS_APPROVED,
        note=payload.note if payload else None,
        request=request,
        session=session,
    )


@app.post("/api/admin/users/{user_id}/reject")
def admin_reject_user(
    user_id: int,
    request: Request,
    payload: AdminUserReviewSchema | None = None,
    session: Session = Depends(get_session),
) -> dict:
    return _review_user_account(
        user_id=user_id,
        status=USER_STATUS_REJECTED,
        note=payload.note if payload else None,
        request=request,
        session=session,
    )


@app.delete("/api/admin/users/{user_id}")
def admin_delete_user(
    user_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> dict:
    """Permanently erase a regular account and all of its related data."""

    _require_admin(request, session)
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    if user_is_admin(user):
        raise HTTPException(
            status_code=409,
            detail="A conta do administrador não pode ser apagada.",
        )

    email = user.email
    deleted = account_data.delete_account(session, user)
    logger.info("account %s deleted by administrator: %s", email, deleted)
    return {"status": "deleted", "removed": deleted}


@app.put("/api/admin/users/{user_id}/ai-settings", response_model=UserAISettingsSchema)
def admin_save_user_ai_settings(
    user_id: int,
    payload: UserAISettingsUpdateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> UserAISettingsSchema:
    _require_admin(request, session)
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    record = save_ai_settings_for_user(
        user_id=user_id,
        payload=payload,
        session=session,
    )
    return build_ai_settings_schema(record)


@app.post("/api/admin/users/{user_id}/ai-credits")
def admin_set_user_ai_credits(
    user_id: int,
    payload: AdminAICreditsSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> dict:
    """Set, top up, or uncap the AI credits of one account."""

    _require_admin(request, session)
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    if (
        payload.credits is None
        and payload.add is None
        and payload.daily_limit is None
        and payload.unlimited is None
    ):
        raise HTTPException(status_code=422, detail="Informe credits, add, daily_limit ou unlimited.")

    refresh_daily_ai_credits(session, user)
    if payload.daily_limit is not None:
        user.ai_daily_credit_limit = payload.daily_limit
        if payload.credits is None and payload.add is None:
            user.ai_credits = max(0, payload.daily_limit - user.ai_credits_used_today)
    if payload.credits is not None:
        user.ai_credits = payload.credits
    if payload.add is not None:
        user.ai_credits = max(0, user.ai_credits + payload.add)
    if payload.unlimited is not None:
        user.ai_unlimited = payload.unlimited

    session.add(user)
    session.commit()
    session.refresh(user)

    ai_settings = get_user_ai_settings_record(user_id, session)
    return _build_admin_user_schema(
        user, ai_settings, _admin_generation_totals(session).get(user.id or 0, 0)
    )


@app.delete("/api/admin/users/{user_id}/ai-settings", response_model=UserAISettingsSchema)
def admin_revoke_user_ai_settings(
    user_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> UserAISettingsSchema:
    """Take the AI authorization back, leaving the account itself untouched.

    Approval and AI access are two separate switches, so revoking here does not
    log the person out or block the rest of the app - only AI generation stops.
    """

    _require_admin(request, session)
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")

    record = get_user_ai_settings_record(user_id, session)
    if record is not None:
        # Dropping the row rather than blanking the key: a row with neither a key
        # nor the global flag is a state save_ai_settings_for_user refuses to
        # create, so keeping one here would be a shape nothing else expects.
        session.delete(record)
        session.commit()
    return build_ai_settings_schema(None)


@app.get("/api/admin/learn/modules")
def admin_list_modules(
    request: Request,
    session: Session = Depends(get_session),
) -> list[dict]:
    _require_admin(request, session)
    modules: list[dict] = []
    if not ADMIN_LEARN_DIR.exists():
        return modules
    for category_dir in sorted(ADMIN_LEARN_DIR.iterdir()):
        if not category_dir.is_dir():
            continue
        for module_file in sorted(category_dir.glob("*.json")):
            try:
                data = json.loads(module_file.read_text(encoding="utf-8"))
                modules.append({
                    "slug": data.get("slug", module_file.stem),
                    "title": data.get("title", module_file.stem),
                    "category": data.get("category", category_dir.name),
                    "description": data.get("description", ""),
                    "total_sections": len(data.get("sections", [])),
                    "total_quiz": len(data.get("quiz", [])),
                })
            except Exception:
                continue
    return modules


@app.get("/api/admin/learn/modules/{slug}")
def admin_get_module(
    slug: str,
    request: Request,
    session: Session = Depends(get_session),
) -> dict:
    _require_admin(request, session)
    if not ADMIN_LEARN_DIR.exists():
        raise HTTPException(status_code=404, detail="Módulo não encontrado.")
    for category_dir in ADMIN_LEARN_DIR.iterdir():
        if not category_dir.is_dir():
            continue
        for module_file in category_dir.glob("*.json"):
            try:
                data = json.loads(module_file.read_text(encoding="utf-8"))
                if data.get("slug") == slug or module_file.stem == slug:
                    return data
            except Exception:
                continue
    raise HTTPException(status_code=404, detail="Módulo não encontrado.")


@app.get("/api/admin/learn/flashcards")
def admin_list_flashcards(
    request: Request,
    session: Session = Depends(get_session),
) -> list[dict]:
    _require_admin(request, session)
    cards = session.exec(select(AdminFlashcard).order_by(AdminFlashcard.created_at.desc())).all()
    return [
        {
            "id": c.id,
            "front": c.front,
            "back": c.back,
            "category": c.category,
            "code_example": c.code_example,
            "created_at": c.created_at.isoformat(),
        }
        for c in cards
    ]


class AdminFlashcardCreateSchema(BaseModel):
    front: str = Field(min_length=1, max_length=300)
    back: str = Field(min_length=1, max_length=1000)
    category: str = Field(default="general", max_length=40)
    code_example: Optional[str] = Field(default=None, max_length=2000)


@app.post("/api/admin/learn/flashcards", status_code=201)
def admin_create_flashcard(
    payload: AdminFlashcardCreateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> dict:
    _require_admin(request, session)
    card = AdminFlashcard(
        front=payload.front.strip(),
        back=payload.back.strip(),
        category=payload.category.strip() or "general",
        code_example=payload.code_example.strip() if payload.code_example else None,
    )
    session.add(card)
    session.commit()
    session.refresh(card)
    return {
        "id": card.id,
        "front": card.front,
        "back": card.back,
        "category": card.category,
        "code_example": card.code_example,
        "created_at": card.created_at.isoformat(),
    }


@app.delete("/api/admin/learn/flashcards/{card_id}", status_code=204)
def admin_delete_flashcard(
    card_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> None:
    _require_admin(request, session)
    card = session.get(AdminFlashcard, card_id)
    if card is None:
        raise HTTPException(status_code=404, detail="Flashcard não encontrado.")
    session.delete(card)
    session.commit()


def _mount_general_curriculum_routes() -> None:
    """Serve every curriculum route again under /api/general/ for "Outras matérias".

    The handlers are the same objects, so reading, flashcards, questions and
    summaries behave identically for both lists; each handler reads the prefix
    (request_curriculum_track) where the list matters. The LeetCode trainer is
    programming-only and is not copied.
    """
    coding_prefix = "/api/coding/"
    for route in list(app.routes):
        if not isinstance(route, APIRoute) or not route.path.startswith(coding_prefix):
            continue
        if route.path.startswith(f"{coding_prefix}leetcode"):
            continue
        app.add_api_route(
            GENERAL_CURRICULUM_PREFIX + route.path[len(coding_prefix):],
            route.endpoint,
            methods=sorted(route.methods or []),
            response_model=route.response_model,
            status_code=route.status_code,
            name=f"general_{route.name}",
            include_in_schema=False,
        )


_mount_general_curriculum_routes()


if __name__ == "__main__":
    import uvicorn

    host = os.getenv("APP_HOST", "0.0.0.0")
    port = int(os.getenv("APP_PORT", 8001))
    uvicorn.run(app, host=host, port=port)
