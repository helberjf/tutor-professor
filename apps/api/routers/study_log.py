"""Routes under /api/study-log/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
from datetime import date
from datetime import datetime
from deps import get_session
from deps import phrase_generation_service
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Query
from fastapi import Request
from learning import STUDY_LOG_REVIEW_ACTIVITY_TYPE
from learning import _delete_study_log_entry
from learning import add_daily_activity
from learning import sync_study_log_activity
from models.database import ProgrammingSubject
from models.database import StudyDiscipline
from models.database import StudyLogAnalysis
from models.database import StudyLogEntry
from schemas.schemas import StudyLogAnalysisCreateSchema
from schemas.schemas import StudyLogAnalysisListItemSchema
from schemas.schemas import StudyLogAnalysisSchema
from schemas.schemas import StudyLogDisciplineOptionSchema
from schemas.schemas import StudyLogEntryCreateSchema
from schemas.schemas import StudyLogEntryListItemSchema
from schemas.schemas import StudyLogEntrySchema
from schemas.schemas import StudyLogEntryUpdateSchema
from schemas.schemas import StudyLogNotebookSchema
from schemas.schemas import StudyLogOptionsSchema
from schemas.schemas import StudyLogPendingSheetSchema
from schemas.schemas import StudyLogPeriodStatsSchema
from schemas.schemas import StudyLogRenameDisciplineSchema
from schemas.schemas import StudyLogRenameResultSchema
from schemas.schemas import StudyLogRenameSubjectSchema
from schemas.schemas import StudyLogReviewItemSchema
from schemas.schemas import StudyLogReviewQuestionSchema
from schemas.schemas import StudyLogReviewResultSchema
from schemas.schemas import StudyLogSearchResultSchema
from schemas.schemas import StudyLogSubjectOptionSchema
from services import objective_analysis_service
from services import study_log_service
from services.coding_service import GENERAL_TRACK
from services.coding_service import PROGRAMMING_TRACK
from sqlalchemy import func
from sqlmodel import Session
from sqlmodel import select
from fastapi import APIRouter

import main
from main import (
    _account_module_enabled,
    _child_log_entries,
    _entries_in,
    _study_log_analysis_for_child,
    _study_log_analysis_schema,
    _study_log_date,
    _study_log_entry_for_child,
    _study_log_entry_schema,
    _study_log_material,
    _study_log_period,
    _study_log_period_data,
    _study_log_text,
    child_age_group,
    plan_ai_config,
    resolve_study_log_subject,
    study_log_discipline_label,
    study_log_subject_options,
)


router = APIRouter()


@router.get("/api/study-log/options", response_model=StudyLogOptionsSchema)
def get_study_log_options(request: Request, session: Session = Depends(get_session)) -> StudyLogOptionsSchema:
    """The disciplines the form offers, each with its subjects.

    The ones already used in the log come first, most recent first, so the usual
    choice is at the top; then programming, the "Outras disciplinas" and the
    language, for the first entry in each.
    """

    user_session = main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    groups: dict[str, dict] = {}

    def add(name: str, kind: str, subjects: list[study_log_service.SubjectOption]) -> None:
        label = study_log_service.clean_label(name, study_log_service.MAX_DISCIPLINE_CHARS)
        key = study_log_service.name_key(label)
        if not key:
            return
        group = groups.setdefault(key, {"name": label, "kind": kind, "subjects": []})
        if group["kind"] == "log" and kind != "log":
            group["kind"] = kind
        group["subjects"].extend(subjects)

    for discipline, subject in session.exec(
        select(StudyLogEntry.discipline, StudyLogEntry.subject)
        .where(StudyLogEntry.child_id == child.id)
        .order_by(StudyLogEntry.studied_on.desc(), StudyLogEntry.id.desc())
    ).all():
        add(discipline, "log", [study_log_service.SubjectOption(name=subject)] if subject else [])

    if _account_module_enabled(request, session, "coding"):
        add(
            study_log_service.programming_label(child.base_language),
            "programming",
            [
                study_log_service.SubjectOption(name=name, subject_id=subject_id)
                for subject_id, name in session.exec(
                    select(ProgrammingSubject.id, ProgrammingSubject.name).where(
                        ProgrammingSubject.child_id == child.id,
                        ProgrammingSubject.track == PROGRAMMING_TRACK,
                    )
                ).all()
            ],
        )
    if _account_module_enabled(request, session, "diverse"):
        general_subjects: dict[int, list[study_log_service.SubjectOption]] = {}
        for subject_id, name, discipline_id in session.exec(
            select(ProgrammingSubject.id, ProgrammingSubject.name, ProgrammingSubject.discipline_id).where(
                ProgrammingSubject.child_id == child.id,
                ProgrammingSubject.track == GENERAL_TRACK,
            )
        ).all():
            if discipline_id:
                general_subjects.setdefault(discipline_id, []).append(
                    study_log_service.SubjectOption(name=name, subject_id=subject_id)
                )
        for discipline in session.exec(
            select(StudyDiscipline)
            .where(StudyDiscipline.child_id == child.id)
            .order_by(func.lower(StudyDiscipline.name), StudyDiscipline.id)
        ).all():
            add(discipline.name, "discipline", general_subjects.get(discipline.id or 0, []))
    add(study_log_service.language_label(child.target_language, child.base_language), "language", [])

    ai_config, _ = plan_ai_config(user_session, session)
    return StudyLogOptionsSchema(
        disciplines=[
            StudyLogDisciplineOptionSchema(
                name=group["name"],
                kind=group["kind"],
                subjects=[
                    StudyLogSubjectOptionSchema(name=option.name, subject_id=option.subject_id)
                    for option in study_log_service.merge_subject_options(group["subjects"])
                ],
            )
            for group in groups.values()
        ],
        ai_available=ai_config is not None,
    )


@router.get("/api/study-log", response_model=list[StudyLogEntryListItemSchema])
def list_study_log(
    request: Request,
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    session: Session = Depends(get_session),
) -> list[StudyLogEntryListItemSchema]:
    """Every entry, newest first, without the long texts — those come one entry at a time."""

    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    query = select(
        StudyLogEntry.id,
        StudyLogEntry.studied_on,
        StudyLogEntry.title,
        StudyLogEntry.title_is_auto,
        StudyLogEntry.discipline,
        StudyLogEntry.subject,
        StudyLogEntry.subject_id,
        StudyLogEntry.subject_is_auto,
        StudyLogEntry.source,
        StudyLogEntry.source_id,
        StudyLogEntry.source_filename,
        StudyLogEntry.duration_minutes,
        (func.coalesce(func.length(StudyLogEntry.content), 0) > 0).label("has_content"),
        (func.coalesce(func.length(StudyLogEntry.summary), 0) > 0).label("has_summary"),
        StudyLogEntry.last_reviewed_at,
        StudyLogEntry.review_count,
        StudyLogEntry.last_review_score,
        StudyLogEntry.created_at,
        StudyLogEntry.updated_at,
    ).where(StudyLogEntry.child_id == child.id)
    if start is not None:
        query = query.where(StudyLogEntry.studied_on >= start)
    if end is not None:
        query = query.where(StudyLogEntry.studied_on <= end)
    rows = session.exec(
        query.order_by(StudyLogEntry.studied_on.desc(), StudyLogEntry.created_at.desc(), StudyLogEntry.id.desc())
    ).all()
    return [
        StudyLogEntryListItemSchema(
            id=row.id,
            studied_on=row.studied_on,
            title=row.title,
            title_is_auto=bool(row.title_is_auto),
            discipline=row.discipline,
            subject=row.subject,
            subject_id=row.subject_id,
            subject_is_auto=bool(row.subject_is_auto),
            source=row.source,
            source_id=row.source_id,
            source_filename=row.source_filename,
            duration_minutes=row.duration_minutes,
            has_content=bool(row.has_content),
            has_summary=bool(row.has_summary),
            last_reviewed_at=row.last_reviewed_at,
            review_count=row.review_count or 0,
            last_review_score=row.last_review_score,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )
        for row in rows
    ]


@router.get("/api/study-log/search", response_model=list[StudyLogSearchResultSchema])
def search_study_log(
    request: Request,
    q: str = Query(default="", max_length=200),
    session: Session = Depends(get_session),
) -> list[StudyLogSearchResultSchema]:
    """Entries whose title, discipline, subject, text or sheet hold every word searched.

    Accents and case do not matter. Each result carries the stretch of text
    around the first word found, so the list can show why it matched.
    """

    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    words = study_log_service.search_words(q)
    if not words:
        return []
    results: list[StudyLogSearchResultSchema] = []
    rows = session.exec(
        select(
            StudyLogEntry.id,
            StudyLogEntry.title,
            StudyLogEntry.discipline,
            StudyLogEntry.subject,
            StudyLogEntry.content,
            StudyLogEntry.summary,
        )
        .where(StudyLogEntry.child_id == child.id)
        .order_by(StudyLogEntry.studied_on.desc(), StudyLogEntry.id.desc())
    ).all()
    for row in rows:
        if not study_log_service.matches_search(
            (row.title, row.discipline, row.subject, row.content, row.summary), words
        ):
            continue
        snippet, field = None, "title"
        for field_name, value in (("content", row.content), ("summary", row.summary)):
            found = study_log_service.search_snippet(value, words)
            if found:
                snippet, field = found, field_name
                break
        results.append(StudyLogSearchResultSchema(id=row.id, snippet=snippet, field=field))
        if len(results) >= study_log_service.MAX_SEARCH_RESULTS:
            break
    return results


@router.post("/api/study-log/disciplines/rename", response_model=StudyLogRenameResultSchema)
def rename_study_log_discipline(
    payload: StudyLogRenameDisciplineSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyLogRenameResultSchema:
    """Rename a discipline of the log; a name already in use merges the two groups.

    Only the log changes: a discipline of "Outras disciplinas" keeps its own
    name there. The subjects are linked again to the curriculum of the new name.
    """

    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    target = study_log_service.clean_label(payload.to_name, study_log_service.MAX_DISCIPLINE_CHARS)
    if not target:
        raise HTTPException(status_code=422, detail="Escolha o novo nome da disciplina.")
    entries = _entries_in(_child_log_entries(session, child), payload.from_name)
    if not entries:
        raise HTTPException(status_code=404, detail="Disciplina não encontrada no Controle de estudos.")
    # A new spelling of the same name is taken as typed; any other name reuses
    # the spelling already in use for it, which is what merging two groups means.
    same_name = study_log_service.name_key(target) == study_log_service.name_key(payload.from_name)
    label = target if same_name else study_log_discipline_label(session, child, target)
    options = study_log_subject_options(session, request, child, label)
    now = datetime.utcnow()
    for entry in entries:
        entry.discipline = label
        if entry.subject:
            match = study_log_service.match_subject(entry.subject, options)
            entry.subject = match.name if match else entry.subject
            entry.subject_id = match.subject_id if match else None
        entry.updated_at = now
        session.add(entry)
    session.flush()
    for entry in entries:
        sync_study_log_activity(session, entry, child)
    objective_analysis_service.rename_log_scopes(
        session, child, {module: _account_module_enabled(request, session, module) for module in ("coding", "diverse")},
        old_discipline=payload.from_name, new_discipline=label,
    )
    session.commit()
    return StudyLogRenameResultSchema(updated=len(entries), name=label)


@router.post("/api/study-log/subjects/rename", response_model=StudyLogRenameResultSchema)
def rename_study_log_subject(
    payload: StudyLogRenameSubjectSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyLogRenameResultSchema:
    """Rename a subject inside a discipline, merge it into another one, or file
    the entries still without a subject under one. The choice becomes the learner's."""

    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    entries = _entries_in(_child_log_entries(session, child), payload.discipline, payload.from_name)
    if not entries:
        raise HTTPException(status_code=404, detail="Matéria não encontrada no Controle de estudos.")
    target = study_log_service.clean_label(payload.to_name, study_log_service.MAX_SUBJECT_CHARS)
    label: str | None = None
    subject_id: int | None = None
    if target:
        options = study_log_subject_options(session, request, child, entries[0].discipline)
        match = study_log_service.match_subject(target, options)
        same_name = study_log_service.name_key(target) == study_log_service.name_key(payload.from_name)
        label = target if (same_name or match is None) else match.name
        subject_id = match.subject_id if match else None
    now = datetime.utcnow()
    for entry in entries:
        entry.subject, entry.subject_id, entry.subject_is_auto = label, subject_id, False
        entry.updated_at = now
        session.add(entry)
    session.flush()
    for entry in entries:
        sync_study_log_activity(session, entry, child)
    objective_analysis_service.rename_log_scopes(
        session, child, {module: _account_module_enabled(request, session, module) for module in ("coding", "diverse")},
        old_discipline=payload.discipline, old_subject=payload.from_name, new_subject=label, subject_rename=True,
    )
    session.commit()
    return StudyLogRenameResultSchema(updated=len(entries), name=label)


