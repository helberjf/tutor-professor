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
from schemas.schemas import CreateStudyDisciplineSchema
from schemas.schemas import StudyDisciplineSchema
from schemas.schemas import UpdateStudyDisciplineSchema
from sqlalchemy import func
from sqlmodel import Session
from sqlmodel import select
from fastapi import APIRouter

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
    session.add(discipline)
    session.commit()
    session.refresh(discipline)
    return _discipline_schema(session, discipline)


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
    session.flush()
    session.delete(discipline)
    session.commit()
