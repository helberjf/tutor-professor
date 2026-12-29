"""The shared collection: content written once, copied by every account.

Before asking the AI for a course outline, a lesson, extra questions or extra
flashcards, the curriculum routes look here. A hit is copied into the student's
own rows, so progress, answers and edits stay theirs and no credit is spent.

What may be stored is narrow on purpose, because strangers will read it:

* nothing produced from a student's own instructions, notes or edits;
* nothing whose prompt carried titles the student made up for other lessons;
* nothing answered by a custom AI address, which could return any text.
"""
from __future__ import annotations

import hashlib
import logging
import re
import unicodedata
from datetime import datetime

from sqlalchemy import update
from sqlmodel import Session, select

from models.database import (
    CodingReviewItem,
    ProgrammingFlashcard,
    ProgrammingQuestion,
    ProgrammingSubject,
    ProgrammingTopic,
    SharedCourse,
    SharedLesson,
    StudyDiscipline,
)
from services.coding_service import GENERAL_TRACK, normalize_front, programming_question_key
from services.phrase_generator_service import OPENAI_COMPATIBLE_BASE_URLS, AIProviderConfig

logger = logging.getLogger(__name__)

MAX_POOL = 60
_TRUSTED_BASE_URLS = {url.rstrip("/") for url in OPENAI_COMPATIBLE_BASE_URLS.values()} | {
    "https://generativelanguage.googleapis.com/v1beta",
}


def _fold(value: object) -> str:
    """Case, accents, punctuation and spacing do not make another subject; C++ and C# do."""
    text = unicodedata.normalize("NFKD", str(value or "")).casefold()
    text = "".join(char for char in text if not unicodedata.combining(char))
    return " ".join(re.findall(r"[^\W_]+[+#]*", text))


def _key(*parts: str) -> str:
    return hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()


def subject_scope(session: Session, subject: ProgrammingSubject) -> tuple[str, str, str]:
    """(track, discipline, subject): the names that identify a subject in the collection."""
    discipline = session.get(StudyDiscipline, subject.discipline_id) if subject.discipline_id else None
    return (subject.track, discipline.name if discipline else "", subject.name)


def course_key(scope: tuple[str, str, str]) -> str:
    return _key("course", scope[0], _fold(scope[1]), _fold(scope[2]))


def lesson_key(scope: tuple[str, str, str], title: str) -> str:
    return _key("lesson", scope[0], _fold(scope[1]), _fold(scope[2]), _fold(title))


def find_course(session: Session, scope: tuple[str, str, str]) -> SharedCourse | None:
    return session.exec(select(SharedCourse).where(SharedCourse.course_key == course_key(scope))).first()


def find_lesson(session: Session, scope: tuple[str, str, str], title: str) -> SharedLesson | None:
    if not _fold(title):
        return None
    return session.exec(select(SharedLesson).where(SharedLesson.lesson_key == lesson_key(scope, title))).first()


def trusted_provider(config: AIProviderConfig | None) -> bool:
    if config is None:
        return False
    return not config.base_url or config.base_url.rstrip("/") in _TRUSTED_BASE_URLS


def follows_course(course: SharedCourse | None, titles: list[str]) -> bool:
    """Whether every lesson the student has is one the shared course already names."""
    known = {_fold(title) for title in (course.titles if course else [])}
    return all(_fold(title) in known for title in titles)


def next_titles(course: SharedCourse | None, existing: list[str], count: int) -> list[str]:
    """The course's next lessons for this student, or nothing when the AI is needed."""
    if course is None or not follows_course(course, existing):
        return []
    have = {_fold(title) for title in existing}
    pending = [title for title in course.titles if _fold(title) not in have]
    # A published course ends where it ends; a planned one must cover the request.
    if course.listed or len(pending) >= count:
        return pending[:count]
    return []


# ── Copying into a student's own rows ────────────────────────────────────────


def _question_rows(lesson: SharedLesson, topic: ProgrammingTopic, child_id: int, known: set[str]) -> list:
    rows = []
    for item in lesson.questions or []:
        key = programming_question_key(item["question"])
        if key in known:
            continue
        known.add(key)
        rows.append(ProgrammingQuestion(
            topic_id=topic.id or 0, subject_id=topic.subject_id, child_id=child_id, question=item["question"],
            question_key=key, options=list(item["options"]), correct_option=item["correct_option"],
            explanation=item["explanation"],
        ))
    return rows


