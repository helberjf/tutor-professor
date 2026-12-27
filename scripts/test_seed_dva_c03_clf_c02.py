"""The DVA-C03 and CLF-C02 courses and simulados are complete, unbiased and only add rows."""

from __future__ import annotations

import os
import sys
import tempfile
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
TMP_DIR = Path(tempfile.mkdtemp(prefix="tutor-dva-c03-clf-"))
os.environ["DATABASE_URL"] = f"sqlite:///{(TMP_DIR / 'seed.sqlite').as_posix()}"
os.environ["APP_ENV"] = "test"
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from sqlmodel import Session, SQLModel, create_engine, select  # noqa: E402

import models.database as m  # noqa: E402
import seed_dva_c03_clf_c02 as seed  # noqa: E402
from services.exam_service import sample_by_blueprint  # noqa: E402

v3, DVA_C03, CLF_C02 = seed.v3, seed.DVA_C03, seed.CLF_C02


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def rank_and_position(items: list[tuple[list[str], str]]) -> tuple[Counter, Counter]:
    rank, position = Counter(), Counter()
    for options, correct in items:
        rank[sorted(options, key=len).index(correct)] += 1
        position[options.index(correct)] += 1
    return rank, position


def build_account(path: Path):
    engine = create_engine(f"sqlite:///{path.as_posix()}")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        user = m.User(first_name="H", last_name="S", email=v3.TARGET_EMAIL, cpf_hash="x", password_hash="x")
        session.add(user)
        session.flush()
        child = m.ChildProfile(user_id=user.id, name=v3.TARGET_CHILD, age_group="18+")
        session.add(child)
        session.flush()
        session.add(m.ProgrammingSubject(id=5, child_id=child.id, name="prova Aws cloud practitioner"))
        session.add(m.ProgrammingSubject(id=v3.SUBJECT_ID, child_id=child.id, name=v3.SUBJECT_NAME, context="{}"))
        session.flush()
        session.add(m.Exam(child_id=child.id, subject_id=v3.SUBJECT_ID, code="DVA-C02", name="Simulado 1"))
        session.commit()
    return engine


def test_simulados_match_the_exam_guides() -> None:
    for spec, min_hard, max_easy in ((DVA_C03, 20, 0), (CLF_C02, 0, 13)):
        papers = seed.load_simulados(spec)
        covered = {row["skill"] for _, rows in papers for row in rows}
        require(covered == spec.every_skill(), f"skills without questions: {sorted(spec.every_skill() - covered)}")
        for title, rows in papers:
            require(len(rows) == 65, title)
            level = Counter(row["difficulty"] for row in rows)
            require(level["hard"] >= min_hard and level["easy"] <= max_easy, f"{title}: too easy {dict(level)}")
            require(sum(row["response_type"] == "multiple" for row in rows) >= 4, f"{title}: too few two-answer items")
            single = [(r["options"], r["correct_options"][0]) for r in rows if r["response_type"] == "single"]
            rank, position = rank_and_position(single)
            # Neither the longest or shortest option nor a fixed place may reveal the answer.
            require(rank[3] / len(single) < 0.45, f"{title}: longest option is a giveaway {dict(rank)}")
            require(rank[0] / len(single) < 0.5, f"{title}: shortest option is a giveaway {dict(rank)}")
            require(max(position.values()) / len(single) < 0.45, f"{title}: answer position {dict(position)}")


def test_course_quality() -> None:
    for spec in seed.COURSES:
        lessons = seed.load_course(spec)
        items = [(q["options"], q["correct_option"]) for lesson in lessons for q in lesson.quiz]
        rank, position = rank_and_position(items)
        require(max(rank.values()) / len(items) < 0.6, f"{spec.name}: answer length is a giveaway {dict(rank)}")
        require(max(position.values()) / len(items) < 0.35, f"{spec.name}: answer position {dict(position)}")
        questions = [q["question"] for lesson in lessons for q in lesson.quiz]
        require(len(set(questions)) == spec.lessons * 10, f"{spec.name}: questions must not repeat between lessons")


def test_seed_only_adds_rows_and_is_idempotent() -> None:
    engine = build_account(TMP_DIR / "add.sqlite")
    with Session(engine) as session:
        report = seed.seed_all(session)
        session.commit()
    require([e["status"] for e in report["exams"]] == ["created"] * 6, str(report))
    require([c["status"] for c in report["courses"]] == ["created"] * 3, str(report))
    dva_id, clf_id, new_id = (c["subject_id"] for c in report["courses"])
    with Session(engine) as session:
        require(len(session.exec(select(m.Exam)).all()) == 7, "six exams join the existing one")
        for entry in report["exams"]:
            exam = session.get(m.Exam, entry["exam_id"])
            blueprint = (exam.code, exam.subject_id, exam.question_count, exam.duration_minutes, exam.passing_percent)
            require(blueprint in {("DVA-C03", dva_id, 65, 130, 72),
                                  ("CLF-C02", clf_id, 65, 90, 70)}, str(blueprint))
            rows = session.exec(select(m.ExamQuestion).where(m.ExamQuestion.exam_id == exam.id)).all()
            require(len(rows) == 65, exam.name)
            require(all(set(r.option_explanations) == set(r.options) and r.reference_url for r in rows), exam.name)
            drawn = sample_by_blueprint(rows, domains=exam.domains, count=65)
            require(len({q.id for q in drawn}) == 65, "a sitting must use the whole paper")
        for subject_id, lessons in ((dva_id, 41), (clf_id, 28), (new_id, 11)):
            topics = session.exec(select(m.ProgrammingTopic).where(m.ProgrammingTopic.subject_id == subject_id)).all()
            require(sorted(t.order_index for t in topics) == list(range(lessons)), f"{lessons} ordered lessons")
            for model in (m.ProgrammingQuestion, m.ProgrammingFlashcard):
                rows = session.exec(select(model).where(model.subject_id == subject_id)).all()
                require(len(rows) == lessons * 10, f"{model.__name__}: ten per lesson")
        require(len(session.exec(select(m.CodingReviewItem)).all()) == 800, "every card enters the review queue")
        require(not session.exec(select(m.ProgrammingTopic).where(m.ProgrammingTopic.subject_id == v3.SUBJECT_ID)).all(),
                "the DVA-C02 course is not touched")
        require(session.get(m.ProgrammingSubject, 5).name == "prova Aws cloud practitioner", "older subject stays")
        again = seed.seed_all(session)
        require(all(e["status"] == "already_current" for e in [*again["exams"], *again["courses"]]), str(again))


def test_different_content_and_wrong_owner_are_refused() -> None:
    engine = build_account(TMP_DIR / "refuse.sqlite")
    with Session(engine) as session:
        child_id = session.exec(select(m.ChildProfile.id)).one()
        session.add(m.Exam(child_id=child_id, subject_id=v3.SUBJECT_ID, code="DVA-C03", name=seed.load_simulados(DVA_C03)[0][0]))
        session.flush()
        for kwargs, error in (({}, seed.SeedError), ({"email": "outra@example.com"}, v3.RewriteError)):
            try:
                seed.seed_all(session, **kwargs)
            except error:
                continue
            raise AssertionError(f"must be refused: {kwargs}")


if __name__ == "__main__":
    test_simulados_match_the_exam_guides()
    test_course_quality()
    test_seed_only_adds_rows_and_is_idempotent()
    test_different_content_and_wrong_owner_are_refused()
    print("DVA-C03 and CLF-C02 simulados and course tests passed")
