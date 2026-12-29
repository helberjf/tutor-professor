"""The public repository: disciplines an adult chose to publish, read live.

Nothing is copied when somebody publishes. Readers see the author's own rows,
so turning a discipline private, or deleting the account, removes it at once.
Whoever takes a subject gets rows of their own, which stay with them.

Who and what stays out, checked again on every read:

* a minor's profile neither publishes nor browses;
* notes, progress, answers and the student's instructions for the AI;
* whole subjects written from those instructions, because the text may repeat them;
* lessons, questions and flashcards that carry a contact or the student's name.
"""
from __future__ import annotations

import json
import re
from datetime import datetime

from pydantic import ValidationError
from sqlalchemy import update
from sqlmodel import Session, select

from models.database import (
    ChildProfile,
    ContentReport,
    DisciplinePublication,
    ProgrammingFlashcard,
    ProgrammingQuestion,
    ProgrammingSubject,
    ProgrammingTopic,
    SharedCourse,
    SharedLesson,
    StudyDiscipline,
    User,
)
from schemas.schemas import TopicAIContentSchema
from services import demo_account, shared_collection_service as shared
from services.audience import requires_adult_supervision
from services.coding_service import GENERAL_TRACK

REPORT_REASONS = {"wrong", "offensive", "personal_data", "copyright", "other"}
# This many accounts hide a discipline until the administrator looks at it.
AUTO_HIDE_REPORTS = 3
PAGE_SIZE = 10

_CONTACT_RES = (
    re.compile(r"[\w.+-]+@(?!(?:exemplo|example|empresa|email|teste|test)\b)[\w-]+(?:\.[\w-]+)+", re.IGNORECASE),
    re.compile(r"\(\d{2}\)\s?9?\d{4}[-\s]?\d{4}\b"),
    re.compile(r"(?<!\d)\d{2}\s9\d{4}-?\d{4}(?!\d)"),
    re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),
)


def is_adult(child: ChildProfile) -> bool:
    return not requires_adult_supervision(child.birth_date, child.age_group)


def can_publish(session: Session, child: ChildProfile) -> bool:
    user = session.get(User, child.user_id) if child.user_id else None
    return user is not None and is_adult(child) and not demo_account.is_demo_email(user.email)


class PersonalData:
    """Finds what would tell strangers who the author is."""

    def __init__(self, session: Session, child: ChildProfile) -> None:
        user = session.get(User, child.user_id) if child.user_id else None
        full = f"{user.first_name} {user.last_name}" if user else ""
        # A first name alone also names saints, kings and characters of a lesson,
        # so the profile's name only counts in what the student typed. A surname
        # alone never does: "Campos elétricos" is a subject, not a person.
        self._full = self._words([full, user.email if user else ""])
        self._typed = self._words([full, child.name])

    @staticmethod
    def _words(names: list[str]) -> re.Pattern[str] | None:
        names = [re.escape(" ".join(name.split())) for name in names if len(name.strip()) > 2]
        return re.compile(rf"(?<!\w)(?:{'|'.join(names)})(?!\w)", re.IGNORECASE) if names else None

    def in_content(self, *texts: object) -> bool:
        text = "\n".join(str(item) for item in texts if item)
        return any(rule.search(text) for rule in _CONTACT_RES) or bool(self._full and self._full.search(text))

    def in_names(self, *texts: object) -> bool:
        text = "\n".join(str(item) for item in texts if item)
        return self.in_content(text) or bool(self._typed and self._typed.search(text))


def _own_instructions(subject: ProgrammingSubject) -> bool:
    """Whether the student wrote AI instructions; seeded courses keep a revision there instead."""
    text = (subject.context or "").strip()
    if not text:
        return False
    try:
        data = json.loads(text)
    except ValueError:
        return True
    return not (isinstance(data, dict) and (not data or "catalog_sha256" in data))


