"""Routes under /api/exams/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
import random
import uuid
from datetime import datetime
from datetime import timedelta
from deps import activity_date_for
from deps import get_session
from deps import logger
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from learning import add_daily_activity
from services.review_schedule import schedule_answer, utc_due
from services.daily_reviews import active_exam_questions
from models.database import Exam
from models.database import ExamAttempt
from models.database import ExamAttemptAnswer
from models.database import ExamPaper
from models.database import ExamQuestion
from models.database import ProgrammingQuestion
from models.database import ProgrammingSubject
from models.database import StudyQuestion
from schemas.schemas import CreateExamFromSubjectSchema
from schemas.schemas import CreateExamPaperSchema
from schemas.schemas import CreateExamSchema
from schemas.schemas import ExamAnswerSchema
from schemas.schemas import ExamAttemptResultSchema
from schemas.schemas import ExamAttemptReviewItemSchema
from schemas.schemas import ExamAttemptSchema
from schemas.schemas import ExamAttemptStartSchema
from schemas.schemas import ExamFromSubjectResultSchema
from schemas.schemas import ExamOverviewSchema
from schemas.schemas import ExamPaperSchema
from schemas.schemas import ExamPoolDomainSchema
from schemas.schemas import ExamSchema
from schemas.schemas import ExamSourceSchema
from schemas.schemas import GenerateExamQuestionsResultSchema
from schemas.schemas import GenerateExamQuestionsSchema
from services import exam_question_generation_service as exam_generation
from services.coding_service import GENERAL_TRACK
from services.coding_service import PROGRAMMING_TRACK
from services.exam_service import build_domain_breakdown
from services.exam_service import duration_minutes_for
from services.exam_service import grade_answer
from services.exam_service import has_passed
from services.exam_service import import_exam_questions
from services.exam_service import normalize_domains
from services.exam_service import remaining_seconds
from services.exam_service import score_percent
from services.exam_service import validate_exam_question_batch
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session
from sqlmodel import select
from fastapi import APIRouter

import main
from main import (
    _active_exam_attempt,
    _attempt_payload,
    _exam_attempt_schema,
    _exam_mistakes,
    _exam_pool,
    _exam_provider,
    _exam_question_schema,
    _exam_schema,
    _exam_source_records,
    _exam_sources,
    _paper_schema,
    _require_attempt,
    _require_exam,
    _require_exam_paper,
    _start_standard_exam_attempt,
    _subject_exam_slot,
    account_has_coding_enabled,
)


router = APIRouter()


@router.post("/api/exams/review")
def review_exam_question(payload: ExamAnswerSchema, request: Request,
                         session: Session = Depends(get_session)) -> dict:
    """A spaced review never modifies an exam sitting or its score."""
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    row = session.exec(
        select(ExamQuestion, Exam.name).join(Exam, Exam.id == ExamQuestion.exam_id)
        .where(Exam.child_id == child.id, ExamQuestion.id == payload.exam_question_id,
               ExamQuestion.id.not_in(active_exam_questions(child.id)))
        .with_for_update()
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail="Questão indisponível para revisão.")
    question, name = row
    now = datetime.utcnow()
    if question.next_review is None or question.next_review > now:
        raise HTTPException(status_code=409, detail="Esta questão ainda não está na hora de revisar.")
    selected = set(payload.selected_options)
    if len(selected) != len(question.correct_options) or not selected.issubset(question.options):
        raise HTTPException(status_code=422, detail="Seleção inválida.")
    correct = grade_answer(selected, question.correct_options)
    schedule_answer(question, correct, now)
    session.add(question)
    add_daily_activity(session, child_id=child.id, activity_type="question",
                       activity_title=f"Revisão: {name}", activity_id=question.id,
                       result_score=100.0 if correct else 0.0,
                       result_details={"area": "exam", "subject_name": name, "question": question.question,
                                       "question_id": question.id, "correct": correct,
                                       "selected_options": payload.selected_options})
    result = dict(correct=question.correct_options, explanation=question.explanation,
                  next_review=utc_due(question.next_review))
    session.commit()
    return result


@router.post("/api/exams/{exam_id}/questions/generate", response_model=GenerateExamQuestionsResultSchema)
def generate_exam_questions(exam_id: int, payload: GenerateExamQuestionsSchema, request: Request,
                            session: Session = Depends(get_session)) -> GenerateExamQuestionsResultSchema:
    user_session = main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    exam = _require_exam(session, exam_id, child_id)
    if payload.attempt_id is not None and payload.mode != "mistakes":
        raise HTTPException(status_code=422, detail="A tentativa de referência só é usada no modo de erros.")
    mistakes = _exam_mistakes(session, exam_id, child_id, payload.attempt_id) if payload.mode == "mistakes" else []
    if payload.mode == "mistakes" and not mistakes:
        raise HTTPException(status_code=422, detail="Ainda não há erros de tentativas encerradas nesta preparação. Gere novas questões.")
    sources = _exam_sources(session, exam)
    existing = [q.question for q in _exam_pool(session, exam_id)]
    name, domains = exam.name, list(exam.domains or [])
    session.rollback()
    try:
        raw = exam_generation.generate_practice_batch(subject_name=name, sources=sources, count=payload.count,
            existing_questions=existing, mistakes=mistakes, context=payload.context, ai_config=None, domains=domains,
            generate=_exam_provider(user_session, session))
        session.rollback()
        with main._generation_lock(session, "exam_question", exam_id):
            _require_exam(session, exam_id, child_id)
            current = _exam_pool(session, exam_id)
            validated = validate_exam_question_batch(raw, domains=domains, existing_questions=[q.question for q in current])
            for q in validated:
                session.add(ExamQuestion(exam_id=exam_id, **q.__dict__))
            session.commit()
        return GenerateExamQuestionsResultSchema(created=len(validated), pool_size=len(current) + len(validated))
    except ValueError as exc:
        session.rollback()
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except RuntimeError as exc:
        session.rollback()
        raise HTTPException(status_code=502, detail="Falha ao gerar questões. Tente novamente.") from exc
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="O acervo mudou e a geração repetiu uma questão. Tente novamente.") from exc


@router.get("/api/exams/{exam_id}/papers", response_model=list[ExamPaperSchema])
def list_exam_papers(exam_id: int, request: Request, session: Session = Depends(get_session)) -> list[ExamPaperSchema]:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    _require_exam(session, exam_id, child.id or 0)
    papers = session.exec(select(ExamPaper).where(ExamPaper.exam_id == exam_id, ExamPaper.child_id == child.id)
                          .order_by(ExamPaper.created_at.desc(), ExamPaper.id.desc()).limit(20)).all()
    return [_paper_schema(p) for p in papers]


@router.post("/api/exams/{exam_id}/papers", response_model=ExamPaperSchema, status_code=201)
def create_exam_paper(exam_id: int, payload: CreateExamPaperSchema, request: Request,
                      session: Session = Depends(get_session)) -> ExamPaperSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    exam = _require_exam(session, exam_id, child.id or 0)
    sources = _exam_sources(session, exam)
    try:
        plan = exam_generation.build_coverage_plan(sources, payload.count, exam.domains)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    paper = ExamPaper(exam_id=exam_id, child_id=child.id or 0, question_count=payload.count,
                      duration_minutes=payload.count * 3, context=payload.context, sources=sources, plan=plan)
    session.add(paper)
    session.commit()
    session.refresh(paper)
    return _paper_schema(paper)


@router.post("/api/exams/{exam_id}/papers/{paper_id}/advance", response_model=ExamPaperSchema)
def advance_exam_paper(exam_id: int, paper_id: int, request: Request,
                       session: Session = Depends(get_session)) -> ExamPaperSchema:
    user_session = main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    paper = _require_exam_paper(session, exam_id, paper_id, child_id)
    if main.jobs.requested(request) and paper.status != "ready":
        return main.jobs.submit(session, "exam", user_session, child,
                                dict(exam_id=exam_id, paper_id=paper_id), module="exams")
    return run_exam_batch(session, user_session, child_id, exam_id, paper_id)


def run_exam_batch(session, user_session, child_id, exam_id, paper_id):
    session.rollback()
    token = uuid.uuid4().hex
    # Claim a durable lease, then release the database transaction before any
    # provider call. A crashed process can be retried after the lease expires.
    with main._generation_lock(session, "exam_paper", paper_id):
        paper = _require_exam_paper(session, exam_id, paper_id, child_id)
        if paper.status == "ready":
            return _paper_schema(paper)
        if paper.generation_token and paper.generation_started_at and paper.generation_started_at > datetime.utcnow() - timedelta(minutes=15):
            raise HTTPException(status_code=409, detail="Esta etapa já está sendo gerada. Aguarde; se houve interrupção, tente novamente em até 15 minutos.")
        counts: dict[str, int] = {}
        approved = session.exec(select(ExamQuestion).where(ExamQuestion.paper_id == paper_id)).all()
        for q in approved:
            counts[q.domain.casefold()] = counts.get(q.domain.casefold(), 0) + 1
        pending = next((p for p in paper.plan if counts.get(p["domain"].casefold(), 0) < p["count"]), None)
        if pending is None:
            raise HTTPException(status_code=409, detail="O plano da prova está inconsistente. Crie uma nova preparação.")
        source = next(s for s in paper.sources if s["domain"] == pending["domain"])
        count = min(5, pending["count"] - counts.get(pending["domain"].casefold(), 0))
        context, name = paper.context, _require_exam(session, exam_id, child_id).name
        existing = [q.question for q in session.exec(select(ExamQuestion).where(ExamQuestion.exam_id == exam_id)).all()]
        paper.generation_token, paper.generation_started_at = token, datetime.utcnow()
        paper.error = None
        session.add(paper)
        session.commit()
    raw = None
    error = None
    provider_error = None
    try:
        raw = exam_generation.generate_competition_batch(subject_name=name, source=source, count=count,
            existing_questions=existing, context=context, ai_config=None, generate=_exam_provider(user_session, session))
    except (ValueError, RuntimeError) as exc:
        error = str(exc) if isinstance(exc, ValueError) else "Falha na comunicação com a IA. Tente retomar a preparação."
    except HTTPException as exc:
        error, provider_error = str(exc.detail), exc
    except Exception:
        logger.exception("Competition paper generation failed", extra={"paper_id": paper_id})
        error = "Não foi possível preparar esta etapa. As questões aprovadas foram preservadas. Tente retomar."
    session.rollback()
    with main._generation_lock(session, "exam_question", exam_id):
        session.expire_all()
        paper = _require_exam_paper(session, exam_id, paper_id, child_id)
        if paper.generation_token != token:
            raise HTTPException(status_code=409, detail="Outra geração assumiu esta etapa. Recarregue a preparação.")
        if raw is not None:
            try:
                all_current = session.exec(select(ExamQuestion).where(ExamQuestion.exam_id == exam_id)).all()
                clean = validate_exam_question_batch(raw, domains=[dict(name=source["domain"], weight=1)],
                                                    existing_questions=[q.question for q in all_current])
                ids = list(paper.question_ids or [])
                with session.begin_nested():
                    for q, metadata in zip(clean, raw):
                        row = ExamQuestion(exam_id=exam_id, paper_id=paper_id, **q.__dict__,
                            option_explanations=metadata["option_explanations"], source_excerpt=metadata["source_excerpt"])
                        # Randomise positions after review; never randomise option texts or keys.
                        row.options = random.sample(row.options, len(row.options))
                        session.add(row)
                        session.flush()
                        ids.append(row.id)
                paper.question_ids = ids
            except (ValueError, IntegrityError):
                error = "O acervo mudou e a geração repetiu uma questão. Tente retomar esta etapa."
        paper.generation_token, paper.generation_started_at = None, None
        paper.error = (error or "")[:1000] or None
        approved_now = session.exec(select(ExamQuestion).where(ExamQuestion.paper_id == paper_id)).all()
        coverage: dict[str, int] = {}
        for q in approved_now:
            coverage[q.domain.casefold()] = coverage.get(q.domain.casefold(), 0) + 1
        complete = len(paper.question_ids or []) == paper.question_count and all(
            coverage.get(p["domain"].casefold(), 0) == p["count"] for p in paper.plan)
        paper.status = "incomplete" if error else ("ready" if complete else "planned")
        session.add(paper)
        session.commit()
        session.refresh(paper)
        result = _paper_schema(paper)
    if provider_error:
        raise provider_error
    return result


@router.post("/api/exams/{exam_id}/papers/{paper_id}/attempts", response_model=ExamAttemptStartSchema, status_code=201)
def start_exam_paper(exam_id: int, paper_id: int, request: Request,
                      session: Session = Depends(get_session)) -> ExamAttemptStartSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    _require_exam_paper(session, exam_id, paper_id, child_id)
    session.rollback()
    with main._generation_lock(session, "exam_attempt", exam_id):
        paper = _require_exam_paper(session, exam_id, paper_id, child_id)
        exam = _require_exam(session, exam_id, child_id)
        active = _active_exam_attempt(session, exam_id, child_id)
        if active:
            if active.paper_id != paper_id:
                raise HTTPException(status_code=409, detail="Continue e encerre a prova em andamento antes de iniciar outro modo.")
            return _attempt_payload(session, active, exam, resumed=True)
        if paper.status != "ready" or len(paper.question_ids or []) != paper.question_count:
            raise HTTPException(status_code=409, detail="Conclua a elaboração e a revisão antes de iniciar a prova.")
        questions = session.exec(select(ExamQuestion).where(ExamQuestion.paper_id == paper_id, ExamQuestion.exam_id == exam_id)).all()
        if {q.id for q in questions} != set(paper.question_ids):
            raise HTTPException(status_code=409, detail="As questões desta preparação estão incompletas.")
        random.shuffle(questions)
        attempt = ExamAttempt(exam_id=exam_id, child_id=child_id, mode="competition", paper_id=paper_id,
                              duration_minutes=paper.duration_minutes, question_count=len(questions))
        session.add(attempt)
        session.flush()
        for i, question in enumerate(questions):
            session.add(ExamAttemptAnswer(attempt_id=attempt.id, exam_question_id=question.id, order_index=i))
        session.commit()
        session.refresh(attempt)
        return _attempt_payload(session, attempt, exam, resumed=False)


@router.get("/api/exams", response_model=list[ExamOverviewSchema])
def list_exams(
    request: Request,
    session: Session = Depends(get_session),
) -> list[ExamOverviewSchema]:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    exams = session.exec(
        select(Exam).where(Exam.child_id == child.id).order_by(Exam.name)
    ).all()

    overviews: list[ExamOverviewSchema] = []
    for exam in exams:
        pool = _exam_pool(session, exam.id or 0)
        by_domain: dict[str, int] = {}
        for question in pool:
            by_domain[question.domain] = by_domain.get(question.domain, 0) + 1
        domains = [
            ExamPoolDomainSchema(
                name=domain["name"],
                weight=domain["weight"],
                available=by_domain.get(domain["name"], 0),
                target=round(domain["weight"] * exam.question_count),
            )
            for domain in (exam.domains or [])
        ]
        attempts = session.exec(
            select(ExamAttempt).where(
                ExamAttempt.exam_id == exam.id,
                ExamAttempt.child_id == child.id,
                ExamAttempt.status == "finished",
            )
        ).all()
        scores = [attempt.score_percent for attempt in attempts if attempt.score_percent is not None and attempt.mode == "standard"]
        mistakes = _exam_mistakes(session, exam.id or 0, child.id or 0)
        open_attempt = _active_exam_attempt(session, exam.id or 0, child.id or 0)
        overviews.append(
            ExamOverviewSchema(
                exam=_exam_schema(exam),
                pool_size=len(pool),
                pool_by_domain=domains,
                best_score_percent=max(scores) if scores else None,
                attempts_count=len(attempts),
                mistakes_count=len(mistakes),
                error_history=exam_generation.error_history([a.model_dump() for a in sorted(attempts, key=lambda a: a.finished_at or a.started_at)]),
                active_attempt_id=open_attempt.id if open_attempt else None,
                active_mode=open_attempt.mode if open_attempt else None,
                active_paper_id=open_attempt.paper_id if open_attempt else None,
                active_seconds_remaining=(
                    remaining_seconds(open_attempt.started_at, open_attempt.duration_minutes or exam.duration_minutes, datetime.utcnow())
                    if open_attempt
                    else None
                ),
            )
        )
    return overviews


@router.get("/api/exams/sources", response_model=list[ExamSourceSchema])
def list_exam_sources(
    request: Request,
    session: Session = Depends(get_session),
) -> list[ExamSourceSchema]:
    """Every subject that already has questions, so any of them can become a simulado."""

    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0

    counted: list[tuple[str, int | None, str, int]] = []
    for area in ("english", "diverse"):
        rows = session.exec(
            select(StudyQuestion.subject_name, func.count(StudyQuestion.id))
            .where(StudyQuestion.child_id == child_id, StudyQuestion.area == area)
            .group_by(StudyQuestion.subject_name)
            .order_by(StudyQuestion.subject_name)
        ).all()
        counted.extend((area, None, name, count) for name, count in rows)
    curriculum_areas = [("general", GENERAL_TRACK)]
    if account_has_coding_enabled(request, session):
        curriculum_areas.append(("coding", PROGRAMMING_TRACK))
    for area, track in curriculum_areas:
        rows = session.exec(
            select(ProgrammingSubject.id, ProgrammingSubject.name, func.count(ProgrammingQuestion.id))
            .join(ProgrammingQuestion, ProgrammingQuestion.subject_id == ProgrammingSubject.id)
            .where(
                ProgrammingSubject.child_id == child_id,
                ProgrammingSubject.track == track,
                ProgrammingQuestion.child_id == child_id,
            )
            .group_by(ProgrammingSubject.id, ProgrammingSubject.name)
            .order_by(ProgrammingSubject.name)
        ).all()
        counted.extend((area, subject_id, name, count) for subject_id, name, count in rows)

    sources: list[ExamSourceSchema] = []
    for area, subject_id, name, count in counted:
        try:
            exam, _ = _subject_exam_slot(session, child_id, area, name)
        except HTTPException:
            exam = None
        sources.append(
            ExamSourceSchema(
                area=area,
                subject_id=subject_id,
                subject_name=name,
                question_count=int(count),
                exam_id=exam.id if exam else None,
            )
        )
    return sources


@router.post("/api/exams/from-subject", response_model=ExamFromSubjectResultSchema)
def create_exam_from_subject(
    payload: CreateExamFromSubjectSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ExamFromSubjectResultSchema:
    """Build — or refresh — the simulado of any subject from the questions it has.

    The questions are copied into the exam pool rather than referenced: an attempt
    keeps pointing at the exact question it drew even if the study question is
    later regenerated. Calling this again only adds what is new, and a legacy
    question that breaks the exam contract is skipped instead of failing the rest.
    """

    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    if payload.area == "coding" and not account_has_coding_enabled(request, session):
        raise HTTPException(status_code=403, detail="Ative o módulo de programação para usar essas questões.")

    subject_name, subject_id, records = _exam_source_records(session, child, payload)
    exam, exam_name = _subject_exam_slot(session, child.id or 0, payload.area, subject_name)
    existing = [question.question for question in _exam_pool(session, exam.id or 0)] if exam else []
    accepted, skipped = import_exam_questions(records, existing_questions=existing)
    if exam is None and not accepted:
        raise HTTPException(
            status_code=422,
            detail="Essa matéria ainda não tem questões de múltipla escolha válidas. Gere questões nela primeiro.",
        )

    if exam is None:
        exam = Exam(
            child_id=child.id or 0,
            subject_id=subject_id,
            code=payload.area,
            name=exam_name,
            question_count=payload.question_count,
            duration_minutes=duration_minutes_for(payload.question_count),
            passing_percent=payload.passing_percent,
            domains=[],
        )
    else:
        exam.question_count = payload.question_count
        exam.duration_minutes = duration_minutes_for(payload.question_count)
        exam.passing_percent = payload.passing_percent
        exam.updated_at = datetime.utcnow()
    session.add(exam)
    session.flush()

    for question in accepted:
        session.add(
            ExamQuestion(
                exam_id=exam.id or 0,
                domain=question.domain,
                question=question.question,
                question_key=question.question_key,
                options=question.options,
                correct_options=question.correct_options,
                response_type=question.response_type,
                explanation=question.explanation,
                reference_url=question.reference_url,
                difficulty=question.difficulty,
            )
        )
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=409, detail="Esse simulado acabou de ser atualizado. Tente de novo."
        ) from exc
    session.refresh(exam)
    return ExamFromSubjectResultSchema(
        exam=_exam_schema(exam),
        imported=len(accepted),
        skipped=skipped,
        pool_size=len(_exam_pool(session, exam.id or 0)),
    )


@router.post("/api/exams", response_model=ExamSchema, status_code=201)
def create_exam(
    payload: CreateExamSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ExamSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    try:
        domains = normalize_domains([domain.model_dump() for domain in payload.domains])
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if payload.subject_id is not None:
        subject = session.get(ProgrammingSubject, payload.subject_id)
        if subject is None or subject.child_id != child.id:
            raise HTTPException(status_code=404, detail="Matéria não encontrada.")

    exam = Exam(
        child_id=child.id or 0,
        subject_id=payload.subject_id,
        code=" ".join(payload.code.split()),
        name=" ".join(payload.name.split()),
        question_count=payload.question_count,
        duration_minutes=duration_minutes_for(payload.question_count),
        passing_percent=payload.passing_percent,
        domains=domains,
    )
    session.add(exam)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="Já existe um simulado com esse nome.") from exc
    session.refresh(exam)
    return _exam_schema(exam)


@router.post("/api/exams/{exam_id}/attempts", response_model=ExamAttemptStartSchema, status_code=201)
def start_exam_attempt(
    exam_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> ExamAttemptStartSchema:
    """Resume the open sitting, or draw a new one by blueprint.

    Closing the exam by accident must not cost the attempt, so an in-progress one
    is handed back as it was: same questions, same order, same answers, and a
    clock counted from when it started rather than from now.

    The questions come back without correct_options or explanation: sending the
    answer key while the sitting is open would defeat the exam.
    """
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    _require_exam(session, exam_id, child_id)
    session.rollback()
    with main._generation_lock(session, "exam_attempt", exam_id):
        return _start_standard_exam_attempt(session, exam_id, child_id)


@router.post("/api/exams/attempts/{attempt_id}/answers", status_code=204)
def record_exam_answer(
    attempt_id: int,
    payload: ExamAnswerSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> None:
    """Store one answer. Deliberately returns nothing: no feedback mid-exam."""
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    attempt = _require_attempt(session, attempt_id, child.id or 0)
    if attempt.status != "in_progress":
        raise HTTPException(status_code=409, detail="Esta tentativa já foi encerrada.")

    answer = session.exec(
        select(ExamAttemptAnswer).where(
            ExamAttemptAnswer.attempt_id == attempt_id,
            ExamAttemptAnswer.exam_question_id == payload.exam_question_id,
        )
    ).first()
    if answer is None:
        raise HTTPException(status_code=404, detail="Questão não faz parte desta tentativa.")

    question = session.get(ExamQuestion, payload.exam_question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Questão não encontrada.")

    valid_options = {option.casefold(): option for option in (question.options or [])}
    selected: list[str] = []
    for option in payload.selected_options:
        match = valid_options.get(" ".join(str(option).split()).casefold())
        if match is None:
            raise HTTPException(status_code=422, detail="Alternativa inválida para esta questão.")
        if match not in selected:
            selected.append(match)

    answer.selected_options = selected
    # Graded here so finishing stays a pure aggregation, but never returned yet.
    answer.correct = grade_answer(selected, question.correct_options or [])
    answer.answered_at = datetime.utcnow()
    session.add(answer)
    session.commit()


@router.post("/api/exams/attempts/{attempt_id}/finish", response_model=ExamAttemptResultSchema)
def finish_exam_attempt(
    attempt_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> ExamAttemptResultSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    attempt = _require_attempt(session, attempt_id, child.id or 0)
    exam = _require_exam(session, attempt.exam_id, child.id or 0)

    answers = list(
        session.exec(
            select(ExamAttemptAnswer)
            .where(ExamAttemptAnswer.attempt_id == attempt_id)
            .order_by(ExamAttemptAnswer.order_index)
        ).all()
    )
    questions_by_id = {
        question.id: question
        for question in session.exec(
            select(ExamQuestion).where(
                ExamQuestion.id.in_([answer.exam_question_id for answer in answers] or [0])
            )
        ).all()
    }

    drawn = [questions_by_id[answer.exam_question_id] for answer in answers if answer.exam_question_id in questions_by_id]
    correct_ids = {
        answer.exam_question_id
        for answer in answers
        if answer.correct and answer.exam_question_id in questions_by_id
    }

    if attempt.status == "in_progress":
        finished_at = datetime.utcnow()
        exam_subject = session.get(ProgrammingSubject, exam.subject_id) if exam.subject_id else None
        percent = score_percent(len(correct_ids), len(answers))
        attempt.status = "finished"
        attempt.finished_at = finished_at
        attempt.duration_seconds = max(0, int((finished_at - attempt.started_at).total_seconds()))
        attempt.correct_count = len(correct_ids)
        attempt.score_percent = percent
        attempt.passed = has_passed(percent, exam.passing_percent)
        attempt.domain_breakdown = build_domain_breakdown(drawn, correct_ids)
        for answer in answers:
            question = questions_by_id.get(answer.exam_question_id)
            if question and question.exam_id == exam.id and answer.selected_options:
                schedule_answer(question, answer.correct, finished_at)
                session.add(question)
        add_daily_activity(
            session,
            child_id=child.id or 0,
            activity_type="exam",
            activity_title=f"Simulado: {exam.name}",
            activity_date=activity_date_for(finished_at),
            activity_id=exam.id,
            result_score=float(percent),
            result_details={
                "exam_id": exam.id,
                "exam_name": exam.name,
                "subject_name": exam_subject.name if exam_subject else None,
                "correct": len(correct_ids),
                "total": len(answers),
                "passed": attempt.passed,
                "passing_percent": exam.passing_percent,
                "questions": [
                    {
                        "question_number": answer.order_index + 1,
                        "question_id": answer.exam_question_id,
                        "question": questions_by_id[answer.exam_question_id].question,
                        "domain": questions_by_id[answer.exam_question_id].domain,
                        "selected_options": list(answer.selected_options or []),
                        "correct": bool(answer.correct),
                    }
                    for answer in answers
                    if answer.exam_question_id in questions_by_id
                ],
            },
            duration_seconds=attempt.duration_seconds,
        )
        session.add(attempt)
        session.commit()
        session.refresh(attempt)

    review = [
        ExamAttemptReviewItemSchema(
            question=_exam_question_schema(questions_by_id[answer.exam_question_id]),
            selected_options=list(answer.selected_options or []),
            correct=answer.correct,
        )
        for answer in answers
        if answer.exam_question_id in questions_by_id
    ]
    return ExamAttemptResultSchema(
        attempt=_exam_attempt_schema(attempt), exam=_exam_schema(exam), review=review
    )


@router.get("/api/exams/{exam_id}/attempts", response_model=list[ExamAttemptSchema])
def list_exam_attempts(
    exam_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> list[ExamAttemptSchema]:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    _require_exam(session, exam_id, child.id or 0)
    attempts = session.exec(
        select(ExamAttempt)
        .where(ExamAttempt.exam_id == exam_id, ExamAttempt.child_id == child.id)
        .order_by(ExamAttempt.started_at.desc())
    ).all()
    return [_exam_attempt_schema(attempt) for attempt in attempts]
