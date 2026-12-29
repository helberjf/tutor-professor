"""Routes under /api/parent/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
import os
import time
from deps import get_session
from deps import normalize_child_voice_preference
from deps import phrase_generation_service
from deps import tts_service
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from models.database import ChildProfile
from models.database import LessonItem
from schemas.schemas import ChildProfileSchema
from schemas.schemas import ChildProgressSummarySchema
from schemas.schemas import CreateChildProfileSchema
from schemas.schemas import GenerateLessonRequestSchema
from schemas.schemas import GenerateLessonResponseSchema
from schemas.schemas import LessonSchema
from schemas.schemas import ParentLoginSchema
from schemas.schemas import ParentSettingsUpdateSchema
from services.audience import resolve_age_group
from services.billing_service import upgrade_message
from sqlmodel import Session
from sqlmodel import select
from fastapi import APIRouter

import main
from main import (
    MAX_LESSONS_PER_REQUEST,
    REQUEST_TIME_BUDGET_SECONDS,
    _persist_generated_language_lesson,
    apply_birth_date,
    build_lesson_response,
    build_progress_for_child,
    child_age_group,
    child_profile_schema,
    clear_parent_session,
    create_parent_session,
    get_entitlement,
    get_next_lesson_day,
    get_request_user,
    validate_birth_date,
)


router = APIRouter()


@router.post("/api/parent/login")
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


@router.post("/api/parent/logout")
def parent_logout(
    request: Request,
    response: Response,
    session: Session = Depends(get_session),
) -> dict[str, str]:
    clear_parent_session(request=request, response=response, session=session)
    return {"status": "success"}


@router.get("/api/parent/settings", response_model=ChildProfileSchema)
def get_parent_settings(
    request: Request,
    session: Session = Depends(get_session),
) -> ChildProfileSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    return child_profile_schema(child)


@router.get("/api/parent/children", response_model=list[ChildProfileSchema])
def list_parent_children(
    request: Request,
    session: Session = Depends(get_session),
) -> list[ChildProfileSchema]:
    session_record = main.require_parent_session(request, session)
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


@router.get("/api/parent/progress", response_model=list[ChildProgressSummarySchema])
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


@router.post("/api/parent/children", response_model=ChildProfileSchema)
def create_parent_child(
    request: Request,
    payload: CreateChildProfileSchema,
    session: Session = Depends(get_session),
) -> ChildProfileSchema:
    session_record = main.require_parent_session(request, session)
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


@router.post("/api/parent/settings", response_model=ChildProfileSchema)
def update_parent_settings(
    request: Request,
    payload: ParentSettingsUpdateSchema,
    session: Session = Depends(get_session),
) -> ChildProfileSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)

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


@router.post("/api/parent/generate-lesson", response_model=GenerateLessonResponseSchema)
def generate_parent_lesson(
    request: Request,
    payload: GenerateLessonRequestSchema,
    session: Session = Depends(get_session),
) -> GenerateLessonResponseSchema:
    session_record = main.require_parent_session(request, session)
    ai_config = main._get_user_ai_config(session_record, session)

    if not phrase_generation_service.is_configured(ai_config):
        raise HTTPException(
            status_code=503,
            detail="Chave de API de IA não está configurada.",
        )

    child = main.get_requested_child(request=request, session=session)
    level = main.compute_and_update_child_level(session=session, child=child)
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
        except HTTPException:
            # Out of credit: keep what was generated before it ran out.
            if i == 0:
                raise
            break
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