@router.get("/api/study-log/notebook", response_model=StudyLogNotebookSchema)
def get_study_log_notebook(
    request: Request,
    discipline: str = Query(min_length=1, max_length=100),
    subject: str | None = Query(default=None, max_length=100),
    session: Session = Depends(get_session),
) -> StudyLogNotebookSchema:
    """The sheets of a discipline, or of one of its subjects, joined for reading.

    Nothing is generated here: entries still without a sheet come back in
    `pending`, so the caller writes exactly those, one at a time.
    """

    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    entries = _entries_in(_child_log_entries(session, child), discipline, subject)
    if not entries:
        raise HTTPException(status_code=404, detail="Nada registrado aqui ainda.")
    # The entries come newest first, so the labels take the spelling in use now.
    discipline_label = entries[0].discipline
    subject_label = next((entry.subject for entry in entries if entry.subject), None) if subject else None
    ordered = sorted(
        entries,
        key=lambda entry: (entry.subject is None, (entry.subject or "").casefold(), entry.studied_on, entry.id or 0),
    )
    content = study_log_service.build_notebook(
        discipline=discipline_label,
        subject=subject_label,
        entries=[
            study_log_service.NotebookEntry(
                title=entry.title,
                subject=entry.subject,
                studied_on=entry.studied_on,
                duration_minutes=entry.duration_minutes,
                summary=entry.summary,
            )
            for entry in ordered
        ],
        base_language=child.base_language,
    )
    pending = [
        StudyLogPendingSheetSchema(
            id=entry.id or 0,
            title=entry.title,
            can_summarize=bool(_study_log_material(session, entry, child)),
        )
        for entry in ordered
        if not (entry.summary or "").strip()
    ]
    return StudyLogNotebookSchema(
        title=content.splitlines()[0].lstrip("#").strip(),
        discipline=discipline_label,
        subject=subject_label,
        content=content,
        entry_count=len(entries),
        summarized_count=len(entries) - len(pending),
        pending=pending,
    )


