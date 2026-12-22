"""Routes under /api/child/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
from deps import get_session
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from schemas.schemas import LevelAnalysisSchema
from schemas.schemas import SetChildLevelSchema
from sqlmodel import Session
from fastapi import APIRouter

import main
from main import (
    MAX_CHILD_LEVEL,
    MIN_CHILD_LEVEL,
    build_level_analysis,
)


router = APIRouter()


@router.get("/api/child/level", response_model=LevelAnalysisSchema)
def get_child_level(request: Request, session: Session = Depends(get_session)) -> LevelAnalysisSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    return build_level_analysis(session=session, child=child)


@router.put("/api/child/level", response_model=LevelAnalysisSchema)
def set_child_level(
    payload: SetChildLevelSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> LevelAnalysisSchema:
    """Pin the level by hand, or hand it back to the automatic ladder.

    payload.level = None  -> back to automatic (follows questions answered)
    payload.level = 1..10 -> pinned; the automatic ladder stops moving it
    """
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)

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
