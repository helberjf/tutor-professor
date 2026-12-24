"""Routes under /api/quiz/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
from datetime import datetime
from deps import get_session
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from learning import add_daily_activity
from models.database import Lesson
from models.database import QuizAttempt
from schemas.schemas import QuizSchema
from schemas.schemas import QuizSubmitResponseSchema
from schemas.schemas import QuizSubmitSchema
from sqlmodel import Session
from fastapi import APIRouter

import main
from main import (
    build_quiz_encouragement,
    build_quiz_from_lesson_content,
    content_service,
    get_current_lesson,
    list_accessible_lessons,
    update_streak,
)


router = APIRouter()


@router.get("/api/quiz/today", response_model=QuizSchema)
def get_today_quiz(
    request: Request,
    lesson_id: int | None = None,
    session: Session = Depends(get_session),
) -> QuizSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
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


@router.post("/api/quiz/submit", response_model=QuizSubmitResponseSchema)
def submit_quiz(
    payload: QuizSubmitSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> QuizSubmitResponseSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    # The lesson may have been deleted while the quiz was open. The result counts
    # all the same, without a link to a lesson that is gone.
    lesson = session.get(Lesson, payload.lesson_id) if payload.lesson_id else None
    lesson_id = lesson.id if lesson else None
    attempt = QuizAttempt(
        lesson_id=lesson_id,
        score=payload.score,
        total_questions=payload.total_questions,
        child_id=child.id,
    )
    update_streak(child=child, now=datetime.utcnow())

    # Calcula a pontuação percentual
    score_percentage = (payload.score / payload.total_questions * 100) if payload.total_questions > 0 else 0
    
    # Obtém o título da lição se disponível
    quiz_title = f"Quiz: {lesson.title}" if lesson else "Quiz"

    # Registra atividade no histórico diário
    add_daily_activity(
        session,
        child_id=child.id or 0,
        activity_type="quiz",
        activity_title=quiz_title,
        activity_id=lesson_id,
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
