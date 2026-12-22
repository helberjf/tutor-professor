"""Routes under /api/activity/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
from datetime import date
from datetime import timedelta
from deps import activity_today
from deps import get_session
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Query
from fastapi import Request
from models.database import DailyActivity
from models.database import StudyDay
from schemas.schemas import ActivityPeriodSummarySchema
from schemas.schemas import DailyActivityCreateSchema
from schemas.schemas import DailyActivitySchema
from schemas.schemas import DailyActivitySummarySchema
from sqlmodel import Session
from sqlmodel import select
from fastapi import APIRouter
from main import (
    account_has_coding_enabled,
    activity_view_type,
    build_activity_metrics,
    build_daily_activity_summary,
    get_child_id_from_session,
)


router = APIRouter()


@router.post("/api/activity/log", response_model=DailyActivitySchema)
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


@router.get("/api/activity/day/{activity_date}", response_model=DailyActivitySummarySchema)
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


@router.get("/api/activity/today", response_model=DailyActivitySummarySchema)
def get_today_activities(
    request: Request,
    child_id: int = Depends(get_child_id_from_session),
    session: Session = Depends(get_session),
):
    """Retorna as atividades de hoje."""
    today = activity_today()
    return get_daily_activities(today, request, child_id, session)


@router.get("/api/activity/week", response_model=list[DailyActivitySummarySchema])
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


@router.get("/api/activity/month", response_model=list[DailyActivitySummarySchema])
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


@router.get("/api/activity/summary", response_model=ActivityPeriodSummarySchema)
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
