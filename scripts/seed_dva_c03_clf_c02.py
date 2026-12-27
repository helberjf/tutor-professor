"""Add the DVA-C03 and CLF-C02 courses with their simulados, plus a DVA-C03 novelties course; dry-run by default.

Each course becomes a new subject that owns its simulados, when it has any. The DVA-C02 course
(subject 30) and the older Cloud Practitioner subject stay as they are.
Only new rows are inserted, so undoing means deleting the ids in the report.
Running it again is a no-op; content that differs from the catalog is refused.

    python scripts/seed_dva_c03_clf_c02.py --env-file ../local.secrets --url-key SUPABASE_DIRECT_URL
    python scripts/seed_dva_c03_clf_c02.py --env-file ../local.secrets --url-key SUPABASE_DIRECT_URL --apply
"""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from sqlmodel import Session, select

# Importing the earlier script also puts apps/api and scripts on sys.path.
import rewrite_dva_c02_v3 as v3
import models.database as m
from schemas.schemas import TopicAIContentSchema
from services.ai_flashcard_service import normalize_front
from services.coding_service import seed_coding_review_item, validate_programming_question_batch
from services.exam_service import validate_exam_question_batch

from aws_simulados import CLF_C02, DVA_C03, ExamSpec, load_simulados
from dva_c02_v3_catalog import Lesson, catalog_hash, load_catalog

CONTENT_DIR = Path(__file__).resolve().parent / "content"


@dataclass(frozen=True)
class CourseSpec:
    content_dir: Path
    name: str
    revision: str
    lessons: int
    emoji: str
    description: str
    exams: ExamSpec | None


DVA_COURSE = CourseSpec(
    content_dir=CONTENT_DIR / "dva_c03", name="AWS Developer Associate — DVA-C03", revision="dva-c03-v1",
    lessons=41, emoji="🚀", exams=DVA_C03, description=(
        "Curso completo para a prova DVA-C03, com exemplos em TypeScript: 41 aulas cobrindo os quatro domínios do guia "
        "oficial, inclusive Amazon Bedrock, agentes, segurança de IA, Kiro e EKS. São 410 questões comentadas, "
        "410 flashcards e três simulados de 65 questões."
    ),
)
CLF_COURSE = CourseSpec(
    content_dir=CONTENT_DIR / "clf_c02", name="AWS Cloud Practitioner — CLF-C02", revision="clf-c02-v1",
    lessons=28, emoji="☁️", exams=CLF_C02, description=(
        "Curso completo do zero para a prova CLF-C02: 28 aulas curtas cobrindo os quatro domínios do guia oficial, "
        "com 280 questões comentadas, 280 flashcards e três simulados de 65 questões. Não exige saber programar."
    ),
)
# Only what the official "Comparison of DVA-C02 and DVA-C03" page lists as additions.
NOVELTIES_COURSE = CourseSpec(
    content_dir=CONTENT_DIR / "dva_c03_novidades", name="DVA-C03 — Só o que mudou da DVA-C02", revision="dva-c03-new-v1",
    lessons=11, emoji="🆕", exams=None, description=(
        "Para quem já estudou a DVA-C02: 11 aulas somente com o que entrou na DVA-C03. Amazon Bedrock, agentes, "
        "segurança de IA, URLs pré-assinadas, imagens no ECR, ECS, EKS, Kiro e IA em operações. "
        "São 110 questões comentadas e 110 flashcards."
    ),
)
COURSES = (DVA_COURSE, CLF_COURSE, NOVELTIES_COURSE)


class SeedError(ValueError):
    pass


def load_course(spec: CourseSpec) -> list[Lesson]:
    lessons = load_catalog(spec.content_dir, normalize_front)
    if len(lessons) != spec.lessons:
        raise SeedError(f"{spec.name}: expected {spec.lessons} lessons, found {len(lessons)}")
    for lesson in lessons:
        TopicAIContentSchema.model_validate(lesson.ai_content())
        validate_programming_question_batch(lesson.quiz, expected_count=len(lesson.quiz), existing_questions=[])
    return lessons


