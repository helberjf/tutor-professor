"""Credits are taken before the provider is called, and progress costs a fixed number of queries.

Runs on a throwaway SQLite file. CONCURRENCY_TEST_DATABASE_URL points the same
checks at an empty, disposable PostgreSQL, where the row locks are real.
"""
from __future__ import annotations

import os
import sys
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

TMP_DIR = Path(tempfile.mkdtemp(prefix="ekt-credit-"))
os.environ["DATABASE_URL"] = (
    os.environ.get("CONCURRENCY_TEST_DATABASE_URL")
    or f"sqlite:///{(TMP_DIR / 'credit.sqlite').as_posix()}"
)
os.environ["APP_ENV"] = "test"
os.environ["PARENT_PASSWORD"] = "parent-pass"
os.environ["SESSION_SECRET"] = "credit-reservation-secret"
os.environ["TTS_PROVIDER"] = "none"
os.environ["AUDIO_CACHE_DIR"] = str(TMP_DIR / "audio")
os.environ["GEMINI_API_KEY"] = "global-admin-key"
os.environ["ADMIN_EMAIL"] = "admin@example.com"

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "apps" / "api"))

from fastapi import HTTPException  # noqa: E402
from sqlalchemy import event  # noqa: E402
from sqlmodel import Session, select  # noqa: E402
from starlette.requests import Request  # noqa: E402

import deps  # noqa: E402
import main  # noqa: E402
from models.database import (  # noqa: E402
    Book, BookPage, ChildLessonProgress, ChildProfile, Lesson, LessonItem, ReviewItem,
    StudyQuestion, UsageRecord, User, UserAISettings,
)
from schemas.schemas import (  # noqa: E402
    BookOutlineSchema, GenerateBookPageRequestSchema, GeneratedBookPageDraftSchema,
)
from services.work_lease import claim_lease, release_lease  # noqa: E402

SERVICE = main.phrase_generation_service
main.on_startup()
_serial = iter(range(1, 10_000))


def new_user(credits: int) -> int:
    number = next(_serial)
    with Session(main.engine) as session:
        user = User(
            first_name="Conta", last_name="Teste", email=f"credit{number}@example.com",
            cpf_hash=f"hash{number}", password_hash="x", ai_credits=credits,
            ai_daily_credit_limit=credits, ai_credits_reset_date=main.activity_today(),
        )
        session.add(user)
        session.commit()
        session.add(UserAISettings(
            user_id=user.id, provider="gemini", model="m", api_key_encrypted="", use_global_key=True,
        ))
        session.commit()
        return user.id


def new_child(user_id: int | None = None) -> int:
    with Session(main.engine) as session:
        child = ChildProfile(
            name=f"c{next(_serial)}", age_group="7-9", target_language="English",
            current_level=1, user_id=user_id,
        )
        session.add(child)
        session.commit()
        return child.id


def account(user_id: int) -> SimpleNamespace:
    with Session(main.engine) as session:
        user = session.get(User, user_id)
        usage = session.exec(select(UsageRecord).where(UsageRecord.user_id == user_id)).all()
        return SimpleNamespace(
            credits=user.ai_credits, used=user.ai_credits_used_today, total=user.ai_credits_used,
            usage=len(usage),
        )


def generate(config) -> str:
    return SERVICE.generate_json_text(system_text="s", prompt="p", temperature=0, ai_config=config)


