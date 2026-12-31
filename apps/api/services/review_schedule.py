"""Binary grading for saved questions and language reviews."""
from dataclasses import asdict
from datetime import datetime, timezone

from models.database import ExamQuestion, LessonQuestion, ProgrammingQuestion, ReviewItem, StudyQuestion
from services import fsrs_service as fsrs


def schedule_answer(
    item: ExamQuestion | LessonQuestion | ProgrammingQuestion | ReviewItem | StudyQuestion,
    correct: bool,
    now: datetime,
) -> None:
    data = dict(item.review_state or {})
    last = data.pop("last_reviewed", None)
    state = fsrs.CardState(**data, last_reviewed=datetime.fromisoformat(last) if last else None)
    result = fsrs.schedule(state, fsrs.GOOD if correct else fsrs.AGAIN, fsrs.DeckOptions(), now)
    item.review_state = {**asdict(result.state), "last_reviewed": now.isoformat()}
    item.next_review = result.due


def utc_due(value: datetime | None) -> datetime | None:
    # Other API timestamps predate time-zone-aware clients.
    return value.replace(tzinfo=timezone.utc) if value else None