def seed_exams(session: Session, child_id: int, subject_id: int, spec: ExamSpec) -> list[dict]:
    report = []
    for name, rows in load_simulados(spec):
        clean = validate_exam_question_batch(rows, domains=spec.blueprint(), existing_questions=[])
        exam = session.exec(select(m.Exam).where(m.Exam.child_id == child_id, m.Exam.name == name)).one_or_none()
        if exam is not None:
            saved = session.exec(select(m.ExamQuestion).where(m.ExamQuestion.exam_id == exam.id)).all()
            current = {q.question_key: (sorted(q.options), sorted(q.correct_options), q.explanation) for q in saved}
            wanted = {q.question_key: (sorted(q.options), sorted(q.correct_options), q.explanation) for q in clean}
            if exam.subject_id != subject_id or exam.code != spec.code or current != wanted:
                raise SeedError(f"An exam named {name!r} already exists with other content")
            report.append({"exam_id": exam.id, "name": name, "status": "already_current"})
            continue
        exam = m.Exam(
            child_id=child_id, subject_id=subject_id, code=spec.code, name=name,
            question_count=spec.question_count, duration_minutes=spec.duration_minutes,
            passing_percent=spec.passing_percent, domains=spec.blueprint(),
        )
        session.add(exam)
        session.flush()
        for raw, question in zip(rows, clean, strict=True):
            if question.question != raw["question"] or set(question.options) != set(raw["option_explanations"]):
                raise SeedError(f"Text would be changed on import: {raw['question'][:60]}")
            session.add(m.ExamQuestion(exam_id=exam.id, **question.__dict__,
                                       option_explanations=raw["option_explanations"]))
        session.flush()
        report.append({"exam_id": exam.id, "name": name, "status": "created", "questions": len(clean)})
    return report


def seed_course(session: Session, child_id: int, spec: CourseSpec) -> dict:
    lessons = load_course(spec)
    digest = catalog_hash(lessons)
    existing = session.exec(
        select(m.ProgrammingSubject).where(m.ProgrammingSubject.child_id == child_id, m.ProgrammingSubject.name == spec.name)
    ).one_or_none()
    if existing is not None:
        if json.loads(existing.context or "{}").get("catalog_sha256") != digest:
            raise SeedError(f"A subject named {spec.name!r} already exists with other content")
        return {"subject_id": existing.id, "name": spec.name, "status": "already_current"}
    subject = m.ProgrammingSubject(
        child_id=child_id, name=spec.name, description=spec.description, icon_emoji=spec.emoji, relevance=5,
        context=json.dumps({"revision": spec.revision, "catalog_sha256": digest, "lessons": len(lessons)}),
    )
    session.add(subject)
    session.flush()
    for index, lesson in enumerate(lessons):
        topic = m.ProgrammingTopic(subject_id=subject.id, title=lesson.title, order_index=index,
                                   ai_content=lesson.ai_content())
        session.add(topic)
        session.flush()
        for q in validate_programming_question_batch(lesson.quiz, expected_count=len(lesson.quiz), existing_questions=[]):
            session.add(m.ProgrammingQuestion(
                topic_id=topic.id, subject_id=subject.id, child_id=child_id, question=q.question,
                question_key=q.question_key, options=q.options, correct_option=q.correct_option, explanation=q.explanation,
            ))
        cards = [m.ProgrammingFlashcard(topic_id=topic.id, subject_id=subject.id, child_id=child_id, **draft)
                 for draft in lesson.flashcards]
        session.add_all(cards)
        session.flush()
        for card in cards:
            seed_coding_review_item(session, child_id, card.id or 0)
    session.flush()
    return {"subject_id": subject.id, "name": spec.name, "status": "created", "topics": len(lessons),
            "questions": sum(len(x.quiz) for x in lessons), "flashcards": sum(len(x.flashcards) for x in lessons)}


def seed_all(session: Session, *, email: str = v3.TARGET_EMAIL, child_name: str = v3.TARGET_CHILD) -> dict:
    subject = v3._locate_subject(session, email, child_name, v3.SUBJECT_ID)
    report: dict = {"courses": [], "exams": []}
    for spec in COURSES:
        course = seed_course(session, subject.child_id, spec)
        report["courses"].append(course)
        if spec.exams is not None:
            report["exams"] += seed_exams(session, subject.child_id, course["subject_id"], spec.exams)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env-file", type=Path, required=True)
    parser.add_argument("--url-key", default="DATABASE_URL")
    parser.add_argument("--apply", action="store_true", help="commit; without it the transaction is rolled back")
    args = parser.parse_args()
    engine = v3._engine(args.env_file, args.url_key)
    try:
        with Session(engine) as session:
            report = seed_all(session)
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