class ReservationTests(unittest.TestCase):
    def test_requests_admitted_together_cannot_outspend_the_balance(self) -> None:
        user_id = new_user(1)
        everybody_checked = threading.Barrier(5)
        calls = []

        def provider(**_kwargs):
            calls.append(1)
            time.sleep(0.05)
            return "{}"

        def request(_index) -> int:
            with Session(main.engine) as session:
                config = deps._get_user_ai_config_for_user_id(user_id, session)
                session.rollback()
                everybody_checked.wait(timeout=20)
                try:
                    generate(config)
                    return 200
                except HTTPException as exc:
                    return exc.status_code

        with patch.object(SERVICE, "_generate_gemini_json_text", side_effect=provider):
            with ThreadPoolExecutor(5) as pool:
                statuses = sorted(pool.map(request, range(5)))
        self.assertEqual(statuses, [200, 402, 402, 402, 402])
        self.assertEqual(len(calls), 1, "a refused request must never reach the provider")
        self.assertEqual(vars(account(user_id)), dict(credits=0, used=1, total=1, usage=1))

    def test_a_failed_call_returns_its_credit(self) -> None:
        user_id = new_user(2)

        def offline(**_kwargs):
            self.assertEqual(account(user_id).credits, 1, "the credit is held during the call")
            raise RuntimeError("provider offline")

        with Session(main.engine) as session, patch.object(
            SERVICE, "_generate_gemini_json_text", side_effect=offline
        ):
            config = deps._get_user_ai_config_for_user_id(user_id, session)
            with self.assertRaises(RuntimeError):
                generate(config)
        self.assertEqual(vars(account(user_id)), dict(credits=2, used=0, total=0, usage=0))

    def test_one_config_pays_for_each_of_its_calls(self) -> None:
        user_id = new_user(2)
        with Session(main.engine) as session, patch.object(
            SERVICE, "_generate_gemini_json_text", return_value="{}"
        ):
            config = deps._get_user_ai_config_for_user_id(user_id, session)
            generate(config)
            generate(config)
            with self.assertRaises(HTTPException) as refused:
                generate(config)
        self.assertEqual(refused.exception.status_code, 402)
        self.assertEqual(vars(account(user_id)), dict(credits=0, used=2, total=2, usage=2))

    def test_a_late_refund_does_not_enlarge_the_next_day(self) -> None:
        user_id = new_user(3)
        with Session(main.engine) as session:
            deps.refund_ai_credit(user_id, session, main.activity_today() - timedelta(days=1))
        self.assertEqual(account(user_id).credits, 3)

    def test_a_stale_request_does_not_refill_the_day_again(self) -> None:
        user_id = new_user(3)
        yesterday = main.activity_today() - timedelta(days=1)
        with Session(main.engine) as session:
            user = session.get(User, user_id)
            user.ai_credits, user.ai_credits_reset_date = 0, yesterday
            session.add(user)
            session.commit()
        with Session(main.engine, expire_on_commit=False) as slow:
            stale = slow.get(User, user_id)
            slow.commit()
            with Session(main.engine) as quick:
                deps.reserve_ai_credit(user_id, quick)
            self.assertEqual(stale.ai_credits_reset_date, yesterday)
            deps.refresh_daily_ai_credits(slow, stale)
        self.assertEqual(account(user_id).credits, 2, "the first request's credit stays spent")

    def test_an_objective_analysis_is_still_a_single_credit(self) -> None:
        user_id = new_user(3)
        with Session(main.engine) as session, patch.object(
            SERVICE, "_generate_gemini_json_text", return_value="{}"
        ):
            config = deps._get_user_ai_config_for_user_id(user_id, session)
            reserved, _refund = main._reserve_objective_analysis_credit(user_id, session, config)
            generate(reserved)
            generate(reserved)
        self.assertEqual(vars(account(user_id)), dict(credits=2, used=1, total=1, usage=1))


class BookPageTests(unittest.TestCase):
    def generate_page(self, user_id: int, book_id: int, provider):
        outline = BookOutlineSchema(
            title="T", theme="cores", synopsis="s", num_pages=1,
            page_outlines=[{"page_number": 1, "scene": "x"}],
        )
        request = Request({"type": "http", "method": "POST", "path": "/"})
        child = SimpleNamespace(id=1, target_language="English", age_group="18+", birth_date=None)
        with patch.object(main, "require_parent_session", return_value=SimpleNamespace(user_id=user_id)), \
             patch.object(main, "get_requested_child", return_value=child), \
             patch.object(main.book_generation_service, "generate_page", side_effect=provider), \
             Session(main.engine) as session:
            return main.generate_and_add_book_page(
                book_id, GenerateBookPageRequestSchema(outline=outline, page_number=1), request, session
            )

    def new_book(self) -> int:
        with Session(main.engine) as session:
            book = Book(title="T", theme="cores", num_pages=1)
            session.add(book)
            session.commit()
            return book.id

    def test_the_credit_is_held_without_releasing_the_page_lock(self) -> None:
        user_id, book_id = new_user(1), self.new_book()

        def provider(**kwargs):
            config = kwargs["ai_config"]
            config.on_start()
            self.assertEqual(account(user_id).credits, 0)
            if main.engine.dialect.name == "postgresql":
                with main.engine.connect() as other:
                    free = other.exec_driver_sql(
                        "SELECT pg_try_advisory_xact_lock(%s)",
                        (deps._advisory_key("book_page", book_id),),
                    ).scalar()
                self.assertFalse(free, "the page lock must survive the reservation")
            config.on_success()
            return GeneratedBookPageDraftSchema(page_number=1, text_en="a", text_pt="b", vocabulary=[])

        self.generate_page(user_id, book_id, provider)
        self.assertEqual(vars(account(user_id)), dict(credits=0, used=1, total=1, usage=1))
        with Session(main.engine) as session:
            self.assertEqual(
                len(session.exec(select(BookPage).where(BookPage.book_id == book_id)).all()), 1
            )

    def test_a_failed_page_returns_the_credit(self) -> None:
        user_id = new_user(1)

        def provider(**kwargs):
            kwargs["ai_config"].on_start()
            kwargs["ai_config"].on_failure()
            raise RuntimeError("provider offline")

        with self.assertRaises(HTTPException):
            self.generate_page(user_id, self.new_book(), provider)
        self.assertEqual(vars(account(user_id)), dict(credits=1, used=0, total=0, usage=0))


