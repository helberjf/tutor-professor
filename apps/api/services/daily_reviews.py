"""Daily FSRS overview. Read existing schedules, never create cards on a GET."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlmodel import Session, select

from deps import activity_date_for
from learning import _QUESTION_OPTION_LABEL_ONLY_RE
from models.database import (
    ChildProfile, CodingDeckConfig, CodingReviewItem, Exam, ExamAttempt, ExamAttemptAnswer,
    ExamQuestion, LessonQuestion, ProgrammingFlashcard, ProgrammingQuestion, ProgrammingSubject,
    ReviewItem, StudyQuestion,
)
from services.fsrs_service import retrievability
from services.review_schedule import utc_due


@dataclass
class Entry:
    kind: str
    id: int
    subject: str
    prompt: str
    due: datetime
    memory: dict
    track: str = ""
    subject_id: int | None = None

    def card(self):
        return dict(kind=self.kind, id=self.id, subject=self.subject, prompt=self.prompt,
                    track=self.track, due=utc_due(self.due))


def active_exam_questions(child_id: int):
    return (select(ExamAttemptAnswer.exam_question_id)
            .join(ExamAttempt, ExamAttempt.id == ExamAttemptAnswer.attempt_id)
            .where(ExamAttempt.child_id == child_id, ExamAttempt.status == "in_progress"))


def _usable(options, correct):
    choices = [" ".join(str(value or "").split()) for value in (options or [])]
    return (len(choices) == 4 and correct in choices and len({c.casefold() for c in choices}) == 4
            and all(c and not _QUESTION_OPTION_LABEL_ONLY_RE.fullmatch(c) for c in choices))


def _entries(session: Session, child: ChildProfile, modules: dict):
    cid = child.id
    for model, kind, prompt in ((ReviewItem, "vocabulary", ReviewItem.word_en),
                                (LessonQuestion, "lesson_question", LessonQuestion.front)):
        rows = select(model.id, prompt, model.next_review, model.review_state).where(
            model.child_id == cid, model.target_language == child.target_language, model.attempt_count > 0)
        for key, text, due, memory in session.exec(rows):
            yield Entry(kind, key, child.target_language, text, due, memory or {})

    study = select(StudyQuestion.id, StudyQuestion.subject_name, StudyQuestion.question,
                   StudyQuestion.next_review, StudyQuestion.review_state,
                   StudyQuestion.options, StudyQuestion.correct_option).where(
        StudyQuestion.child_id == cid, StudyQuestion.next_review.is_not(None))
    if not modules["diverse"]:
        study = study.where(StudyQuestion.area != "diverse")
    for key, subject, text, due, memory, choices, correct in session.exec(study):
        if not _usable(choices, correct):
            continue
        yield Entry("study", key, subject, text, due, memory or {})

    tracks = [track for track, module in (("programming", "coding"), ("general", "diverse"))
              if modules[module]]
    subject = ProgrammingSubject
    if tracks:
        q = ProgrammingQuestion
        rows = (select(q.id, subject.name, q.question, q.next_review, q.review_state, subject.track,
                       q.options, q.correct_option)
                .join(subject, subject.id == q.subject_id)
                .where(q.child_id == cid, subject.child_id == cid, subject.track.in_(tracks),
                       q.next_review.is_not(None)))
        for key, name, text, due, memory, track, choices, correct in session.exec(rows):
            if not _usable(choices, correct):
                continue
            yield Entry("topic", key, name, text, due, memory or {}, track)

        r, fc = CodingReviewItem, ProgrammingFlashcard
        rows = (select(r.id, subject.name, fc.front, r.next_review, r.fsrs_difficulty, r.stability,
                       r.last_reviewed, r.fsrs_state, subject.track, subject.id)
                .select_from(r).join(fc, r.flashcard_id == fc.id).join(subject, subject.id == fc.subject_id)
                .where(r.child_id == cid, fc.child_id == cid, subject.child_id == cid,
                       subject.track.in_(tracks), r.suspended.is_(False), r.attempt_count > 0))
        for key, name, text, due, difficulty, stability, last, state, track, sid in session.exec(rows):
            yield Entry("deck", key, name, text, due, dict(difficulty=difficulty, stability=stability,
                        last_reviewed=last.isoformat() if last else None, state=state), track, sid)

    if modules["exams"]:
        q = ExamQuestion
        rows = (select(q.id, Exam.name, q.question, q.next_review, q.review_state)
                .join(Exam, Exam.id == q.exam_id)
                .where(Exam.child_id == cid, q.next_review.is_not(None),
                       q.id.not_in(active_exam_questions(cid))))
        for key, name, text, due, memory in session.exec(rows):
            yield Entry("exam", key, name, text, due, memory or {})


def _round(session: Session, available: list[Entry]) -> list[dict]:
    """Fetch explanations and choices only for the requested round."""
    ids = defaultdict(list)
    for entry in available:
        ids[entry.kind].append(entry.id)
    answers = {}
    for kind, model, value in (("vocabulary", ReviewItem, ReviewItem.word_pt),
                               ("lesson_question", LessonQuestion, LessonQuestion.back)):
        if ids[kind]:
            answers[kind] = dict(session.exec(select(model.id, value).where(model.id.in_(ids[kind]))).all())
    if ids["deck"]:
        answers["deck"] = dict(session.exec(
            select(CodingReviewItem.id, ProgrammingFlashcard.back)
            .join(ProgrammingFlashcard, CodingReviewItem.flashcard_id == ProgrammingFlashcard.id)
            .where(CodingReviewItem.id.in_(ids["deck"]))
        ).all())
    for kind, model in (("topic", ProgrammingQuestion), ("study", StudyQuestion), ("exam", ExamQuestion)):
        if ids[kind]:
            answers[kind] = {q.id: q for q in session.exec(select(model).where(model.id.in_(ids[kind])))}

    cards = []
    for entry in available:
        value = answers[entry.kind].get(entry.id)
        if value is None:
            continue
        card = entry.card()
        if entry.kind == "exam":
            card.update(options=value.options, choose=len(value.correct_options))
        elif entry.kind in ("topic", "study"):
            card.update(options=value.options, correct=[value.correct_option],
                        choose=1, explanation=value.explanation)
        else:
            card["answer"] = value
        cards.append(card)
    return cards


def daily_reviews(session: Session, child: ChildProfile, modules: dict, *,
                  practice: bool = False, now: datetime | None = None) -> dict:
    now = now or datetime.utcnow()
    today = activity_date_for(now)
    forecast = [{"date": today + timedelta(days=i), "count": 0} for i in range(1, 8)]
    retention = defaultdict(list)
    difficult = []
    due = []
    overdue = ready = later = 0
    upcoming = None
    for entry in _entries(session, child, modules):
        memory = entry.memory
        stability, last = memory.get("stability"), memory.get("last_reviewed")
        if last and stability:
            elapsed = (now - datetime.fromisoformat(last)).total_seconds() / 86400
            retention[entry.subject].append(retrievability(max(0, elapsed), stability))
        difficulty = memory.get("difficulty", 0)
        if difficulty and entry.kind in ("topic", "study", "exam", "lesson_question"):
            difficult.append((difficulty, entry))
        days = (activity_date_for(entry.due) - today).days
        if entry.due <= now:
            due.append(entry)
            if days < 0:
                overdue += 1
            else:
                ready += 1
        else:
            upcoming = min(upcoming, entry.due) if upcoming else entry.due
            if days == 0:
                later += 1
            elif days <= 7:
                forecast[days - 1]["count"] += 1

    # Learning steps remain available even when a deck's daily review cap is hit.
    limits = {c.subject_id: max(0, c.max_reviews_per_day -
              (c.reviews_done_today if c.counter_date == now.date() else 0))
              for c in session.exec(select(CodingDeckConfig).where(CodingDeckConfig.child_id == child.id))}
    available = []
    for entry in sorted(due, key=lambda e: (e.due, -e.memory.get("difficulty", 0), e.kind, e.id)):
        if entry.kind == "deck" and entry.memory.get("state") == "review" and entry.subject_id in limits:
            if not limits[entry.subject_id]:
                continue
            limits[entry.subject_id] -= 1
        available.append(entry)
    difficult.sort(key=lambda pair: -pair[0])
    return dict(
        today=ready, overdue=overdue, later=later, available=len(available), upcoming=utc_due(upcoming),
        forecast=forecast,
        retention=[dict(subject=name, percent=round(100 * sum(values) / len(values)), count=len(values))
                   for name, values in sorted(retention.items())],
        hardest=[dict(subject=e.subject, prompt=e.prompt, difficulty=round(score, 1))
                 for score, e in difficult[:5]],
        cards=_round(session, available[:12]) if practice else [],
    )
