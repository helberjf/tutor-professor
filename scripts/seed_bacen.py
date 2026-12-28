"""Add a Banco Central (FGV) discipline, for Auditor or Técnico; dry-run by default.

The discipline sits in "Outras disciplinas" and each subject of the exam notice is one
subject of it. Only new rows are inserted, and running it again is a no-op. A subject
already there with other content is refused, so new subjects can be added later.

    python scripts/seed_bacen.py --course tecnico --env-file ../local.secrets --url-key SUPABASE_DIRECT_URL
    python scripts/seed_bacen.py --course tecnico --env-file ../local.secrets --url-key SUPABASE_DIRECT_URL --apply
"""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path

from sqlmodel import Session, select

# Importing the earlier script also puts apps/api and scripts on sys.path.
import rewrite_dva_c02_v3 as v3
import models.database as m
from schemas.schemas import TopicAIContentSchema
from services.coding_service import GENERAL_TRACK, programming_question_key, seed_coding_review_item

from bacen_catalog import AUDITOR, TECNICO, SubjectSpec, load_subject
from dva_c02_v3_catalog import catalog_hash

EXAM_DATE = date(2027, 4, 11)


@dataclass(frozen=True)
class Course:
    discipline: str
    revision: str
    description: str
    subjects: tuple[SubjectSpec, ...]
    emoji: str = "🏦"


COURSES = {
    "auditor": Course(
        "Banco Central — Auditor, Perfil 3 (FGV)", "bacen-auditor-p3-v1",
        "Inteligência de Dados, edital nº 1/2026. Objetiva: 90 questões de 5 alternativas, das 8h às 13h; mínimo de 15 "
        "acertos em Conhecimentos Gerais e 30 em Específicos. Discursiva: 2 questões de até 30 linhas e 20 pontos, das "
        "16h às 20h; mínimo de 10 pontos em cada uma.",
        AUDITOR,
    ),
    "tecnico": Course(
        "Banco Central — Técnico (FGV)", "bacen-tecnico-v1",
        "Nível médio, edital nº 2/2026. Prova das 8h às 13h30. Objetiva: 80 questões de 5 alternativas; mínimo de 15 "
        "acertos em Conhecimentos Gerais e 25 em Específicos. Redação de 20 a 30 linhas, 60 pontos; mínimo de 30.",
        TECNICO,
    ),
}


class SeedError(ValueError):
    pass


def seed_subject(session: Session, child_id: int, discipline_id: int, spec: SubjectSpec, revision: str) -> dict:
    topics = load_subject(spec)
    digest = catalog_hash(topics)
    existing = session.exec(select(m.ProgrammingSubject).where(
        m.ProgrammingSubject.discipline_id == discipline_id, m.ProgrammingSubject.name == spec.name)).one_or_none()
    if existing is not None:
        if json.loads(existing.context or "{}").get("catalog_sha256") != digest:
            raise SeedError(f"A subject named {spec.name!r} already exists with other content")
        return {"subject_id": existing.id, "name": spec.name, "status": "already_current"}
    subject = m.ProgrammingSubject(
        child_id=child_id, discipline_id=discipline_id, track=GENERAL_TRACK, name=spec.name,
        description=spec.description, icon_emoji=spec.emoji, relevance=spec.relevance, exam_date=EXAM_DATE,
        context=json.dumps({"revision": revision, "catalog_sha256": digest, "lessons": len(topics)}),
    )
    session.add(subject)
    session.flush()
    for index, lesson in enumerate(topics):
        content = lesson.ai_content()
        TopicAIContentSchema.model_validate(content)
        topic = m.ProgrammingTopic(subject_id=subject.id, title=lesson.title, order_index=index, ai_content=content)
        session.add(topic)
        session.flush()
        session.add_all(m.ProgrammingQuestion(
            topic_id=topic.id, subject_id=subject.id, child_id=child_id,
            question_key=programming_question_key(q["question"]), **q) for q in lesson.quiz)
        cards = [m.ProgrammingFlashcard(topic_id=topic.id, subject_id=subject.id, child_id=child_id, **draft)
                 for draft in lesson.flashcards]
        session.add_all(cards)
        session.flush()
        for card in cards:
            seed_coding_review_item(session, child_id, card.id or 0)
    session.flush()
    return {"subject_id": subject.id, "name": spec.name, "status": "created", "topics": len(topics),
            "questions": sum(len(t.quiz) for t in topics), "flashcards": sum(len(t.flashcards) for t in topics)}


def seed_all(session: Session, course: Course, *, email: str = v3.TARGET_EMAIL, child_name: str = v3.TARGET_CHILD) -> dict:
    child_id = v3._locate_subject(session, email, child_name, v3.SUBJECT_ID).child_id
    discipline = session.exec(select(m.StudyDiscipline).where(
        m.StudyDiscipline.child_id == child_id, m.StudyDiscipline.name == course.discipline)).one_or_none()
    if discipline is None:
        discipline = m.StudyDiscipline(
            child_id=child_id, name=course.discipline, description=course.description, icon_emoji=course.emoji)
        session.add(discipline)
        session.flush()
    # The app lists the newest subject first, so the first priority goes in last.
    reports = [seed_subject(session, child_id, discipline.id, spec, course.revision)
               for spec in reversed(course.subjects)]
    return {"discipline_id": discipline.id, "subjects": reports[::-1]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--course", choices=COURSES, required=True)
    parser.add_argument("--env-file", type=Path, required=True)
    parser.add_argument("--url-key", default="DATABASE_URL")
    parser.add_argument("--apply", action="store_true", help="commit; without it the transaction is rolled back")
    args = parser.parse_args()
    engine = v3._engine(args.env_file, args.url_key)
    try:
        with Session(engine) as session:
            report = seed_all(session, COURSES[args.course])
            if args.apply:
                session.commit()
            else:
                session.rollback()
            report["mode"] = "committed" if args.apply else "dry_run_rolled_back"
            report["timestamp_utc"] = datetime.now(timezone.utc).isoformat()
            print(json.dumps(report, ensure_ascii=False, indent=1))
    finally:
        engine.dispose()


if __name__ == "__main__":
    try:
        main()
    except (SeedError, v3.RewriteError) as error:
        print("Seed stopped:", error)
        raise SystemExit(1) from None
