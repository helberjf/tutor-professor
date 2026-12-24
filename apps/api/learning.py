"""Learning-domain helpers shared by main.py and the routers in routers/.

Daily activity and the objective credit it triggers, the study day record,
study-log sync and the curriculum track rules. Kept apart from deps.py, which
holds infrastructure; main.py re-exports these names.
"""

import re
from datetime import date, datetime
from typing import Iterable

from sqlmodel import select, Session

from deps import activity_date_for, activity_today
from models.database import (
    ChildProfile,
    CodingDeckConfig,
    CodingReviewItem,
    DailyActivity,
    Exam,
    Objective,
    ObjectiveItem,
    ProgrammingFlashcard,
    ProgrammingQuestion,
    ProgrammingSubject,
    ProgrammingTopic,
    StudyDay,
    StudyLogEntry,
    StudyPlan,
)
from services import study_log_service
from services.coding_service import GENERAL_TRACK, PROGRAMMING_TRACK


# Which objective area each kind of activity credits. Studying is supposed to
# move the objectives on its own, and this is the single table that says how.
# "study" (the written day note) and "objective" itself are absent on purpose:
# the first is not tied to any area, and the second would credit the very
# milestone it reports.
ACTIVITY_TYPE_TO_OBJECTIVE_AREA = {
    "lesson": "language",
    "quiz": "language",
    "review": "language",
    "exam": "exam",
    "diverse": "diverse",
    "chat": "language",
    "coding": "coding",
    "coding_review": "coding",
    "flashcard": "coding",
    "leetcode": "coding",
    "coding_topic": "coding",
}
# An entry of the "Controle de estudos". Its area is not fixed by the type: it
# comes from the discipline the learner filed it under, like a question's does.
STUDY_LOG_ACTIVITY_TYPE = "study_log"
# Answering the questions of an entry's sheet in the review mode.
STUDY_LOG_REVIEW_ACTIVITY_TYPE = "study_log_review"
STUDY_LOG_OBJECTIVE_AREAS = frozenset({"language", "coding", "diverse"})


def objective_area_for_activity(activity_type: str, result_details: dict | None) -> str | None:
    """The objective area one logged activity counts towards, if any."""

    if activity_type == "question":
        # A question carries the area it came from, because the same endpoint
        # serves idiomas, matérias gerais and programação.
        details = result_details if isinstance(result_details, dict) else {}
        raw_area = str(details.get("area") or "").strip()
        if raw_area == "coding":
            return "coding"
        return STUDY_QUESTION_AREA_TO_OBJECTIVE.get(raw_area)
    if activity_type in (STUDY_LOG_ACTIVITY_TYPE, STUDY_LOG_REVIEW_ACTIVITY_TYPE):
        # An entry, and a review of it, carry the area of the discipline it was filed under.
        details = result_details if isinstance(result_details, dict) else {}
        raw_area = str(details.get("area") or "").strip()
        return raw_area if raw_area in STUDY_LOG_OBJECTIVE_AREAS else None
    return ACTIVITY_TYPE_TO_OBJECTIVE_AREA.get(activity_type)


def add_daily_activity(
    session: Session,
    *,
    child_id: int,
    activity_type: str,
    activity_title: str,
    activity_date: date | None = None,
    activity_id: int | None = None,
    result_score: float | None = None,
    result_details: dict | None = None,
    duration_seconds: int | None = None,
) -> DailyActivity:
    activity = DailyActivity(
        child_id=child_id,
        activity_date=activity_date or activity_today(),
        activity_type=activity_type[:40],
        activity_title=activity_title[:200],
        activity_id=activity_id,
        result_score=result_score,
        result_details=result_details,
        duration_seconds=duration_seconds,
    )
    session.add(activity)

    # Every study event passes through here, so this is the one place that has
    # to know that studying advances the objectives. Doing it at each of the
    # fourteen call sites would mean the next one added forgets.
    credit_objective_area(
        session,
        child_id=child_id,
        area=objective_area_for_activity(activity_type, result_details),
    )
    return activity


