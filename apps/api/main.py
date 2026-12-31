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
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.routing import APIRoute
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import BaseHTTPMiddleware
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import and_, case, func, inspect, or_, text, update
from sqlalchemy.exc import DataError, IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.pool import NullPool
from sqlalchemy.orm.attributes import set_committed_value
from sqlmodel import Session, SQLModel, create_engine, select

from database_bootstrap import bootstrap_database
from services.key_vault import KeyVaultError, build_key_vault, derive_fernet_key
from services import account_data, billing_service, demo_account, experiments
from services import exam_question_generation_service as exam_generation
from services.review_schedule import utc_due
from models.database import ExamPaper
from schemas.schemas import (
    GenerateExamQuestionsSchema, GenerateExamQuestionsResultSchema,
    CreateExamPaperSchema, ExamPaperSchema,
)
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
from services.work_lease import claim_lease, release_lease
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
    validate_exam_question_batch,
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
from services import fsrs_service, public_disciplines_service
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
    language_in_sentence,
    level_from_placement,
)
from services.study_log_service import STUDY_LANGUAGE_LABELS_PT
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
configure_logging()

# Configuration, the engine, request auth and the helpers more than one area of
# the API needs live in deps.py and learning.py, so a router in routers/ can
# import them without importing main. They are imported back here for the
# routes still in this file and for scripts that reach them as main.<name>.
from deps import (  # noqa: E402
    _advisory_key,
    _diverse_question_locks,
    _engine_kwargs,
    _generation_lock,
    _get_global_ai_config,
    _get_user_ai_config,
    _get_user_ai_config_for_user_id,
    activity_date_for,
    activity_today,
    ADMIN_EMAIL,
    AI_GENERATION_COST_MICROS,
    ALLOW_GUEST_ACCESS,
    audio_cache_dir,
    audio_store,
    BASE_DIR,
    CONTENT_DIR,
    DATABASE_URL,
    decrypt_api_key,
    DEFAULT_AGE_GROUP,
    engine,
    get_request_user_session,
    get_requested_child,
    get_session,
    get_user_ai_settings_record,
    hash_session_token,
    key_vault,
    logger,
    NO_AI_CREDITS_DETAIL,
    normalize_child_voice_preference,
    PARENT_SESSION_COOKIE_NAME,
    phrase_generation_service,
    record_usage,
    daily_ai_credit_limit,
    raise_ai_credits_to_plan,
    refund_ai_credit,
    reserve_ai_credit,
    settle_ai_credit,
    refresh_daily_ai_credits,
    request_session_token,
    require_parent_session,
    SESSION_SECRET,
    to_nonnegative_int,
    tts_service,
    USAGE_AI_GENERATION,
    USAGE_AI_GENERATION_OWN_KEY,
    user_has_ai_credit,
    user_is_admin,
    USER_STATUS_APPROVED,
    USER_STATUS_REJECTED,
)
from services import jobs  # noqa: E402
from learning import (  # noqa: E402
    _DEFAULT_CODING_SUBJECTS,
    _delete_study_log_entry,
    _delete_subject_tree,
    _QUESTION_OPTION_LABEL_ONLY_RE,
    _source_log_entry,
    add_daily_activity,
    archived_plan_ids,
    GENERAL_CURRICULUM_PREFIX,
    get_study_day_record,
    OBJECTIVE_ACTIVE,
    OBJECTIVE_ARCHIVED,
    objective_items_for,
    objective_progress,
    sorted_objectives,
    STUDY_LOG_REVIEW_ACTIVITY_TYPE,
    subject_track,
    sync_objective_achievement,
    sync_study_log_activity,
)
from routers.coding import router as coding_router  # noqa: E402

ADMIN_PASSWORD_HASH = os.getenv("ADMIN_PASSWORD_HASH", "").strip()

# A registered account only reaches the app once the administrator approves it.
USER_STATUS_PENDING = "pending"
USER_STATUSES = (USER_STATUS_PENDING, USER_STATUS_APPROVED, USER_STATUS_REJECTED)

# Password guessing brake. The window is short and clears itself: a long or
# permanent lock would hand anyone an easy way to lock a real person out.
MAX_FAILED_LOGINS = int(os.getenv("MAX_FAILED_LOGINS", "5"))
LOGIN_LOCK_MINUTES = int(os.getenv("LOGIN_LOCK_MINUTES", "15"))

# "manual" keeps the administrator's approval queue in front of the door;
# "open" lets a verified e-mail in on its own, which is what self-service needs.
SIGNUP_MODE = os.getenv("SIGNUP_MODE", "manual").strip().lower()
SIGNUP_MODE_OPEN = "open"
SIGNUP_MODE_MANUAL = "manual"
if SIGNUP_MODE not in (SIGNUP_MODE_OPEN, SIGNUP_MODE_MANUAL):
    SIGNUP_MODE = SIGNUP_MODE_MANUAL

try:
    POMODORO_FOCUS_SECONDS = max(60, int(os.getenv("POMODORO_FOCUS_SECONDS", str(25 * 60))))
except ValueError:
    logger.warning("Invalid POMODORO_FOCUS_SECONDS; falling back to 1500 seconds")
    POMODORO_FOCUS_SECONDS = 25 * 60

PARENT_COOKIE_SECURE = os.getenv("PARENT_COOKIE_SECURE", "false").lower() == "true"
PARENT_COOKIE_SAMESITE = os.getenv("PARENT_COOKIE_SAMESITE", "lax").lower()
PARENT_COOKIE_DOMAIN = os.getenv("PARENT_COOKIE_DOMAIN") or None
PARENT_COOKIE_MAX_AGE = int(os.getenv("PARENT_COOKIE_MAX_AGE", str(60 * 60 * 24 * 7)))
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "").strip()
FRONTEND_BASE_URL = os.getenv("FRONTEND_BASE_URL", "http://localhost:3000").rstrip("/")
GOOGLE_OAUTH_STATE_COOKIE_NAME = "google_oauth_state"
GOOGLE_OAUTH_NEXT_COOKIE_NAME = "google_oauth_next"
GOOGLE_OAUTH_CHALLENGE_COOKIE_NAME = "google_oauth_challenge"
# The terms and privacy text in force. Change it when the text changes, so the
# record says which version each person accepted.
TERMS_VERSION = os.getenv("TERMS_VERSION", "2026-12-28").strip()[:20]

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