@router.get("/api/study-log/review", response_model=list[StudyLogReviewItemSchema])
def get_study_log_review(
    request: Request,
    discipline: str | None = Query(default=None, max_length=100),
    subject: str | None = Query(default=None, max_length=100),
    entry_id: int | None = Query(default=None),
    limit: int = Query(default=5, ge=1, le=20),
    session: Session = Depends(get_session),
) -> list[StudyLogReviewItemSchema]:
    """A review session: the questions of the sheets that went longest without one.

    Entries never reviewed come first, then the oldest reviews, older studies
    before newer ones. A sheet without questions in the expected format is
    skipped rather than shown with nothing to answer.
    """

    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    entries = [entry for entry in _child_log_entries(session, child) if (entry.summary or "").strip()]
    if entry_id is not None:
        entries = [entry for entry in entries if entry.id == entry_id]
    elif discipline:
        entries = _entries_in(entries, discipline, subject)
    entries.sort(
        key=lambda entry: (
            entry.last_reviewed_at is not None,
            entry.last_reviewed_at or datetime.min,
            entry.studied_on,
            entry.id or 0,
        )
    )
    session_items: list[StudyLogReviewItemSchema] = []
    question_total = 0
    for entry in entries:
        questions = study_log_service.extract_review_questions(entry.summary)
        if not questions:
            continue
        session_items.append(
            StudyLogReviewItemSchema(
                id=entry.id or 0,
                title=entry.title,
                discipline=entry.discipline,
                subject=entry.subject,
                studied_on=entry.studied_on,
                last_reviewed_at=entry.last_reviewed_at,
                review_count=entry.review_count or 0,
                last_review_score=entry.last_review_score,
                questions=[
                    StudyLogReviewQuestionSchema(question=item.question, answer=item.answer)
                    for item in questions
                ],
            )
        )
        question_total += len(questions)
        if len(session_items) >= limit or question_total >= study_log_service.MAX_REVIEW_QUESTIONS_PER_SESSION:
            break
    return session_items


