"""Private pull worker and authenticated per-profile job receipts."""
import asyncio
import hmac
import logging
import os
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlmodel import Session, select

import main
from deps import get_session, user_can_use_app
from models.database import AuthToken, ChildProfile, ProgrammingSubject, User, UserSession, WorkItem
from schemas.schemas import GenerateBookPageRequestSchema, GenerateCourseOutlineSchema, StudyLogAnalysisCreateSchema
from services import demo_account, jobs
from services.email_service import EmailMessageSpec
from services.modules import is_module_enabled

router = APIRouter()
logger = logging.getLogger(__name__)


def _actor(db, job, data):
    user = db.get(User, job.user_id)
    if user is None or demo_account.is_demo_email(user.email):
        raise HTTPException(403)
    if job.kind == "email":
        return user, None
    child = db.get(ChildProfile, job.child_id)
    actor = db.get(UserSession, data["session_id"])
    if (not user_can_use_app(user) or not child or child.user_id != user.id or not actor
            or actor.user_id != user.id or actor.expires_at <= datetime.utcnow()):
        raise HTTPException(403)
    module = data.get("module")
    if module and not is_module_enabled(user.enabled_modules, module):
        raise HTTPException(403)
    return actor, child


def execute(job):
    from routers import books, coding, exams, objectives, study_log

    data = jobs.unseal(job.payload)
    with Session(main.engine) as db:
        actor, child = _actor(db, job, data)
        kind = job.kind
        if kind == "email":
            token = db.exec(select(AuthToken).where(
                AuthToken.token_hash == data["digest"], AuthToken.user_id == job.user_id,
                AuthToken.used_at.is_(None), AuthToken.expires_at > datetime.utcnow()
            )).first()
            if token is None or actor.email != data["to"]:
                raise HTTPException(410)
            db.rollback()
            if not main.email_service.send(EmailMessageSpec(
                to=data["to"], subject=data["subject"], body=data["body"]
            )):
                raise HTTPException(503)
            return None, False
        if kind == "questions":
            db.rollback()
            main._prefetch_study_questions_job(
                user_id=job.user_id, child_id=job.child_id, queued=True,
                **{k: data[k] for k in ("area", "subject_name", "topic_key", "topic_title", "threshold")}
            )
            return None, False
        if kind == "audio":
            voice = child.voice_preference
            db.rollback()
            if not asyncio.run(main.tts_service.generate_speech(
                data["text"], voice, language=data["language"], kokoro_url=main.resolve_kokoro_url()
            )):
                raise HTTPException(503)
            return None, False
        if kind == "objective":
            state = objectives.run_objective_step(
                db, job.user_id, job.child_id, data["objective_id"], data["job_id"]
            )
            return state, state.status != "complete"
        if kind == "exam":
            paper = exams.run_exam_batch(db, actor, job.child_id, data["exam_id"], data["paper_id"])
            return paper, paper.status == "planned"
        if kind == "course":
            subject = db.get(ProgrammingSubject, data["subject_id"])
            if not subject or subject.child_id != job.child_id:
                raise HTTPException(404)
            return coding.run_course(db, actor, subject, GenerateCourseOutlineSchema(**data["payload"])), False
        if kind == "page":
            return books.run_book_page(
                db, actor, child, data["book_id"], GenerateBookPageRequestSchema(**data["payload"])
            ), False
        if kind == "report":
            return study_log.run_report(db, actor, child, StudyLogAnalysisCreateSchema(**data["payload"])), False
        raise HTTPException(422)


@router.post("/api/internal/jobs/run", include_in_schema=False)
def run_one(request: Request):
    supplied = request.headers.get("authorization", "")
    if not jobs.enabled() or not hmac.compare_digest(
        supplied.encode(), ("Bearer " + os.environ["JOB_RUNNER_SECRET"]).encode()
    ):
        raise HTTPException(404)
    job = jobs.claim(main.engine)
    if job is None:
        return {"state": "idle"}
    try:
        result, more = execute(job)
    except HTTPException as exc:
        retry = exc.status_code in (429, 502, 503, 504) and job.kind in ("objective", "audio", "email")
        state = jobs.finish(main.engine, job, code=exc.status_code, retry=retry)
    except Exception as exc:
        # Provider errors can contain personal material. Keep logs and dead letters minimal.
        logger.error("Job failed kind=%s exception=%s", job.kind, type(exc).__name__)
        state = jobs.finish(main.engine, job, code=500, retry=job.kind in ("objective", "audio", "email"))
    else:
        state = jobs.finish(main.engine, job, result=result, more=more)
    return {"state": state}


def _owned(db, request, task_id, *, lock=False):
    actor = main.require_parent_session(request, db)
    child = main.get_requested_child(request, db)
    stmt = select(WorkItem).where(
        WorkItem.id == task_id, WorkItem.user_id == actor.user_id, WorkItem.child_id == child.id,
        WorkItem.kind.in_(["questions", "objective", "exam", "course", "page", "report"]),
    )
    job = db.exec(stmt.with_for_update() if lock else stmt).first()
    if job is None:
        raise HTTPException(404, "Tarefa não encontrada.")
    if job.kind in ("page", "exam", "course"):
        user = db.get(User, actor.user_id)
        module = job.module
        if module and not is_module_enabled(user.enabled_modules, module):
            raise HTTPException(403)
    return job


@router.get("/api/jobs/{task_id}")
def read_job(task_id: str, request: Request, response: Response, session: Session = Depends(get_session)):
    job = _owned(session, request, task_id)
    response.headers["Cache-Control"] = "private, no-store"
    if job.state == "dead":
        code = job.error_code or 500
        detail = {402: main.NO_AI_CREDITS_DETAIL, 403: "Acesso revogado. Confira a conta e a chave de IA.",
                  429: "Limite de IA atingido. Aguarde antes de tentar novamente.",
                  504: "A execução foi interrompida. Confira o progresso salvo antes de retomar."}
        raise HTTPException(code, detail.get(code, "Não foi possível concluir a tarefa. Confira o progresso salvo."))
    return {"state": job.state, "result": jobs.unseal(job.result) if job.result else None}


@router.post("/api/jobs/{task_id}/stop")
def stop_job(task_id: str, request: Request, session: Session = Depends(get_session)):
    job = _owned(session, request, task_id, lock=True)
    if job.kind != "exam":
        raise HTTPException(409, "Apenas provas podem parar após o lote atual.")
    if job.state == "pending":
        jobs.close(job, "cancelled")
    elif job.state == "running":
        job.stop_requested = True
    session.add(job)
    session.commit()
    return {"state": job.state}