def _card_rows(lesson: SharedLesson, topic: ProgrammingTopic, child_id: int, known: set[str]) -> list:
    rows = []
    for item in lesson.flashcards or []:
        key = normalize_front(item["front"])
        if key in known:
            continue
        known.add(key)
        rows.append(ProgrammingFlashcard(
            topic_id=topic.id or 0, subject_id=topic.subject_id, child_id=child_id, front=item["front"],
            back=item["back"], code_example=item.get("code_example"),
        ))
    return rows


def _add_cards(session: Session, cards: list, child_id: int) -> None:
    session.add_all(cards)
    session.flush()
    now = datetime.utcnow()
    session.add_all(CodingReviewItem(flashcard_id=card.id or 0, child_id=child_id, next_review=now) for card in cards)


def _count_use(session: Session, model, row_ids: list[int]) -> None:
    session.execute(update(model).where(model.id.in_(row_ids)).values(use_count=model.use_count + 1))


def copy_lesson(session: Session, lesson: SharedLesson, topic: ProgrammingTopic, child_id: int) -> None:
    """Fill a topic from the collection, keeping whatever the student already has there."""
    topic.ai_content = lesson.ai_content
    topic.reading_progress = None
    topic.updated_at = datetime.utcnow()
    session.add(topic)
    session.flush()
    questions = set(session.exec(
        select(ProgrammingQuestion.question_key).where(ProgrammingQuestion.topic_id == topic.id)).all())
    fronts = {normalize_front(front) for front in session.exec(
        select(ProgrammingFlashcard.front).where(ProgrammingFlashcard.topic_id == topic.id)).all()}
    session.add_all(_question_rows(lesson, topic, child_id, questions))
    _add_cards(session, _card_rows(lesson, topic, child_id, fronts), child_id)
    _count_use(session, SharedLesson, [lesson.id or 0])


def add_topics(session: Session, subject: ProgrammingSubject, scope: tuple[str, str, str], titles: list[str],
               first_index: int) -> list[ProgrammingTopic]:
    """Create topics from titles, already filled where the collection has the lesson."""
    lessons = {row.lesson_key: row for row in session.exec(select(SharedLesson).where(
        SharedLesson.lesson_key.in_([lesson_key(scope, title) for title in titles]))).all()}
    pairs = [(ProgrammingTopic(subject_id=subject.id or 0, title=title, order_index=first_index + offset),
              lessons.get(lesson_key(scope, title))) for offset, title in enumerate(titles)]
    for topic, lesson in pairs:
        topic.ai_content = lesson.ai_content if lesson else None
        session.add(topic)
    session.flush()
    filled = [(topic, lesson) for topic, lesson in pairs if lesson]
    session.add_all(row for topic, lesson in filled for row in _question_rows(lesson, topic, subject.child_id, set()))
    _add_cards(session, [row for topic, lesson in filled
                         for row in _card_rows(lesson, topic, subject.child_id, set())], subject.child_id)
    if filled:
        _count_use(session, SharedLesson, [lesson.id or 0 for _, lesson in filled])
    return [topic for topic, _ in pairs]


def copy_course(session: Session, course: SharedCourse, subject: ProgrammingSubject) -> None:
    """Fill a new, empty subject with every lesson of a published course."""
    add_topics(session, subject, (course.track, course.discipline_name, course.subject_name), list(course.titles), 0)
    _count_use(session, SharedCourse, [course.id or 0])


def _pool_matches(lesson: SharedLesson | None, topic: ProgrammingTopic) -> bool:
    """Extra questions belong to the lesson text they were written from."""
    return lesson is not None and lesson.ai_content == topic.ai_content


def pooled_questions(session: Session, lesson: SharedLesson | None, topic: ProgrammingTopic, child_id: int,
                     existing: list[str], count: int = 5) -> list[ProgrammingQuestion]:
    if not _pool_matches(lesson, topic):
        return []
    rows = _question_rows(lesson, topic, child_id, {programming_question_key(text) for text in existing})
    if len(rows) < count:
        return []
    session.add_all(rows[:count])
    session.flush()
    return rows[:count]


