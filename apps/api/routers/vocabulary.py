"""Routes under /api/vocabulary: the student's words in each language."""
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlmodel import Session

import main
from deps import get_session
from models.database import ReviewItem
from schemas.schemas import (
    CreateWordSchema,
    UpdateWordSchema,
    VocabularySchema,
    VocabularyWordSchema,
)
from services import vocabulary_service
from services.study_log_service import STUDY_LANGUAGE_LABELS_PT


router = APIRouter()

DUPLICATE_WORD = "Essa palavra já está na sua lista."


def _word_schema(item: ReviewItem) -> VocabularyWordSchema:
    return VocabularyWordSchema(
        id=item.id or 0,
        word_en=item.word_en,
        word_pt=item.word_pt,
        status=vocabulary_service.word_status(item),
        streak=item.streak,
        error_count=item.error_count,
        is_hard=item.is_hard,
        is_custom=item.is_custom,
    )


def _owned_word(session: Session, word_id: int, child_id: int) -> ReviewItem:
    item = session.get(ReviewItem, word_id)
    if item is None or item.child_id != child_id:
        raise HTTPException(status_code=404, detail="Palavra não encontrada.")
    return item


def _required_text(value: str, detail: str) -> str:
    text = vocabulary_service.clean_word(value)
    if not text:
        raise HTTPException(status_code=422, detail=detail)
    return text


@router.get("/api/vocabulary", response_model=VocabularySchema)
def get_vocabulary(
    request: Request,
    language: str = Query(default="", max_length=40),
    word_filter: Literal["all", "hard", "learning", "learned", "custom"] = Query(default="all", alias="filter"),
    q: str = Query(default="", max_length=120),
    before_id: Optional[int] = Query(default=None, gt=0, le=2_147_483_647),
    limit: int = Query(default=30, ge=0, le=100, description="0 returns only the counts."),
    session: Session = Depends(get_session),
) -> VocabularySchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    selected = language.strip() or child.target_language
    items, total, has_more = vocabulary_service.list_words(
        session, child_id, selected, word_filter=word_filter, search=q, before_id=before_id, limit=limit
    )
    return VocabularySchema(
        language=selected,
        study_language=child.target_language,
        learned_streak=vocabulary_service.LEARNED_STREAK,
        languages=vocabulary_service.count_words_by_language(session, child_id),
        items=[_word_schema(item) for item in items],
        total=total,
        has_more=has_more,
    )


@router.post("/api/vocabulary", response_model=VocabularyWordSchema, status_code=201)
def create_word(
    payload: CreateWordSchema, request: Request, session: Session = Depends(get_session)
) -> VocabularyWordSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    language = (payload.language or "").strip() or child.target_language
    if language not in STUDY_LANGUAGE_LABELS_PT and language != child.target_language:
        raise HTTPException(status_code=422, detail="Escolha um idioma da lista.")
    word = _required_text(payload.word_en, "Escreva a palavra.")
    translation = _required_text(payload.word_pt, "Escreva a tradução.")
    try:
        item = vocabulary_service.add_word(
            session, child.id or 0, language, word, translation, is_hard=payload.is_hard
        )
    except vocabulary_service.DuplicateWord as exc:
        raise HTTPException(status_code=409, detail=DUPLICATE_WORD) from exc
    session.commit()
    session.refresh(item)
    return _word_schema(item)


@router.patch("/api/vocabulary/{word_id}", response_model=VocabularyWordSchema)
def update_word(
    word_id: int, payload: UpdateWordSchema, request: Request, session: Session = Depends(get_session)
) -> VocabularyWordSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    item = _owned_word(session, word_id, child.id or 0)
    if payload.word_en is not None or payload.word_pt is not None:
        if not item.is_custom:
            raise HTTPException(status_code=409, detail="Só dá para editar palavras que você cadastrou.")
        word = None if payload.word_en is None else _required_text(payload.word_en, "Escreva a palavra.")
        translation = None if payload.word_pt is None else _required_text(payload.word_pt, "Escreva a tradução.")
        try:
            vocabulary_service.rename_word(session, item, word, translation)
        except vocabulary_service.DuplicateWord as exc:
            raise HTTPException(status_code=409, detail=DUPLICATE_WORD) from exc
    if payload.is_hard is not None:
        vocabulary_service.set_hard(item, payload.is_hard)
    session.add(item)
    session.commit()
    session.refresh(item)
    return _word_schema(item)


@router.delete("/api/vocabulary/{word_id}", status_code=204)
def delete_word(word_id: int, request: Request, session: Session = Depends(get_session)) -> None:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    item = _owned_word(session, word_id, child.id or 0)
    # A lesson word would come back the next time the lesson is finished.
    if not item.is_custom:
        raise HTTPException(status_code=409, detail="Só dá para excluir palavras que você cadastrou.")
    session.delete(item)
    session.commit()
