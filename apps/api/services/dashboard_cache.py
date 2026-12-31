"""Short-lived encrypted dashboard snapshots, invalidated after study writes."""
import logging
import uuid

from sqlalchemy import event
from sqlmodel import Session

from deps import key_vault
from models.database import ChildProfile, DailyActivity, ProgrammingQuestion, ProgrammingSubject, StudyDay
from schemas.schemas import StudyDashboardSchema
from services import redis_store as redis

log = logging.getLogger(__name__)


def _version(child_id):
    return redis.key("dashboard-version", child_id)


def lookup(child, today, coding):
    if not redis.configured() or not child.user_id:
        return None, None
    try:
        revision = redis.command("GET", _version(child.id)) or "initial"
        key = redis.key("dashboard", child.user_id, child.id, today, coding, revision)
        raw = redis.command("GET", key)
        if raw:
            return key, StudyDashboardSchema.model_validate_json(key_vault.decrypt(raw))
        return key, None
    except redis.Unavailable:
        return None, None
    except Exception:
        log.warning("Ignoring invalid dashboard cache entry")
        return None, None


def save(key, value):
    if key:
        try:
            redis.command("SET", key, key_vault.encrypt(value.model_dump_json()), "EX", 20)
        except redis.Unavailable:
            pass
    return value


@event.listens_for(Session, "before_flush")
def _changed(session, *_):
    if not redis.configured():
        return
    ids = session.info.setdefault("changed_dashboards", set())
    for row in session.new | session.dirty | session.deleted:
        if isinstance(row, ChildProfile) and row.id:
            ids.add(row.id)
        elif isinstance(row, (DailyActivity, StudyDay, ProgrammingQuestion, ProgrammingSubject)) and row.child_id:
            ids.add(row.child_id)


@event.listens_for(Session, "after_commit")
def _invalidate(session):
    if session.in_nested_transaction():
        return
    for cid in session.info.pop("changed_dashboards", ()):
        try:
            redis.command("SET", _version(cid), uuid.uuid4().hex, "EX", 300)
        except redis.Unavailable:
            break  # existing snapshots expire even if the invalidation was missed