@router.get("/api/study-log/period", response_model=StudyLogPeriodStatsSchema)
def get_study_log_period(
    request: Request,
    start: date = Query(),
    end: date = Query(),
    session: Session = Depends(get_session),
) -> StudyLogPeriodStatsSchema:
    """The numbers of a period of the log: time, study days, disciplines, reviews.

    Nothing here calls the AI, so the page can show them for any period at once.
    """

    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    _study_log_period(start, end)
    stats, _ = _study_log_period_data(session, child, start, end)
    return StudyLogPeriodStatsSchema.model_validate(stats)


@router.get("/api/study-log/analyses", response_model=list[StudyLogAnalysisListItemSchema])
def list_study_log_analyses(
    request: Request, session: Session = Depends(get_session)
) -> list[StudyLogAnalysisListItemSchema]:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    analyses = session.exec(
        select(StudyLogAnalysis)
        .where(StudyLogAnalysis.child_id == child.id)
        .order_by(StudyLogAnalysis.updated_at.desc(), StudyLogAnalysis.id.desc())
        .limit(study_log_service.MAX_ANALYSES_LISTED)
    ).all()
    return [
        StudyLogAnalysisListItemSchema(
            id=analysis.id or 0,
            period_start=analysis.period_start,
            period_end=analysis.period_end,
            title=analysis.title,
            created_at=analysis.created_at,
            updated_at=analysis.updated_at,
        )
        for analysis in analyses
    ]


