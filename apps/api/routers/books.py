"""Routes under /api/books/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
import json
from dataclasses import replace
from datetime import datetime
from deps import get_session
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from models.database import Book
from models.database import BookPage
from schemas.schemas import BookOutlineSchema
from schemas.schemas import BookPageSchema
from schemas.schemas import BookSchema
from schemas.schemas import BookSummarySchema
from schemas.schemas import GenerateBookOutlineRequestSchema
from schemas.schemas import GenerateBookPageRequestSchema
from schemas.schemas import GenerateBookRequestSchema
from schemas.schemas import GeneratedBookPageDraftSchema
from schemas.schemas import StartBookFromOutlineRequestSchema
from sqlmodel import Session
from sqlmodel import select
from fastapi import APIRouter

import main
from main import (
    _build_book_page_schema,
    _build_book_schema,
    book_generation_service,
    child_age_group,
)


router = APIRouter()


@router.get("/api/books", response_model=list[BookSummarySchema])
def list_books(
    request: Request,
    session: Session = Depends(get_session),
) -> list[BookSummarySchema]:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    # Return shared books at the child's current level (visible to everyone at that level)
    books = session.exec(
        select(Book)
        .where(Book.child_id == None, Book.level == child.current_level)
        .order_by(Book.created_at.desc())
    ).all()
    return [
        BookSummarySchema(
            id=b.id or 0,
            title=b.title,
            theme=b.theme,
            level=b.level,
            num_pages=b.num_pages,
            created_at=b.created_at.isoformat(),
        )
        for b in books
    ]


@router.get("/api/books/{book_id}", response_model=BookSchema)
def get_book(
    book_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> BookSchema:
    main.require_parent_session(request, session)
    book = session.get(Book, book_id)
    # Shared books (child_id=None) are readable by any authenticated user
    if book is None:
        raise HTTPException(status_code=404, detail="Livro não encontrado.")
    pages = session.exec(select(BookPage).where(BookPage.book_id == book_id)).all()
    return _build_book_schema(book, list(pages))


@router.post("/api/books/generate", response_model=BookSchema)
def generate_book(
    payload: GenerateBookRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> BookSchema:
    session_record = main.require_parent_session(request, session)
    ai_config = main._get_user_ai_config(session_record, session)
    if session_record.user_id is not None and ai_config is None:
        raise HTTPException(
            status_code=403,
            detail="Configure uma chave de API de IA na sua conta antes de gerar livros.",
        )
    if not book_generation_service.is_configured(ai_config):
        raise HTTPException(
            status_code=503,
            detail="Chave de API de IA não está configurada.",
        )

    child = main.get_requested_child(request=request, session=session)

    # Resolve level: 0 means use child's current level
    level = payload.level if payload.level > 0 else main.compute_and_update_child_level(
        session=session, child=child
    )

    # ── Check shared pool before generating ──────────────────────────────────
    theme_lower = (payload.theme or "").strip().lower()
    requested_pages = payload.num_pages
    shared_at_level = session.exec(
        select(Book)
        .where(
            Book.child_id == None,
            Book.level == level,
            Book.num_pages == requested_pages,
            Book.target_language == child.target_language,
        )
        .order_by(Book.created_at.desc())
    ).all()

    if shared_at_level:
        if not theme_lower:
            # No theme specified: return a random book from the pool with exact page count
            candidate = shared_at_level[0]
            pages = session.exec(select(BookPage).where(BookPage.book_id == candidate.id)).all()
            return _build_book_schema(candidate, list(pages))
        else:
            # Theme specified: return a book with a matching theme if one exists
            match = next((b for b in shared_at_level if b.theme.lower() == theme_lower), None)
            if match:
                pages = session.exec(select(BookPage).where(BookPage.book_id == match.id)).all()
                return _build_book_schema(match, list(pages))

    if payload.num_pages > 1:
        raise HTTPException(status_code=400, detail="Crie o roteiro e gere uma página por vez para limitar o uso de IA.")

    # ── Generate a new shared book ────────────────────────────────────────────
    try:
        draft = book_generation_service.generate_book(
            level=level,
            num_pages=payload.num_pages,
            theme=payload.theme or None,
            age_group=child_age_group(child),
            target_language=child.target_language,
            ai_config=ai_config,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    book = Book(
        child_id=None,  # shared — visible to all users at this level
        title=draft.title,
        theme=draft.theme,
        level=level,
        num_pages=len(draft.pages),
        target_language=child.target_language,
    )
    session.add(book)
    session.commit()
    session.refresh(book)

    pages: list[BookPage] = []
    for page_draft in draft.pages:
        vocab_json = json.dumps(page_draft.vocabulary, ensure_ascii=False)
        page = BookPage(
            book_id=book.id or 0,
            page_number=page_draft.page_number,
            text_en=page_draft.text_en,
            text_pt=page_draft.text_pt,
            vocabulary_json=vocab_json,
        )
        session.add(page)
        pages.append(page)

    session.commit()
    for page in pages:
        session.refresh(page)

    return _build_book_schema(book, pages)


@router.post("/api/books/outline", response_model=BookOutlineSchema)
def generate_book_outline(
    payload: GenerateBookOutlineRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> BookOutlineSchema:
    session_record = main.require_parent_session(request, session)
    ai_config = main._get_user_ai_config(session_record, session)
    if session_record.user_id is not None and ai_config is None:
        raise HTTPException(status_code=403, detail="Configure uma chave de API de IA na sua conta antes de gerar livros.")
    if not book_generation_service.is_configured(ai_config):
        raise HTTPException(status_code=503, detail="Chave de API de IA não está configurada.")

    child = main.get_requested_child(request=request, session=session)
    level = payload.level if payload.level > 0 else main.compute_and_update_child_level(session=session, child=child)
    try:
        return book_generation_service.generate_outline(
            level=level,
            num_pages=payload.num_pages,
            theme=payload.theme or None,
            target_language=child.target_language,
            ai_config=ai_config,
            age_group=child_age_group(child),
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/api/books/start", response_model=BookSchema, status_code=201)
def start_book_from_outline(
    payload: StartBookFromOutlineRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> BookSchema:
    main.require_parent_session(request, session)
    now = datetime.utcnow()
    book = Book(
        child_id=None,
        title=payload.title.strip()[:200],
        theme=payload.theme.strip()[:80],
        level=payload.level,
        num_pages=payload.num_pages,
        target_language=payload.target_language,
        created_at=now,
    )
    session.add(book)
    session.commit()
    session.refresh(book)
    return _build_book_schema(book, [])


@router.post("/api/books/{book_id}/pages", response_model=BookPageSchema, status_code=201)
def generate_and_add_book_page(
    book_id: int,
    payload: GenerateBookPageRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> BookPageSchema:
    session_record = main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    if main.jobs.requested(request):
        return main.jobs.submit(session, "page", session_record, child, dict(book_id=book_id, payload=payload),
                                module="books", identity=[book_id, payload.page_number])
    return run_book_page(session, session_record, child, book_id, payload)


def run_book_page(session, session_record, child, book_id, payload):
    child_id, age_group = child.id, child_age_group(child)
    book = session.get(Book, book_id)
    if book is None or (book.child_id is not None and book.child_id != child_id):
        raise HTTPException(status_code=404, detail="Livro não encontrado.")
    saved = session.exec(select(BookPage).where(
        BookPage.book_id == book_id, BookPage.page_number == payload.page_number,
    )).first()
    if saved is not None:
        return _build_book_page_schema(saved)
    # Resolving daily credits can commit, so it must precede the advisory lock.
    ai_config = main._get_user_ai_config(session_record, session)
    if session_record.user_id is not None and ai_config is None:
        raise HTTPException(status_code=403, detail="Configure uma chave de API de IA na sua conta.")
    if not book_generation_service.is_configured(ai_config):
        raise HTTPException(status_code=503, detail="Chave de API de IA não está configurada.")
    # Release the authentication write before waiting for another generator.
    session.commit()
    with main._generation_lock(session, "book_page", book_id):
        book = session.get(Book, book_id)
        if book is None or (book.child_id is not None and book.child_id != child_id):
            raise HTTPException(status_code=404, detail="Livro não encontrado.")
        if payload.page_number > book.num_pages:
            raise HTTPException(status_code=400, detail="Este livro já atingiu o limite de páginas.")
        existing_pages = list(session.exec(
            select(BookPage).where(BookPage.book_id == book_id).order_by(BookPage.page_number)
        ).all())
        saved = next((page for page in existing_pages if page.page_number == payload.page_number), None)
        if saved is not None:
            return _build_book_page_schema(saved)
        if len(existing_pages) >= book.num_pages:
            raise HTTPException(status_code=400, detail="Este livro já está completo.")
        if book.num_pages > 5 or payload.page_number != len(existing_pages) + 1:
            raise HTTPException(status_code=409, detail="Gere uma página por vez, na ordem, até o limite de 5 páginas.")
        if any(getattr(payload.outline, key) != getattr(book, key)
               for key in ("title", "theme", "level", "num_pages", "target_language")):
            raise HTTPException(status_code=400, detail="O roteiro não corresponde ao livro salvo.")

        context_pages = [GeneratedBookPageDraftSchema(
            page_number=page.page_number, text_en=page.text_en[:800], text_pt=page.text_pt[:800],
            vocabulary=[str(word)[:40] for word in _build_book_page_schema(page).vocabulary[:5]],
        ) for page in existing_pages[-3:]]
        # A provider hook may commit. Defer it until the page is flushed so that
        # releasing the advisory lock always exposes the cached page to waiters.
        on_success = ai_config.on_success if ai_config else None
        provider_answered = False
        def note_provider_answer() -> None:
            nonlocal provider_answered
            provider_answered = True
        # The credit is taken and refunded on a session of its own: a commit on
        # this one would release the lock while the page is still being written.
        def on_billing_session(hook):
            if hook is None:
                return None
            def run() -> None:
                with Session(session.get_bind()) as billing_session:
                    hook(billing_session)
            return run
        generation_config = replace(
            ai_config, on_success=note_provider_answer,
            on_start=on_billing_session(ai_config.on_start),
            on_failure=on_billing_session(ai_config.on_failure),
        ) if ai_config else None
        try:
            page_draft = book_generation_service.generate_page(
                level=book.level, outline=payload.outline, page_number=payload.page_number,
                context_pages=context_pages, target_language=book.target_language,
                ai_config=generation_config, age_group=age_group,
            )
        except RuntimeError as exc:
            # Invalid JSON still used provider tokens. Preserve existing credit
            # and usage semantics, while a failed provider call costs no credit.
            if provider_answered and on_success is not None:
                on_success()
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        page = BookPage(
            book_id=book.id or 0, page_number=page_draft.page_number,
            text_en=page_draft.text_en, text_pt=page_draft.text_pt,
            vocabulary_json=json.dumps(page_draft.vocabulary, ensure_ascii=False),
        )
        session.add(page)
        session.flush()
        if provider_answered and on_success is not None:
            on_success()
        session.commit()
        session.refresh(page)
        return _build_book_page_schema(page)