def get_study_day_record(session: Session, child_id: int, target_date: date) -> StudyDay | None:
    return session.exec(
        select(StudyDay).where(
            StudyDay.child_id == child_id,
            StudyDay.study_date == target_date,
        )
    ).first()


def _study_log_activity(session: Session, entry: StudyLogEntry) -> DailyActivity | None:
    return session.exec(
        select(DailyActivity).where(
            DailyActivity.child_id == entry.child_id,
            DailyActivity.activity_type == STUDY_LOG_ACTIVITY_TYPE,
            DailyActivity.activity_id == entry.id,
        )
    ).first()


def sync_study_log_activity(session: Session, entry: StudyLogEntry, child: ChildProfile) -> None:
    """Keep the entry's line in the activity log in step with the entry.

    A written entry always has one, so its time counts in the dashboard and the
    day closes. An entry that came from a topic, a lesson or an old note gets one
    only once the learner adds time to it: the study itself was logged when it
    happened, and a second line for it would count it twice.
    """

    activity = _study_log_activity(session, entry)
    wanted = entry.source in study_log_service.LEARNER_SOURCES or bool(entry.duration_minutes)
    if not wanted:
        if activity is not None:
            session.delete(activity)
        return
    duration = entry.duration_minutes * 60 if entry.duration_minutes else None
    title = f"Registro: {entry.title}"
    details = {
        "entry_id": entry.id,
        "discipline": entry.discipline,
        "subject": entry.subject,
        "area": study_log_service.objective_area_for(entry.discipline, target_language=child.target_language),
        # Read by build_activity_metrics, like every other study event's.
        "subject_name": entry.subject or entry.discipline,
        "topic_name": entry.title,
    }
    if activity is None:
        add_daily_activity(
            session,
            child_id=entry.child_id,
            activity_type=STUDY_LOG_ACTIVITY_TYPE,
            activity_title=title,
            activity_date=entry.studied_on,
            activity_id=entry.id,
            result_details=details,
            duration_seconds=duration,
        )
        return
    activity.activity_title = title[:200]
    activity.activity_date = entry.studied_on
    activity.duration_seconds = duration
    activity.result_details = details
    session.add(activity)


def _delete_study_log_entry(session: Session, entry: StudyLogEntry) -> None:
    activity = _study_log_activity(session, entry)
    if activity is not None:
        session.delete(activity)
    session.delete(entry)


def _source_log_entry(session: Session, child_id: int, source: str, source_id: int | None) -> StudyLogEntry | None:
    if source_id is None:
        return None
    return session.exec(
        select(StudyLogEntry).where(
            StudyLogEntry.child_id == child_id,
            StudyLogEntry.source == source,
            StudyLogEntry.source_id == source_id,
        )
    ).first()


_DEFAULT_CODING_SUBJECTS: dict[str, list[dict]] = {
    "react": [
        {"topic": "useState e useEffect", "done": False},
        {"topic": "Componentes e props", "done": False},
        {"topic": "Context API", "done": False},
    ],
    "leetcode": [
        {"topic": "Arrays e sliding window", "done": False},
        {"topic": "Strings e dois ponteiros", "done": False},
        {"topic": "Hash maps", "done": False},
    ],
    "typescript": [
        {"topic": "Types e interfaces", "done": False},
        {"topic": "Generics", "done": False},
        {"topic": "Utility types (Partial, Pick, Omit)", "done": False},
        {"topic": "Narrowing e uniões discriminadas", "done": False},
        {"topic": "Tipos avançados", "done": False},
        {"topic": "Async e tratamento de erros", "done": False},
        {"topic": "Node.js com TypeScript", "done": False},
        {"topic": "Event loop e streams", "done": False},
        {"topic": "API HTTP com Fastify", "done": False},
        {"topic": "Filas em Node.js", "done": False},
        {"topic": "BullMQ e Redis", "done": False},
        {"topic": "Filas avançadas", "done": False},
        {"topic": "Testes com node:test", "done": False},
        {"topic": "Projeto final: API + worker", "done": False},
    ],
    "nextjs": [
        {"topic": "App Router e layouts", "done": False},
        {"topic": "Server Components", "done": False},
        {"topic": "Route handlers e API", "done": False},
    ],
}


