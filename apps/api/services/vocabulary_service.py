"""The student's own word list: what was learned in each language, and what they added.

Every word lives in ReviewItem, whether a lesson taught it or the student typed
it in, so one list feeds the count, the screen and the reviews.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import case, func, or_
from sqlmodel import Session, select

from models.database import ReviewItem

# Right answers in a row that make a word "learned". Three, because the quick
# review offers three options: one lucky guess must not count. A mistake zeroes
# the streak, and the word stops counting until it is known again.
LEARNED_STREAK = 3


class DuplicateWord(ValueError):
    """The word is already on the list of this language."""


def clean_word(value: str) -> str:
    """One line, single spaces, no control characters."""
    printable = "".join(char for char in value if char.isprintable() or char.isspace())
    return " ".join(printable.split())


def word_status(item: ReviewItem) -> str:
    if item.streak >= LEARNED_STREAK:
        return "learned"
    return "learning" if item.attempt_count else "new"


def count_words_by_language(session: Session, child_id: int) -> list[dict[str, object]]:
    rows = session.exec(
        select(
            ReviewItem.target_language,
            func.count(),
            func.sum(case((ReviewItem.streak >= LEARNED_STREAK, 1), else_=0)),
            func.sum(case((ReviewItem.is_hard.is_(True), 1), else_=0)),
        )
        .where(ReviewItem.child_id == child_id)
        .group_by(ReviewItem.target_language)
    ).all()
    counts = [
        {"language": language, "total": total, "learned": int(learned or 0), "hard": int(hard or 0)}
        for language, total, learned, hard in rows
    ]
    return sorted(counts, key=lambda row: (-row["total"], row["language"]))


def list_words(
    session: Session,
    child_id: int,
    language: str,
    *,
    word_filter: str = "all",
    search: str = "",
    before_id: int | None = None,
    limit: int = 30,
) -> tuple[list[ReviewItem], int, bool]:
    """Words newest first, how many match in total, and whether there are more.

    The next page starts after the last word seen, not after a number of rows:
    unmarking or deleting a word would shift the rows and hide one of them.
    """
    conditions = [ReviewItem.child_id == child_id, ReviewItem.target_language == language]
    if word_filter == "hard":
        conditions.append(ReviewItem.is_hard.is_(True))
    elif word_filter == "custom":
        conditions.append(ReviewItem.is_custom.is_(True))
    elif word_filter == "learned":
        conditions.append(ReviewItem.streak >= LEARNED_STREAK)
    elif word_filter == "learning":
        conditions.append(ReviewItem.streak < LEARNED_STREAK)
    text = clean_word(search)
    if text:
        conditions.append(
            or_(
                ReviewItem.word_en.icontains(text, autoescape=True),
                ReviewItem.word_pt.icontains(text, autoescape=True),
            )
        )
    total = session.exec(select(func.count(ReviewItem.id)).where(*conditions)).one()
    if limit <= 0:
        return [], total, total > 0
    if before_id is not None:
        conditions.append(ReviewItem.id < before_id)
    items = session.exec(
        select(ReviewItem).where(*conditions).order_by(ReviewItem.id.desc()).limit(limit + 1)
    ).all()
    return list(items[:limit]), total, len(items) > limit


def _require_new_word(
    session: Session, child_id: int, language: str, word: str, ignore_id: int | None = None
) -> None:
    # Compared here and not in SQL: SQLite only lowers ASCII, so "Été" and "été"
    # would pass for two words there and one on Postgres.
    known = session.exec(
        select(ReviewItem.id, ReviewItem.word_en).where(
            ReviewItem.child_id == child_id, ReviewItem.target_language == language
        )
    ).all()
    if any(clean_word(text).casefold() == word.casefold() for item_id, text in known if item_id != ignore_id):
        raise DuplicateWord(word)


def add_word(
    session: Session, child_id: int, language: str, word: str, translation: str, is_hard: bool = False
) -> ReviewItem:
    _require_new_word(session, child_id, language, word)
    item = ReviewItem(
        child_id=child_id,
        word_en=word,
        word_pt=translation,
        target_language=language,
        difficulty_score=0.45,
        next_review=datetime.utcnow(),
        is_hard=is_hard,
        is_custom=True,
    )
    session.add(item)
    return item


def rename_word(session: Session, item: ReviewItem, word: str | None, translation: str | None) -> None:
    if word is not None and word != item.word_en:
        _require_new_word(session, item.child_id or 0, item.target_language, word, ignore_id=item.id)
        item.word_en = word
    if translation is not None:
        item.word_pt = translation


def set_hard(item: ReviewItem, is_hard: bool) -> None:
    """Mark or unmark a word. A word marked now is asked in the very next review."""
    if is_hard and not item.is_hard:
        item.next_review = min(item.next_review, datetime.utcnow())
    item.is_hard = is_hard