def pooled_flashcards(session: Session, lesson: SharedLesson | None, topic: ProgrammingTopic, child_id: int,
                      existing: list[str], count: int = 5) -> list[ProgrammingFlashcard]:
    if not _pool_matches(lesson, topic):
        return []
    rows = _card_rows(lesson, topic, child_id, {normalize_front(front) for front in existing})
    if len(rows) < count:
        return []
    _add_cards(session, rows[:count], child_id)
    return rows[:count]


# ── Storing what the AI wrote ────────────────────────────────────────────────


def _question_data(rows: list) -> list[dict]:
    return [{"question": row.question, "options": list(row.options), "correct_option": row.correct_option,
             "explanation": row.explanation} for row in rows]


def _card_data(rows: list) -> list[dict]:
    return [{"front": row.front, "back": row.back, "code_example": row.code_example} for row in rows]


def _commit_quietly(session: Session, what: str) -> None:
    """Sharing is a bonus: the student's own content is saved before and never depends on it."""
    try:
        session.commit()
    except Exception:  # noqa: BLE001 - two accounts may store the same lesson at once
        session.rollback()
        logger.warning("Shared collection: could not store %s", what, exc_info=True)


def remember_lesson(session: Session, scope: tuple[str, str, str], topic: ProgrammingTopic,
                    questions: list, flashcards: list) -> None:
    if not topic.ai_content or not _fold(topic.title) or find_lesson(session, scope, topic.title) is not None:
        return
    session.add(SharedLesson(lesson_key=lesson_key(scope, topic.title), title=topic.title, ai_content=topic.ai_content,
                             questions=_question_data(questions), flashcards=_card_data(flashcards)))
    _commit_quietly(session, "a lesson")


def remember_titles(session: Session, scope: tuple[str, str, str], titles: list[str]) -> None:
    """Add lesson titles the AI chose to the course of this subject. A published one is never changed."""
    course = find_course(session, scope)
    if course is not None and course.listed:
        return
    if course is None:
        course = SharedCourse(course_key=course_key(scope), track=scope[0], discipline_name=scope[1],
                              subject_name=scope[2], titles=[])
    known = {_fold(title) for title in course.titles}
    course.titles = [*course.titles, *(title for title in titles if _fold(title) not in known)]
    course.updated_at = datetime.utcnow()
    session.add(course)
    _commit_quietly(session, "a course outline")


def remember_questions(session: Session, lesson: SharedLesson | None, topic: ProgrammingTopic,
                       existing: list[str], created: list[ProgrammingQuestion]) -> None:
    if not _pool_matches(lesson, topic) or len(lesson.questions) + len(created) > MAX_POOL:
        return
    known = {programming_question_key(item["question"]) for item in lesson.questions}
    if any(programming_question_key(text) not in known for text in existing):
        return
    lesson.questions = [*lesson.questions, *(item for item in _question_data(created)
                                             if programming_question_key(item["question"]) not in known)]
    lesson.updated_at = datetime.utcnow()
    session.add(lesson)
    _commit_quietly(session, "extra questions")


def remember_flashcards(session: Session, lesson: SharedLesson | None, topic: ProgrammingTopic,
                        existing: list[str], created: list[ProgrammingFlashcard]) -> None:
    if not _pool_matches(lesson, topic) or len(lesson.flashcards) + len(created) > MAX_POOL:
        return
    known = {normalize_front(item["front"]) for item in lesson.flashcards}
    if any(normalize_front(front) not in known for front in existing):
        return
    lesson.flashcards = [*lesson.flashcards, *(item for item in _card_data(created)
                                               if normalize_front(item["front"]) not in known)]
    lesson.updated_at = datetime.utcnow()
    session.add(lesson)
    _commit_quietly(session, "extra flashcards")


# ── Publishing (owner only, from scripts/publish_shared_courses.py) ──────────