# The interactive docs list every route, the administrator's included. Useful on
# a developer's machine, of no use to a customer: a hosted deployment has to ask.
EXPOSE_API_DOCS = (
    os.getenv("EXPOSE_API_DOCS", "false" if os.getenv("VERCEL") else "true").strip().lower() == "true"
)
app = FastAPI(
    title="Tutor Professor API",
    version="1.0.0",
    docs_url="/docs" if EXPOSE_API_DOCS else None,
    redoc_url="/redoc" if EXPOSE_API_DOCS else None,
    openapi_url="/openapi.json" if EXPOSE_API_DOCS else None,
)

# ── Values nothing can store ──────────────────────────────────────────────────
# An identifier larger than the column, a NUL character, half of an emoji: they
# pass as valid JSON and only fail at the database, which used to answer 500.
# Whoever sent it gets a 422; the log still says where it happened, because the
# same exceptions can come from a mistake of ours.
UNUSABLE_VALUE_DETAIL = "Algum valor enviado não pode ser usado. Confira os dados e tente de novo."


@app.exception_handler(RequestValidationError)
async def _invalid_request(request: Request, exc: RequestValidationError) -> Response:
    # What was typed stays out of the answer: it can be a password, and it can be
    # text that no JSON response is able to carry.
    errors = [{key: error[key] for key in ("type", "loc", "msg") if key in error} for error in exc.errors()]
    return Response(
        json.dumps({"detail": jsonable_encoder(errors)}, ensure_ascii=True),
        status_code=422,
        media_type="application/json",
    )


@app.exception_handler(DataError)
@app.exception_handler(OverflowError)
@app.exception_handler(UnicodeEncodeError)
@app.exception_handler(ValueError)
async def _unusable_value(request: Request, exc: Exception) -> Response:
    # psycopg2 reports a NUL character as a plain ValueError. Any other is a bug.
    known = isinstance(exc, (DataError, OverflowError, UnicodeEncodeError)) or "NUL (0x00)" in str(exc)
    if not known:
        raise exc
    logger.warning("unusable value on %s %s", request.method, request.url.path, exc_info=exc)
    return JSONResponse(status_code=422, content={"detail": UNUSABLE_VALUE_DETAIL})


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
    is_demo: bool = False


_ACCOUNT_NOT_LOOKED_UP = object()


def _lookup_request_account(token: str) -> RequestAccount | None:
    """The live session behind a token, read in one query that writes nothing."""

    with Session(engine) as db:
        row = db.exec(
            select(UserSession.expires_at, User.id, User.enabled_modules, User.email)
            .select_from(UserSession)
            .join(User, User.id == UserSession.user_id, isouter=True)
            .where(UserSession.session_token_hash == hash_session_token(token))
        ).first()
    if row is None:
        return None
    expires_at, user_id, enabled_modules, email = row
    if expires_at <= datetime.utcnow():
        # get_request_user_session deletes it the next time a route asks.
        return None
    return RequestAccount(
        user_id=user_id,
        enabled_modules=enabled_modules,
        is_demo=demo_account.is_demo_email(email),
    )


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

# ── Demo account gate ─────────────────────────────────────────────────────────
# A "Try the demo" account can read the app and answer study cards.
# What it may do is listed in services/demo_account.py.
async def _demo_gate(request: Request, call_next):
    if not request.url.path.startswith("/api"):
        return await call_next(request)
    account = await request_account(request)
    if account is None or not account.is_demo:
        return await call_next(request)
    if not demo_account.is_request_allowed(request.method, request.url.path):
        return JSONResponse(status_code=403, content={"detail": demo_account.DEMO_BLOCKED_DETAIL, "demo": True})
    marker = demo_account.demo_request.set(True)
    try:
        return await call_next(request)
    finally:
        demo_account.demo_request.reset(marker)


app.add_middleware(BaseHTTPMiddleware, dispatch=_demo_gate)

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
# Vercel is always a proxy, and it overwrites whatever address the caller sent.
TRUST_PROXY_HEADERS = os.getenv("TRUST_PROXY_HEADERS", "true" if os.getenv("VERCEL") else "false").lower() == "true"
RATE_LIMITED_AUTH_PATHS = {
    "/api/auth/demo",
    "/api/auth/google/exchange",
    "/api/client-errors",
    "/api/auth/login",
    "/api/auth/register",
    "/api/auth/password/forgot",
    "/api/auth/password/reset",
    "/api/auth/email/resend",
    "/api/parent/login",
}
RATE_LIMITED_AI_PATHS = {
    "/api/chat",
    "/api/parent/generate-lesson",
    # The analysis of a period of the study log.
    "/api/study-log/analyses",
}


AUDIO_RATE_RULE = RateLimitRule(
    name="audio", limit=int(os.getenv("AUDIO_RATE_LIMIT", "120")),
    window_seconds=int(os.getenv("AUDIO_RATE_WINDOW_SECONDS", "3600")),
)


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
        or re.fullmatch(r"/api/exams/\d+/papers/\d+/advance", path) is not None
        or re.fullmatch(r"/api/books/\d+/pages", path) is not None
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
    elif _is_ai_request(request) or (request.method == "POST" and path == "/api/audio/speak"):
        # Keyed by account, so one noisy household cannot spend a shared budget,
        # and a signed-out caller falls back to their address.
        account = await request_account(request)
        user_id = account.user_id if account else None
        key = f"user:{user_id}" if user_id is not None else f"ip:{client_address(request)}"
        rule = AUDIO_RATE_RULE if path == "/api/audio/speak" else AI_RATE_RULE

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
    except Exception as exc:
        # Somebody who changes screens before the answer arrives is not an error,
        # and its traceback would bury the ones that are.
        if str(exc) == "No response returned." and await request.is_disconnected():
            logger.info("client left before the answer: %s %s", request.method, path)
            return Response(status_code=499)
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

