"""Routes under /api/progress/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
from deps import get_session
from fastapi import Depends
from fastapi import Request
from schemas.schemas import StudyProgressSchema
from sqlmodel import Session
from fastapi import APIRouter

import main
from main import (
    account_has_coding_enabled,
    build_progress_for_child,
    compute_active_study_streak,
)


router = APIRouter()


@router.get("/api/progress", response_model=StudyProgressSchema)
def get_progress(request: Request, session: Session = Depends(get_session)) -> StudyProgressSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    streak_days, _ = compute_active_study_streak(
        session, child.id or 0, coding_enabled=account_has_coding_enabled(request, session)
    )
    progress = build_progress_for_child(session=session, child=child)
    return StudyProgressSchema(**progress.model_dump(), study_streak_count=streak_days)