@router.post("/api/study-log/analyses", response_model=StudyLogAnalysisSchema)
def create_study_log_analysis(
    payload: StudyLogAnalysisCreateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyLogAnalysisSchema:
    """The AI's analysis of a period: what was studied, the rhythm, what to review, what next.

    The numbers come from the app and go to the AI as facts; the analysis is
    stored with them. Analysing the same period again replaces the text.
    """

    user_session = main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    if main.jobs.requested(request):
        _study_log_period(payload.start, payload.end)
        return main.jobs.submit(session, "report", user_session, child, dict(payload=payload))
    return run_report(session, user_session, child, payload)


def run_report(session, user_session, child, payload):
    start, end = payload.start, payload.end
    _study_log_period(start, end)
    stats, entries = _study_log_period_data(session, child, start, end)
    if not entries:
        raise HTTPException(status_code=422, detail="Nada registrado nesse período para analisar.")
    ai_config = main._get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.",
        )
    child_id = child.id or 0
    base_language = child.base_language
    system_text, prompt = study_log_service.build_analysis_prompts(
        stats=stats,
        entries=entries,
        base_language=base_language,
        age_group=child_age_group(child),
    )

    # Close the read transaction before the external provider call.
    session.rollback()
    try:
        raw_text = phrase_generation_service.generate_json_text(
            system_text=system_text,
            prompt=prompt,
            temperature=0.4,
            ai_config=ai_config,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    try:
        result = study_log_service.parse_analysis_response(raw_text)
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    now = datetime.utcnow()
    title = result.title or study_log_service.analysis_fallback_title(start, end, base_language)
    analysis = session.exec(
        select(StudyLogAnalysis).where(
            StudyLogAnalysis.child_id == child_id,
            StudyLogAnalysis.period_start == start,
            StudyLogAnalysis.period_end == end,
        )
    ).first()
    if analysis is None:
        analysis = StudyLogAnalysis(
            child_id=child_id,
            period_start=start,
            period_end=end,
            title=title,
            content=result.analysis,
            stats=stats,
            created_at=now,
            updated_at=now,
        )
    else:
        analysis.title, analysis.content, analysis.stats, analysis.updated_at = title, result.analysis, stats, now
    session.add(analysis)
    session.commit()
    session.refresh(analysis)
    return _study_log_analysis_schema(analysis)


@router.get("/api/study-log/analyses/{analysis_id}", response_model=StudyLogAnalysisSchema)
def get_study_log_analysis(
    analysis_id: int, request: Request, session: Session = Depends(get_session)
) -> StudyLogAnalysisSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    return _study_log_analysis_schema(_study_log_analysis_for_child(session, analysis_id, child))


@router.delete("/api/study-log/analyses/{analysis_id}", status_code=204)
def delete_study_log_analysis(analysis_id: int, request: Request, session: Session = Depends(get_session)) -> None:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    session.delete(_study_log_analysis_for_child(session, analysis_id, child))
    session.commit()


@router.get("/api/study-log/{entry_id}", response_model=StudyLogEntrySchema)
def get_study_log_entry(entry_id: int, request: Request, session: Session = Depends(get_session)) -> StudyLogEntrySchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    entry = _study_log_entry_for_child(session, entry_id, child)
    return _study_log_entry_schema(session, entry, child)


@router.post("/api/study-log", response_model=StudyLogEntrySchema, status_code=201)
def create_study_log_entry(
    payload: StudyLogEntryCreateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyLogEntrySchema:
    """Save what the learner studied. The sheet is asked for separately, so a
    provider that fails or is slow never costs the learner what they typed."""

    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    discipline = study_log_service.clean_label(payload.discipline, study_log_service.MAX_DISCIPLINE_CHARS)
    if not discipline:
        raise HTTPException(status_code=422, detail="Escolha a disciplina do que você estudou.")
    content = _study_log_text(payload.content)
    if not content and not payload.duration_minutes:
        raise HTTPException(status_code=422, detail="Cole o que estudou ou informe quanto tempo estudou.")
    studied_on = _study_log_date(payload.studied_on)
    discipline = study_log_discipline_label(session, child, discipline)
    subject, subject_id = resolve_study_log_subject(session, request, child, discipline, payload.subject)
    title = study_log_service.clean_label(payload.title, study_log_service.MAX_TITLE_CHARS)
    filename = study_log_service.clean_label(payload.source_filename, study_log_service.MAX_FILENAME_CHARS)
    now = datetime.utcnow()
    entry = StudyLogEntry(
        child_id=child.id or 0,
        studied_on=studied_on,
        title=title or study_log_service.provisional_title(content, discipline, base_language=child.base_language),
        title_is_auto=not title,
        discipline=discipline,
        subject=subject,
        subject_id=subject_id,
        subject_is_auto=False,
        content=content or None,
        source=study_log_service.SOURCE_FILE if filename else study_log_service.SOURCE_MANUAL,
        source_filename=filename or None,
        duration_minutes=payload.duration_minutes,
        created_at=now,
        updated_at=now,
    )
    session.add(entry)
    session.flush()
    sync_study_log_activity(session, entry, child)
    session.commit()
    session.refresh(entry)
    return _study_log_entry_schema(session, entry, child)


@router.put("/api/study-log/{entry_id}", response_model=StudyLogEntrySchema)
def update_study_log_entry(
    entry_id: int,
    payload: StudyLogEntryUpdateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyLogEntrySchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    entry = _study_log_entry_for_child(session, entry_id, child)

    if payload.discipline is not None:
        discipline = study_log_service.clean_label(payload.discipline, study_log_service.MAX_DISCIPLINE_CHARS)
        if not discipline:
            raise HTTPException(status_code=422, detail="Escolha a disciplina do que você estudou.")
        discipline = study_log_discipline_label(session, child, discipline)
        if study_log_service.name_key(discipline) != study_log_service.name_key(entry.discipline):
            if payload.subject is None and entry.subject_is_auto:
                # The AI's pick belonged to the old discipline; the next sheet picks again.
                entry.subject, entry.subject_id, entry.subject_is_auto = None, None, False
            elif payload.subject is None and entry.subject:
                entry.subject, entry.subject_id = resolve_study_log_subject(
                    session, request, child, discipline, entry.subject
                )
        entry.discipline = discipline
    if payload.subject is not None:
        subject, subject_id = resolve_study_log_subject(session, request, child, entry.discipline, payload.subject)
        # A subject the learner picked is theirs; clearing the field hands the choice back to the AI.
        entry.subject, entry.subject_id, entry.subject_is_auto = subject, subject_id, False
    if payload.content is not None:
        entry.content = _study_log_text(payload.content) or None
    if payload.duration_minutes is not None:
        entry.duration_minutes = payload.duration_minutes or None
    if (
        entry.source in study_log_service.LEARNER_SOURCES
        and not (entry.content or "").strip()
        and not entry.duration_minutes
    ):
        raise HTTPException(status_code=422, detail="Cole o que estudou ou informe quanto tempo estudou.")
    if payload.title is not None:
        title = study_log_service.clean_label(payload.title, study_log_service.MAX_TITLE_CHARS)
        entry.title = title or study_log_service.provisional_title(
            entry.content, entry.discipline, base_language=child.base_language
        )
        entry.title_is_auto = not title
    if payload.studied_on is not None:
        entry.studied_on = _study_log_date(payload.studied_on)
    now = datetime.utcnow()
    if payload.summary is not None:
        entry.summary = payload.summary.strip() or None
        entry.summary_updated_at = now
    entry.updated_at = now
    session.add(entry)
    sync_study_log_activity(session, entry, child)
    session.commit()
    session.refresh(entry)
    return _study_log_entry_schema(session, entry, child)


@router.delete("/api/study-log/{entry_id}", status_code=204)
def delete_study_log_entry(entry_id: int, request: Request, session: Session = Depends(get_session)) -> None:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    entry = _study_log_entry_for_child(session, entry_id, child)
    _delete_study_log_entry(session, entry)
    session.commit()


@router.post("/api/study-log/{entry_id}/summary", response_model=StudyLogEntrySchema)
def summarize_study_log_entry(
    entry_id: int,
    request: Request,
    regenerate: bool = False,
    session: Session = Depends(get_session),
) -> StudyLogEntrySchema:
    """Write the entry's sheet, and its title and subject where nobody chose them.

    A stored sheet is returned as it is unless a new one is asked for, so opening
    an entry never costs a call and an edited sheet is never overwritten.
    """

    user_session = main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    entry = _study_log_entry_for_child(session, entry_id, child)
    if (entry.summary or "").strip() and not regenerate:
        return _study_log_entry_schema(session, entry, child)

    material = _study_log_material(session, entry, child)
    if not material:
        raise HTTPException(
            status_code=422,
            detail="Este registro não tem texto para resumir. Cole o que estudou para gerar a ficha.",
        )
    ai_config = main._get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.",
        )
    choose_subject = not entry.subject or entry.subject_is_auto
    options = study_log_subject_options(session, request, child, entry.discipline) if choose_subject else []
    system_text, prompt = study_log_service.build_sheet_prompts(
        discipline=entry.discipline,
        subject=entry.subject,
        choose_subject=choose_subject,
        subject_options=options,
        title=entry.title,
        title_is_auto=entry.title_is_auto,
        material=material,
        base_language=child.base_language,
        age_group=child_age_group(child),
    )

    # Close the read transaction before the external provider call.
    session.rollback()
    try:
        raw_text = phrase_generation_service.generate_json_text(
            system_text=system_text,
            prompt=prompt,
            # Low: the sheet should recall the material, not improvise around it.
            temperature=0.3,
            ai_config=ai_config,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    try:
        sheet = study_log_service.parse_sheet_response(raw_text)
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    entry = _study_log_entry_for_child(session, entry_id, child)
    now = datetime.utcnow()
    entry.summary = sheet.summary
    entry.summary_updated_at = now
    if entry.title_is_auto and sheet.title:
        entry.title = sheet.title
    if (not entry.subject or entry.subject_is_auto) and sheet.subject:
        match = study_log_service.match_subject(sheet.subject, options)
        entry.subject = match.name if match else sheet.subject
        entry.subject_id = match.subject_id if match else None
        entry.subject_is_auto = True
    entry.updated_at = now
    session.add(entry)
    sync_study_log_activity(session, entry, child)
    session.commit()
    session.refresh(entry)
    return _study_log_entry_schema(session, entry, child)


@router.post("/api/study-log/{entry_id}/review", response_model=StudyLogEntrySchema)
def record_study_log_review(
    entry_id: int,
    payload: StudyLogReviewResultSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyLogEntrySchema:
    """Record one review of an entry's sheet: when, and how much the learner knew.

    Each review is a study event of its own, so it reaches the activity log as a
    review, advances the objective area of the discipline and counts its
    questions in the dashboard.
    """

    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    entry = _study_log_entry_for_child(session, entry_id, child)
    if payload.known > payload.total:
        raise HTTPException(status_code=422, detail="Não dá para saber mais perguntas do que as revisadas.")
    score = round(100 * payload.known / payload.total)
    entry.last_reviewed_at = datetime.utcnow()
    entry.review_count = (entry.review_count or 0) + 1
    entry.last_review_score = score
    session.add(entry)
    add_daily_activity(
        session,
        child_id=child.id or 0,
        activity_type=STUDY_LOG_REVIEW_ACTIVITY_TYPE,
        activity_title=f"Revisão: {entry.title}",
        activity_id=entry.id,
        result_score=float(score),
        result_details={
            "entry_id": entry.id,
            "discipline": entry.discipline,
            "subject": entry.subject,
            "area": study_log_service.objective_area_for(entry.discipline, target_language=child.target_language),
            "known": payload.known,
            "total": payload.total,
            # Read by build_activity_metrics, like every other study event's.
            "subject_name": entry.subject or entry.discipline,
            "topic_name": entry.title,
        },
    )
    session.commit()
    session.refresh(entry)
    return _study_log_entry_schema(session, entry, child)