email_service = EmailService()
content_service = ContentService(CONTENT_DIR / "quizzes")
tutor_service = TutorService(BASE_DIR / "prompts" / "tutor_system_prompt.txt")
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
    # Other children's private lessons and other languages' shared ones never
    # qualify, so they are left in the database instead of loaded and dropped.
    lessons = session.exec(
        select(Lesson)
        .where(
            or_(
                Lesson.child_id == child_id,
                and_(Lesson.child_id.is_(None), Lesson.target_language == target_language),
            )
        )
        .order_by(Lesson.id)
    ).all()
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


def count_lesson_items(session: Session, lesson_ids: Iterable[int]) -> int:
    """How many items these lessons hold together, in one query."""
    wanted = set(lesson_ids)
    if not wanted:
        return 0
    return session.exec(
        select(func.count()).select_from(LessonItem).where(LessonItem.lesson_id.in_(wanted))
    ).one()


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
    # Every surface keeps its own counters, so sums are enough and there is no
    # need to pull every row the child has ever answered.
    review_attempts = func.coalesce(ReviewItem.attempt_count, 0)
    review_hits = func.coalesce(ReviewItem.correct_count, 0)
    review_errors = func.coalesce(ReviewItem.error_count, 0)
    totals = [
        # attempt_count is the authoritative counter, but fall back to the
        # correct/error split for rows written before it was maintained.
        select(
            func.sum(case((review_attempts != 0, review_attempts), else_=review_hits + review_errors)),
            func.sum(review_hits),
        ).where(ReviewItem.child_id == child_id),
        select(func.sum(QuizAttempt.total_questions), func.sum(QuizAttempt.score)).where(
            QuizAttempt.child_id == child_id
        ),
        select(func.sum(ExamAttempt.question_count), func.sum(ExamAttempt.correct_count)).where(
            ExamAttempt.child_id == child_id,
            ExamAttempt.status == "finished",
        ),
        *(
            select(func.sum(model.attempt_count), func.sum(model.correct_count)).where(
                model.child_id == child_id
            )
            for model in (StudyQuestion, ProgrammingQuestion)
        ),
    ]
    answered = 0
    correct = 0
    for statement in totals:
        attempts, hits = session.exec(statement).one()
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


def compute_and_update_child_level(
    session: Session, child: ChildProfile, answered: tuple[int, int] | None = None
) -> int:
    """Resolve the child's level, persisting it when it changed.

    A manual level (child.level_override) always wins: once the child or the
    parent pins a level, the automatic ladder stops moving it until they switch
    back to automatic. Otherwise the level follows how many questions the child
    has answered — see compute_automatic_child_level. `answered` spares the
    count for a caller that already has it.
    """
    if child.level_override is not None:
        level = max(MIN_CHILD_LEVEL, min(MAX_CHILD_LEVEL, child.level_override))
    else:
        questions_answered, correct_answers = answered or count_child_answered_questions(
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
    language_label = STUDY_LANGUAGE_LABELS_PT.get(child.target_language, child.target_language)
    lesson = Lesson(
        id=next_day,
        title=f"{language_label} de hoje - Dia {next_day}",
        theme="Frases do dia",
        objective=f"Aprenda 3 frases úteis em {language_label.lower()} hoje.",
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
    except HTTPException:
        # Out of credit already says what happened.
        raise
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
        for item in session.exec(
            # Wrong answers in another language give the right one away.
            select(LessonItem)
            .join(Lesson, Lesson.id == LessonItem.lesson_id)
            .where(Lesson.target_language == target_language)
            .order_by(LessonItem.id)
        ).all()
        if item.word_en not in {lesson_item.word_en for lesson_item in lesson_items}
    ]
    generated_questions: list[QuizQuestionSchema] = []
    language_name = language_in_sentence(target_language, "Portuguese")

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
                question=f"Como se diz '{lesson_item.word_pt}' em {language_name}?",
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
    max_age_seconds: int | None = None,
) -> str:
    max_age = max_age_seconds or PARENT_COOKIE_MAX_AGE
    token = build_parent_session_token()
    now = datetime.utcnow()
    session_record = UserSession(
        session_token_hash=hash_session_token(token),
        user_id=user_id,
        created_at=now,
        last_seen_at=now,
        expires_at=now + timedelta(seconds=max_age),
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
        max_age=max_age,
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
        is_demo=demo_account.is_demo_email(user.email),
        modules=resolve_modules(user.enabled_modules),
        experiments=experiments.enabled_for(user.email, is_admin=user_is_admin(user)),
        terms_outdated=not demo_account.is_demo_email(user.email) and user.terms_version != TERMS_VERSION,
    )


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