_QUESTION_OPTION_LABEL_ONLY_RE = re.compile(r"^[A-Da-d][\).:\-]?$")


# The same curriculum endpoints serve two lists. Programming lives under
# /api/coding/ (the coding module); "Outras matérias" reaches the very same
# handlers under /api/general/ (the diverse module) — see the route copy at the
# end of this file. The prefix a request came in on says which list it means.
GENERAL_CURRICULUM_PREFIX = "/api/general/"


def subject_track(subject: ProgrammingSubject | None) -> str:
    if subject is not None and subject.track == GENERAL_TRACK:
        return GENERAL_TRACK
    return PROGRAMMING_TRACK


def _delete_subject_tree(session: Session, subject: ProgrammingSubject) -> None:
    """Remove a subject with its topics, questions, flashcards and their review state.

    A simulado of the subject stays, on its own: its results are the student's
    history, and there is no other place to delete them by accident.
    """
    subject_id = subject.id
    for exam in session.exec(select(Exam).where(Exam.subject_id == subject_id)).all():
        exam.subject_id = None
        session.add(exam)
    session.flush()
    topics = session.exec(select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject_id)).all()
    for topic in topics:
        questions = session.exec(select(ProgrammingQuestion).where(ProgrammingQuestion.topic_id == topic.id)).all()
        for question in questions:
            session.delete(question)
        flashcards = session.exec(select(ProgrammingFlashcard).where(ProgrammingFlashcard.topic_id == topic.id)).all()
        for fc in flashcards:
            for ri in session.exec(select(CodingReviewItem).where(CodingReviewItem.flashcard_id == fc.id)).all():
                session.delete(ri)
            session.delete(fc)
        session.delete(topic)
    for config in session.exec(select(CodingDeckConfig).where(CodingDeckConfig.subject_id == subject_id)).all():
        session.delete(config)
    session.delete(subject)


OBJECTIVE_ACTIVE = "active"
OBJECTIVE_ARCHIVED = "archived"


def objective_items_for(session: Session, objective_id: int) -> list[ObjectiveItem]:
    items = session.exec(
        select(ObjectiveItem).where(ObjectiveItem.objective_id == objective_id)
    ).all()
    return sorted(items, key=lambda item: (item.order_index, item.id or 0))


def objective_progress(items: list[ObjectiveItem]) -> tuple[int, int, int]:
    """(done_weight, total_weight, percent) for one objective's items.

    An objective with no items yet is 0% rather than 100%: nothing was studied,
    and reporting a finished goal for an empty list is the one answer that would
    make the number useless.
    """

    total_weight = sum(max(1, item.weight) for item in items)
    done_weight = sum(max(1, item.weight) for item in items if item.done)
    if total_weight <= 0:
        return 0, 0, 0
    return done_weight, total_weight, round(done_weight * 100 / total_weight)


def sync_objective_achievement(
    session: Session,
    objective: Objective,
    items: list[ObjectiveItem],
) -> None:
    """Keep ``achieved_at`` honest, and log the day the objective was reached.

    Unchecking an item after the celebration clears the flag again: the badge
    describes the current list, not the best moment it ever had.
    """

    _, _, percent = objective_progress(items)
    reached = bool(items) and percent >= 100
    if reached and objective.achieved_at is None:
        objective.achieved_at = datetime.utcnow()
        add_daily_activity(
            session,
            child_id=objective.child_id,
            activity_type="objective",
            activity_title=f"Objetivo concluído: {objective.title}",
            activity_id=objective.id,
            result_score=100.0,
            result_details={"items": len(items)},
        )
    elif not reached and objective.achieved_at is not None:
        objective.achieved_at = None