def publication_of(session: Session, discipline_id: int) -> DisciplinePublication | None:
    return session.exec(select(DisciplinePublication).where(
        DisciplinePublication.discipline_id == discipline_id)).first()


def _open_subjects(session: Session, discipline: StudyDiscipline, personal: PersonalData) -> list[ProgrammingSubject]:
    subjects = session.exec(select(ProgrammingSubject).where(
        ProgrammingSubject.discipline_id == discipline.id).order_by(ProgrammingSubject.id.desc())).all()
    return [subject for subject in subjects
            if not _own_instructions(subject) and not personal.in_names(subject.name, subject.description)]


def _open_topics(session: Session, subject: ProgrammingSubject, personal: PersonalData) -> list[ProgrammingTopic]:
    """The lessons strangers may read, in study order and valid for the app."""
    topics = []
    for topic in session.exec(select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject.id).order_by(
            ProgrammingTopic.order_index, ProgrammingTopic.id)).all():
        if not topic.ai_content or personal.in_names(topic.title):
            continue
        if personal.in_content(json.dumps(topic.ai_content, ensure_ascii=False)):
            continue
        try:
            TopicAIContentSchema.model_validate(topic.ai_content)
        except ValidationError:
            continue
        topics.append(topic)
    return topics


def visible(session: Session, discipline_id: int) -> tuple[StudyDiscipline, ChildProfile] | None:
    """A discipline strangers may see now, with its author's profile."""
    publication = publication_of(session, discipline_id)
    if publication is None or not publication.active or publication.blocked:
        return None
    discipline = session.get(StudyDiscipline, discipline_id)
    child = session.get(ChildProfile, discipline.child_id) if discipline else None
    if discipline is None or child is None or not can_publish(session, child):
        return None
    if PersonalData(session, child).in_names(discipline.name, discipline.description):
        return None
    return discipline, child


def set_public(session: Session, discipline: StudyDiscipline, public: bool, terms_version: str) -> None:
    """Record the author's choice; the caller already checked who may publish."""
    publication = publication_of(session, discipline.id or 0)
    if publication is None:
        if not public:
            return
        publication = DisciplinePublication(discipline_id=discipline.id or 0, terms_version=terms_version)
    if public:
        publication.terms_version = terms_version
        publication.published_at = datetime.utcnow()
    publication.active = public
    session.add(publication)


def withheld(session: Session, discipline: StudyDiscipline, child: ChildProfile) -> int:
    """How many lessons with content stay out, so the author knows."""
    personal = PersonalData(session, child)
    subject_ids = session.exec(select(ProgrammingSubject.id).where(
        ProgrammingSubject.discipline_id == discipline.id)).all()
    contents = session.exec(select(ProgrammingTopic.ai_content).where(
        ProgrammingTopic.subject_id.in_(subject_ids))).all() if subject_ids else []
    shared_count = sum(len(_open_topics(session, subject, personal))
                       for subject in _open_subjects(session, discipline, personal))
    return sum(1 for content in contents if content) - shared_count


