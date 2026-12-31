"""Routes under /api/study/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
import re
from datetime import date
from datetime import datetime
from datetime import timedelta
from deps import activity_today
from deps import get_request_user_session
from deps import get_session
from deps import get_user_ai_settings_record
from deps import phrase_generation_service
from deps import refresh_daily_ai_credits
from deps import user_has_ai_credit
from fastapi import BackgroundTasks
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Query
from fastapi import Request
from learning import add_daily_activity
from learning import get_study_day_record
from learning import subject_track
from services.review_schedule import schedule_answer, utc_due
from services.daily_reviews import daily_reviews
from models.database import ChildProfile
from models.database import CodingDay
from models.database import DailyActivity
from models.database import DiverseDay
from models.database import FocusSession
from models.database import ProgrammingSubject
from models.database import StudyDay
from models.database import StudyQuestion
from models.database import StudyResume
from models.database import StudySession
from models.database import User
from schemas.schemas import CodingDaySchema
from schemas.schemas import CodingDayUpdateSchema
from schemas.schemas import CodingTopicSchema
from schemas.schemas import CreateFocusSessionSchema
from schemas.schemas import DiverseDaySchema
from schemas.schemas import DiverseDayUpdateSchema
from schemas.schemas import DiverseSubjectSchema
from schemas.schemas import EnsureStudyQuestionsSchema
from schemas.schemas import FocusSessionSchema
from schemas.schemas import GenerateDiverseQuestionsSchema
from schemas.schemas import GenerateFlashcardsRequestSchema
from schemas.schemas import GenerateFlashcardsResponseSchema
from schemas.schemas import GenerateStudyQuestionsSchema
from schemas.schemas import GeneratedFlashcardSchema
from schemas.schemas import PrefetchStudyQuestionsResultSchema
from schemas.schemas import PrefetchStudyQuestionsSchema
from schemas.schemas import StudyDashboardSchema
from schemas.schemas import StudyDaySchema
from schemas.schemas import StudyDayUpdateSchema
from schemas.schemas import StudyLastSubjectSchema
from schemas.schemas import StudyMotivationSchema
from schemas.schemas import StudyMotivationSubjectSchema
from schemas.schemas import StudyQuestionAttemptResultSchema
from schemas.schemas import StudyQuestionAttemptSchema
from schemas.schemas import StudyQuestionSchema
from schemas.schemas import StudyResumeSchema
from schemas.schemas import StudyResumeUpdateSchema
from schemas.schemas import StudySessionFinishResultSchema
from schemas.schemas import StudySessionFinishSchema
from schemas.schemas import StudySessionProgressSchema
from schemas.schemas import StudySessionSchema
from schemas.schemas import StudySessionStateSchema
from schemas.schemas import UpdateDailyReadingGoalSchema
from schemas.schemas import UpdateFocusSessionSchema
from schemas.schemas import UpdateSubjectExamDateSchema
from services.ai_flashcard_service import sanitize_context
from services.coding_service import GENERAL_TRACK
from services.coding_service import programming_question_key
from services.diverse_question_service import has_canonical_subject_identities
from services.diverse_question_service import normalize_subjects
from services.diverse_question_service import normalize_text
from services.diverse_question_service import stable_question_id
from services.diverse_question_service import validate_generated_question_batch
from services.phrase_generator_service import AI_PROVIDER_DEFAULT_MODELS
from services.study_question_service import QUESTIONS_PER_BATCH
from services.study_question_service import generate_study_questions
from services.study_question_service import validate_study_question_batch
from services.study_queue_service import DEFAULT_QUEUE_LIMIT
from services.study_queue_service import build_study_queue
from services.study_queue_service import count_queue_sources
from services.study_queue_service import count_unmastered_questions
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session
from sqlmodel import select
from typing import Literal
from fastapi import APIRouter

import main
from services import dashboard_cache
from main import (
    POMODORO_FOCUS_SECONDS,
    STUDY_SESSION_ACTIVE,
    STUDY_SESSION_COMPLETED,
    _account_module_enabled,
    _active_session_resume,
    _assign_new_diverse_identities,
    _build_coding_schema,
    _build_diverse_subject_schema,
    _build_diverse_topic_schema,
    _coding_resume,
    _english_lesson_for_topic,
    _ensure_diverse_question_capacity,
    _extract_json_object,
    _focus_session_schema,
    _list_study_questions,
    _next_diverse_updated_at,
    _normalize_diverse_subject_input,
    _offline_bank_applies,
    _owned_focus_session,
    _prefetch_study_questions_job,
    _study_question_has_usable_options,
    _study_question_schema,
    _study_question_source_content,
    _validate_diverse_identity_update,
    _validate_manual_diverse_subject,
    _validated_resume_context,
    account_has_coding_enabled,
    active_study_streak,
    build_exam_countdowns,
    build_question_subject_metrics,
    build_readiness,
    build_study_day_schema,
    build_study_heatmap,
    build_study_session_schema,
    build_study_week,
    compute_active_study_streak,
    count_activities_by_date,
    ensure_offline_choice_questions,
    get_active_study_session,
    get_lesson_items,
    get_owned_study_session,
    get_study_resume,
    resolve_pending_lesson,
    resolve_study_resume,
    sanitize_distractions,
    sanitize_study_text,
    seed_free_content_for_child,
    studied_dates,
    study_session_items,
    study_week,
    summarize_coding_activity,
    summarize_diverse_activity,
    summarize_study_activity,
    sync_day_note_log_entry,
)


router = APIRouter()


@router.get("/api/study/daily-reviews")
def get_daily_reviews(request: Request, practice: bool = False,
                      session: Session = Depends(get_session)) -> dict:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    user = main.get_request_user(request=request, session=session)
    modules = main.resolve_modules(user.enabled_modules if user else None)
    return daily_reviews(session, child, modules, practice=practice)


@router.get("/api/study/dashboard", response_model=StudyDashboardSchema)
def get_study_dashboard(request: Request, session: Session = Depends(get_session)) -> StudyDashboardSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    today = activity_today()
    coding_enabled = account_has_coding_enabled(request, session)
    cache_key, cached = dashboard_cache.lookup(child, today, coding_enabled)
    if cached is not None:
        return cached
    today_record = get_study_day_record(session=session, child_id=child_id, target_date=today)
    recent_records = session.exec(
        select(StudyDay)
        .where(StudyDay.child_id == child_id)
        .order_by(StudyDay.study_date.desc())
        .limit(30)
    ).all()
    streak_count, last_study_date = compute_active_study_streak(
        session=session, child_id=child_id, coding_enabled=coding_enabled
    )
    activity_counts = count_activities_by_date(
        session,
        child_id=child_id,
        dates=[today, *(record.study_date for record in recent_records)],
        coding_enabled=coding_enabled,
    )

    result = StudyDashboardSchema(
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
    return dashboard_cache.save(cache_key, result)


# A lesson has three to five parts. Goals saved when the app counted parts are
# read as the topics they amount to, so nobody has to set the goal again.
PARTS_PER_TOPIC = 5


def daily_topic_goal(child: ChildProfile) -> int | None:
    goal = child.daily_reading_goal
    if not goal or child.daily_reading_goal_unit == "topics":
        return goal
    return max(1, -(-goal // PARTS_PER_TOPIC))


@router.get("/api/study/motivation", response_model=StudyMotivationSchema)
def get_study_motivation(request: Request, session: Session = Depends(get_session)) -> StudyMotivationSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    today = activity_today()
    coding_enabled = account_has_coding_enabled(request, session)
    studied = studied_dates(session, child_id, coding_enabled=coding_enabled)
    streak = active_study_streak(studied, today)
    today_record = get_study_day_record(session=session, child_id=child_id, target_date=today)
    parts_today = (today_record.reading_parts or 0) if today_record else 0
    goal = daily_topic_goal(child)
    subjects = list(
        session.exec(
            select(ProgrammingSubject)
            .where(ProgrammingSubject.child_id == child_id)
            .order_by(ProgrammingSubject.name)
        ).all()
    )
    if not coding_enabled:
        subjects = [subject for subject in subjects if subject_track(subject) == GENERAL_TRACK]
    # Count distinct topics explicitly completed today, restricted to this
    # profile and its accessible subjects. A later mastery/reset cannot add one.
    allowed_subjects = {subject.id for subject in subjects}
    completed_topics = set()
    # A finished language lesson is the topic of the day for who studies one.
    completed_lessons = set()
    for activity in session.exec(select(DailyActivity).where(
        DailyActivity.child_id == child_id, DailyActivity.activity_date == today,
    )).all():
        details = activity.result_details or {}
        subject_id = details.get("subject_id")
        topic_id = details.get("topic_id")
        if (activity.activity_type in ("coding_topic", "diverse")
                and isinstance(subject_id, int) and subject_id in allowed_subjects
                and isinstance(topic_id, int) and topic_id > 0
                and details.get("status") in ("studied", "mastered")
                and (details.get("reading_completed") is True
                     or details.get("previous_status") == "not_started")):
            completed_topics.add(topic_id)
        elif activity.activity_type == "lesson" and activity.activity_id:
            completed_lessons.add(activity.activity_id)
    topics_today = len(completed_topics) + len(completed_lessons)
    week_start = today - timedelta(days=today.weekday())
    frozen_this_week = any(study_week(day) == study_week(today) for day in streak.frozen_days)
    topics_total, topics_done = main.count_subject_topics(session, subjects)

    return StudyMotivationSchema(
        today=today,
        study_streak_count=streak.days,
        streak_frozen_days=sorted(streak.frozen_days, reverse=True),
        freeze_available_this_week=not frozen_this_week,
        studied_today=today in studied,
        reading_parts_today=parts_today,
        daily_reading_goal=goal,
        daily_reading_goal_unit="topics",
        topics_completed_today=topics_today,
        goal_met_today=bool(goal and topics_today >= goal),
        exams=build_exam_countdowns(session, subjects, today),
        subjects=[
            StudyMotivationSubjectSchema(
                id=subject.id or 0,
                name=subject.name,
                exam_date=subject.exam_date,
                last_used_at=subject.last_used_at,
                study_tab=main.curriculum_study_tab(subject),
                discipline_id=subject.discipline_id,
                topics_total=topics_total.get(subject.id or 0, 0),
                topics_done=topics_done.get(subject.id or 0, 0),
            )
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


@router.get("/api/study/focus-sessions", response_model=list[FocusSessionSchema])
def list_focus_sessions(request: Request, session: Session = Depends(get_session)) -> list[FocusSessionSchema]:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    since = activity_today() - timedelta(days=6)
    records = session.exec(
        select(FocusSession)
        .where(FocusSession.child_id == child.id, FocusSession.study_date >= since)
        .order_by(FocusSession.started_at.desc())
    ).all()
    return [_focus_session_schema(record) for record in records]


@router.post("/api/study/focus-sessions", response_model=FocusSessionSchema, status_code=201)
def create_focus_session(
    payload: CreateFocusSessionSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> FocusSessionSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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


@router.put("/api/study/focus-sessions/{focus_id}", response_model=FocusSessionSchema)
def update_focus_session(
    focus_id: int,
    payload: UpdateFocusSessionSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> FocusSessionSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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


@router.put("/api/study/motivation/goal", response_model=StudyMotivationSchema)
def update_daily_reading_goal(
    payload: UpdateDailyReadingGoalSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyMotivationSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child.daily_reading_goal = payload.daily_reading_goal
    child.daily_reading_goal_unit = payload.daily_reading_goal_unit
    session.add(child)
    session.commit()
    return get_study_motivation(request=request, session=session)


@router.put("/api/study/subjects/{subject_id}/exam-date", response_model=StudyMotivationSchema)
def update_subject_exam_date(
    subject_id: int,
    payload: UpdateSubjectExamDateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyMotivationSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    subject = session.get(ProgrammingSubject, subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")
    subject.exam_date = payload.exam_date
    session.add(subject)
    session.commit()
    return get_study_motivation(request=request, session=session)


@router.get("/api/study/day/{study_date}", response_model=StudyDaySchema)
def get_study_day(
    study_date: date,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyDaySchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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


@router.put("/api/study/day/{study_date}", response_model=StudyDaySchema)
def upsert_study_day(
    study_date: date,
    payload: StudyDayUpdateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyDaySchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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


def _last_used_subject(request: Request, session: Session, child_id: int) -> ProgrammingSubject | None:
    """The subject opened last, even after a lesson or a practice run moved the bookmark."""
    tracks = [track for track, module in (("programming", "coding"), ("general", "diverse"))
              if _account_module_enabled(request, session, module)]
    return session.exec(
        select(ProgrammingSubject).where(
            ProgrammingSubject.child_id == child_id,
            ProgrammingSubject.track.in_(tracks),
            ProgrammingSubject.last_used_at.is_not(None),
        ).order_by(ProgrammingSubject.last_used_at.desc(), ProgrammingSubject.id.desc())
    ).first()


def _subject_resume(session: Session, child_id: int, subject: ProgrammingSubject) -> StudyResumeSchema:
    result, _, _ = _coding_resume(
        session, child_id=child_id, kind="coding_subject",
        context={"subject_id": subject.id}, updated_at=subject.last_used_at,
    )
    return result


@router.get("/api/study/resume", response_model=StudyResumeSchema)
def read_study_resume(
    request: Request,
    session: Session = Depends(get_session),
    scope: Literal["curriculum"] | None = Query(default=None),
) -> StudyResumeSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    subject = _last_used_subject(request, session, child_id)
    if scope == "curriculum":
        # This lookup writes nothing.
        return _subject_resume(session, child_id, subject) if subject else StudyResumeSchema()
    # Read before the commit below, which expires what was loaded.
    last_subject = None
    if subject is not None:
        totals, done = main.count_subject_topics(session, [subject])
        last_subject = StudyLastSubjectSchema(
            id=subject.id or 0,
            name=subject.name,
            href=_subject_resume(session, child_id, subject).href,
            topics_total=totals.get(subject.id or 0, 0),
            topics_done=done.get(subject.id or 0, 0),
        )
    record = get_study_resume(session, child_id)
    if record is None:
        result = _active_session_resume(session, child_id)
    else:
        result, normalized_kind, normalized_context = resolve_study_resume(session, child, record)
        if record.kind != normalized_kind or record.context != normalized_context:
            record.kind = normalized_kind
            record.context = normalized_context
            session.add(record)
            session.commit()
    result.last_subject = last_subject
    return result


@router.put("/api/study/resume", response_model=StudyResumeSchema)
def write_study_resume(
    payload: StudyResumeUpdateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyResumeSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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


@router.get("/api/study/session", response_model=StudySessionStateSchema)
def get_study_session_state(
    request: Request,
    session: Session = Depends(get_session),
) -> StudySessionStateSchema:
    """What the home screen needs to offer "continuar de onde parou" honestly.

    It never builds or changes anything: a button that quietly started a session
    just by rendering the page would take the decision away from the child.
    """

    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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


@router.post("/api/study/session/start", response_model=StudySessionSchema)
def start_study_session(
    request: Request,
    restart: bool = Query(default=False, description="Discard the open session and build a new queue."),
    limit: int = Query(default=DEFAULT_QUEUE_LIMIT, ge=1, le=30),
    session: Session = Depends(get_session),
) -> StudySessionSchema:
    """Resume the open session, or assemble a new queue and store it."""

    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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


@router.post("/api/study/session/{session_id}/progress", response_model=StudySessionSchema)
def save_study_session_progress(
    session_id: int,
    payload: StudySessionProgressSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudySessionSchema:
    """Move the bookmark. Forward only, so a stale client cannot rewind the child."""

    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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


@router.post("/api/study/session/{session_id}/finish", response_model=StudySessionFinishResultSchema)
def finish_study_session(
    session_id: int,
    payload: StudySessionFinishSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudySessionFinishResultSchema:
    """Close the session and, with it, the day — without asking anybody to type."""

    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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


@router.get("/api/study/coding/{study_date}", response_model=CodingDaySchema)
def get_coding_day(
    study_date: date,
    request: Request,
    session: Session = Depends(get_session),
) -> CodingDaySchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    record = session.exec(
        select(CodingDay).where(CodingDay.child_id == child.id, CodingDay.study_date == study_date)
    ).first()
    return _build_coding_schema(record, study_date)


@router.put("/api/study/coding/{study_date}", response_model=CodingDaySchema)
def upsert_coding_day(
    study_date: date,
    payload: CodingDayUpdateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> CodingDaySchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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


@router.get("/api/study/diverse/catalog")
def get_diverse_catalog(request: Request, session: Session = Depends(get_session)) -> list[dict]:
    """Returns all unique subjects ever created, most recent topics per name."""
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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


@router.get("/api/study/diverse/{study_date}", response_model=DiverseDaySchema)
def get_diverse_day(
    study_date: date,
    request: Request,
    session: Session = Depends(get_session),
) -> DiverseDaySchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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


@router.put("/api/study/diverse/{study_date}", response_model=DiverseDaySchema)
def upsert_diverse_day(
    study_date: date,
    payload: DiverseDayUpdateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> DiverseDaySchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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
        if not main._cas_update_diverse_day(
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


@router.post(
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
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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
        if not main._cas_update_diverse_day(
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


@router.post("/api/study/diverse/questions/generate", response_model=list[CodingTopicSchema])
def generate_diverse_questions(
    payload: GenerateDiverseQuestionsSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> list[CodingTopicSchema]:
    user_session = main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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
        if record.id is None or not main._cas_update_diverse_day(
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

    ai_config = main._get_user_ai_config(user_session, session)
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
    with main._generation_lock(session, "diverse_question", child_id, payload.study_date):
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
        if current_record.id is None or not main._cas_update_diverse_day(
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


@router.get("/api/study/questions", response_model=list[StudyQuestionSchema])
def list_study_questions(
    request: Request,
    area: str,
    subject_name: str,
    topic_key: str,
    session: Session = Depends(get_session),
) -> list[StudyQuestionSchema]:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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


@router.post("/api/study/questions/{question_id}/attempt", response_model=StudyQuestionAttemptResultSchema)
def submit_study_question_attempt(
    question_id: int,
    payload: StudyQuestionAttemptSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyQuestionAttemptResultSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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
    schedule_answer(question, correct, answered_at)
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
        next_review=utc_due(question.next_review),
    )


@router.post("/api/study/questions/generate", response_model=list[StudyQuestionSchema])
def generate_study_question_batch(
    payload: GenerateStudyQuestionsSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> list[StudyQuestionSchema]:
    user_session = main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    subject_name = " ".join(payload.subject_name.split())
    topic_title = " ".join(payload.topic_title.split())
    topic_key = payload.topic_key.strip()

    ai_config = main._get_user_ai_config(user_session, session)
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
    user_context = sanitize_context(payload.context)

    session.rollback()
    topic = (child_id, payload.area, subject_name, topic_key)
    receipt = main.claim_lease(main.engine, main.QUESTION_TOP_UP_LEASE, *topic,
                               seconds=main.QUESTION_TOP_UP_LEASE_SECONDS)
    if receipt is None:
        raise HTTPException(409, "Há um lote em preparação. Aguarde a atualização das questões.")
    try:
        # A top-up may have committed while we were validating the request.
        existing = _list_study_questions(
            session,
            child_id=child_id,
            area=payload.area,
            subject_name=subject_name,
            topic_key=topic_key,
        )
        existing_prompts = [question.question for question in existing]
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
                created.append(record)
            session.flush()
            response = [_study_question_schema(record) for record in created]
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

        return response
    finally:
        session.rollback()
        try:
            main.release_lease(main.engine, main.QUESTION_TOP_UP_LEASE, *topic, receipt=receipt)
        except main.SQLAlchemyError:
            main.logger.warning("Question lease will expire automatically")


@router.post("/api/study/questions/ensure", response_model=list[StudyQuestionSchema])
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

    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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


@router.post("/api/study/questions/prefetch", response_model=PrefetchStudyQuestionsResultSchema)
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

    session_record = main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    subject_name = " ".join(payload.subject_name.split())
    topic_key = payload.topic_key.strip()
    topic_title = " ".join(payload.topic_title.split())

    def pending_count() -> int:
        return count_unmastered_questions(session, child_id, topic=(payload.area, subject_name, topic_key))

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

    if main.jobs.enabled():
        task_id = main.jobs.enqueue(session, "questions", user_id, child_id, dict(
            session_id=session_record.id, area=payload.area, subject_name=subject_name,
            topic_key=topic_key, topic_title=topic_title, threshold=payload.threshold,
        ), identity=[payload.area, subject_name, topic_key])
        session.commit()
        return PrefetchStudyQuestionsResultSchema(scheduled=True, pending=pending, reason="gerando", task_id=task_id)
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


@router.post("/api/study/diverse/generate-flashcards", response_model=GenerateFlashcardsResponseSchema)
def generate_diverse_flashcards(
    payload: GenerateFlashcardsRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> GenerateFlashcardsResponseSchema:
    main.require_parent_session(request, session)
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
        ai_config = main._get_user_ai_config(session_record, session)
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