def _ensure_lesson_question_capacity(current_count: int) -> None:
    if current_count > MAX_LESSON_QUESTIONS - 5:
        raise HTTPException(
            status_code=409,
            detail="Esta lição atingiu o limite de perguntas geradas.",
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

    vocabulary_learned = count_lesson_items(session, completed_lesson_ids)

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
            key=lambda review_item: (review_item.is_hard, compute_review_priority(review_item)),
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


STUDY_HEATMAP_DAYS = 371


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


def count_subject_topics(
    session: Session,
    subjects: list[ProgrammingSubject],
) -> tuple[dict[int, int], dict[int, int]]:
    """How many topics each subject has and how many were studied, in one query."""

    totals: dict[int, int] = {}
    done: dict[int, int] = {}
    subject_ids = [subject.id for subject in subjects if subject.id is not None]
    if not subject_ids:
        return totals, done
    for subject_id, status, count in session.exec(
        select(ProgrammingTopic.subject_id, ProgrammingTopic.status, func.count())
        .where(ProgrammingTopic.subject_id.in_(subject_ids))
        .group_by(ProgrammingTopic.subject_id, ProgrammingTopic.status)
    ).all():
        totals[subject_id] = totals.get(subject_id, 0) + count
        if str(getattr(status, "value", status)) in {"studied", "mastered"}:
            done[subject_id] = done.get(subject_id, 0) + count
    return totals, done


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
    totals, done = count_subject_topics(session, upcoming)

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
        or "Treino do dia"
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


def get_owned_study_session(session: Session, *, session_id: int, child_id: int) -> StudySession:
    record = session.get(StudySession, session_id)
    if record is None or record.child_id != child_id:
        raise HTTPException(status_code=404, detail="Sessão de estudo não encontrada.")
    return record


# ── Guided first run ──────────────────────────────────────────────────────────
# Three steps: who is studying, which language, and a five-question placement so
# the first lesson lands at the right level instead of always at level 1.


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


def _ensure_diverse_question_capacity(subject: dict, lesson: dict) -> None:
    if len(subject.get("topics") or []) > 1545 or len(lesson.get("topic_ids") or []) > 45:
        raise HTTPException(
            status_code=409,
            detail="A matéria ou lição atingiu o limite para adicionar mais cinco questões.",
        )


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
    vocab = count_lesson_items(session, (p.lesson_id for p in completed if p.lesson_id))

    questions_answered, correct_answers = count_child_answered_questions(
        session=session, child_id=child.id or 0
    )
    accuracy = round(correct_answers / questions_answered, 3) if questions_answered else 0.0

    # avg review difficulty
    avg_diff = round(float(session.exec(
        select(func.avg(ReviewItem.difficulty_score)).where(ReviewItem.child_id == child.id)
    ).one() or 0.0), 2)

    level = compute_and_update_child_level(
        session=session, child=child, answered=(questions_answered, correct_answers)
    )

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


def encrypt_api_key(api_key: str) -> str:
    return key_vault.encrypt(api_key)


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


DEFAULT_DAILY_AI_CREDITS = 3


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
    reservation_date = reserve_ai_credit(user_id, session)
    if reservation_date is None:
        return config, None
    answered = False

    def record_answer() -> None:
        nonlocal answered
        if answered:
            return
        answered = True
        settle_ai_credit(user_id, session, reservation_date, provider=config.provider, model=config.model)

    def refund_before_answer() -> None:
        if not answered:
            refund_ai_credit(user_id, session, reservation_date)

    # Already admitted as one operation: the per-call hooks must not take more.
    return replace(config, on_start=None, on_failure=None, on_success=record_answer), refund_before_answer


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
        current_period_end=record.current_period_end if record else None,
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


# ── Coding Curriculum endpoints ───────────────────────────────────────────────


def curriculum_study_tab(subject: ProgrammingSubject | None) -> str:
    return "diverse" if subject_track(subject) == GENERAL_TRACK else "coding"


# ── Disciplines of "Outras disciplinas" ───────────────────────────────────────


def _discipline_schema(session: Session, discipline: StudyDiscipline) -> StudyDisciplineSchema:
    subject_count = int(
        session.exec(
            select(func.count(ProgrammingSubject.id)).where(ProgrammingSubject.discipline_id == discipline.id)
        ).one()
        or 0
    )
    publication = public_disciplines_service.publication_of(session, discipline.id or 0)
    return StudyDisciplineSchema(
        is_public=publication is not None and publication.active,
        can_publish=public_disciplines_service.can_publish(session, session.get(ChildProfile, discipline.child_id)),
        is_blocked=publication is not None and publication.blocked,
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


app.include_router(coding_router)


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
        option_explanations=dict(question.option_explanations or {}),
        source_excerpt=question.source_excerpt,
        created_at=question.created_at,
    )


def _exam_attempt_schema(attempt: ExamAttempt) -> ExamAttemptSchema:
    return ExamAttemptSchema(
        id=attempt.id or 0,
        exam_id=attempt.exam_id,
        mode=attempt.mode,
        paper_id=attempt.paper_id,
        duration_minutes=attempt.duration_minutes,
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
            attempt.started_at, attempt.duration_minutes or exam.duration_minutes, datetime.utcnow()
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
            .where(ExamQuestion.exam_id == exam_id, ExamQuestion.paper_id.is_(None))
            .order_by(ExamQuestion.id)
        ).all()
    )


def _exam_mistakes(session: Session, exam_id: int, child_id: int, attempt_id: int | None = None) -> list[dict]:
    if attempt_id is not None:
        attempt = _require_attempt(session, attempt_id, child_id)
        if attempt.exam_id != exam_id:
            raise HTTPException(status_code=404, detail="Tentativa não encontrada neste simulado.")
        if attempt.status != "finished":
            raise HTTPException(status_code=422, detail="Encerre a tentativa antes de gerar questões pelos erros.")
    statement = (select(ExamAttemptAnswer, ExamQuestion, ExamAttempt)
        .join(ExamQuestion, ExamQuestion.id == ExamAttemptAnswer.exam_question_id)
        .join(ExamAttempt, ExamAttempt.id == ExamAttemptAnswer.attempt_id)
        .where(ExamAttempt.exam_id == exam_id, ExamAttempt.child_id == child_id,
               ExamAttempt.status == "finished", ExamQuestion.exam_id == exam_id)
        .order_by(ExamAttempt.finished_at, ExamAttempt.id, ExamAttemptAnswer.order_index))
    if attempt_id is not None:
        statement = statement.where(ExamAttempt.id == attempt_id)
    records = []
    for order, (answer, question, attempt) in enumerate(session.exec(statement).all()):
        records.append(dict(question_id=question.id, correct=answer.correct, order=order,
            question=question.question, domain=question.domain,
            selected_options=list(answer.selected_options or []),
            correct_options=list(question.correct_options or []), explanation=question.explanation))
    return exam_generation.select_mistakes(records)


def _exam_sources(session: Session, exam: Exam) -> list[dict]:
    """Never silently omit a registered topic or replace missing material by its title."""
    if exam.subject_id:
        subject = session.get(ProgrammingSubject, exam.subject_id)
        if subject is None or subject.child_id != exam.child_id:
            raise HTTPException(status_code=404, detail="Matéria não encontrada.")
        topics = session.exec(select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject.id)
                              .order_by(ProgrammingTopic.order_index, ProgrammingTopic.id)).all()
        sources = []
        for topic in topics:
            if topic.ai_content:
                # A source is the lesson, not its already answered quiz/cards.
                # Including them needlessly inflated every generation request.
                material = topic.ai_content
                if isinstance(material, dict) and isinstance(material.get("sections"), list):
                    material = {"title": material.get("title", topic.title), "sections": material["sections"]}
                content = json.dumps(material, ensure_ascii=False)
                label = f"Aula: {topic.title} (conteúdo salvo em {topic.updated_at.date().isoformat()})"
            else:
                content = "\n".join(v for v in [topic.summary, topic.notes] if v)
                label = f"Resumo e notas: {topic.title}"
            sources.append(dict(domain=" ".join(topic.title.split()), source_label=label, content=content))
        if sources:
            return sources
    # Legacy English/free subjects and standalone certification banks have only
    # their saved items as sources. Explicitly disclose this narrower base.
    grouped: dict[str, list[str]] = {}
    for question in _exam_pool(session, exam.id or 0):
        grouped.setdefault(question.domain, []).append(
            question.question + "\nResposta: " + "; ".join(question.correct_options or []) + "\n" + question.explanation)
    return [dict(domain=domain, source_label=f"Acervo salvo: {domain} (sem edital vinculado)", content="\n\n".join(blocks))
            for domain, blocks in grouped.items()]