class QuestionTopUpTests(unittest.TestCase):
    def setUp(self) -> None:
        source = patch.object(main, "_study_question_source_content", return_value="Brasil colonial")
        source.start()
        self.addCleanup(source.stop)

    def top_up(self, child_id: int, user_id: int) -> None:
        main._prefetch_study_questions_job(
            child_id=child_id, user_id=user_id, area="diverse", subject_name="História",
            topic_key="t", topic_title="Brasil", threshold=3,
        )

    @staticmethod
    def batch() -> list[dict]:
        return [
            {
                "question": f"Pergunta número {i} sobre o Brasil colonial?",
                "options": [f"Alternativa {i}{letter}" for letter in "ABCD"],
                "correct_option": 0,
                "explanation": f"Explicação completa da pergunta {i}.",
            }
            for i in range(main.QUESTIONS_PER_BATCH)
        ]

    def stored(self, child_id: int) -> int:
        with Session(main.engine) as session:
            return len(session.exec(select(StudyQuestion).where(StudyQuestion.child_id == child_id)).all())

    def test_simultaneous_top_ups_pay_once(self) -> None:
        user_id = new_user(5)
        child_id = new_child(user_id)
        calls, held = [], []

        def provider(**kwargs):
            calls.append(1)
            kwargs["ai_config"].on_start()
            # Long enough for the other three to have been turned away.
            time.sleep(0.5)
            held.append(main.engine.pool.checkedout())
            kwargs["ai_config"].on_success()
            return self.batch()

        start = threading.Barrier(4)

        def run(_index) -> None:
            start.wait(timeout=20)
            self.top_up(child_id, user_id)

        with patch.object(main, "generate_study_questions", side_effect=provider), \
             patch.object(main, "validate_study_question_batch", side_effect=lambda raw, **_: [
                 SimpleNamespace(**item) for item in raw
             ]):
            with ThreadPoolExecutor(4) as pool:
                list(pool.map(run, range(4)))
        self.assertEqual(len(calls), 1)
        self.assertEqual(held, [0], "no connection is held while the provider works")
        self.assertEqual(self.stored(child_id), main.QUESTIONS_PER_BATCH)
        self.assertEqual(account(user_id).credits, 4)

    def test_a_failure_lets_the_next_top_up_try_at_once(self) -> None:
        user_id = new_user(5)
        child_id = new_child(user_id)
        with patch.object(main, "generate_study_questions", side_effect=RuntimeError("offline")) as provider:
            self.top_up(child_id, user_id)
            self.top_up(child_id, user_id)
        self.assertEqual(provider.call_count, 2)

    def test_an_expired_lease_is_taken_over_and_not_released_by_its_old_owner(self) -> None:
        old = claim_lease(main.engine, "test", 1, seconds=-1)
        self.assertIsNotNone(old)
        new = claim_lease(main.engine, "test", 1, seconds=60)
        self.assertIsNotNone(new)
        release_lease(main.engine, "test", 1, receipt=old)
        self.assertIsNone(claim_lease(main.engine, "test", 1, seconds=60))
        self.assertIsNotNone(claim_lease(main.engine, "test", 2, seconds=60))
        release_lease(main.engine, "test", 1, receipt=new)
        self.assertIsNotNone(claim_lease(main.engine, "test", 1, seconds=60))


