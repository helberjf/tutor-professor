"""Routes under /api/objectives/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
import json
import time
import uuid
from dataclasses import replace
from datetime import datetime
from datetime import timedelta
from deps import NO_AI_CREDITS_DETAIL
from deps import activity_today
from deps import get_session
from deps import logger
from deps import phrase_generation_service
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from learning import OBJECTIVE_ACTIVE
from learning import OBJECTIVE_ARCHIVED
from learning import archived_plan_ids
from learning import objective_items_for
from learning import objective_progress
from learning import sorted_objectives
from learning import sync_objective_achievement
from models.database import ChildProfile
from models.database import Objective
from models.database import StudyPlan
from schemas.schemas import CreateObjectiveItemSchema
from schemas.schemas import CreateObjectiveSchema
from schemas.schemas import CreatePlanRequestSchema
from schemas.schemas import GeneratePlanRequestSchema
from schemas.schemas import ObjectiveAnalysisJobSchema
from schemas.schemas import ObjectiveSchema
from schemas.schemas import ObjectiveStudyOptionsSchema
from schemas.schemas import ObjectivesSummarySchema
from schemas.schemas import PlanContextSchema
from schemas.schemas import PlanDraftSchema
from schemas.schemas import PlanFormSchema
from schemas.schemas import PlanTemplateSummarySchema
from schemas.schemas import RevisePlanRequestSchema
from schemas.schemas import StudyPlanSchema
from schemas.schemas import UpdateObjectiveItemSchema
from schemas.schemas import UpdateObjectiveSchema
from schemas.schemas import UpdatePlanSchema
from services import objective_analysis_job_service
from services import objective_analysis_service
from services.ai_flashcard_service import normalize_front
from services.study_plan_service import CurrentPriority
from services.study_plan_service import build_plan_prompts
from services.study_plan_service import draft_to_payload
from services.study_plan_service import load_plan_templates
from services.study_plan_service import parse_plan_response
from sqlalchemy import func
from sqlalchemy import text
from sqlmodel import Session
from sqlmodel import select
from fastapi import APIRouter

import main
from main import (
    MAX_ITEMS_PER_OBJECTIVE,
    MAX_OBJECTIVES_PER_CHILD,
    MAX_PLANS_PER_CHILD,
    MAX_REVISION_ITEMS_SHOWN,
    OBJECTIVE_ANALYSIS_CLAIM_SECONDS,
    OBJECTIVE_ANALYSIS_STEP_TIMEOUT_SECONDS,
    PLAN_AI_NOT_CONFIGURED,
    PLAN_AI_UNUSABLE,
    PLAN_GENERATION_TIMEOUT_SECONDS,
    PLAN_PRIORITY_WITHOUT_ITEMS,
    PLAN_REVISION_MISMATCH,
    PLAN_TEMPLATE_NOT_FOUND,
    _admit_analysis_job,
    _analysis_job_envelope,
    _analysis_job_provider,
    _analysis_job_signatures,
    _begin_analysis_transaction,
    _locked_analysis_objective,
    _record_analysis_job_answer,
    _refund_analysis_job,
    _release_analysis_job_claim,
    _require_analysis_claim,
    _require_analysis_job_current,
    _reserve_objective_analysis_credit,
    add_plan_objective,
    apply_plan_form,
    build_objective_schema,
    build_study_plan_schema,
    child_age_group,
    create_objective_items,
    ensure_objective_capacity,
    learner_snapshot_for,
    next_objective_item_order,
    objective_study_options_for,
    plan_ai_config,
    plan_objectives_for,
    plan_source_for,
    require_owned_objective,
    require_owned_objective_item,
    require_owned_plan,
)


router = APIRouter()


@router.get("/api/objectives/study-options", response_model=ObjectiveStudyOptionsSchema)
def get_objective_study_options(request: Request, session: Session = Depends(get_session)) -> ObjectiveStudyOptionsSchema:
    session_record = main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    config, reason = plan_ai_config(session_record, session)
    return ObjectiveStudyOptionsSchema(disciplines=objective_study_options_for(session, child),
                                       ai_available=config is not None, ai_unavailable_reason=reason)


@router.post("/api/objectives/{objective_id}/analyze", response_model=ObjectiveSchema)
def analyze_objective(objective_id: int, request: Request, session: Session = Depends(get_session)) -> ObjectiveSchema:
    started_at = time.monotonic()
    session_record = main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    user_id = session_record.user_id
    objective = require_owned_objective(session, objective_id=objective_id, child_id=child_id)
    scope = objective_analysis_service.current_scope(objective.study_scope, objective_study_options_for(session, child))
    if scope is None or not scope["available"]:
        raise HTTPException(status_code=422, detail="Escolha uma disciplina e tópicos disponíveis antes de analisar o objetivo.")
    config, reason = plan_ai_config(session_record, session)
    if config is None:
        if reason == "no_credits":
            raise HTTPException(status_code=402, detail=NO_AI_CREDITS_DETAIL)
        raise HTTPException(status_code=403, detail="Configure sua chave de API em Configurações para analisar o objetivo.")
    signature = objective_analysis_service.input_signature(objective)
    scope_signature = objective_analysis_service.scope_signature(scope)
    curriculum_signature = objective_analysis_service.curriculum_signature(session, child_id, scope)
    evaluated_scope = scope
    evaluated_objective = dict(title=objective.title, description=objective.description)
    context = objective_analysis_service.collect_evidence(session, child, scope)
    base_language, age_group = child.base_language, child_age_group(child)
    # Do not retain a read transaction or row lock during the external call.
    session.rollback()
    config, refund = _reserve_objective_analysis_credit(user_id, session, config)
    provider_answered = False
    original_success = config.on_success

    def record_operation_answer() -> None:
        nonlocal provider_answered
        if provider_answered:
            return
        provider_answered = True
        if original_success is not None:
            original_success()
        # Own-key callbacks can reopen a read transaction while loading their
        # configuration. Release it before the next batch's external call.
        session.rollback()

    config = replace(config, on_success=record_operation_answer)
    try:
        result = objective_analysis_service.analyze_history(
            **evaluated_objective, scope=scope, context=context, base_language=base_language,
            age_group=age_group, generate=phrase_generation_service.generate_json_text,
            ai_config=config, timeout_seconds=PLAN_GENERATION_TIMEOUT_SECONDS, started_at=started_at,
        )
    except Exception as exc:
        if refund is not None and not provider_answered:
            refund()
        if isinstance(exc, ValueError):
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        if isinstance(exc, RuntimeError):
            detail = (str(exc) if str(exc) == objective_analysis_service.INCOMPLETE_HISTORY_DETAIL else
                      "Não foi possível concluir a análise de todo o histórico agora. A análise anterior foi mantida. Tente novamente.")
            raise HTTPException(status_code=502, detail=detail) from exc
        raise

    # Credit/usage callbacks can reload rows; expire everything before the check.
    session.rollback()
    if session.get_bind().dialect.name == "sqlite":
        # SQLite ignores SELECT FOR UPDATE. Acquire its write lock only after
        # the provider, covering the final reload/check/write as one operation.
        session.execute(text("BEGIN IMMEDIATE"))
    session.expire_all()
    objective = session.exec(select(Objective).where(Objective.id == objective_id,
                              Objective.child_id == child_id).with_for_update()).first()
    if objective is None:
        raise HTTPException(status_code=404, detail="Objetivo não encontrado.")
    if objective_analysis_service.input_signature(objective) != signature:
        raise HTTPException(status_code=409, detail="O objetivo mudou durante a análise. Atualize a página e peça a análise de novo.")
    child = session.get(ChildProfile, child_id)
    if child is None:
        raise HTTPException(status_code=404, detail="Perfil não encontrado.")
    scope = objective_analysis_service.current_scope(objective.study_scope, objective_study_options_for(session, child))
    if (scope is None or not scope["available"] or objective_analysis_service.scope_signature(scope) != scope_signature
            or objective_analysis_service.curriculum_signature(session, child_id, scope) != curriculum_signature):
        raise HTTPException(status_code=409, detail="Os tópicos mudaram durante a análise. Revise o escopo e tente novamente.")
    now = datetime.utcnow()
    objective.study_analysis = dict(result, evidence_count=context["learning_count"],
                                    evidence_refs=context["evidence_refs"], context_truncated=context["context_truncated"],
                                    generated_at=now.isoformat(), input_signature=signature,
                                    evaluated_scope=evaluated_scope, evaluated_objective=evaluated_objective)
    objective.updated_at = now
    session.add(objective)
    session.commit()
    session.refresh(objective)
    return build_objective_schema(objective, objective_items_for(session, objective_id), session=session)


@router.post("/api/objectives/{objective_id}/analysis-job", response_model=ObjectiveAnalysisJobSchema)
def start_objective_analysis_job(objective_id: int, request: Request, session: Session = Depends(get_session)) -> ObjectiveAnalysisJobSchema:
    session_record = main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id, user_id = child.id or 0, session_record.user_id
    objective = _locked_analysis_objective(session, objective_id, child_id)
    child = session.get(ChildProfile, child_id)
    scope, signatures = _analysis_job_signatures(session, objective, child)
    _, provider_signature, mode = _analysis_job_provider(session, user_id)
    context = objective_analysis_service.collect_evidence(session, child, scope)
    evidence_signature = objective_analysis_job_service.signature(context)
    saved = objective.analysis_workflow
    if (saved and saved["status"] != "complete" and saved["signatures"] == signatures
            and saved["evidence_signature"] == evidence_signature and saved["provider_signature"] == provider_signature):
        if main.jobs.requested(request):
            return main.jobs.submit(session, "objective", session_record, child,
                                    dict(objective_id=objective_id, job_id=saved["job_id"]))
        result = _analysis_job_envelope(session, objective)
        session.rollback()
        return result
    if saved:
        old = json.loads(json.dumps(saved))
        _refund_analysis_job(session, old)
    workflow = objective_analysis_job_service.new_workflow(title=objective.title, description=objective.description,
        scope=scope, context=context, base_language=child.base_language, age_group=child_age_group(child))
    workflow.update(job_id=str(uuid.uuid4()), signatures=signatures, evidence_signature=evidence_signature,
                    provider_signature=provider_signature,
                    billing=dict(user_id=user_id, mode=mode, admitted=False, reserved=False, answered=False, reservation_date=None))
    objective.analysis_workflow = workflow
    session.add(objective)
    if main.jobs.requested(request):
        return main.jobs.submit(session, "objective", session_record, child,
                                dict(objective_id=objective_id, job_id=workflow["job_id"]))
    session.commit()
    return _analysis_job_envelope(session, objective)


@router.post("/api/objectives/{objective_id}/analysis-job/{job_id}/step", response_model=ObjectiveAnalysisJobSchema)
def step_objective_analysis_job(objective_id: int, job_id: str, request: Request,
                                session: Session = Depends(get_session)) -> ObjectiveAnalysisJobSchema:
    session_record = main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id, user_id = child.id or 0, session_record.user_id
    return run_objective_step(session, user_id, child_id, objective_id, job_id)


def run_objective_step(session, user_id, child_id, objective_id, job_id):
    objective = _locked_analysis_objective(session, objective_id, child_id)
    saved = objective.analysis_workflow
    if not saved or saved["job_id"] != job_id:
        raise HTTPException(status_code=404, detail="Análise não encontrada. Inicie ou retome a análise atual.")
    if saved["status"] == "complete":
        result = _analysis_job_envelope(session, objective)
        session.rollback()
        return result
    child = session.get(ChildProfile, child_id)
    config, provider_signature, _ = _analysis_job_provider(session, user_id)
    _require_analysis_job_current(session, objective, child, saved, provider_signature)
    claim = saved.get("claim")
    if claim and datetime.fromisoformat(claim["expires_at"]) > datetime.utcnow():
        result = _analysis_job_envelope(session, objective)
        session.rollback()
        return result
    workflow = json.loads(json.dumps(saved))
    system, prompt = objective_analysis_job_service.step_prompts(workflow)
    _admit_analysis_job(session, workflow)
    token = str(uuid.uuid4())
    workflow.update(status="running", claim=dict(token=token,
        expires_at=(datetime.utcnow() + timedelta(seconds=OBJECTIVE_ANALYSIS_CLAIM_SECONDS)).isoformat()))
    objective.analysis_workflow = workflow
    session.add(objective)
    session.commit()
    answered = False

    def record_answer() -> None:
        nonlocal answered
        if not answered:
            _record_analysis_job_answer(session, objective_id, child_id, job_id, token, config)
            answered = True

    try:
        raw = phrase_generation_service.generate_json_text(system_text=system, prompt=prompt, temperature=0.3,
            ai_config=replace(config, on_success=record_answer), timeout_seconds=OBJECTIVE_ANALYSIS_STEP_TIMEOUT_SECONDS)
        # A provider adapter that returns an answer without its hook still counts.
        record_answer()
        objective = _locked_analysis_objective(session, objective_id, child_id)
        workflow = _require_analysis_claim(objective, job_id, token)
        child = session.get(ChildProfile, child_id)
        _, current_provider_signature, _ = _analysis_job_provider(session, user_id)
        _require_analysis_job_current(session, objective, child, workflow, current_provider_signature)
        advanced, result = objective_analysis_job_service.checkpoint(workflow, raw)
        if result is not None:
            context = advanced["context"]
            now = datetime.utcnow()
            objective.study_analysis = dict(result, evidence_count=context["learning_count"], evidence_refs=context["evidence_refs"],
                context_truncated=False, generated_at=now.isoformat(), input_signature=advanced["signatures"]["input"],
                evaluated_scope=advanced["inputs"]["scope"], evaluated_objective=dict(
                    title=advanced["inputs"]["title"], description=advanced["inputs"]["description"]))
            objective.updated_at = now
            # Retain the receipt for idempotent final retries; release large private evidence.
            advanced.update(context=None, groups=[], summaries=[])
        objective.analysis_workflow = advanced
        session.add(objective)
        session.commit()
        return _analysis_job_envelope(session, objective)
    except Exception as exc:
        _release_analysis_job_claim(session, objective_id, child_id, job_id, token)
        if isinstance(exc, HTTPException):
            raise
        detail = str(exc) if isinstance(exc, ValueError) else "Não foi possível concluir esta etapa agora. A análise anterior foi mantida. Tente novamente."
        raise HTTPException(status_code=502, detail=detail) from exc


@router.get("/api/objectives", response_model=list[ObjectiveSchema])
def list_objectives(
    request: Request,
    include_archived: bool = False,
    session: Session = Depends(get_session),
) -> list[ObjectiveSchema]:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    query = select(Objective).where(Objective.child_id == child_id)
    if not include_archived:
        query = query.where(Objective.status == OBJECTIVE_ACTIVE)
    objectives = sorted_objectives(session.exec(query).all())
    if not include_archived:
        hidden_plans = archived_plan_ids(session, child_id)
        objectives = [objective for objective in objectives if objective.plan_id not in hidden_plans]
    return [
        build_objective_schema(objective, objective_items_for(session, objective.id or 0), session=session)
        for objective in objectives
    ]


@router.get("/api/objectives/summary", response_model=ObjectivesSummarySchema)
def get_objectives_summary(
    request: Request,
    session: Session = Depends(get_session),
) -> ObjectivesSummarySchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    objectives = sorted_objectives(
        session.exec(select(Objective).where(Objective.child_id == child_id)).all()
    )
    hidden_plans = archived_plan_ids(session, child_id)
    active = [
        objective
        for objective in objectives
        if objective.status == OBJECTIVE_ACTIVE and objective.plan_id not in hidden_plans
    ]
    schemas = [
        build_objective_schema(objective, objective_items_for(session, objective.id or 0), session=session)
        for objective in active
    ]
    average = round(sum(schema.progress_percent for schema in schemas) / len(schemas)) if schemas else 0
    return ObjectivesSummarySchema(
        active_count=len(active),
        achieved_count=sum(1 for schema in schemas if schema.progress_percent >= 100),
        archived_count=sum(1 for objective in objectives if objective.status == OBJECTIVE_ARCHIVED),
        total_items=sum(schema.item_count for schema in schemas),
        done_items=sum(schema.done_count for schema in schemas),
        average_progress_percent=average,
        objectives=schemas,
    )


@router.post("/api/objectives", response_model=ObjectiveSchema, status_code=201)
def create_objective(
    payload: CreateObjectiveSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ObjectiveSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    existing = session.exec(
        select(func.count()).select_from(Objective).where(Objective.child_id == child_id)
    ).one()
    if int(existing or 0) >= MAX_OBJECTIVES_PER_CHILD:
        raise HTTPException(
            status_code=422,
            detail=f"Limite de {MAX_OBJECTIVES_PER_CHILD} objetivos atingido. Arquive ou exclua algum antes de criar outro.",
        )
    now = datetime.utcnow()
    try:
        study_scope = objective_analysis_service.resolve_scope(
            payload.study_scope.model_dump() if payload.study_scope else None,
            objective_study_options_for(session, child) if payload.study_scope else [],
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    objective = Objective(
        child_id=child_id,
        title=payload.title.strip(),
        description=(payload.description or "").strip() or None,
        icon_emoji=(payload.icon_emoji or "").strip() or None,
        target_date=payload.target_date,
        order_index=int(existing or 0) + 1,
        study_scope=study_scope,
        created_at=now,
        updated_at=now,
    )
    session.add(objective)
    session.flush()
    create_objective_items(
        session,
        objective=objective,
        child_id=child_id,
        payloads=payload.items[:MAX_ITEMS_PER_OBJECTIVE],
        start_order=1,
    )
    session.commit()
    session.refresh(objective)
    return build_objective_schema(objective, objective_items_for(session, objective.id or 0), session=session)


@router.put("/api/objectives/{objective_id}", response_model=ObjectiveSchema)
def update_objective(
    objective_id: int,
    payload: UpdateObjectiveSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ObjectiveSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    objective = require_owned_objective(session, objective_id=objective_id, child_id=child.id or 0)
    if "study_scope" in payload.model_fields_set:
        try:
            objective.study_scope = objective_analysis_service.resolve_scope(
                payload.study_scope.model_dump() if payload.study_scope else None,
                objective_study_options_for(session, child) if payload.study_scope else [],
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    if payload.title is not None:
        objective.title = payload.title.strip() or objective.title
    if payload.description is not None:
        objective.description = payload.description.strip() or None
    if payload.icon_emoji is not None:
        objective.icon_emoji = payload.icon_emoji.strip() or None
    if payload.clear_target_date:
        objective.target_date = None
    elif payload.target_date is not None:
        objective.target_date = payload.target_date
    if payload.status is not None:
        objective.status = payload.status
    objective.updated_at = datetime.utcnow()
    session.add(objective)
    session.commit()
    session.refresh(objective)
    return build_objective_schema(objective, objective_items_for(session, objective.id or 0), session=session)


@router.delete("/api/objectives/{objective_id}", status_code=204)
def delete_objective(
    objective_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> None:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    objective = _locked_analysis_objective(session, objective_id, child.id or 0)
    if objective.analysis_workflow:
        _refund_analysis_job(session, json.loads(json.dumps(objective.analysis_workflow)))
    # The items first: the schema has no cascade, so deleting the objective on
    # its own would leave rows nobody can reach.
    for item in objective_items_for(session, objective.id or 0):
        session.delete(item)
    # Without ORM relationships, the unit of work does not order these deletes.
    session.flush()
    session.delete(objective)
    session.commit()


@router.post("/api/objectives/{objective_id}/items", response_model=ObjectiveSchema, status_code=201)
def add_objective_item(
    objective_id: int,
    payload: CreateObjectiveItemSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ObjectiveSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    objective = require_owned_objective(session, objective_id=objective_id, child_id=child_id)
    items = objective_items_for(session, objective.id or 0)
    if len(items) >= MAX_ITEMS_PER_OBJECTIVE:
        raise HTTPException(
            status_code=422,
            detail=f"Limite de {MAX_ITEMS_PER_OBJECTIVE} itens por objetivo atingido.",
        )
    create_objective_items(
        session,
        objective=objective,
        child_id=child_id,
        payloads=[payload],
        start_order=next_objective_item_order(session, objective.id or 0),
    )
    objective.updated_at = datetime.utcnow()
    session.add(objective)
    session.flush()
    # A new unchecked item can pull a finished objective back below 100%.
    sync_objective_achievement(session, objective, objective_items_for(session, objective.id or 0))
    session.commit()
    session.refresh(objective)
    return build_objective_schema(objective, objective_items_for(session, objective.id or 0), session=session)


@router.put("/api/objectives/items/{item_id}", response_model=ObjectiveSchema)
def update_objective_item(
    item_id: int,
    payload: UpdateObjectiveItemSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ObjectiveSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    item = require_owned_objective_item(session, item_id=item_id, child_id=child_id)
    objective = require_owned_objective(session, objective_id=item.objective_id, child_id=child_id)
    if payload.title is not None:
        item.title = payload.title.strip() or item.title
    if payload.notes is not None:
        item.notes = payload.notes.strip() or None
    if payload.area is not None:
        item.area = payload.area
    if payload.weight is not None:
        item.weight = payload.weight
    if payload.done is not None and payload.done != item.done:
        item.done = payload.done
        item.completed_at = datetime.utcnow() if payload.done else None
        # Touching the checkbox by hand makes it the learner's call either way,
        # so the "concluído estudando" badge stops applying.
        item.auto_completed = False
    session.add(item)
    objective.updated_at = datetime.utcnow()
    session.add(objective)
    session.flush()
    sync_objective_achievement(session, objective, objective_items_for(session, objective.id or 0))
    session.commit()
    session.refresh(objective)
    return build_objective_schema(objective, objective_items_for(session, objective.id or 0), session=session)


@router.delete("/api/objectives/items/{item_id}", response_model=ObjectiveSchema)
def delete_objective_item(
    item_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> ObjectiveSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    item = require_owned_objective_item(session, item_id=item_id, child_id=child_id)
    objective = require_owned_objective(session, objective_id=item.objective_id, child_id=child_id)
    session.delete(item)
    objective.updated_at = datetime.utcnow()
    session.add(objective)
    session.flush()
    # Removing the last unchecked item can complete the objective.
    sync_objective_achievement(session, objective, objective_items_for(session, objective.id or 0))
    session.commit()
    session.refresh(objective)
    return build_objective_schema(objective, objective_items_for(session, objective.id or 0), session=session)


@router.get("/api/objectives/plan/context", response_model=PlanContextSchema)
def get_study_plan_context(
    request: Request,
    session: Session = Depends(get_session),
) -> PlanContextSchema:
    session_record = main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    config, reason = plan_ai_config(session_record, session)
    last_plan = session.exec(
        select(StudyPlan)
        .where(StudyPlan.child_id == (child.id or 0))
        .order_by(StudyPlan.updated_at.desc(), StudyPlan.id.desc())
    ).first()
    return PlanContextSchema(
        ai_available=config is not None,
        ai_unavailable_reason=reason,
        snapshot=learner_snapshot_for(session, request, child),
        last_form=(
            PlanFormSchema(
                goal=last_plan.goal,
                profile=last_plan.profile,
                weekly_hours=last_plan.weekly_hours,
                target_date=last_plan.target_date,
            )
            if last_plan is not None
            else None
        ),
    )


@router.get("/api/objectives/plan/templates", response_model=list[PlanTemplateSummarySchema])
def list_study_plan_templates(
    request: Request,
    session: Session = Depends(get_session),
) -> list[PlanTemplateSummarySchema]:
    main.require_parent_session(request, session)
    return [
        PlanTemplateSummarySchema(
            slug=template.slug,
            title=template.title,
            summary=template.summary,
            priority_count=len(template.draft.priorities),
        )
        for template in load_plan_templates().values()
    ]


@router.get("/api/objectives/plan/templates/{slug}", response_model=PlanDraftSchema)
def get_study_plan_template(
    slug: str,
    request: Request,
    session: Session = Depends(get_session),
) -> PlanDraftSchema:
    main.require_parent_session(request, session)
    template = load_plan_templates().get(slug)
    if template is None:
        raise HTTPException(status_code=404, detail=PLAN_TEMPLATE_NOT_FOUND)
    return PlanDraftSchema.model_validate(
        draft_to_payload(template.draft, source=f"template:{template.slug}")
    )


@router.post("/api/objectives/plan/generate", response_model=PlanDraftSchema)
def generate_study_plan_draft(
    payload: GeneratePlanRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> PlanDraftSchema:
    session_record = main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0

    revising: StudyPlan | None = None
    labels: dict[str, int] = {}
    current_plan = None
    if payload.plan_id is not None:
        revising = require_owned_plan(session, plan_id=payload.plan_id, child_id=child_id)
        priorities: list[CurrentPriority] = []
        active = [
            objective
            for objective in plan_objectives_for(session, revising)
            if objective.status == OBJECTIVE_ACTIVE
        ]
        for position, objective in enumerate(active, start=1):
            items = objective_items_for(session, objective.id or 0)
            _, _, percent = objective_progress(items)
            label = f"P{position}"
            labels[label] = objective.id or 0
            priorities.append(
                CurrentPriority(
                    label=label,
                    objective_id=objective.id or 0,
                    title=objective.title,
                    percent=percent,
                    items=tuple((item.title, item.done) for item in items[:MAX_REVISION_ITEMS_SHOWN]),
                )
            )
        current_plan = (revising.diagnosis, priorities)

    config, reason = plan_ai_config(session_record, session)
    if config is None:
        if reason == "no_credits":
            raise HTTPException(status_code=402, detail=NO_AI_CREDITS_DETAIL)
        raise HTTPException(status_code=403, detail=PLAN_AI_NOT_CONFIGURED)

    snapshot = (
        learner_snapshot_for(
            session,
            request,
            child,
            exclude_plan_id=revising.id if revising is not None else None,
        )
        if payload.include_app_history
        else []
    )
    system_text, prompt = build_plan_prompts(
        goal=payload.goal,
        profile=payload.profile,
        weekly_hours=payload.weekly_hours,
        target_date=payload.target_date,
        snapshot=snapshot,
        base_language=child.base_language,
        age_group=child_age_group(child),
        today=activity_today(),
        current_plan=current_plan,
    )
    try:
        response_text = phrase_generation_service.generate_json_text(
            system_text=system_text,
            prompt=prompt,
            temperature=0.4,
            ai_config=config,
            timeout_seconds=PLAN_GENERATION_TIMEOUT_SECONDS,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    try:
        draft = parse_plan_response(response_text, allowed_continues=labels.keys())
    except ValueError as exc:
        logger.warning("study plan draft rejected: %s", exc)
        raise HTTPException(status_code=502, detail=PLAN_AI_UNUSABLE) from exc

    body = draft_to_payload(draft, source="ai")
    if revising is not None:
        continued: set[int] = set()
        for priority_body, priority in zip(body["priorities"], draft.priorities):
            if priority.continues:
                objective_id = labels[priority.continues]
                priority_body["objective_id"] = objective_id
                continued.add(objective_id)
                # Models repeat existing items despite being told not to. Saving
                # would skip them anyway; dropping them here keeps the review
                # screen from announcing them as new.
                existing = {
                    normalize_front(item.title)
                    for item in objective_items_for(session, objective_id)
                }
                priority_body["items"] = [
                    item
                    for item in priority_body["items"]
                    if normalize_front(item["title"]) not in existing
                ]
        body["plan_id"] = revising.id
        body["dropped_objective_ids"] = [
            objective_id for objective_id in labels.values() if objective_id not in continued
        ]
    return PlanDraftSchema.model_validate(body)


@router.get("/api/objectives/plans", response_model=list[StudyPlanSchema])
def list_study_plans(
    request: Request,
    include_archived: bool = False,
    session: Session = Depends(get_session),
) -> list[StudyPlanSchema]:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    query = select(StudyPlan).where(StudyPlan.child_id == (child.id or 0))
    if not include_archived:
        query = query.where(StudyPlan.status == OBJECTIVE_ACTIVE)
    plans = session.exec(query.order_by(StudyPlan.created_at.desc(), StudyPlan.id.desc())).all()
    return [build_study_plan_schema(session, plan) for plan in plans]


@router.post("/api/objectives/plans", response_model=StudyPlanSchema, status_code=201)
def create_study_plan(
    payload: CreatePlanRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyPlanSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    draft = payload.draft
    if any(not priority.items for priority in draft.priorities):
        raise HTTPException(status_code=422, detail=PLAN_PRIORITY_WITHOUT_ITEMS)
    plans = int(
        session.exec(
            select(func.count()).select_from(StudyPlan).where(StudyPlan.child_id == child_id)
        ).one()
        or 0
    )
    if plans >= MAX_PLANS_PER_CHILD:
        raise HTTPException(
            status_code=422,
            detail=f"Limite de {MAX_PLANS_PER_CHILD} planos atingido. Exclua um plano antigo antes de criar outro.",
        )
    existing = ensure_objective_capacity(session, child_id, len(draft.priorities))

    now = datetime.utcnow()
    plan = StudyPlan(
        child_id=child_id,
        title=draft.title.strip(),
        goal=payload.goal.strip(),
        diagnosis=draft.diagnosis.strip(),
        focus=(draft.focus or "").strip() or None,
        avoid=[entry.model_dump() for entry in draft.avoid],
        shortest_path=[step.strip() for step in draft.shortest_path if step.strip()],
        source=plan_source_for(draft),
        created_at=now,
        updated_at=now,
    )
    apply_plan_form(plan, payload)
    session.add(plan)
    session.flush()
    for position, priority in enumerate(draft.priorities, start=1):
        add_plan_objective(
            session,
            plan=plan,
            priority=priority,
            plan_order=position,
            order_index=existing + position,
            now=now,
        )
    session.commit()
    session.refresh(plan)
    return build_study_plan_schema(session, plan)


@router.put("/api/objectives/plans/{plan_id}", response_model=StudyPlanSchema)
def update_study_plan(
    plan_id: int,
    payload: UpdatePlanSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyPlanSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    plan = require_owned_plan(session, plan_id=plan_id, child_id=child.id or 0)
    if payload.title is not None:
        plan.title = payload.title.strip() or plan.title
    if payload.status is not None:
        plan.status = payload.status
    plan.updated_at = datetime.utcnow()
    session.add(plan)
    session.commit()
    session.refresh(plan)
    return build_study_plan_schema(session, plan)


@router.delete("/api/objectives/plans/{plan_id}", status_code=204)
def delete_study_plan(
    plan_id: int,
    request: Request,
    delete_objectives: bool = False,
    session: Session = Depends(get_session),
) -> None:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    _begin_analysis_transaction(session)
    plan = session.exec(select(StudyPlan).where(StudyPlan.id == plan_id, StudyPlan.child_id == child_id).with_for_update()).first()
    if plan is None:
        raise HTTPException(status_code=404, detail="Plano não encontrado.")
    objectives = session.exec(select(Objective).where(Objective.plan_id == plan_id,
                              Objective.child_id == child_id).order_by(Objective.id).with_for_update()).all()
    for objective in objectives:
        if delete_objectives:
            if objective.analysis_workflow:
                _refund_analysis_job(session, json.loads(json.dumps(objective.analysis_workflow)))
            for item in objective_items_for(session, objective.id or 0):
                session.delete(item)
            # Persist child deletes before a later query can autoflush the parent.
            session.flush()
            session.delete(objective)
        else:
            # The progress belongs to the learner, not to the plan: without the
            # plan these simply become standalone objectives.
            objective.plan_id = None
            objective.plan_order = None
            objective.updated_at = datetime.utcnow()
            session.add(objective)
    session.flush()
    session.delete(plan)
    session.commit()


@router.post("/api/objectives/plans/{plan_id}/revise", response_model=StudyPlanSchema)
def revise_study_plan(
    plan_id: int,
    payload: RevisePlanRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyPlanSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    child_id = child.id or 0
    plan = require_owned_plan(session, plan_id=plan_id, child_id=child_id)
    by_id = {objective.id: objective for objective in plan_objectives_for(session, plan)}
    draft = payload.draft

    continued_ids = [priority.objective_id for priority in draft.priorities if priority.objective_id is not None]
    archive_ids = set(payload.archive_objective_ids)
    if (
        any(objective_id not in by_id for objective_id in continued_ids)
        or len(set(continued_ids)) != len(continued_ids)
        or any(objective_id not in by_id for objective_id in archive_ids)
        or archive_ids & set(continued_ids)
    ):
        raise HTTPException(status_code=422, detail=PLAN_REVISION_MISMATCH)
    new_priorities = [priority for priority in draft.priorities if priority.objective_id is None]
    if any(not priority.items for priority in new_priorities):
        raise HTTPException(status_code=422, detail=PLAN_PRIORITY_WITHOUT_ITEMS)
    existing = ensure_objective_capacity(session, child_id, len(new_priorities))

    now = datetime.utcnow()
    touched: list[Objective] = []
    position = 0
    created = 0
    for priority in draft.priorities:
        position += 1
        if priority.objective_id is None:
            created += 1
            add_plan_objective(
                session,
                plan=plan,
                priority=priority,
                plan_order=position,
                order_index=existing + created,
                now=now,
            )
            continue
        objective = by_id[priority.objective_id]
        objective.plan_order = position
        objective.status = OBJECTIVE_ACTIVE
        if priority.why and priority.why.strip():
            objective.description = priority.why.strip()
        # Existing items are never removed or rewritten, done or not: the
        # revision only adds what is new.
        items = objective_items_for(session, objective.id or 0)
        known = {normalize_front(item.title) for item in items}
        fresh = []
        for item in priority.items:
            key = normalize_front(item.title)
            if key and key not in known:
                known.add(key)
                fresh.append(item)
        create_objective_items(
            session,
            objective=objective,
            child_id=child_id,
            payloads=fresh[: max(0, MAX_ITEMS_PER_OBJECTIVE - len(items))],
            start_order=next_objective_item_order(session, objective.id or 0),
        )
        objective.updated_at = now
        session.add(objective)
        touched.append(objective)

    # Priorities the revision neither kept nor archived carry on, after the rest.
    continued_set = set(continued_ids)
    for objective in by_id.values():
        if objective.status != OBJECTIVE_ACTIVE or objective.id in continued_set or objective.id in archive_ids:
            continue
        position += 1
        objective.plan_order = position
        session.add(objective)
    for objective_id in archive_ids:
        objective = by_id[objective_id]
        objective.status = OBJECTIVE_ARCHIVED
        objective.updated_at = now
        session.add(objective)

    plan.title = draft.title.strip()
    plan.diagnosis = draft.diagnosis.strip()
    plan.focus = (draft.focus or "").strip() or None
    plan.avoid = [entry.model_dump() for entry in draft.avoid]
    plan.shortest_path = [step.strip() for step in draft.shortest_path if step.strip()]
    if payload.form is not None:
        apply_plan_form(plan, payload.form)
    plan.revision = (plan.revision or 1) + 1
    plan.revised_at = now
    plan.updated_at = now
    session.add(plan)
    session.flush()
    # New unchecked items can pull a finished priority back below 100%.
    for objective in touched:
        sync_objective_achievement(session, objective, objective_items_for(session, objective.id or 0))
    session.commit()
    session.refresh(plan)
    return build_study_plan_schema(session, plan)
