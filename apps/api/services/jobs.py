"""A transactional PostgreSQL queue. One bounded unit of work per HTTP invocation."""
from __future__ import annotations

import hashlib
import json
import logging
import os
import random
import uuid
from datetime import datetime, timedelta

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy import case, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlmodel import Session, select

from deps import key_vault
from models.database import WorkItem

log = logging.getLogger(__name__)
LANES = {"email": "critical", "audio": "audio", "questions": "ai", "objective": "ai",
         "exam": "ai", "course": "ai", "page": "ai", "report": "ai"}
LEASE_SECONDS = 330
MAX_ATTEMPTS = 4


def enabled() -> bool:
    return os.getenv("JOBS_ENABLED", "").lower() == "true" and len(os.getenv("JOB_RUNNER_SECRET", "")) >= 32


def requested(request) -> bool:
    return enabled() and request.query_params.get("background") == "1"


def seal(value) -> str:
    return key_vault.encrypt(json.dumps(jsonable_encoder(value), separators=(",", ":"), sort_keys=True))


def unseal(value: str):
    return json.loads(key_vault.decrypt(value))


def enqueue(db: Session, kind: str, uid: int, cid: int | None, data: dict, *, identity=None) -> str:
    """Caller commits. A second producer gets the same active id."""
    digest = hashlib.sha256(json.dumps(
        [kind, uid, cid, jsonable_encoder(data if identity is None else identity)], sort_keys=True
    ).encode()).hexdigest()
    job = WorkItem(id=str(uuid.uuid4()), user_id=uid, child_id=cid, lane=LANES[kind], module=data.get("module"),
                   kind=kind, active_key=digest, payload=seal(data))
    insert = sqlite_insert if db.get_bind().dialect.name == "sqlite" else pg_insert
    db.flush()
    # A conflict can disappear between INSERT and SELECT when another worker finishes.
    for _ in range(3):
        inserted = db.execute(insert(WorkItem).values(**job.model_dump()).on_conflict_do_nothing(
            index_elements=["active_key"]).returning(WorkItem.id)).scalar_one_or_none()
        if inserted:
            return inserted
        found = db.exec(select(WorkItem.id).where(WorkItem.active_key == digest)).first()
        if found:
            return found
    raise HTTPException(409, "A tarefa mudou. Atualize a página.")


def submit(db, kind, actor, child, data, *, module=None, identity=None):
    if not actor.user_id or child.user_id != actor.user_id:
        raise HTTPException(403, "Perfil indisponível.")
    body = dict(data, session_id=actor.id, module=module)
    job_id = enqueue(db, kind, actor.user_id, child.id, body, identity=data if identity is None else identity)
    db.commit()
    return JSONResponse({"task_id": job_id}, status_code=202)


def close(job, state, code=None):
    job.state, job.error_code = state, code
    job.receipt = job.active_key = None
    job.payload = ""
    job.updated_at = datetime.utcnow()


def claim(engine):
    now = datetime.utcnow()
    with Session(engine, expire_on_commit=False) as db:
        if db.get_bind().dialect.name == "postgresql":
            # One short transaction arbitrates the worker slots, even via Supavisor.
            if not db.execute(text("SELECT pg_try_advisory_xact_lock(180319901)")).scalar():
                return None
        else:
            db.execute(text("BEGIN IMMEDIATE"))
        running = db.exec(select(WorkItem.lane, WorkItem.user_id).where(
            WorkItem.state == "running", WorkItem.available_at > now)).all()
        busy = [uid for lane, uid in running if lane == "ai"]
        blocked = [lane for lane, cap in (("critical", 1), ("ai", 2), ("audio", 1))
                   if sum(1 for active, _ in running if active == lane) >= cap]
        stmt = select(WorkItem).where(
            WorkItem.state.in_(["pending", "running"]), WorkItem.available_at <= now,
            WorkItem.lane.notin_(blocked),
            (WorkItem.lane != "ai") | WorkItem.user_id.notin_(busy),
        ).order_by(case((WorkItem.lane == "critical", 0), (WorkItem.lane == "ai", 1), else_=2),
                   WorkItem.available_at, WorkItem.id).limit(1).with_for_update(skip_locked=True)
        job = db.exec(stmt).first()
        if job is None:
            return None
        if job.stop_requested:
            close(job, "cancelled")
        elif job.attempts >= MAX_ATTEMPTS or (job.state == "running" and job.kind in
                                               {"course", "questions", "report", "exam"}):
            # Unknown outcome of a paid call. Never bill again automatically.
            close(job, "dead", 504)
        else:
            job.receipt = str(uuid.uuid4())
            job.state = "running"
            job.attempts += 1
            job.updated_at = now
            job.available_at = now + timedelta(seconds=LEASE_SECONDS)
        db.add(job)
        db.commit()
        return job if job.receipt else None


def finish(engine, claimed, *, result=None, more=False, code=None, retry=False):
    with Session(engine) as db:
        job = db.exec(select(WorkItem).where(WorkItem.id == claimed.id,
            WorkItem.receipt == claimed.receipt, WorkItem.state == "running").with_for_update()).first()
        if job is None:
            return "stale"
        now = datetime.utcnow()
        if result is not None:
            job.result = seal(result)
        if job.stop_requested and (more or code):
            close(job, "cancelled")
        elif more or (retry and job.attempts < MAX_ATTEMPTS):
            job.receipt = None
            job.state = "pending"
            job.updated_at = now
            if more:
                job.attempts = 0
            wait = 0 if more else min(120, 5 * 2 ** job.attempts) + random.uniform(0, 4)
            job.available_at = now + timedelta(seconds=wait)
        else:
            close(job, "dead" if code else "done", code)
        state = job.state
        db.add(job)
        db.commit()
        log.info("job kind=%s state=%s status=%s", claimed.kind, state, code or 200)
        return state