def _paper_schema(paper: ExamPaper) -> ExamPaperSchema:
    return ExamPaperSchema(id=paper.id or 0, exam_id=paper.exam_id, status=paper.status,
        question_count=paper.question_count, duration_minutes=paper.duration_minutes,
        generated_count=len(paper.question_ids or []), plan=paper.plan or [], error=paper.error, created_at=paper.created_at)


def _require_exam_paper(session: Session, exam_id: int, paper_id: int, child_id: int) -> ExamPaper:
    _require_exam(session, exam_id, child_id)
    paper = session.get(ExamPaper, paper_id)
    if paper is None or paper.exam_id != exam_id or paper.child_id != child_id:
        raise HTTPException(status_code=404, detail="Preparação de prova não encontrada.")
    return paper


def _exam_provider(user_session: UserSession, session: Session) -> Callable:
    """Admit and meter EACH generation/review, including bounded retries."""
    user_id = user_session.user_id
    def generate(**kwargs) -> str:
        config = _get_user_ai_config(user_session, session)
        if config is None:
            raise HTTPException(status_code=422, detail="Configure sua chave de IA em Configurações para gerar questões.")
        reserved, refund = _reserve_objective_analysis_credit(user_id, session, config)
        kwargs["ai_config"] = reserved
        try:
            return exam_generation._service.generate_json_text(**kwargs)
        except Exception:
            if refund:
                refund()
            raise
    return generate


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


def _start_standard_exam_attempt(session: Session, exam_id: int, child_id: int) -> ExamAttemptStartSchema:
    exam = _require_exam(session, exam_id, child_id)
    open_attempt = _active_exam_attempt(session, exam_id, child_id)
    if open_attempt is not None:
        if open_attempt.mode != "standard":
            raise HTTPException(status_code=409, detail="Continue a prova estilo concurso em andamento antes de iniciar a prova normal.")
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
        child_id=child_id,
        mode="standard",
        duration_minutes=exam.duration_minutes,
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
        next_review=utc_due(question.next_review),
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


QUESTION_TOP_UP_LEASE = "study_question_top_up"
# Longer than a request may live on the host, so it only expires on a dead worker.
QUESTION_TOP_UP_LEASE_SECONDS = 120


def _prefetch_study_questions_job(
    *,
    child_id: int,
    user_id: int,
    area: str,
    subject_name: str,
    topic_key: str,
    topic_title: str,
    threshold: int,
    queued: bool = False,
) -> None:
    """Generate one batch for a topic running low, after the response was sent.

    Nobody is waiting on this, so it never raises and never reports: a child who
    keeps answering should find the next questions already there, and a child
    whose provider failed should notice nothing at all.
    """

    # Two answers in a row, or two tabs, ask for the same top-up. Only the first
    # may pay for it: the others would buy a batch the topic no longer needs.
    topic = (child_id, area, subject_name, topic_key)
    receipt = None
    try:
        receipt = claim_lease(engine, QUESTION_TOP_UP_LEASE, *topic, seconds=QUESTION_TOP_UP_LEASE_SECONDS)
        if receipt is None:
            return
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
            # Nothing is pending: give the connection back while the provider works.
            db.rollback()
            if not rate_limiter.check(AI_RATE_RULE, f"user:{user_id}").allowed:
                raise HTTPException(429, "Limite de IA atingido.")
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
        if queued:
            raise
        logger.warning(
            "Background question top-up failed for %s/%s", subject_name, topic_key, exc_info=True
        )
    finally:
        if receipt is not None:
            try:
                release_lease(engine, QUESTION_TOP_UP_LEASE, *topic, receipt=receipt)
            except SQLAlchemyError:
                # It expires by itself; until then this topic just waits.
                logger.warning("Could not release the question top-up lease", exc_info=True)


# ── Flashcard deck (Anki-style) endpoints ─────────────────────────────────────


# ── LeetCode trainer endpoints ────────────────────────────────────────────────


# ── Auth endpoints ────────────────────────────────────────────────────────────

# ── E-mail verification and password reset ────────────────────────────────────
# Both flows answer the same way whether or not the address exists. Anything
# else turns the endpoint into a way to ask "does this person have an account
# here?", which is not a question a stranger gets to ask.
AUTH_TOKEN_EMAIL_VERIFICATION = "email_verification"
AUTH_TOKEN_PASSWORD_RESET = "password_reset"
# Carries a finished Google sign-in from the API's domain to the website's. It
# goes through the address bar, so it lives for two minutes and only works
# together with the secret kept in the tab that started the sign-in.
AUTH_TOKEN_GOOGLE_LOGIN = "google_login"
GOOGLE_LOGIN_CODE_TTL = timedelta(minutes=2)
EMAIL_VERIFICATION_TTL_HOURS = int(os.getenv("EMAIL_VERIFICATION_TTL_HOURS", "48"))
PASSWORD_RESET_TTL_MINUTES = int(os.getenv("PASSWORD_RESET_TTL_MINUTES", "60"))
GENERIC_EMAIL_SENT_DETAIL = (
    "Se existir uma conta com esse e-mail, enviamos as instruções para ela."
)
INVALID_TOKEN_DETAIL = "Link inválido ou expirado. Peça um novo."


def hash_auth_token(token: str) -> str:
    return hashlib.sha256(f"{SESSION_SECRET}:auth:{token}".encode("utf-8")).hexdigest()


def google_login_challenge(verifier: str) -> str:
    return hashlib.sha256(verifier.encode("utf-8")).hexdigest()