# Which objective area each kind of study credits. `free` is deliberately
# absent: an item the learner wrote as "ler o capítulo 3" has no event in the
# app that could stand for it, and guessing would check off the wrong line.
STUDY_QUESTION_AREA_TO_OBJECTIVE = {"english": "language", "diverse": "diverse"}
AUTO_CREDITABLE_OBJECTIVE_AREAS = {"language", "coding", "diverse", "exam"}


def credit_objective_area(
    session: Session,
    *,
    child_id: int,
    area: str | None,
) -> ObjectiveItem | None:
    """Check off the next open item of ``area``, so studying moves the goal.

    The learner still writes the checklist; this only decides *when* its next
    line is done. Two rules keep the percentage honest:

    * one item per area per day. Any finer and a single quiz would tick off a
      whole objective in one sitting — twenty answers are one study block, not
      twenty milestones. Any coarser and the list would never move on its own,
      which is the complaint this answers.
    * always the first item still open, in the order the learner arranged, so
      the objective advances down the list instead of sideways.

    Returns the item it credited, or None when nothing was owed today.
    """

    if area not in AUTO_CREDITABLE_OBJECTIVE_AREAS:
        return None

    today = activity_today()
    # Only the newest few matter: the question is whether *any* item of this
    # area was already credited today, not how many ever were.
    recently_credited = session.exec(
        select(ObjectiveItem)
        .where(
            ObjectiveItem.child_id == child_id,
            ObjectiveItem.area == area,
            ObjectiveItem.auto_completed == True,  # noqa: E712 - SQL, not Python
            ObjectiveItem.completed_at != None,  # noqa: E711 - SQL, not Python
        )
        .order_by(ObjectiveItem.completed_at.desc())
        .limit(5)
    ).all()
    if any(activity_date_for(item.completed_at) == today for item in recently_credited):
        return None

    hidden_plans = archived_plan_ids(session, child_id)
    objectives = [
        objective
        for objective in sorted_objectives(
            session.exec(
                select(Objective).where(
                    Objective.child_id == child_id,
                    Objective.status == OBJECTIVE_ACTIVE,
                )
            ).all()
        )
        if objective.plan_id not in hidden_plans
    ]
    if not objectives:
        return None

    for objective in objectives:
        pending = [
            item
            for item in objective_items_for(session, objective.id or 0)
            if item.area == area and not item.done
        ]
        if not pending:
            continue

        item = pending[0]
        item.done = True
        item.completed_at = datetime.utcnow()
        item.auto_completed = True
        objective.updated_at = item.completed_at
        session.add(item)
        session.add(objective)
        session.flush()
        sync_objective_achievement(
            session, objective, objective_items_for(session, objective.id or 0)
        )
        return item

    return None


def sorted_objectives(objectives: Iterable[Objective]) -> list[Objective]:
    """Nearest deadline first, then the order the learner arranged them in.

    A dated objective outranks an undated one because that is the one with a
    clock on it; everything else falls back to creation order.
    """

    return sorted(
        objectives,
        key=lambda objective: (
            objective.target_date is None,
            objective.target_date or date.max,
            objective.order_index,
            objective.id or 0,
        ),
    )


def archived_plan_ids(session: Session, child_id: int) -> set[int]:
    """Plans put away by the learner. Their priorities leave the active views with them."""

    return {
        plan_id
        for plan_id in session.exec(
            select(StudyPlan.id).where(
                StudyPlan.child_id == child_id,
                StudyPlan.status == OBJECTIVE_ARCHIVED,
            )
        ).all()
        if plan_id is not None
    }
