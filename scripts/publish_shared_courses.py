"""Publish subjects of one account in the shared collection; dry-run by default.

Everybody can then add them ready-made, without spending AI. Lessons, questions and
flashcards are copied; notes, summaries, answers and progress are not. Read the report
before --apply: flashcards the owner wrote by hand go along with the others.
Publishing again replaces the published copy; subjects students already added stay as they are.

    python scripts/publish_shared_courses.py --env-file ../local.secrets --url-key SUPABASE_DIRECT_URL \
        --email OWNER --discipline "Banco Central — Auditor, Perfil 3 (FGV)"
    (add --subject NAME to publish one subject; use --programming instead of --discipline for programming)
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from sqlmodel import Session, select

# Importing the earlier script also puts apps/api and scripts on sys.path.
import rewrite_dva_c02_v3 as v3
import models.database as m
from services.coding_service import GENERAL_TRACK, PROGRAMMING_TRACK
from services.shared_collection_service import publish_subject


def publish(session: Session, *, email: str, child_name: str | None, discipline: str | None,
            subject: str | None) -> list[dict]:
    query = select(m.ProgrammingSubject).join(
        m.ChildProfile, m.ChildProfile.id == m.ProgrammingSubject.child_id).join(
        m.User, m.User.id == m.ChildProfile.user_id).where(m.User.email == email)
    if child_name:
        query = query.where(m.ChildProfile.name == child_name)
    if discipline:
        query = query.join(m.StudyDiscipline, m.StudyDiscipline.id == m.ProgrammingSubject.discipline_id).where(
            m.StudyDiscipline.name == discipline, m.ProgrammingSubject.track == GENERAL_TRACK)
    else:
        query = query.where(m.ProgrammingSubject.track == PROGRAMMING_TRACK)
    # Newest first, the order the owner sees on screen.
    subjects = session.exec(query.order_by(m.ProgrammingSubject.id.desc())).all()
    if not any(subject in (None, row.name) for row in subjects):
        raise ValueError("No subject matches these names")
    if len({row.child_id for row in subjects}) > 1:
        raise ValueError("The account has more than one student with these subjects; use --child")
    report = []
    for position, row in enumerate(subjects):
        if subject not in (None, row.name):
            continue
        course = publish_subject(session, row, position=position)
        report.append({"subject": course.subject_name, "lessons": len(course.titles),
                       "questions": course.question_count, "flashcards": course.flashcard_count})
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env-file", type=Path, required=True)
    parser.add_argument("--url-key", default="DATABASE_URL")
    parser.add_argument("--email", required=True)
    parser.add_argument("--child")
    shelf = parser.add_mutually_exclusive_group(required=True)
    shelf.add_argument("--discipline")
    shelf.add_argument("--programming", action="store_true")
    parser.add_argument("--subject")
    parser.add_argument("--apply", action="store_true", help="commit; without it the transaction is rolled back")
    args = parser.parse_args()
    engine = v3._engine(args.env_file, args.url_key)
    try:
        with Session(engine) as session:
            report = publish(session, email=args.email, child_name=args.child, discipline=args.discipline,
                             subject=args.subject)
            if args.apply:
                session.commit()
            else:
                session.rollback()
        print(json.dumps({"mode": "committed" if args.apply else "dry_run_rolled_back", "subjects": report},
                         ensure_ascii=False, indent=1))
    finally:
        engine.dispose()


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        print("Publishing stopped:", error)
        raise SystemExit(1) from None