def issue_auth_token(
    *, user: User, purpose: str, ttl: timedelta, session: Session, binding: str = "", commit: bool = True
) -> str:
    """Mint a one-time token, spending any earlier one for the same purpose.

    ``binding`` is mixed into what is stored, so the token alone is not enough:
    whoever spends it has to present the same binding.
    """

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
            token_hash=hash_auth_token(raw_token + binding),
            expires_at=now + ttl,
            created_at=now,
        )
    )
    if commit:
        session.commit()
    return raw_token


def consume_auth_token(
    *, raw_token: str, purpose: str, session: Session, binding: str = ""
) -> User:
    record = session.exec(
        select(AuthToken).where(
            AuthToken.token_hash == hash_auth_token(raw_token + binding),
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


def _send_auth_message(db: Session, user: User, token: str, message: EmailMessageSpec) -> None:
    if not jobs.enabled():
        email_service.send(message)
        return
    # The one-time link and the task live or die in the same transaction.
    jobs.enqueue(db, "email", user.id, None, dict(
        to=message.to, subject=message.subject, body=message.body, digest=hash_auth_token(token)
    ))
    db.commit()


def send_verification_email(user: User, session: Session) -> None:
    token = issue_auth_token(
        user=user,
        purpose=AUTH_TOKEN_EMAIL_VERIFICATION,
        ttl=timedelta(hours=EMAIL_VERIFICATION_TTL_HOURS),
        session=session, commit=not jobs.enabled(),
    )
    link = f"{FRONTEND_BASE_URL}/verify-email?token={token}"
    _send_auth_message(session, user, token, EmailMessageSpec(
            to=user.email,
            subject="Confirme seu e-mail — Tutor Professor",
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
        session=session, commit=not jobs.enabled(),
    )
    link = f"{FRONTEND_BASE_URL}/reset-password?token={token}"
    _send_auth_message(session, user, token, EmailMessageSpec(
            to=user.email,
            subject="Redefinir sua senha — Tutor Professor",
            body=(
                f"Olá, {user.first_name}!\n\n"
                "Recebemos um pedido para redefinir sua senha:\n\n"
                f"{link}\n\n"
                f"O link vale por {PASSWORD_RESET_TTL_MINUTES} minutos. "
                "Se não foi você, ignore esta mensagem: sua senha continua a mesma."
            ),
        )
    )


def notify_admin_of_signup(user: User) -> None:
    """Tell the administrator there is somebody waiting at the door."""

    if not ADMIN_EMAIL or user.email == ADMIN_EMAIL or user.status != USER_STATUS_PENDING:
        return
    if SIGNUP_MODE == SIGNUP_MODE_OPEN:
        # The person lets themselves in by confirming the address.
        return
    email_service.send(
        EmailMessageSpec(
            to=ADMIN_EMAIL,
            subject="Novo cadastro aguardando aprovação — Tutor Professor",
            body=(
                f"{user.first_name} {user.last_name} ({user.email}) criou uma conta e "
                "está aguardando a sua aprovação:\n\n"
                f"{FRONTEND_BASE_URL}/admin"
            ),
        )
    )


def send_review_result_email(user: User) -> None:
    """Tell the person the answer, instead of leaving them to keep trying."""

    if user.status == USER_STATUS_APPROVED:
        subject = "Sua conta foi liberada — Tutor Professor"
        body = (
            f"Olá, {user.first_name}!\n\n"
            "Sua conta foi aprovada. Você já pode entrar e começar a estudar:\n\n"
            f"{FRONTEND_BASE_URL}/login"
        )
    else:
        subject = "Sobre o seu cadastro — Tutor Professor"
        body = (
            f"Olá, {user.first_name}!\n\n"
            "Seu cadastro não foi aprovado desta vez, então a conta não dá acesso ao aplicativo."
        )
    email_service.send(EmailMessageSpec(to=user.email, subject=subject, body=body))


def revoke_all_sessions_for_user(user_id: int, session: Session) -> None:
    for record in session.exec(select(UserSession).where(UserSession.user_id == user_id)).all():
        session.delete(record)
    session.commit()


def demo_login_available() -> bool:
    return demo_account.demo_login_enabled() and not demo_account.is_demo_email(ADMIN_EMAIL)


def normalize_oauth_next(next_path: str | None) -> str:
    value = (next_path or "/parents").strip()
    # A browser reads "/\\host" as "//host", which is another site.
    if not value.startswith("/") or value.startswith("//") or "\\" in value:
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
_DEFAULT_OAUTH_LANDINGS = {"/", "/account", "/parents", "/study"}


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
    is_new = user is None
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
        if user.google_sub is None and user.email_verified_at is None:
            # Whoever made this account never proved the address was theirs, and
            # Google just did. The old password goes, or a stranger who signed up
            # with somebody else's e-mail would keep a way in.
            user.password_hash = hash_password(secrets.token_urlsafe(32))
            if user.id is not None:
                revoke_all_sessions_for_user(user.id, session)
        user.google_sub = google_sub
        user.auth_provider = "google" if user.auth_provider == "password" else user.auth_provider
        if not user.first_name:
            user.first_name = first_name
        if not user.last_name:
            user.last_name = last_name

    # Google already confirmed the address, which is what open signup asks for.
    if user.email_verified_at is None:
        user.email_verified_at = datetime.utcnow()
    if SIGNUP_MODE == SIGNUP_MODE_OPEN and user.status == USER_STATUS_PENDING:
        user.status = USER_STATUS_APPROVED
        user.reviewed_at = datetime.utcnow()
        user.review_note = "Aprovada automaticamente: e-mail confirmado pelo Google."

    session.add(user)
    session.commit()
    session.refresh(user)
    if is_new:
        notify_admin_of_signup(user)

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


# ── Billing ───────────────────────────────────────────────────────────────────
# Everything here works with no gateway: the catalogue, the account's entitlement
# and the usage it has run up. Mercado Pago is switched on by environment
# variables and lives in services/billing_gateway.py. The signed webhook below is
# the generic one, for a gateway that posts our own event format.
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
        daily_ai_generations=max(plan.daily_ai_generations, DEFAULT_DAILY_AI_CREDITS),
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


def record_terms_acceptance(user: User) -> None:
    user.terms_accepted_at = datetime.utcnow()
    user.terms_version = TERMS_VERSION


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


def _apply_billing_event(*, event: dict, event_type: str, session: Session) -> bool:
    """Move an account's subscription to match what the gateway says.

    The webhook is the source of truth, not the browser coming back from
    checkout: the browser can close, and a card can fail an hour later.
    """

    data = event.get("data")
    data = data if isinstance(data, dict) else {}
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


# ══════════════════════════════════════════════════════════════════════════════
# USER AI SETTINGS
# ══════════════════════════════════════════════════════════════════════════════


# ══════════════════════════════════════════════════════════════════════════════
# AI FLASHCARD GENERATION (Diverse Tab)
# ══════════════════════════════════════════════════════════════════════════════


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


# ══════════════════════════════════════════════════════════════════════════════
# OBJETIVOS
#
# An objective is a goal plus the study it takes to get there. The learner adds
# the items ("ler o capítulo 3", "fazer um simulado"), checks them off, and the
# percentage is simply how much of that weighted list is done — nothing is
# inferred from activity elsewhere, so the number always matches the list on
# screen.
# ══════════════════════════════════════════════════════════════════════════════

OBJECTIVE_NOT_FOUND = "Objetivo não encontrado."
OBJECTIVE_ITEM_NOT_FOUND = "Item do objetivo não encontrado."
# One account cannot be allowed to grow the table without bound; these are far
# above any real plan and only exist to stop a script.
MAX_OBJECTIVES_PER_CHILD = 60
MAX_ITEMS_PER_OBJECTIVE = 200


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
            user.ai_credits = daily_ai_credit_limit(session, user)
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

    status_changed = user.status != status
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
    if status_changed:
        send_review_result_email(user)

    ai_settings = session.exec(
        select(UserAISettings).where(UserAISettings.user_id == user_id)
    ).first()
    return _build_admin_user_schema(
        user, ai_settings, _admin_generation_totals(session).get(user.id or 0, 0)
    )


class AdminStudyStreak(BaseModel):
    profile_id: int
    profile_name: str
    streak_days: int
    last_study_date: date | None


class AdminProfileMetrics(BaseModel):
    profile_id: int
    profile_name: str
    study_days: int
    study_days_last_7: int
    study_days_last_30: int
    first_study_date: date | None
    last_study_date: date | None
    study_seconds: int
    activities: int
    questions_answered: int
    questions_correct: int
    lessons_completed: int
    topics_studied: int
    subjects_studied: int
    exams_finished: int
    pomodoros: int


class AdminUserMetrics(BaseModel):
    # Logging out deletes the session, so this is None for an account that left.
    last_seen_at: datetime | None
    profiles: list[AdminProfileMetrics]


def _build_admin_profile_metrics(
    session: Session, profile_id: int, profile_name: str, *, coding_enabled: bool
) -> AdminProfileMetrics:
    """What one profile did since it was created, by the learner dashboard's own rules."""

    today = activity_today()
    studied = {
        day for day in studied_dates(session, profile_id, coding_enabled=coding_enabled) if day <= today
    }
    summary = build_daily_activity_summary(
        today,
        list(session.exec(select(DailyActivity).where(DailyActivity.child_id == profile_id)).all()),
        coding_enabled=coding_enabled,
        include_activities=False,
    )
    answered, correct = count_child_answered_questions(session, profile_id)
    lessons_completed = session.exec(
        select(func.count(func.distinct(ChildLessonProgress.lesson_id))).where(
            ChildLessonProgress.child_id == profile_id,
            ChildLessonProgress.is_completed == True,  # noqa: E712
        )
    ).one()
    exams_finished = session.exec(
        select(func.count(ExamAttempt.id)).where(
            ExamAttempt.child_id == profile_id, ExamAttempt.status == "finished"
        )
    ).one()
    pomodoros = session.exec(
        select(func.coalesce(func.sum(StudyDay.pomodoro_count), 0)).where(StudyDay.child_id == profile_id)
    ).one()
    return AdminProfileMetrics(
        profile_id=profile_id,
        profile_name=profile_name,
        study_days=len(studied),
        study_days_last_7=sum(day > today - timedelta(days=7) for day in studied),
        study_days_last_30=sum(day > today - timedelta(days=30) for day in studied),
        first_study_date=min(studied, default=None),
        last_study_date=max(studied, default=None),
        study_seconds=summary.total_duration_seconds,
        activities=summary.total_activities,
        questions_answered=answered,
        questions_correct=correct,
        lessons_completed=int(lessons_completed),
        topics_studied=summary.topics_studied,
        subjects_studied=summary.subjects_studied,
        exams_finished=int(exams_finished),
        pomodoros=int(pomodoros),
    )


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


class AdminFlashcardCreateSchema(BaseModel):
    front: str = Field(min_length=1, max_length=300)
    back: str = Field(min_length=1, max_length=1000)
    category: str = Field(default="general", max_length=40)
    code_example: Optional[str] = Field(default=None, max_length=2000)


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


# Route modules split out of this file. They import shared helpers from here,
# so they are included last, after everything above is defined.
from routers.lessons import router as lessons_router  # noqa: E402
from routers.quiz import router as quiz_router  # noqa: E402
from routers.review import router as review_router  # noqa: E402
from routers.vocabulary import router as vocabulary_router  # noqa: E402
from routers.progress import router as progress_router  # noqa: E402
from routers.study import router as study_router  # noqa: E402
from routers.study_log import router as study_log_router  # noqa: E402
from routers.onboarding import router as onboarding_router  # noqa: E402
from routers.child import router as child_router  # noqa: E402
from routers.chat import router as chat_router  # noqa: E402
from routers.audio import router as audio_router  # noqa: E402
from routers.parent import router as parent_router  # noqa: E402
from routers.general import router as general_router  # noqa: E402
from routers.exams import router as exams_router  # noqa: E402
from routers.auth import router as auth_router  # noqa: E402
from routers.account import router as account_router  # noqa: E402
from routers.billing import router as billing_router  # noqa: E402
from routers.ai import router as ai_router  # noqa: E402
from routers.activity import router as activity_router  # noqa: E402
from routers.objectives import router as objectives_router  # noqa: E402
from routers.books import router as books_router  # noqa: E402
from routers.admin import router as admin_router  # noqa: E402
from routers.client_errors import router as client_errors_router  # noqa: E402
app.include_router(lessons_router)
app.include_router(quiz_router)
app.include_router(review_router)
app.include_router(vocabulary_router)
app.include_router(progress_router)
app.include_router(study_router)
app.include_router(study_log_router)
app.include_router(onboarding_router)
app.include_router(child_router)
app.include_router(chat_router)
app.include_router(audio_router)
app.include_router(parent_router)
app.include_router(general_router)
app.include_router(exams_router)
app.include_router(auth_router)
app.include_router(account_router)
app.include_router(billing_router)
app.include_router(ai_router)
app.include_router(activity_router)
app.include_router(objectives_router)
app.include_router(books_router)
app.include_router(admin_router)
app.include_router(client_errors_router)

# Re-exported so scripts and tests that call `main.<handler>` keep working.
from routers.lessons import (  # noqa: E402
    list_all_lessons,
    get_next_lesson,
    get_today_lesson,
    get_lesson_by_id,
    generate_lesson_questions,
    complete_lesson,
)
from routers.quiz import (  # noqa: E402
    get_today_quiz,
    submit_quiz,
)
from routers.review import (  # noqa: E402
    get_review_session,
    submit_review_attempt,
)
from routers.progress import (  # noqa: E402
    get_progress,
)
from routers.study import (  # noqa: E402
    get_study_dashboard,
    get_study_motivation,
    list_focus_sessions,
    create_focus_session,
    update_focus_session,
    update_daily_reading_goal,
    update_subject_exam_date,
    get_study_day,
    upsert_study_day,
    read_study_resume,
    write_study_resume,
    get_study_session_state,
    start_study_session,
    save_study_session_progress,
    finish_study_session,
    get_coding_day,
    upsert_coding_day,
    get_diverse_catalog,
    get_diverse_day,
    upsert_diverse_day,
    import_diverse_subject,
    generate_diverse_questions,
    list_study_questions,
    submit_study_question_attempt,
    generate_study_question_batch,
    ensure_study_questions,
    prefetch_study_questions,
    generate_diverse_flashcards,
)
from routers.study_log import (  # noqa: E402
    get_study_log_options,
    list_study_log,
    search_study_log,
    rename_study_log_discipline,
    rename_study_log_subject,
    get_study_log_notebook,
    get_study_log_review,
    get_study_log_period,
    list_study_log_analyses,
    create_study_log_analysis,
    get_study_log_analysis,
    delete_study_log_analysis,
    get_study_log_entry,
    create_study_log_entry,
    update_study_log_entry,
    delete_study_log_entry,
    summarize_study_log_entry,
    record_study_log_review,
)
from routers.onboarding import (  # noqa: E402
    get_onboarding_state,
    get_onboarding_placement,
    complete_onboarding,
)
from routers.child import (  # noqa: E402
    get_child_level,
    set_child_level,
)
from routers.chat import (  # noqa: E402
    chat_with_tutor,
)
from routers.audio import (  # noqa: E402
    get_audio_file,
    speak_text,
)
from routers.parent import (  # noqa: E402
    parent_login,
    parent_logout,
    get_parent_settings,
    list_parent_children,
    list_parent_progress,
    create_parent_child,
    update_parent_settings,
    generate_parent_lesson,
)
from routers.general import (  # noqa: E402
    list_study_disciplines,
    create_study_discipline,
    update_study_discipline,
    delete_study_discipline,
)
from routers.exams import (  # noqa: E402
    generate_exam_questions,
    list_exam_papers,
    create_exam_paper,
    advance_exam_paper,
    start_exam_paper,
    list_exams,
    list_exam_sources,
    create_exam_from_subject,
    create_exam,
    start_exam_attempt,
    record_exam_answer,
    finish_exam_attempt,
    list_exam_attempts,
)
from routers.auth import (  # noqa: E402
    resend_verification_email,
    verify_email,
    forgot_password,
    reset_password,
    user_register,
    user_login,
    demo_status,
    demo_login,
    user_me,
    user_logout,
    google_auth_start,
    google_auth_callback,
)
from routers.account import (  # noqa: E402
    change_own_password,
    export_own_account,
    delete_own_account,
    revoke_own_sessions,
    get_account_modules,
    update_account_modules,
)
from routers.billing import (  # noqa: E402
    list_plans,
    get_my_subscription,
    start_checkout,
    billing_webhook,
)
from routers.ai import (  # noqa: E402
    list_ai_providers,
    get_my_ai_credits,
    get_user_ai_settings,
    save_user_ai_settings,
)
from routers.activity import (  # noqa: E402
    log_daily_activity,
    get_daily_activities,
    get_today_activities,
    get_week_activities,
    get_month_activities,
    get_activity_period_summary,
)
from routers.objectives import (  # noqa: E402
    get_objective_study_options,
    analyze_objective,
    start_objective_analysis_job,
    step_objective_analysis_job,
    list_objectives,
    get_objectives_summary,
    create_objective,
    update_objective,
    delete_objective,
    add_objective_item,
    update_objective_item,
    delete_objective_item,
    get_study_plan_context,
    list_study_plan_templates,
    get_study_plan_template,
    generate_study_plan_draft,
    list_study_plans,
    create_study_plan,
    update_study_plan,
    delete_study_plan,
    revise_study_plan,
)
from routers.books import (  # noqa: E402
    list_books,
    get_book,
    generate_book,
    generate_book_outline,
    start_book_from_outline,
    generate_and_add_book_page,
)
from routers.admin import (  # noqa: E402
    admin_check,
    admin_system_health,
    admin_list_users,
    admin_list_user_study_streaks,
    admin_overview,
    admin_approve_user,
    admin_reject_user,
    admin_delete_user,
    admin_save_user_ai_settings,
    admin_set_user_ai_credits,
    admin_revoke_user_ai_settings,
    admin_list_modules,
    admin_get_module,
    admin_list_flashcards,
    admin_create_flashcard,
    admin_delete_flashcard,
)


from routers.jobs import router as jobs_router  # noqa: E402
app.include_router(jobs_router)