def listed(session: Session, reader: ChildProfile, query: str = "", page: int = 1) -> dict:
    """One page of the disciplines other accounts published, in alphabetical order."""
    wanted = shared.fold(query)
    found_items = []
    for publication in session.exec(select(DisciplinePublication).where(
            DisciplinePublication.active.is_(True), DisciplinePublication.blocked.is_(False),
    )).all():
        found = visible(session, publication.discipline_id)
        if found is None or found[1].user_id == reader.user_id:
            continue
        discipline, author = found
        subjects = _open_subjects(session, discipline, PersonalData(session, author))
        counts = _lesson_counts(session, [subject.id or 0 for subject in subjects])
        subjects = [subject for subject in subjects if counts.get(subject.id or 0)]
        names = " ".join([discipline.name, discipline.description or "", *(subject.name for subject in subjects)])
        if not subjects or (wanted and wanted not in shared.fold(names)):
            continue
        found_items.append((shared.fold(discipline.name), discipline, publication, subjects, counts))
    found_items.sort(key=lambda item: (item[0], item[1].id or 0))
    total_pages = max(1, (len(found_items) + PAGE_SIZE - 1) // PAGE_SIZE)
    page = min(max(1, page), total_pages)
    items = [{
        "id": discipline.id, "name": discipline.name, "description": discipline.description,
        "icon_emoji": discipline.icon_emoji, "use_count": publication.use_count,
        "subjects": [{"id": subject.id, "name": subject.name, "icon_emoji": subject.icon_emoji,
                      "lesson_count": counts[subject.id or 0],
                      "added": shared.owned_subject(
                          session, reader.id or 0, (GENERAL_TRACK, discipline.name, subject.name)) is not None}
                     for subject in subjects],
    } for _name, discipline, publication, subjects, counts in found_items[(page - 1) * PAGE_SIZE:page * PAGE_SIZE]]
    return {"items": items, "page": page, "total": len(found_items), "total_pages": total_pages}


def _lesson_counts(session: Session, subject_ids: list[int]) -> dict[int, int]:
    """Lessons that have questions, counted without loading their text."""
    if not subject_ids:
        return {}
    pairs = set(session.exec(select(ProgrammingQuestion.subject_id, ProgrammingQuestion.topic_id).where(
        ProgrammingQuestion.subject_id.in_(subject_ids)).distinct()).all())
    counts: dict[int, int] = {}
    for subject_id, _topic in pairs:
        counts[subject_id] = counts.get(subject_id, 0) + 1
    return counts


def outline(session: Session, discipline: StudyDiscipline, child: ChildProfile, *, full: bool = False) -> list[dict]:
    """Subjects and lesson titles; with the text too when the administrator reviews a report."""
    personal = PersonalData(session, child)
    result = []
    for subject in _open_subjects(session, discipline, personal):
        lessons = [{"title": topic.title, "text": "\n\n".join(
            f"{section.get('title', '')}\n{section.get('body', '')}"
            for section in topic.ai_content.get("sections", [])) if full else ""}
            for topic in _open_topics(session, subject, personal)]
        if lessons:
            result.append({"id": subject.id, "name": subject.name, "lessons": lessons})
    return result


def copy_subject(session: Session, discipline: StudyDiscipline, author: ChildProfile, subject_id: int,
                 reader: ChildProfile) -> ProgrammingSubject:
    """Give the reader rows of their own. Raises LookupError or ValueError when it cannot."""
    personal = PersonalData(session, author)
    source = next((item for item in _open_subjects(session, discipline, personal) if item.id == subject_id), None)
    topics = _open_topics(session, source, personal) if source else []
    if source is None or not topics:
        raise LookupError("Matéria não encontrada no repositório.")
    scope = (GENERAL_TRACK, discipline.name, source.name)
    if shared.owned_subject(session, reader.id or 0, scope) is not None:
        raise ValueError("Você já tem esta matéria.")
    # Never added to the session: it only carries the names to the shared helper.
    names = SharedCourse(course_key="", track=GENERAL_TRACK, discipline_name=discipline.name,
                         discipline_description=discipline.description, discipline_emoji=discipline.icon_emoji,
                         subject_name=source.name)
    subject = ProgrammingSubject(
        child_id=reader.id or 0, discipline_id=shared.discipline_for_course(session, names, reader.id or 0),
        track=GENERAL_TRACK, name=source.name, description=source.description, icon_emoji=source.icon_emoji,
        relevance=source.relevance, exam_date=source.exam_date)
    session.add(subject)
    session.flush()
    copies = [ProgrammingTopic(subject_id=subject.id or 0, title=topic.title, order_index=index,
                               ai_content=topic.ai_content) for index, topic in enumerate(topics)]
    session.add_all(copies)
    session.flush()
    questions, cards = _rows_by_topic(session, ProgrammingQuestion, topics), _rows_by_topic(session, ProgrammingFlashcard, topics)
    new_questions, new_cards = [], []
    for topic, copy in zip(topics, copies):
        lesson = SharedLesson(
            lesson_key="", title=topic.title, ai_content=topic.ai_content,
            questions=[item for item in shared._question_data(questions.get(topic.id or 0, []))
                       if not personal.in_content(json.dumps(item, ensure_ascii=False))],
            flashcards=[item for item in shared._card_data(cards.get(topic.id or 0, []))
                        if not personal.in_content(json.dumps(item, ensure_ascii=False))])
        new_questions += shared._question_rows(lesson, copy, reader.id or 0, set())
        new_cards += shared._card_rows(lesson, copy, reader.id or 0, set())
    session.add_all(new_questions)
    shared._add_cards(session, new_cards, reader.id or 0)
    session.execute(update(DisciplinePublication).where(
        DisciplinePublication.discipline_id == discipline.id).values(use_count=DisciplinePublication.use_count + 1))
    return subject


def _rows_by_topic(session: Session, model, topics: list[ProgrammingTopic]) -> dict[int, list]:
    grouped: dict[int, list] = {}
    for row in session.exec(select(model).where(
            model.topic_id.in_([topic.id for topic in topics])).order_by(model.id)).all():
        grouped.setdefault(row.topic_id, []).append(row)
    return grouped


# ── Reports ──────────────────────────────────────────────────────────────────


def report(session: Session, user: User, kind: str, target_id: int, reason: str, details: str) -> None:
    """Store one report per account and target; enough of them hide a discipline."""
    if kind == "discipline":
        found = visible(session, target_id)
        name = found[0].name if found else None
    else:
        course = session.get(SharedCourse, target_id)
        name = f"{course.discipline_name} — {course.subject_name}".strip(" —") if course and course.listed else None
    if name is None:
        raise LookupError("Conteúdo não encontrado.")
    row = session.exec(select(ContentReport).where(
        ContentReport.reporter_user_id == user.id, ContentReport.kind == kind,
        ContentReport.target_id == target_id)).first() or ContentReport(
            reporter_user_id=user.id or 0, kind=kind, target_id=target_id, target_name=name, reason=reason)
    row.target_name, row.reason, row.details = name[:220], reason, details or None
    row.status, row.resolved_at, row.created_at = "open", None, datetime.utcnow()
    session.add(row)
    session.flush()
    if kind == "discipline" and len(_reports_on(session, kind, target_id)) >= AUTO_HIDE_REPORTS:
        _set_blocked(session, kind, target_id, True)


def _reports_on(session: Session, kind: str, target_id: int) -> list[ContentReport]:
    return list(session.exec(select(ContentReport).where(
        ContentReport.kind == kind, ContentReport.target_id == target_id, ContentReport.status == "open")).all())


def _set_blocked(session: Session, kind: str, target_id: int, blocked: bool) -> None:
    if kind == "discipline":
        target = publication_of(session, target_id)
        if target is not None:
            target.blocked = blocked
    else:
        target = session.get(SharedCourse, target_id)
        if target is not None:
            target.listed = not blocked
    if target is not None:
        session.add(target)


def is_hidden(session: Session, kind: str, target_id: int) -> bool:
    if kind == "discipline":
        publication = publication_of(session, target_id)
        return publication is None or publication.blocked or not publication.active
    course = session.get(SharedCourse, target_id)
    return course is None or not course.listed


def resolve(session: Session, row: ContentReport, remove: bool) -> None:
    """The administrator's decision settles every report about the same content."""
    _set_blocked(session, row.kind, row.target_id, remove)
    for item in {item.id: item for item in [row, *_reports_on(session, row.kind, row.target_id)]}.values():
        item.status = "removed" if remove else "dismissed"
        item.resolved_at = datetime.utcnow()
        session.add(item)
