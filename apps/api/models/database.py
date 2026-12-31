from datetime import date, datetime
from enum import Enum as PyEnum
from typing import Optional, Dict, Any
from sqlalchemy import Index, Text, UniqueConstraint, text
from sqlmodel import SQLModel, Field, JSON, Column


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(min_length=1, max_length=80)
    email: str = Field(unique=True, index=True, max_length=254)
    cpf_hash: str = Field(unique=True, index=True)
    password_hash: str
    google_sub: Optional[str] = Field(default=None, unique=True, index=True)
    auth_provider: str = Field(default="password", max_length=40)
    # A new signup waits for the administrator: only "approved" reaches the app.
    status: str = Field(
        default="pending",
        max_length=20,
        index=True,
        sa_column_kwargs={"server_default": "pending"},
    )
    reviewed_at: Optional[datetime] = Field(default=None)
    reviewed_by_user_id: Optional[int] = Field(default=None)
    review_note: Optional[str] = Field(default=None, max_length=300)
    # AI credits meter the administrator's own key: one credit per successful
    # generation. They are ignored for an account using its own API key, which
    # costs the administrator nothing.
    ai_credits: int = Field(default=3, sa_column_kwargs={"server_default": "3"})
    ai_credits_used: int = Field(default=0, sa_column_kwargs={"server_default": "0"})
    ai_credits_used_today: int = Field(default=0, sa_column_kwargs={"server_default": "0"})
    ai_daily_credit_limit: int = Field(default=3, sa_column_kwargs={"server_default": "3"})
    ai_credits_reset_date: Optional[date] = Field(default=None)
    ai_unlimited: bool = Field(default=False, sa_column_kwargs={"server_default": "false"})
    # No longer read: the plan's allowance now arrives by the day (see
    # deps.daily_ai_credit_limit). The column stays so an older deployment keeps
    # working against the same database.
    ai_credits_period: Optional[str] = Field(default=None, max_length=7)
    # Brute-force brake. The lock is short and self-healing on purpose: a
    # permanent one would let anybody lock a real person out just by guessing
    # their e-mail and failing on purpose.
    failed_login_attempts: int = Field(default=0, sa_column_kwargs={"server_default": "0"})
    locked_until: Optional[datetime] = Field(default=None)
    # Optional product modules the account switched on or off. Empty means "use
    # the defaults", which keeps the programming side out of the way until
    # somebody asks for it. See services/modules.py.
    enabled_modules: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    # Set once the person proves they own the address. Self-service signup uses
    # this instead of the administrator's queue as the anti-spam barrier.
    email_verified_at: Optional[datetime] = Field(default=None)
    # Set when the guided first-run finished (child, language, placement). Null
    # means the account still gets sent to /onboarding after login.
    onboarding_completed_at: Optional[datetime] = Field(default=None)
    # When the person accepted the terms and the privacy policy, and which text
    # it was. Null on accounts older than the record.
    terms_accepted_at: Optional[datetime] = Field(default=None)
    terms_version: Optional[str] = Field(default=None, max_length=20)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class AuthToken(SQLModel, table=True):
    """One-time token for e-mail verification and password reset.

    Stored as a hash for the same reason session tokens are: a leaked database
    should not hand over working links. A token is spent the moment it is used,
    and every other token of the same purpose for that account is spent with it.
    """

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    purpose: str = Field(max_length=40, index=True)
    token_hash: str = Field(unique=True, index=True)
    expires_at: datetime
    used_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Subscription(SQLModel, table=True):
    """What an account is entitled to, and who is paying for it.

    One row per account. An account with no row is on the free plan: the
    absence of a subscription is a valid state, not a missing one, so nothing
    has to be created at signup for the app to work.
    """

    __table_args__ = (UniqueConstraint("user_id"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    plan_code: str = Field(max_length=40, index=True)
    # trialing | active | past_due | canceled
    status: str = Field(default="active", max_length=20, index=True)
    # "none" while the gateway is not configured: the plan still applies, it is
    # simply not being charged for yet.
    provider: str = Field(default="none", max_length=40)
    provider_customer_id: Optional[str] = Field(default=None, max_length=120, index=True)
    provider_subscription_id: Optional[str] = Field(default=None, max_length=120, index=True)
    # A checkout that was opened and not paid yet. It grants nothing until the
    # gateway confirms it, and only then takes the place of the id above.
    pending_subscription_id: Optional[str] = Field(default=None, max_length=120)
    trial_ends_at: Optional[datetime] = Field(default=None)
    current_period_start: Optional[datetime] = Field(default=None)
    current_period_end: Optional[datetime] = Field(default=None)
    cancel_at_period_end: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class UsageRecord(SQLModel, table=True):
    """One line per billable thing an account did.

    Without this there is no answer to "what did this account cost us", which is
    the number that decides whether a plan price is a business or a donation.
    Kept as raw lines rather than a running total so a wrong price or a bad
    month can be recomputed instead of argued about.
    """

    __table_args__ = (
        Index("ix_usagerecord_user_period", "user_id", "period_key"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    # ai_generation | tts
    kind: str = Field(max_length=40, index=True)
    provider: str = Field(default="", max_length=40)
    model: str = Field(default="", max_length=120)
    tokens_in: int = Field(default=0)
    tokens_out: int = Field(default=0)
    # Millionths of a currency unit: an AI call can cost less than a cent, and
    # rounding each one to a cent turns a real bill into zero.
    cost_micros: int = Field(default=0)
    # "YYYY-MM" of the account's billing period, so a month's usage is one index
    # lookup rather than a date range scan.
    period_key: str = Field(max_length=7, index=True)
    occurred_at: datetime = Field(default_factory=datetime.utcnow)


class AppConfig(SQLModel, table=True):
    """Small pieces of configuration that change while the app is running.

    Environment variables are fixed for the life of a deployment, which is fine
    for almost everything and wrong for one thing: the address of a tunnel that
    rotates every time it is restarted. That value has to be writable by the
    machine hosting the tunnel and readable by the server, so it lives here.
    """

    key: str = Field(primary_key=True, max_length=64)
    value: str = Field(max_length=1000)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class RateLimitCounter(SQLModel, table=True):
    """One row per (rule, subject, time bucket) so the limit is shared.

    The bucket start is an epoch integer rather than a timestamp: it keeps the
    arithmetic in Python, makes the composite key cheap, and sidesteps every
    timezone question. See services/rate_limit.py for how two adjacent buckets
    are weighted into a sliding window.
    """

    __table_args__ = (Index("ix_ratelimitcounter_expires_at", "expires_at"),)

    rule: str = Field(primary_key=True, max_length=40)
    subject: str = Field(primary_key=True, max_length=200)
    window_start: int = Field(primary_key=True)
    hits: int = Field(default=0)
    expires_at: datetime = Field(default_factory=datetime.utcnow)


class BillingEvent(SQLModel, table=True):
    """Gateway webhooks already handled.

    Gateways retry, and a retried "subscription canceled" that runs twice is
    harmless while a retried "payment succeeded" that extends the period twice
    is not. The unique id is what makes handling idempotent.
    """

    __table_args__ = (UniqueConstraint("provider", "provider_event_id"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    provider: str = Field(max_length=40)
    provider_event_id: str = Field(max_length=200, index=True)
    event_type: str = Field(max_length=80)
    received_at: datetime = Field(default_factory=datetime.utcnow)


class UserAISettings(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("user_id"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    provider: str = Field(default="gemini", max_length=40)
    api_key_encrypted: str
    use_global_key: bool = Field(default=False)
    model: str = Field(default="gemini-3.1-flash-lite", max_length=120)
    base_url: Optional[str] = Field(default=None, max_length=300)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class UserSession(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    session_token_hash: str = Field(unique=True, index=True)
    user_id: Optional[int] = Field(default=None, foreign_key="user.id", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_seen_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime


class ChildProfile(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None, foreign_key="user.id", index=True)
    name: str
    # The band content is written for. Derived from birth_date when there is one;
    # kept as a column because profiles created before the date was asked for
    # still carry only this.
    age_group: str  # e.g., "4-6", "7-9", "10-12", "13-17", "18+"
    # Asked for at signup and in the account area. It decides whether this is a
    # minor's profile, which is what the supervision clause in the terms hangs on.
    birth_date: Optional[date] = Field(default=None)
    # When the account holder accepted to supervise this minor's use.
    supervision_accepted_at: Optional[datetime] = Field(default=None)
    base_language: str = "Portuguese"
    current_level: int = 1
    # When set, the child (or parent) pinned the level by hand and the automatic
    # question-count ladder stops moving it. None means "follow the automatic level".
    level_override: Optional[int] = Field(default=None)
    streak_count: int = 0
    last_activity: Optional[datetime] = None
    voice_preference: str = "af_bella"
    auto_audio: bool = True
    target_language: str = "English"
    # Lesson parts to read per day; None means no daily goal was set.
    daily_reading_goal: Optional[int] = Field(default=None)
    daily_reading_goal_unit: Optional[str] = Field(default=None, max_length=16)
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Lesson(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    theme: str
    objective: str
    content: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))
    is_completed: bool = False
    completed_at: Optional[datetime] = None
    child_id: Optional[int] = Field(default=None, foreign_key="childprofile.id")
    level: Optional[int] = Field(default=None, index=True)  # nivel para licoes compartilhadas
    target_language: str = Field(default="English")

class LessonItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    word_en: str
    word_pt: str
    example_sentence_en: str
    example_sentence_pt: str
    lesson_id: Optional[int] = Field(default=None, foreign_key="lesson.id")


class LessonQuestion(SQLModel, table=True):
    __table_args__ = (
        UniqueConstraint(
            "child_id",
            "lesson_id",
            "front_key",
            name="uq_lessonquestion_child_lesson_front_key",
        ),
    )

    review_state: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    id: Optional[int] = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    lesson_id: int = Field(foreign_key="lesson.id", index=True)
    target_language: str = Field(max_length=40)
    question_type: str = Field(max_length=40)
    front: str = Field(max_length=500)
    front_key: str = Field(max_length=64)
    back: str = Field(max_length=2000)
    supporting_example: Optional[str] = Field(default=None, max_length=1000)
    front_translation: Optional[str] = Field(default=None, max_length=500)
    supporting_example_translation: Optional[str] = Field(default=None, max_length=1000)
    difficulty_score: float = Field(default=0.45)
    attempt_count: int = Field(default=0)
    correct_count: int = Field(default=0)
    error_count: int = Field(default=0)
    streak: int = Field(default=0)
    last_reviewed: Optional[datetime] = Field(default=None)
    next_review: datetime = Field(default_factory=datetime.utcnow)
    created_at: datetime = Field(default_factory=datetime.utcnow)

class ReviewItem(SQLModel, table=True):
    review_state: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    id: Optional[int] = Field(default=None, primary_key=True)
    word_en: str
    word_pt: str
    # The language the word was learned in. Without it a child who switched
    # from English to French kept being asked English words forever, because
    # the review queue only knew whose card it was, not what it taught.
    target_language: str = Field(default="English")
    difficulty_score: float = 0.5  # 0.0 to 1.0
    attempt_count: int = 0
    correct_count: int = 0
    error_count: int = 0
    streak: int = 0
    last_reviewed: datetime = Field(default_factory=datetime.utcnow)
    next_review: datetime = Field(default_factory=datetime.utcnow)
    child_id: Optional[int] = Field(default=None, foreign_key="childprofile.id")
    # Marked by the student: the word is asked more often until they unmark it.
    is_hard: bool = Field(default=False, sa_column_kwargs={"server_default": text("false")})
    # Typed in by the student instead of coming from a lesson.
    is_custom: bool = Field(default=False, sa_column_kwargs={"server_default": text("false")})

class ChildLessonProgress(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    lesson_id: int = Field(foreign_key="lesson.id", index=True)
    is_completed: bool = False
    completed_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

class QuizAttempt(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    lesson_id: Optional[int] = Field(default=None, foreign_key="lesson.id")
    score: int
    total_questions: int
    attempted_at: datetime = Field(default_factory=datetime.utcnow)
    child_id: Optional[int] = Field(default=None, foreign_key="childprofile.id")

class StudyDay(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("child_id", "study_date"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    study_date: date = Field(index=True)
    plan_text: str = ""
    studied_text: str = ""
    distractions: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    pomodoro_count: int = Field(default=0)
    # Stamped when a study session was finished on this day. The written record
    # stays optional: a child who answered the queue has studied, whether or not
    # anybody typed a line about it.
    auto_completed_at: Optional[datetime] = Field(default=None)
    # Lesson parts read for the first time on this day (None counts as 0). It
    # is what the daily reading goal is measured against.
    reading_parts: Optional[int] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class FocusSession(SQLModel, table=True):
    """One pomodoro of focus: what it was for, how often the learner left, how it went."""

    __table_args__ = (Index("ix_focussession_child_id_study_date", "child_id", "study_date"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    study_date: date
    goal: str = Field(default="", max_length=200)
    planned_seconds: int = Field(default=1500)
    started_at: datetime = Field(default_factory=datetime.utcnow)
    ended_at: Optional[datetime] = Field(default=None)
    # Times the learner switched to another tab or app while the timer ran.
    leave_count: int = Field(default=0)
    away_seconds: int = Field(default=0)
    # done | partial | not, answered when the pomodoro ends; None until then.
    outcome: Optional[str] = Field(default=None, max_length=20)
    # Thoughts parked during the session to deal with afterwards.
    thoughts: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=datetime.utcnow)

class AudioCache(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    text_hash: str = Field(index=True)
    voice: str
    file_path: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

class ParentSettings(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    password_hash: str
    session_token: Optional[str] = None


class Book(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    child_id: Optional[int] = Field(default=None, foreign_key="childprofile.id", index=True)  # None = livro compartilhado
    title: str
    theme: str
    level: int = 1
    num_pages: int = 5
    target_language: str = "English"
    created_at: datetime = Field(default_factory=datetime.utcnow)


class BookPage(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    book_id: int = Field(foreign_key="book.id", index=True)
    page_number: int
    text_en: str = Field(sa_column=Column(JSON))          # stored as str, long text
    text_pt: str = Field(sa_column=Column(JSON))
    vocabulary_json: str = Field(default="[]")            # JSON array of key words


class DiverseDay(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("child_id", "study_date"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    study_date: date = Field(index=True)
    custom_subjects: list = Field(default_factory=list, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class CodingDay(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("child_id", "study_date"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    study_date: date = Field(index=True)
    subjects: dict = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class AdminFlashcard(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    front: str = Field(max_length=300)       # term / question
    back: str = Field(max_length=1000)       # definition / answer
    category: str = Field(default="general", max_length=40)  # react | typescript | general
    code_example: Optional[str] = Field(default=None, max_length=2000)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class TopicStatus(str, PyEnum):
    not_started = "not_started"
    studied = "studied"
    mastered = "mastered"


class StudyDiscipline(SQLModel, table=True):
    """A discipline of "Outras disciplinas" — Francês, Direito — that holds subjects.

    Programming is the built-in discipline: its subjects have no row here. Every
    other discipline groups its subjects (Gramática, Conversação...) the same way
    programming groups Python or DVA-C02, and each subject holds its topics.
    """

    id: Optional[int] = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    name: str = Field(min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, max_length=500)
    icon_emoji: Optional[str] = Field(default=None, max_length=10)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ProgrammingSubject(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    name: str = Field(min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, max_length=500)
    context: Optional[str] = Field(default=None, max_length=2000)
    icon_emoji: Optional[str] = Field(default=None, max_length=10)
    relevance: int = Field(default=3, ge=1, le=5, index=True)
    last_used_at: Optional[datetime] = Field(default=None, index=True)
    # Which shelf the subject sits on: "programming" (the coding module) or
    # "general" (Outras matérias). Both are studied the same way — reading,
    # flashcards, questions, simulado — so they share these tables and differ
    # only in which list shows them and how the AI writes their lessons.
    track: str = Field(default="programming", max_length=20, index=True)
    # The discipline a general subject belongs to; empty for programming.
    discipline_id: Optional[int] = Field(default=None, foreign_key="studydiscipline.id", index=True)
    # The day of the exam this subject prepares for, behind the countdown.
    exam_date: Optional[date] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ProgrammingTopic(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    subject_id: int = Field(foreign_key="programmingsubject.id", index=True)
    title: str = Field(min_length=1, max_length=200)
    order_index: int = Field(default=0)
    status: TopicStatus = Field(default=TopicStatus.not_started)
    ai_content: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))
    notes: Optional[str] = Field(default=None, max_length=5000)
    # Revision sheet for this topic. The subject sheet is the join of these, so
    # it is generated once and reread instead of costing an AI call per visit.
    summary: Optional[str] = Field(default=None, sa_column=Column(Text))
    summary_updated_at: Optional[datetime] = Field(default=None)
    # Where the reader stopped in the lesson and which steps they starred:
    # {"step_index": 5, "favorites": [2, 8]}. Indices point into
    # ai_content's sections followed by its quiz, and are cleared whenever the
    # content is regenerated.
    reading_progress: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON, nullable=True))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ProgrammingFlashcard(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    topic_id: int = Field(foreign_key="programmingtopic.id", index=True)
    subject_id: int = Field(foreign_key="programmingsubject.id", index=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    front: str = Field(min_length=1, max_length=500)
    back: str = Field(min_length=1, max_length=2000)
    code_example: Optional[str] = Field(default=None, max_length=3000)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ProgrammingQuestion(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("topic_id", "question_key"),)

    review_state: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    next_review: Optional[datetime] = Field(default=None)
    id: Optional[int] = Field(default=None, primary_key=True)
    topic_id: int = Field(foreign_key="programmingtopic.id", index=True)
    subject_id: int = Field(foreign_key="programmingsubject.id", index=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    question: str = Field(min_length=1, max_length=1000)
    question_key: str = Field(min_length=1, max_length=64)
    options: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    correct_option: str = Field(min_length=1, max_length=500)
    explanation: str = Field(min_length=1, max_length=2000)
    attempt_count: int = Field(default=0)
    correct_count: int = Field(default=0)
    error_count: int = Field(default=0)
    last_selected_option: Optional[str] = Field(default=None, max_length=500)
    last_answered_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Exam(SQLModel, table=True):
    """A certification blueprint: how many questions a sitting draws, and from where.

    Distinct from ProgrammingTopic on purpose. A topic is a theme you study; an
    exam is a rehearsal you sit, scored once per attempt against a pass mark.
    """

    __table_args__ = (UniqueConstraint("child_id", "name", name="uq_exam_child_name"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    subject_id: Optional[int] = Field(default=None, foreign_key="programmingsubject.id", index=True)
    code: str = Field(min_length=1, max_length=40)  # DVA-C02
    name: str = Field(min_length=1, max_length=200)
    question_count: int = Field(default=65)
    duration_minutes: int = Field(default=130)
    passing_percent: int = Field(default=72)
    # [{"name": "Security", "weight": 0.26}, ...]
    domains: list = Field(default_factory=list, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ExamPaper(SQLModel, table=True):
    """A resumable, source-frozen competition paper, prepared before the clock starts."""

    id: Optional[int] = Field(default=None, primary_key=True)
    exam_id: int = Field(foreign_key="exam.id", index=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    status: str = Field(default="planned", max_length=20)
    question_count: int
    duration_minutes: int
    context: str = Field(default="", max_length=2000)
    plan: list = Field(default_factory=list, sa_column=Column(JSON))
    sources: list = Field(default_factory=list, sa_column=Column(JSON))
    question_ids: list = Field(default_factory=list, sa_column=Column(JSON))
    generation_token: Optional[str] = Field(default=None, max_length=40)
    generation_started_at: Optional[datetime] = None
    error: Optional[str] = Field(default=None, max_length=1000)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ExamQuestion(SQLModel, table=True):
    """Exam-style question: 4-6 options and one *or more* correct answers.

    ProgrammingQuestion holds a single correct_option, which cannot express the
    "choose TWO" items the real certification exams ask.
    """

    __table_args__ = (UniqueConstraint("exam_id", "question_key", name="uq_examquestion_identity"),)

    review_state: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    next_review: Optional[datetime] = Field(default=None)
    id: Optional[int] = Field(default=None, primary_key=True)
    exam_id: int = Field(foreign_key="exam.id", index=True)
    paper_id: Optional[int] = Field(default=None, foreign_key="exampaper.id", index=True)
    domain: str = Field(min_length=1, max_length=120, index=True)
    question: str = Field(min_length=1, max_length=1000)
    question_key: str = Field(min_length=1, max_length=64)
    options: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    correct_options: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    response_type: str = Field(default="single", max_length=20)  # single | multiple
    explanation: str = Field(min_length=1, max_length=2000)
    reference_url: Optional[str] = Field(default=None, max_length=500)
    difficulty: str = Field(default="medium", max_length=20)
    option_explanations: dict = Field(default_factory=dict, sa_column=Column(JSON))
    source_excerpt: Optional[str] = Field(default=None, sa_column=Column(Text))
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ExamAttempt(SQLModel, table=True):
    """One sitting. This is what the questions mode cannot represent."""

    id: Optional[int] = Field(default=None, primary_key=True)
    exam_id: int = Field(foreign_key="exam.id", index=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    mode: str = Field(default="standard", max_length=20)
    paper_id: Optional[int] = Field(default=None, foreign_key="exampaper.id", index=True)
    duration_minutes: Optional[int] = None
    status: str = Field(default="in_progress", max_length=20)  # in_progress | finished | expired
    started_at: datetime = Field(default_factory=datetime.utcnow)
    finished_at: Optional[datetime] = Field(default=None)
    duration_seconds: Optional[int] = Field(default=None)
    question_count: int = Field(default=0)
    correct_count: int = Field(default=0)
    score_percent: Optional[int] = Field(default=None)
    passed: Optional[bool] = Field(default=None)
    # {"Security": {"total": 17, "correct": 12}}
    domain_breakdown: dict = Field(default_factory=dict, sa_column=Column(JSON))


class ExamAttemptAnswer(SQLModel, table=True):
    __table_args__ = (
        UniqueConstraint("attempt_id", "exam_question_id", name="uq_examattemptanswer_identity"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    attempt_id: int = Field(foreign_key="examattempt.id", index=True)
    exam_question_id: int = Field(foreign_key="examquestion.id", index=True)
    # Position in the drawn sitting, so the questions can be replayed in order.
    order_index: int = Field(default=0)
    selected_options: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    correct: bool = Field(default=False)
    answered_at: Optional[datetime] = Field(default=None)


class StudyQuestion(SQLModel, table=True):
    """Multiple-choice question for study areas outside the programming curriculum.

    ProgrammingQuestion hangs off ProgrammingTopic, but the "diverse" and English
    areas have no relational subject entity: a diverse subject is a name inside a
    per-day JSON blob and an English topic is a Lesson. So questions here are keyed
    by the natural identifiers those areas already use, which is also what keeps a
    subject's questions alive across days.
    """

    __table_args__ = (
        UniqueConstraint(
            "child_id",
            "area",
            "subject_name",
            "topic_key",
            "question_key",
            name="uq_studyquestion_identity",
        ),
        Index("ix_studyquestion_child_area_subject", "child_id", "area", "subject_name"),
    )

    review_state: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    next_review: Optional[datetime] = Field(default=None)
    id: Optional[int] = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    # diverse | english
    area: str = Field(max_length=20)
    subject_name: str = Field(min_length=1, max_length=120)
    topic_key: str = Field(min_length=1, max_length=120)
    topic_title: str = Field(min_length=1, max_length=300)
    question: str = Field(min_length=1, max_length=1000)
    question_key: str = Field(min_length=1, max_length=64)
    options: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    correct_option: str = Field(min_length=1, max_length=500)
    explanation: str = Field(min_length=1, max_length=2000)
    attempt_count: int = Field(default=0)
    correct_count: int = Field(default=0)
    error_count: int = Field(default=0)
    last_selected_option: Optional[str] = Field(default=None, max_length=500)
    last_answered_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class CodingReviewItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    flashcard_id: int = Field(foreign_key="programmingflashcard.id", index=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    difficulty_score: float = Field(default=0.5)
    attempt_count: int = Field(default=0)
    correct_count: int = Field(default=0)
    error_count: int = Field(default=0)
    streak: int = Field(default=0)
    last_reviewed: Optional[datetime] = Field(default=None)
    next_review: datetime = Field(default_factory=datetime.utcnow)
    # ── FSRS (Anki-style) scheduling state ──────────────────────────────────
    # state: new | learning | review | relearning
    fsrs_state: str = Field(default="new", max_length=12)
    stability: float = Field(default=0.0)
    fsrs_difficulty: float = Field(default=0.0)  # FSRS difficulty 1..10
    reps: int = Field(default=0)
    lapses: int = Field(default=0)
    learning_step: int = Field(default=0)
    scheduled_days: int = Field(default=0)
    last_rating: Optional[str] = Field(default=None, max_length=8)
    suspended: bool = Field(default=False)
    is_leech: bool = Field(default=False)


class CodingDeckConfig(SQLModel, table=True):
    """Per-subject Anki-style flashcard deck options (one per child + subject)."""

    __table_args__ = (UniqueConstraint("child_id", "subject_id"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    subject_id: int = Field(foreign_key="programmingsubject.id", index=True)
    new_per_day: int = Field(default=20)
    max_reviews_per_day: int = Field(default=200)
    # learning/relearning steps in minutes, space-separated (Anki format)
    learning_steps: str = Field(default="1 10", max_length=120)
    relearning_steps: str = Field(default="10", max_length=120)
    graduating_interval: int = Field(default=1)  # days
    easy_interval: int = Field(default=4)         # days
    desired_retention: float = Field(default=0.9)
    maximum_interval: int = Field(default=36500)  # days
    # new card insertion order: sequential | random
    insertion_order: str = Field(default="sequential", max_length=12)
    new_cards_ignore_review_limit: bool = Field(default=False)
    leech_threshold: int = Field(default=8)
    leech_action: str = Field(default="tag", max_length=12)  # tag | suspend
    # FSRS weights override (empty = use defaults); 19 comma/space separated values
    fsrs_parameters: str = Field(default="", max_length=400)
    # Daily counters (reset when counter_date != today)
    counter_date: Optional[date] = Field(default=None)
    new_done_today: int = Field(default=0)
    reviews_done_today: int = Field(default=0)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class StudySession(SQLModel, table=True):
    """One study run: the queue that was assembled and where the child stopped.

    The queue is a snapshot rather than a live query on purpose. A child who
    answers three cards, closes the app and comes back at night has to land on
    card four — not on a list that reshuffled itself in the meantime, which is
    what makes "continuar de onde parou" a promise instead of a label.

    Only one session per child is `active`; starting another one resumes it.
    """

    __table_args__ = (Index("ix_studysession_child_status", "child_id", "status"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    # active | completed
    status: str = Field(default="active", max_length=12)
    session_date: date = Field(index=True)
    # The cards, in order, as built by services/study_queue_service.py.
    items: list = Field(default_factory=list, sa_column=Column(JSON))
    # Index of the next unanswered card. Only ever moves forward.
    position: int = Field(default=0)
    answered_count: int = Field(default=0)
    correct_count: int = Field(default=0)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = Field(default=None)


class StudyResume(SQLModel, table=True):
    """The last valid study destination opened by one child, across devices."""

    __table_args__ = (UniqueConstraint("child_id"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    kind: str = Field(max_length=32, index=True)
    context: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class DailyActivity(SQLModel, table=True):
    """Registra cada atividade estudada no dia, incluindo questões e simulados."""
    __table_args__ = (Index("ix_daily_activity_child_id_activity_date", "child_id", "activity_date"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    activity_date: date = Field(index=True)  # data da atividade
    activity_type: str = Field(max_length=40, index=True)  # lesson | review | quiz | coding | question | exam
    activity_title: str = Field(max_length=200)  # ex: "Lesson 1: Colors", "Quiz: Day 5"
    activity_id: Optional[int] = Field(default=None)  # ID da lição/quiz/item relacionado
    result_score: Optional[float] = Field(default=None)  # pontuação (0-100) ou tempo gasto
    result_details: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))  # dados adicionais
    duration_seconds: Optional[int] = Field(default=None)  # tempo gasto em segundos
    created_at: datetime = Field(default_factory=datetime.utcnow)


class LeetCodeMethod(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    name: str = Field(max_length=200)
    category: Optional[str] = Field(default=None, max_length=80)
    language: str = Field(default="TypeScript", max_length=40)
    explanation: str = ""
    code_example: str = ""
    example_output: str = ""
    complexity_time: Optional[str] = Field(default=None, max_length=60)
    complexity_space: Optional[str] = Field(default=None, max_length=60)
    order_index: int = Field(default=0)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class StudyPlan(SQLModel, table=True):
    """A strategy for getting somewhere, and the objectives that carry it out.

    The plan holds what does not fit a checklist: the diagnosis of the biggest
    gap, the order the priorities go in, what to leave alone for now and the
    shortest path through all of it. Each accepted priority is an ordinary
    Objective pointing back here, so its percentage is computed the same way as
    any objective's, and the plan's progress is simply theirs.
    """

    __table_args__ = (Index("ix_studyplan_child_status", "child_id", "status"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    title: str = Field(min_length=1, max_length=120)
    # What the learner said they want, in their own words.
    goal: str = Field(min_length=1, max_length=500)
    # The "about you" text sent to the AI. Kept so the next plan, or a revision,
    # starts from it instead of asking for everything again.
    profile: Optional[str] = Field(default=None, sa_column=Column(Text))
    weekly_hours: Optional[int] = Field(default=None)
    target_date: Optional[date] = Field(default=None)
    diagnosis: str = Field(default="", max_length=1000)
    focus: Optional[str] = Field(default=None, max_length=300)
    # [{"title": ..., "reason": ...}] — what not to prioritize right now.
    avoid: list = Field(default_factory=list, sa_column=Column(JSON))
    # Ordered steps, e.g. ["CV em inglês", "LinkedIn", ...].
    shortest_path: list = Field(default_factory=list, sa_column=Column(JSON))
    # "ai", or "template:<slug>" for a plan started from a ready-made model.
    source: str = Field(default="ai", max_length=60)
    # active | archived
    status: str = Field(default="active", max_length=12)
    # Starts at 1 and goes up every time a revision is applied.
    revision: int = Field(default=1)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    revised_at: Optional[datetime] = Field(default=None)


class Objective(SQLModel, table=True):
    """Something the learner is working towards, plus the study that gets there.

    An objective on its own is a wish ("passar na DVA-C02"). What makes it
    measurable is the list of items hanging off it: each one is a piece of study
    the person wrote down, and the percentage is how much of that list is done.
    So the progress here is never guessed from activity elsewhere in the app —
    it is exactly what the learner said the objective requires.
    """

    __table_args__ = (Index("ix_objective_child_status", "child_id", "status"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    title: str = Field(min_length=1, max_length=120)
    description: Optional[str] = Field(default=None, max_length=500)
    icon_emoji: Optional[str] = Field(default=None, max_length=10)
    # Optional deadline. Only ever shown, never enforced: a missed date should
    # not delete the objective or reset what was already studied.
    target_date: Optional[date] = Field(default=None)
    # active | archived. Archived keeps the history without crowding the list.
    status: str = Field(default="active", max_length=12)
    # Set the first time the list reaches 100% and cleared if an item is
    # unchecked afterwards, so "conquistado" always matches the current items.
    achieved_at: Optional[datetime] = Field(default=None)
    order_index: int = Field(default=0)
    # Set when the objective is one of a plan's priorities. Deleting the plan can
    # leave the objective behind with this cleared, so the progress survives.
    plan_id: Optional[int] = Field(default=None, foreign_key="studyplan.id", index=True)
    # Position among the plan's priorities; 1 is the first thing to do.
    plan_order: Optional[int] = Field(default=None)
    # A server-resolved discipline and its selected curriculum/log targets.
    study_scope: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON, nullable=True))
    # The last valid AI assessment, including the input signature it evaluated.
    study_analysis: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON, nullable=True))
    # Private durable evidence snapshot, reduction checkpoints and expiring lease.
    # Deliberately absent from every public objective schema.
    analysis_workflow: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON, nullable=True))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ObjectiveItem(SQLModel, table=True):
    """One thing to study for an objective, and whether it is done.

    ``weight`` exists because the items are rarely the same size: reading one
    chapter and finishing a whole course both check one box, and counting them
    equally would make the percentage lie. The default of 1 keeps the simple
    case simple — a plain checklist.
    """

    __table_args__ = (Index("ix_objectiveitem_objective_done", "objective_id", "done"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    objective_id: int = Field(foreign_key="objective.id", index=True)
    # Denormalized from the objective so every query can be scoped by tenant
    # without a join, the way the rest of the child-owned tables are.
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    title: str = Field(min_length=1, max_length=200)
    notes: Optional[str] = Field(default=None, max_length=1000)
    # Which part of the app this belongs to: language | coding | diverse | exam | free.
    area: str = Field(default="free", max_length=20)
    weight: int = Field(default=1)
    done: bool = Field(default=False)
    completed_at: Optional[datetime] = Field(default=None)
    # True when studying checked this off instead of the learner. Kept so the
    # list can say which lines it filled in on its own — a checkbox that moves
    # by itself is only reassuring while it is clear why it moved.
    auto_completed: bool = Field(default=False)
    order_index: int = Field(default=0)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class StudyLogEntry(SQLModel, table=True):
    """One thing the learner studied, as it goes into the "Controle de estudos".

    Most entries are written by the learner — pasted notes, an uploaded file, or
    only the time spent — and filed under a discipline they picked. Topics marked
    as studied and finished lessons arrive on their own, so the log holds every
    study in one place instead of only the ones somebody remembered to type.

    ``subject_id`` and ``source_id`` point into the curriculum without a foreign
    key, like ``DailyActivity.activity_id``: deleting a subject or a topic must
    not take the history of having studied it along, and the labels stored here
    keep the entry readable after the row it came from is gone.
    """

    __table_args__ = (
        Index("ix_studylogentry_child_studied_on", "child_id", "studied_on"),
        UniqueConstraint("child_id", "source", "source_id", name="uq_studylogentry_child_source"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    studied_on: date
    title: str = Field(min_length=1, max_length=200)
    # True while nobody typed the title: the AI may replace it with a better one.
    title_is_auto: bool = Field(default=False)
    # Always chosen by the learner — the grouping is theirs, not a guess.
    discipline: str = Field(min_length=1, max_length=100)
    # The matéria inside the discipline. Empty until the learner or the AI picks one.
    subject: Optional[str] = Field(default=None, max_length=100)
    subject_id: Optional[int] = Field(default=None)
    # True when the AI chose the subject, so it may choose again; a choice the
    # learner made is never overwritten.
    subject_is_auto: bool = Field(default=False)
    content: Optional[str] = Field(default=None, sa_column=Column(Text))
    # manual | file | topic | lesson | day_note
    source: str = Field(default="manual", max_length=12)
    source_id: Optional[int] = Field(default=None)
    source_filename: Optional[str] = Field(default=None, max_length=255)
    duration_minutes: Optional[int] = Field(default=None)
    # The study sheet: enough to review from and to teach somebody else.
    summary: Optional[str] = Field(default=None, sa_column=Column(Text))
    summary_updated_at: Optional[datetime] = Field(default=None)
    # Reviewing the sheet's questions: when it last happened, how many times,
    # and how much of it the learner knew then (0-100). The review queue starts
    # from the entries that went longest without one.
    last_reviewed_at: Optional[datetime] = Field(default=None)
    review_count: int = Field(default=0, sa_column_kwargs={"server_default": "0"})
    last_review_score: Optional[int] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class StudyLogAnalysis(SQLModel, table=True):
    """The AI's reading of one period of the study log, kept to be read again.

    One per period: analysing the same days again replaces the text. The numbers
    it was written from are stored with it, so an old analysis still shows the
    figures it talks about after the log has changed.
    """

    __table_args__ = (
        UniqueConstraint("child_id", "period_start", "period_end", name="uq_studyloganalysis_child_period"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    child_id: int = Field(foreign_key="childprofile.id", index=True)
    period_start: date
    period_end: date
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(sa_column=Column(Text, nullable=False))
    stats: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class DisciplinePublication(SQLModel, table=True):
    """An adult's choice to let other accounts copy a discipline.

    A discipline without a row was never published. ``terms_version`` and
    ``published_at`` say what the author agreed to and when. ``blocked`` is the
    administrator's (or enough reports'), and the author cannot undo it.
    """

    id: Optional[int] = Field(default=None, primary_key=True)
    discipline_id: int = Field(foreign_key="studydiscipline.id", unique=True, index=True)
    active: bool = Field(default=True, index=True)
    blocked: bool = Field(default=False)
    terms_version: str = Field(max_length=20)
    published_at: datetime = Field(default_factory=datetime.utcnow)
    use_count: int = Field(default=0)


class ContentReport(SQLModel, table=True):
    """Somebody saying that public content is wrong or should not be there."""

    __table_args__ = (UniqueConstraint("reporter_user_id", "kind", "target_id"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    reporter_user_id: int = Field(foreign_key="user.id", index=True)
    # "discipline" (StudyDiscipline) or "course" (SharedCourse).
    kind: str = Field(max_length=20)
    target_id: int = Field(index=True)
    # The name when it was reported: the content may be gone when it is reviewed.
    target_name: str = Field(max_length=220)
    reason: str = Field(max_length=20)
    details: Optional[str] = Field(default=None, max_length=500)
    status: str = Field(default="open", max_length=20, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    resolved_at: Optional[datetime] = Field(default=None)


class SharedCourse(SQLModel, table=True):
    """One subject of the shared collection, written once and copied by every account.

    ``listed`` courses were published by the owner and are shown to everybody. The
    others only remember the lesson titles the AI planned for a subject, so the next
    student who creates the same subject gets the same course without an AI call;
    they are found by exact name and never listed. No row points at an account.
    """

    id: Optional[int] = Field(default=None, primary_key=True)
    course_key: str = Field(max_length=64, unique=True, index=True)
    track: str = Field(max_length=20)
    listed: bool = Field(default=False, index=True)
    discipline_name: str = Field(default="", max_length=100)
    discipline_description: Optional[str] = Field(default=None, max_length=500)
    discipline_emoji: Optional[str] = Field(default=None, max_length=10)
    subject_name: str = Field(max_length=100)
    description: Optional[str] = Field(default=None, max_length=500)
    icon_emoji: Optional[str] = Field(default=None, max_length=10)
    relevance: int = Field(default=3)
    exam_date: Optional[date] = Field(default=None)
    position: int = Field(default=0)
    # Lesson titles in study order; each one leads to a SharedLesson by its key.
    titles: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    question_count: int = Field(default=0)
    flashcard_count: int = Field(default=0)
    use_count: int = Field(default=0)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class SharedLesson(SQLModel, table=True):
    """The content of one lesson of the shared collection: text, questions, flashcards."""

    id: Optional[int] = Field(default=None, primary_key=True)
    lesson_key: str = Field(max_length=64, unique=True, index=True)
    title: str = Field(max_length=200)
    ai_content: Dict[str, Any] = Field(sa_column=Column(JSON, nullable=False))
    questions: list[dict] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    flashcards: list[dict] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    use_count: int = Field(default=0)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class WorkItem(SQLModel, table=True):
    """Durable outbox and execution state. Only ciphertext leaves the process."""

    __table_args__ = (
        Index("ix_workitem_due", "state", "available_at"),
        Index("ix_workitem_owner", "user_id", "child_id"),
    )
    id: str = Field(primary_key=True, max_length=36)
    user_id: int = Field(foreign_key="user.id")
    child_id: Optional[int] = Field(default=None, foreign_key="childprofile.id")
    module: Optional[str] = Field(default=None, max_length=24)
    lane: str = Field(max_length=16)
    kind: str = Field(max_length=24)
    state: str = Field(default="pending", max_length=16)
    active_key: Optional[str] = Field(default=None, unique=True, max_length=64)
    payload: str = Field(sa_column=Column(Text, nullable=False))
    result: Optional[str] = Field(default=None, sa_column=Column(Text))
    attempts: int = 0
    receipt: Optional[str] = Field(default=None, max_length=36)
    stop_requested: bool = False
    error_code: Optional[int] = None
    available_at: datetime = Field(default_factory=datetime.utcnow)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
