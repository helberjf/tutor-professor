"""Each Banco Central discipline is complete, unbiased, only adds rows and is usable in the app."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
TMP_DIR = Path(tempfile.mkdtemp(prefix="tutor-bacen-"))
os.environ["DATABASE_URL"] = f"sqlite:///{(TMP_DIR / 'seed.sqlite').as_posix()}"
os.environ["APP_ENV"] = "test"
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from sqlmodel import Session, SQLModel, create_engine, select  # noqa: E402

import models.database as m  # noqa: E402
import seed_bacen as seed  # noqa: E402
from publish_shared_courses import publish
from bacen_catalog import length_rank, load_subject  # noqa: E402
from routers.coding import _programming_question_has_usable_options  # noqa: E402

v3 = seed.v3


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def build_account(name: str):
    engine = create_engine(f"sqlite:///{(TMP_DIR / f'{name}.sqlite').as_posix()}")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        user = m.User(first_name="H", last_name="S", email=v3.TARGET_EMAIL, cpf_hash="x", password_hash="x")
        session.add(user)
        session.flush()
        child = m.ChildProfile(user_id=user.id, name=v3.TARGET_CHILD, age_group="18+")
        session.add(child)
        session.flush()
        session.add(m.ProgrammingSubject(id=v3.SUBJECT_ID, child_id=child.id, name=v3.SUBJECT_NAME, context="{}"))
        session.commit()
    return engine


def test_answers_are_not_given_away() -> None:
    for spec in {spec for course in seed.COURSES.values() for spec in course.subjects}:
        topics = load_subject(spec)
        rank = length_rank(topics)
        total = sum(rank.values())
        require(max(rank.values()) / total < 0.4, f"{spec.name}: answer length is a giveaway {dict(rank)}")
        place = [q["options"].index(q["correct_option"]) for t in topics for q in t.quiz]
        require(max(place.count(i) for i in range(5)) / total < 0.35, f"{spec.name}: answer position")
        for q in (q for t in topics for q in t.quiz):
            marks = (q["explanation"].count("\n✔ "), q["explanation"].count("\n✘ "))
            require(marks == (1, 4), f"every option needs a reason: {q['question'][:60]}")


def test_seed_only_adds_rows_and_every_question_is_usable() -> None:
    for name, course in seed.COURSES.items():
        check_course(name, course)


def check_course(name: str, course: seed.Course) -> None:
    engine = build_account(name)
    with Session(engine) as session:
        report = seed.seed_all(session, course)
        session.commit()
        require([s["status"] for s in report["subjects"]] == ["created"] * len(course.subjects), str(report))
        for entry in report["subjects"]:
            subject = session.get(m.ProgrammingSubject, entry["subject_id"])
            require((subject.track, subject.discipline_id, subject.exam_date)
                    == ("general", report["discipline_id"], seed.EXAM_DATE), entry["name"])
            rows = session.exec(select(m.ProgrammingQuestion).where(
                m.ProgrammingQuestion.subject_id == subject.id)).all()
            require(len(rows) == entry["questions"], entry["name"])
            require(all(len(r.options) == 5 and _programming_question_has_usable_options(r) for r in rows),
                    "the app must show and accept five-option questions")
            # The attempt route joins the words of the chosen option before comparing.
            require(all(" ".join(o.split()) == o for r in rows for o in r.options), "options need single spaces")
        # Newest shows first in the app and in the shared collection: study priority must come out on top.
        newest_first = session.exec(select(m.ProgrammingSubject.name).where(
            m.ProgrammingSubject.discipline_id == report["discipline_id"]).order_by(
            m.ProgrammingSubject.id.desc())).all()
        require(list(newest_first) == [s.name for s in course.subjects], str(newest_first))
        published = publish(session, email=seed.v3.TARGET_EMAIL, child_name=None,
                            discipline=course.discipline, subject=None)
        require([row["subject"] for row in published] == list(newest_first), str(published))
        again = seed.seed_all(session, course)
        require(all(s["status"] == "already_current" for s in again["subjects"]), str(again))
        subject.context = "{}"
        session.add(subject)
        session.flush()
        try:
            seed.seed_all(session, course)
        except seed.SeedError:
            pass
        else:
            raise AssertionError("other content must be refused")
        broken = m.ProgrammingQuestion(topic_id=1, subject_id=1, child_id=1, question="q", question_key="q",
                                       options=["um", "dois", "três"], correct_option="um", explanation="e")
        require(not _programming_question_has_usable_options(broken), "three options stay hidden")


if __name__ == "__main__":
    test_answers_are_not_given_away()
    test_seed_only_adds_rows_and_every_question_is_usable()
    print("Banco Central course tests passed")
