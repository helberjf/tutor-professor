"""Routes under /api/lessons/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
from datetime import datetime
from deps import get_session
from deps import phrase_generation_service
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from learning import add_daily_activity
from models.database import Lesson
from models.database import LessonQuestion
from schemas.schemas import GenerateLessonQuestionsSchema
from schemas.schemas import LessonQuestionSchema
from schemas.schemas import LessonSchema
from schemas.schemas import LessonSummarySchema
from services.language_question_service import build_language_questions_prompt
from services.language_question_service import front_key_for
from services.language_question_service import validate_language_question_batch
from services.review_service import seed_review_items_for_lesson
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session
from sqlmodel import select
from fastapi import APIRouter

import main
from main import (
    _ensure_lesson_question_capacity,
    _extract_json_object,
    auto_generate_lesson_for_child,
    build_lesson_response,
    ensure_offline_lesson_questions,
    get_child_completed_lesson_map,
    get_current_lesson,
    get_lesson_items,
    get_or_create_lesson_progress,
    lessons_in_language,
    list_accessible_lessons,
    sync_lesson_log_entry,
    update_streak,
)


router = APIRouter()


@router.get("/api/lessons", response_model=list[LessonSummarySchema])
def list_all_lessons(request: Request, session: Session = Depends(get_session)) -> list[LessonSummarySchema]:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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


@router.get("/api/lesson/next", response_model=LessonSchema)
def get_next_lesson(request: Request, session: Session = Depends(get_session)) -> LessonSchema:
    """Returns the next incomplete lesson without generating — 404 if all done."""
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    lesson = get_current_lesson(session=session, child_id=child.id or 0, child_level=child.current_level, target_language=child.target_language)
    if lesson is None:
        raise HTTPException(status_code=404, detail="Nenhuma lição pendente")
    return build_lesson_response(session=session, lesson=lesson, child_id=child.id or 0)


@router.get("/api/lesson/today", response_model=LessonSchema)
def get_today_lesson(request: Request, session: Session = Depends(get_session)) -> LessonSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    lesson = get_current_lesson(session=session, child_id=child.id or 0, child_level=child.current_level, target_language=child.target_language)
    if lesson is None:
        lesson = auto_generate_lesson_for_child(session=session, child=child)
    return build_lesson_response(session=session, lesson=lesson, child_id=child.id or 0)


@router.get("/api/lesson/{lesson_id}", response_model=LessonSchema)
def get_lesson_by_id(lesson_id: int, request: Request, session: Session = Depends(get_session)) -> LessonSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    lesson = session.get(Lesson, lesson_id)
    accessible_lesson_ids = {item.id or 0 for item in list_accessible_lessons(session=session, child_id=child.id or 0, child_level=child.current_level, target_language=child.target_language)}
    if lesson is None or (lesson.id or 0) not in accessible_lesson_ids:
        raise HTTPException(status_code=404, detail="Lição não encontrada")
    return build_lesson_response(session=session, lesson=lesson, child_id=child.id or 0)


@router.post(
    "/api/lessons/{lesson_id}/questions/generate",
    response_model=list[LessonQuestionSchema],
)
def generate_lesson_questions(
    lesson_id: int,
    payload: GenerateLessonQuestionsSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> list[LessonQuestionSchema]:
    user_session = main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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

    ai_config = main._get_user_ai_config(user_session, session)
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
    with main._generation_lock(session, "lesson_question", child_id, lesson_id):
        try:
            current_child = main.get_requested_child(request=request, session=session)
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


@router.post("/api/lesson/complete")
def complete_lesson(lesson_id: int, request: Request, session: Session = Depends(get_session)) -> dict[str, str]:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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
