"""Routes under /api/general/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
from deps import get_session
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from learning import _delete_subject_tree
from models.database import ProgrammingSubject
from models.database import StudyDiscipline
from models.database import User
from schemas.schemas import CreateContentReportSchema
from schemas.schemas import CreateStudyDisciplineSchema
from schemas.schemas import DisciplineVisibilityResultSchema
from schemas.schemas import DisciplineVisibilitySchema
from schemas.schemas import ProgrammingSubjectSchema
from schemas.schemas import RepositoryOutlineSchema
from schemas.schemas import RepositorySchema
from schemas.schemas import StudyDisciplineSchema
from schemas.schemas import UpdateStudyDisciplineSchema
from services import public_disciplines_service as public
from sqlalchemy import func
from sqlmodel import Session
from sqlmodel import select
from fastapi import APIRouter
from routers.coding import _coding_subject_schemas

import main
from main import (
    _discipline_schema,
    _owned_discipline,
)


router = APIRouter()


@router.get("/api/general/disciplines", response_model=list[StudyDisciplineSchema])
def list_study_disciplines(request: Request, session: Session = Depends(get_session)) -> list[StudyDisciplineSchema]:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    disciplines = session.exec(
        select(StudyDiscipline)
        .where(StudyDiscipline.child_id == child.id)
        .order_by(func.lower(StudyDiscipline.name), StudyDiscipline.id)
    ).all()
    return [_discipline_schema(session, discipline) for discipline in disciplines]


@router.post("/api/general/disciplines", response_model=StudyDisciplineSchema, status_code=201)
def create_study_discipline(
    payload: CreateStudyDisciplineSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyDisciplineSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    name = " ".join(payload.name.split())
    duplicate = session.exec(
        select(StudyDiscipline.id).where(
            StudyDiscipline.child_id == child.id,
            func.lower(StudyDiscipline.name) == name.lower(),
        )
    ).first()
    if duplicate is not None:
        raise HTTPException(status_code=409, detail="Você já tem uma disciplina com esse nome.")
    discipline = StudyDiscipline(
        child_id=child.id or 0,
        name=name,
        description=(payload.description or "").strip() or None,
        icon_emoji=(payload.icon_emoji or "").strip() or None,
    )
    if payload.is_public:
        _require_publishable(session, child, discipline)
    session.add(discipline)
    session.flush()
    public.set_public(session, discipline, payload.is_public, main.TERMS_VERSION)
    session.commit()
    session.refresh(discipline)
    return _discipline_schema(session, discipline)


def _require_publishable(session: Session, child, discipline: StudyDiscipline) -> None:
    if not public.can_publish(session, child):
        raise HTTPException(status_code=403, detail="Só o perfil de um adulto pode publicar disciplinas.")
    if public.PersonalData(session, child).in_names(discipline.name, discipline.description):
        raise HTTPException(
            status_code=422,
            detail="Para deixar pública, tire seu nome, e-mail, telefone ou CPF do nome e da descrição.",
        )


@router.put("/api/general/disciplines/{discipline_id}/visibility", response_model=DisciplineVisibilityResultSchema)
def set_discipline_visibility(
    discipline_id: int,
    payload: DisciplineVisibilitySchema,
    request: Request,
    session: Session = Depends(get_session),
) -> DisciplineVisibilityResultSchema:
    """Publish a discipline or take it back. Taking it back is immediate."""
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    discipline = _owned_discipline(session, discipline_id, child.id or 0)
    if payload.is_public:
        _require_publishable(session, child, discipline)
        publication = public.publication_of(session, discipline_id)
        if publication is not None and publication.blocked:
            raise HTTPException(status_code=409, detail="Esta disciplina foi retirada pela moderação.")
    public.set_public(session, discipline, payload.is_public, main.TERMS_VERSION)
    session.commit()
    return DisciplineVisibilityResultSchema(
        discipline=_discipline_schema(session, discipline),
        withheld_lessons=public.withheld(session, discipline, child) if payload.is_public else 0,
    )


# ── The public repository ────────────────────────────────────────────────────


@router.get("/api/general/repository", response_model=RepositorySchema)
def list_repository(request: Request, q: str = "", page: int = 1, session: Session = Depends(get_session)) -> RepositorySchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    adult = public.is_adult(child)
    return RepositorySchema(
        can_browse=adult,
        can_publish=public.can_publish(session, child),
        **(public.listed(session, child, q[:100], page) if adult else {}),
    )


def _readable_discipline(session: Session, discipline_id: int, reader):
    if not public.is_adult(reader):
        raise HTTPException(status_code=403, detail="O repositório é aberto só para perfis de adultos.")
    found = public.visible(session, discipline_id)
    if found is None:
        raise HTTPException(status_code=404, detail="Disciplina não encontrada no repositório.")
    return found


@router.get("/api/general/repository/{discipline_id}", response_model=list[RepositoryOutlineSchema])
def read_repository_discipline(discipline_id: int, request: Request, session: Session = Depends(get_session)):
    """The lesson titles, to look before taking it."""
    main.require_parent_session(request, session)
    reader = main.get_requested_child(request=request, session=session)
    discipline, author = _readable_discipline(session, discipline_id, reader)
    return public.outline(session, discipline, author)


@router.post(
    "/api/general/repository/{discipline_id}/subjects/{subject_id}/use",
    response_model=ProgrammingSubjectSchema,
    status_code=201,
)
def use_repository_subject(
    discipline_id: int, subject_id: int, request: Request, session: Session = Depends(get_session)
) -> ProgrammingSubjectSchema:
    """Copy one subject, lessons included, into the reader's own list."""
    main.require_parent_session(request, session)
    reader = main.get_requested_child(request=request, session=session)
    discipline, author = _readable_discipline(session, discipline_id, reader)
    if author.user_id == reader.user_id:
        raise HTTPException(status_code=409, detail="Esta disciplina já é sua.")
    try:
        subject = public.copy_subject(session, discipline, author, subject_id, reader)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from None
    session.commit()
    session.refresh(subject)
    return _coding_subject_schemas(session, reader.id or 0, [subject])[0]


