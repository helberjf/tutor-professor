"""Routes under /api/onboarding/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
from datetime import datetime
from deps import get_session
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Query
from fastapi import Request
from models.database import ChildProfile
from schemas.schemas import CompleteOnboardingSchema
from schemas.schemas import OnboardingResultSchema
from schemas.schemas import OnboardingStateSchema
from schemas.schemas import PlacementQuestionSchema
from services.audience import resolve_age_group
from services.billing_service import upgrade_message
from services.offline_question_service import build_placement_questions
from services.offline_question_service import level_from_placement
from sqlmodel import Session
from sqlmodel import select
from fastapi import APIRouter

import main
from main import (
    MAX_CHILD_LEVEL,
    MIN_CHILD_LEVEL,
    child_age_group,
    child_needs_supervision,
    get_entitlement,
    get_request_user,
    record_terms_acceptance,
    validate_birth_date,
)


router = APIRouter()


@router.get("/api/onboarding/state", response_model=OnboardingStateSchema)
def get_onboarding_state(
    request: Request,
    session: Session = Depends(get_session),
) -> OnboardingStateSchema:
    session_record = main.require_parent_session(request, session)
    user = get_request_user(request=request, session=session)
    children = session.exec(
        select(ChildProfile)
        .where(ChildProfile.user_id == session_record.user_id)
        .order_by(ChildProfile.id)
    ).all()
    first = children[0] if children else None
    target_language = first.target_language if first else "English"
    return OnboardingStateSchema(
        # An account that already studied is past its first run even if it never
        # saw these steps: placing it again would reset a level it earned.
        completed=bool(
            (user and user.onboarding_completed_at) or any(child.last_activity for child in children)
        ),
        child_count=len(children),
        child_name=first.name if first else "",
        birth_date=getattr(first, "birth_date", None) if first else None,
        target_language=target_language,
        base_language=first.base_language if first else "Portuguese",
        placement_available=bool(build_placement_questions(target_language)),
        terms_accepted=bool(user and user.terms_accepted_at),
    )


@router.get("/api/onboarding/placement", response_model=list[PlacementQuestionSchema])
def get_onboarding_placement(
    request: Request,
    target_language: str = Query(default="English", max_length=40),
    session: Session = Depends(get_session),
) -> list[PlacementQuestionSchema]:
    """The placement test. Answered before the account has any content of its own."""

    main.require_parent_session(request, session)
    return [
        PlacementQuestionSchema(
            level=question.level,
            question=question.question,
            options=list(question.options),
            correct_option=question.correct_option,
        )
        for question in build_placement_questions(target_language)
    ]


@router.post("/api/onboarding/complete", response_model=OnboardingResultSchema)
def complete_onboarding(
    payload: CompleteOnboardingSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> OnboardingResultSchema:
    """Create (or adopt) the first child and start it at the placed level."""

    session_record = main.require_parent_session(request, session)
    user = get_request_user(request=request, session=session)
    user_id = session_record.user_id
    if payload.accept_terms is False:
        raise HTTPException(status_code=422, detail="Aceite os termos de uso para continuar.")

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

    if payload.accept_supervision and child_needs_supervision(child):
        child.supervision_accepted_at = datetime.utcnow()

    session.add(child)
    if user is not None:
        if payload.accept_terms:
            record_terms_acceptance(user)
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