def publish_subject(session: Session, subject: ProgrammingSubject, *, position: int = 0) -> SharedCourse:
    """Publish a subject for everybody: lessons, questions and flashcards, never notes or progress."""
    scope = subject_scope(session, subject)
    discipline = session.get(StudyDiscipline, subject.discipline_id) if subject.discipline_id else None
    topics = [topic for topic in session.exec(select(ProgrammingTopic).where(
        ProgrammingTopic.subject_id == subject.id).order_by(ProgrammingTopic.order_index, ProgrammingTopic.id)).all()
        if topic.ai_content]
    if not topics:
        raise ValueError(f"{subject.name!r} has no lesson with content to publish")
    if len({_fold(topic.title) for topic in topics}) != len(topics):
        raise ValueError(f"{subject.name!r} has two lessons with the same title")
    totals = [0, 0]
    for topic in topics:
        questions = _question_data(session.exec(select(ProgrammingQuestion).where(
            ProgrammingQuestion.topic_id == topic.id).order_by(ProgrammingQuestion.id)).all())
        cards = _card_data(session.exec(select(ProgrammingFlashcard).where(
            ProgrammingFlashcard.topic_id == topic.id).order_by(ProgrammingFlashcard.id)).all())
        totals = [totals[0] + len(questions), totals[1] + len(cards)]
        lesson = find_lesson(session, scope, topic.title) or SharedLesson(
            lesson_key=lesson_key(scope, topic.title), title=topic.title, ai_content=topic.ai_content)
        lesson.title, lesson.ai_content, lesson.updated_at = topic.title, topic.ai_content, datetime.utcnow()
        lesson.questions, lesson.flashcards = questions, cards
        session.add(lesson)
    course = find_course(session, scope) or SharedCourse(
        course_key=course_key(scope), track=scope[0], subject_name=scope[2])
    course.listed = True
    course.discipline_name, course.subject_name = scope[1], scope[2]
    course.discipline_description = discipline.description if discipline else None
    course.discipline_emoji = discipline.icon_emoji if discipline else None
    course.description, course.icon_emoji = subject.description, subject.icon_emoji
    course.relevance, course.exam_date, course.position = subject.relevance, subject.exam_date, position
    course.titles = [topic.title for topic in topics]
    course.question_count, course.flashcard_count = totals
    course.updated_at = datetime.utcnow()
    session.add(course)
    session.flush()
    return course


def listed_courses(session: Session, track: str) -> list[SharedCourse]:
    return list(session.exec(select(SharedCourse).where(
        SharedCourse.listed.is_(True), SharedCourse.track == track,
    ).order_by(SharedCourse.discipline_name, SharedCourse.position, SharedCourse.subject_name)).all())


def outline(session: Session, course: SharedCourse) -> list[dict]:
    """The lessons of a course with their text, for whoever reviews a report."""
    scope = (course.track, course.discipline_name, course.subject_name)
    lessons = [lesson for title in course.titles if (lesson := find_lesson(session, scope, title))]
    return [{"id": course.id, "name": course.subject_name, "lessons": [
        {"title": lesson.title, "text": "\n\n".join(
            f"{section.get('title', '')}\n{section.get('body', '')}" for section in lesson.ai_content.get("sections", []))}
        for lesson in lessons]}]


def owned_subject(session: Session, child_id: int, scope: tuple[str, str, str]) -> ProgrammingSubject | None:
    """The student's subject with the same names, so a course is never copied twice."""
    wanted = course_key(scope)
    return next((subject for subject in session.exec(select(ProgrammingSubject).where(
        ProgrammingSubject.child_id == child_id, ProgrammingSubject.track == scope[0])).all()
        if course_key(subject_scope(session, subject)) == wanted), None)


def discipline_for_course(session: Session, course: SharedCourse, child_id: int) -> int | None:
    """The student's discipline the course goes into, created from the course when missing."""
    if course.track != GENERAL_TRACK:
        return None
    for discipline in session.exec(select(StudyDiscipline).where(StudyDiscipline.child_id == child_id)).all():
        if _fold(discipline.name) == _fold(course.discipline_name):
            return discipline.id
    discipline = StudyDiscipline(child_id=child_id, name=course.discipline_name or course.subject_name,
                                 description=course.discipline_description, icon_emoji=course.discipline_emoji)
    session.add(discipline)
    session.flush()
    return discipline.id