@router.post("/api/general/repository/reports", status_code=202)
def report_content(
    payload: CreateContentReportSchema, request: Request, session: Session = Depends(get_session)
) -> dict[str, str]:
    record = main.require_parent_session(request, session)
    user = session.get(User, record.user_id) if record.user_id else None
    if user is None or public.demo_account.is_demo_email(user.email):
        raise HTTPException(status_code=403, detail="Entre com a sua conta para denunciar.")
    try:
        public.report(session, user, payload.kind, payload.target_id, payload.reason, (payload.details or "").strip())
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    session.commit()
    return {"detail": "Denúncia recebida. Obrigado por avisar."}


@router.put("/api/general/disciplines/{discipline_id}", response_model=StudyDisciplineSchema)
def update_study_discipline(
    discipline_id: int,
    payload: UpdateStudyDisciplineSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> StudyDisciplineSchema:
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    discipline = _owned_discipline(session, discipline_id, child.id or 0)
    if payload.name is not None:
        discipline.name = " ".join(payload.name.split())
    if payload.description is not None:
        discipline.description = payload.description.strip() or None
    if payload.icon_emoji is not None:
        discipline.icon_emoji = payload.icon_emoji.strip() or None
    publication = public.publication_of(session, discipline_id)
    if publication is not None and publication.active:
        _require_publishable(session, child, discipline)
    session.add(discipline)
    session.commit()
    session.refresh(discipline)
    return _discipline_schema(session, discipline)


@router.delete("/api/general/disciplines/{discipline_id}", status_code=204)
def delete_study_discipline(
    discipline_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> None:
    """Remove a discipline with every subject in it, like removing each subject."""
    main.require_parent_session(request, session)
    child = main.get_requested_child(request=request, session=session)
    discipline = _owned_discipline(session, discipline_id, child.id or 0)
    for subject in session.exec(
        select(ProgrammingSubject).where(ProgrammingSubject.discipline_id == discipline.id)
    ).all():
        _delete_subject_tree(session, subject)
    publication = public.publication_of(session, discipline_id)
    if publication is not None:
        session.delete(publication)
    session.flush()
    session.delete(discipline)
    session.commit()