class ProgressQueryTests(unittest.TestCase):
    def child_with_lessons(self, lessons: int) -> int:
        child_id = new_child()
        with Session(main.engine) as session:
            first = main.get_next_lesson_day(session)
            for lesson_id in range(first, first + lessons):
                session.add(Lesson(
                    id=lesson_id, title="t", theme="t", objective="o", content={},
                    child_id=child_id, level=1, target_language="English",
                ))
            session.commit()
            for lesson_id in range(first, first + lessons):
                session.add(ChildLessonProgress(child_id=child_id, lesson_id=lesson_id, is_completed=True))
                for word in ("a", "b"):
                    session.add(LessonItem(
                        lesson_id=lesson_id, word_en=word, word_pt=word,
                        example_sentence_en=word, example_sentence_pt=word,
                    ))
            session.commit()
        return child_id

    def measure(self, child_id: int, build):
        statements = []

        def record(_conn, _cursor, statement, *_rest):
            statements.append(statement)

        with Session(main.engine) as session:
            child = session.get(ChildProfile, child_id)
            event.listen(main.engine, "before_cursor_execute", record)
            try:
                return build(session, child), len(statements)
            finally:
                event.remove(main.engine, "before_cursor_execute", record)

    def test_queries_do_not_grow_with_the_lessons_completed(self) -> None:
        few, many = self.child_with_lessons(2), self.child_with_lessons(100)
        for build, ceiling in ((main.build_progress_for_child, 5), (main.build_level_analysis, 9)):
            small, small_count = self.measure(few, build)
            large, large_count = self.measure(many, build)
            with self.subTest(build=build.__name__):
                self.assertEqual(small.vocabulary_learned, 4)
                self.assertEqual(large.vocabulary_learned, 200)
                self.assertEqual(small_count, large_count)
                self.assertLessEqual(large_count, ceiling)

    def test_review_totals_keep_the_fallback_for_old_rows(self) -> None:
        child_id = new_child()
        with Session(main.engine) as session:
            lesson_id = session.exec(select(Lesson.id)).first()
            for index, (attempts, hits, errors, difficulty) in enumerate(((5, 3, 2, 1.0), (0, 2, 1, 2.0))):
                session.add(ReviewItem(
                    child_id=child_id, lesson_id=lesson_id, word_en=f"w{index}", word_pt="p",
                    front=f"w{index}", back="p", front_key=f"w{index}-{child_id}",
                    attempt_count=attempts, correct_count=hits, error_count=errors,
                    difficulty_score=difficulty,
                ))
            session.commit()
            self.assertEqual(main.count_child_answered_questions(session, child_id), (8, 5))
        analysis, _count = self.measure(child_id, main.build_level_analysis)
        self.assertEqual(analysis.avg_review_difficulty, 1.5)

    def test_accessible_lessons_leave_out_other_children_and_languages(self) -> None:
        mine, other = new_child(), new_child()
        with Session(main.engine) as session:
            first = main.get_next_lesson_day(session)
            rows = [
                dict(child_id=mine, target_language="French"),   # private: any language stays openable
                dict(child_id=other, target_language="English"),
                dict(child_id=None, target_language="French"),
                dict(child_id=None, target_language="English"),
            ]
            for offset, row in enumerate(rows):
                session.add(Lesson(id=first + offset, title="t", theme="t", objective="o", content={}, level=1, **row))
            session.commit()
            ids = {lesson.id for lesson in main.list_accessible_lessons(session, mine, 1, "English")}
        self.assertEqual(ids & set(range(first, first + 4)), {first, first + 3})


class ConfigTests(unittest.TestCase):
    def test_resolving_a_config_keeps_every_hook(self) -> None:
        config = deps.AIProviderConfig(
            provider="gemini", api_key="k", model="m",
            on_success=lambda: None, on_start=lambda: None, on_failure=lambda: None,
        )
        resolved = SERVICE._resolve_config(replace(config))
        for hook in ("on_success", "on_start", "on_failure"):
            self.assertIs(getattr(resolved, hook), getattr(config, hook))


if __name__ == "__main__":
    unittest.main()
