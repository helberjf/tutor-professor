"""Routes under /api/review/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
from datetime import datetime
from deps import get_session
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Query
from fastapi import Request
from learning import add_daily_activity
from models.database import Lesson
from schemas.schemas import ReviewAttemptSchema
from schemas.schemas import ReviewResultSchema
from schemas.schemas import ReviewSessionSchema
from services.language_question_service import register_lesson_question_attempt
from services.review_service import build_mixed_review_cards
from services.review_service import build_review_cards
from services.review_service import count_due_mixed_review_items
from services.review_service import count_due_review_items
from services.review_service import register_review_attempt
from sqlmodel import Session
from fastapi import APIRouter

import main


router = APIRouter()


@router.get("/api/review", response_model=ReviewSessionSchema)
def get_review_session(
    request: Request,
    limit: int = 5,
    vocabulary_only: bool = Query(
        default=False,
        description="Return only vocabulary cards for vocabulary-only review clients.",
    ),
    session: Session = Depends(get_session),
) -> ReviewSessionSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    if vocabulary_only:
        return ReviewSessionSchema(
            total_due=count_due_review_items(
                session=session, child_id=child_id, target_language=child.target_language
            ),
            items=build_review_cards(
                session=session,
                child_id=child_id,
                limit=limit,
                target_language=child.target_language,
            ),
        )
    return ReviewSessionSchema(
        total_due=count_due_mixed_review_items(
            session=session, child_id=child_id, target_language=child.target_language
        ),
        items=build_mixed_review_cards(
            session=session,
            child_id=child_id,
            limit=limit,
            target_language=child.target_language,
        ),
    )


@router.post("/api/review/attempt", response_model=ReviewResultSchema)
def submit_review_attempt(
    payload: ReviewAttemptSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ReviewResultSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    if payload.card_type == "lesson_question":
        try:
            reviewed_item = register_lesson_question_attempt(
                session=session,
                child_id=child.id or 0,
                lesson_question_id=payload.lesson_question_id or 0,
                correct=payload.correct,
            )
        except ValueError as exc:
            raise HTTPException(status_code=404, detail="Pergunta da lição não encontrada.") from exc
        card_id = reviewed_item.id or 0
        activity_title = f"Review: {reviewed_item.front}"
        lesson = session.get(Lesson, reviewed_item.lesson_id)
        activity_details = {
            "card_type": "lesson_question",
            "lesson_question_id": card_id,
            "lesson_id": reviewed_item.lesson_id,
            "question": reviewed_item.front,
            "subject_name": lesson.theme if lesson else "Inglês",
            "topic_name": lesson.title if lesson else "Revisão de vocabulário",
            "correct": payload.correct,
        }
    else:
        try:
            reviewed_item = register_review_attempt(
                session=session,
                child_id=child.id or 0,
                word_en=payload.word_en or "",
                word_pt=payload.word_pt or "",
                correct=payload.correct,
                review_item_id=payload.review_item_id,
                target_language=child.target_language,
            )
        except ValueError as exc:
            raise HTTPException(status_code=404, detail="Item de revisão não encontrado.") from exc
        card_id = reviewed_item.id or 0
        activity_title = f"Review: {reviewed_item.word_en}"
        activity_details = {
            "card_type": "vocabulary",
            "review_item_id": card_id,
            "word_en": reviewed_item.word_en,
            "word_pt": reviewed_item.word_pt,
            "subject_name": "Inglês",
            "topic_name": "Vocabulário",
            "correct": payload.correct,
        }
    child.last_activity = datetime.utcnow()

    # Registra atividade de review no histórico diário
    add_daily_activity(
        session,
        child_id=child.id or 0,
        activity_type="review",
        activity_title=activity_title,
        activity_id=None,
        result_score=100.0 if payload.correct else 0.0,
        result_details=activity_details,
    )

    session.add(child)
    session.add(reviewed_item)
    session.commit()
    session.refresh(reviewed_item)

    return ReviewResultSchema(
        card_type=payload.card_type,
        card_id=card_id,
        difficulty_score=reviewed_item.difficulty_score,
        next_review=reviewed_item.next_review,
        error_count=reviewed_item.error_count,
        correct_count=reviewed_item.correct_count,
    )
