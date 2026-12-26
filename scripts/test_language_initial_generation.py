"""Initial language lesson generation must persist canonical questions atomically."""
from __future__ import annotations

import json
import os
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from sqlmodel import Session, SQLModel, create_engine, select


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("DATABASE_URL", "sqlite://")
sys.path.insert(0, str(API_DIR))

import main  # noqa: E402
from models.database import ChildProfile, Lesson, LessonItem, LessonQuestion  # noqa: E402
from schemas.schemas import GenerateLessonRequestSchema  # noqa: E402
from services.phrase_generator_service import AIProviderConfig  # noqa: E402


def combined_lesson_payload(*, valid: bool = True) -> str:
    questions = [
        {
            "front": "Comment dit-on bonjour en portugais ?",
            "back": "Olá.",
            "question_type": "translation",
            "supporting_example": "Bonjour, Léa !",
        },
        {
            "front": "Quel mot complète la phrase : Je ___ Léa ?",
            "back": "m'appelle",
            "question_type": "sentence_completion",
            "supporting_example": None,
        },
        {
            "front": "Quel pronom français signifie eu ?",
            "back": "Je.",
            "question_type": "grammar",
            "supporting_example": "Je suis ici.",
        },
        {
            "front": "Que signifie merci en portugais ?",
            "back": "Obrigado ou obrigada.",
            "question_type": "vocabulary",
            "supporting_example": None,
        },
        {
            "front": "Comment répond-on poliment à Comment ça va ?",
            "back": "Ça va bien, merci.",
            "question_type": "contextual_usage",
            "supporting_example": "Ça va bien, merci !",
        },
    ]
    if not valid:
        questions[-1]["front"] = questions[0]["front"]
    return json.dumps(
        {
            "phrases": [
                {
                    "phrase_en": "Bonjour",
                    "phrase_pt": "Olá",
                    "example_sentence_en": "Bonjour, Léa !",
                    "example_sentence_pt": "Olá, Léa!",
                    "word_by_word": [{"en": "Bonjour", "pt": "Olá"}],
                },
                {
                    "phrase_en": "Je m'appelle Léa",
                    "phrase_pt": "Eu me chamo Léa",
                    "example_sentence_en": "Je m'appelle Léa.",
                    "example_sentence_pt": "Eu me chamo Léa.",
                    "word_by_word": [
                        {"en": "Je", "pt": "Eu"},
                        {"en": "m'appelle", "pt": "me chamo"},
                        {"en": "Léa", "pt": "Léa"},
                    ],
                },
                {
                    "phrase_en": "Merci beaucoup",
                    "phrase_pt": "Muito obrigado",
                    "example_sentence_en": "Merci beaucoup, maman !",
                    "example_sentence_pt": "Muito obrigado, mamãe!",
                    "word_by_word": [
                        {"en": "Merci", "pt": "Obrigado"},
                        {"en": "beaucoup", "pt": "muito"},
                    ],
                },
            ],
            "questions": questions,
        },
        ensure_ascii=False,
    )


class InitialLanguageLessonGenerationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://")
        SQLModel.metadata.create_all(self.engine)
        self.session = Session(self.engine)
        self.child = ChildProfile(
            id=1,
            user_id=7,
            name="Léa",
            age_group="10-12",
            base_language="Portuguese",
            target_language="French",
        )
        self.session.add(self.child)
        self.session.commit()
        self.config = AIProviderConfig(
            provider="gemini",
            api_key="test-key",
            model="test-model",
        )

    def tearDown(self) -> None:
        self.session.close()
        SQLModel.metadata.drop_all(self.engine)
        self.engine.dispose()

    def _common_patches(self, provider):
        return (
            patch.object(main, "require_parent_session", return_value=SimpleNamespace(user_id=7)),
            patch.object(main, "_get_user_ai_config", return_value=self.config),
            patch.object(main, "_get_user_ai_config_for_user_id", return_value=self.config),
            patch.object(main, "get_requested_child", return_value=self.child),
            patch.object(main, "compute_and_update_child_level", return_value=1),
            patch.object(main.phrase_generation_service, "generate_json_text", side_effect=provider),
        )

    def test_parent_route_uses_one_provider_call_and_returns_five_persisted_questions(self) -> None:
        calls = 0

        def provider(**_kwargs) -> str:
            nonlocal calls
            calls += 1
            return combined_lesson_payload()

        patches = self._common_patches(provider)
        with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5]:
            response = main.generate_parent_lesson(
                object(), GenerateLessonRequestSchema(topic="Salutations", quantity=1), self.session
            )

        self.assertEqual(calls, 1)
        self.assertEqual(len(response.lesson.questions), 5)
        self.assertEqual({item.target_language for item in response.lesson.questions}, {"French"})
        lesson_id = response.lesson.id
        persisted = self.session.exec(
            select(LessonQuestion).where(
                LessonQuestion.child_id == (self.child.id or 0),
                LessonQuestion.lesson_id == lesson_id,
            )
        ).all()
        self.assertEqual(len(persisted), 5)
        self.assertTrue(all(question.front.endswith("?") for question in persisted))

    def test_auto_generation_uses_one_provider_call_and_exposes_five_questions(self) -> None:
        calls = 0

        def provider(**_kwargs) -> str:
            nonlocal calls
            calls += 1
            return combined_lesson_payload()

        patches = self._common_patches(provider)
        with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5]:
            lesson = main.auto_generate_lesson_for_child(self.session, self.child)

        response = main.build_lesson_response(self.session, lesson, self.child.id or 0)
        self.assertEqual(calls, 1)
        self.assertEqual(len(response.questions), 5)
        self.assertEqual({question.lesson_id for question in response.questions}, {lesson.id})

    def test_shared_lesson_materializes_same_questions_once_for_second_child_without_ai(self) -> None:
        calls = 0

        def provider(**_kwargs) -> str:
            nonlocal calls
            calls += 1
            return combined_lesson_payload()

        second_child = ChildProfile(
            id=2,
            user_id=8,
            name="Noé",
            age_group="10-12",
            base_language="Portuguese",
            target_language="French",
        )
        self.session.add(second_child)
        self.session.commit()
        patches = self._common_patches(provider)
        with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5]:
            lesson = main.auto_generate_lesson_for_child(self.session, self.child)
            source_questions = self.session.exec(
                select(LessonQuestion)
                .where(
                    LessonQuestion.child_id == (self.child.id or 0),
                    LessonQuestion.lesson_id == (lesson.id or 0),
                )
                .order_by(LessonQuestion.id)
            ).all()
            source_questions[0].attempt_count = 4
            source_questions[0].correct_count = 3
            source_questions[0].error_count = 1
            source_questions[0].streak = 2
            source_questions[0].difficulty_score = 0.2
            source_questions[0].last_reviewed = datetime.utcnow()
            source_questions[0].next_review = datetime.utcnow() + timedelta(days=30)
            self.session.add(source_questions[0])
            self.session.commit()

            reused = main.auto_generate_lesson_for_child(self.session, second_child)
            repeated = main.auto_generate_lesson_for_child(self.session, second_child)

        second_questions = self.session.exec(
            select(LessonQuestion)
            .where(
                LessonQuestion.child_id == (second_child.id or 0),
                LessonQuestion.lesson_id == (lesson.id or 0),
            )
            .order_by(LessonQuestion.id)
        ).all()
        self.assertEqual(calls, 1)
        self.assertEqual(reused.id, lesson.id)
        self.assertEqual(repeated.id, lesson.id)
        self.assertEqual(len(second_questions), 5)
        self.assertEqual(
            [
                (question.front, question.back, question.question_type, question.supporting_example)
                for question in second_questions
            ],
            [
                (question.front, question.back, question.question_type, question.supporting_example)
                for question in source_questions
            ],
        )
        self.assertTrue(
            all(question.child_id == (second_child.id or 0) for question in second_questions)
        )
        self.assertTrue(all(question.attempt_count == 0 for question in second_questions))
        self.assertTrue(all(question.correct_count == 0 for question in second_questions))
        self.assertTrue(all(question.error_count == 0 for question in second_questions))
        self.assertTrue(all(question.streak == 0 for question in second_questions))
        self.assertTrue(all(question.difficulty_score == 0.45 for question in second_questions))
        self.assertTrue(all(question.last_reviewed is None for question in second_questions))
        self.assertTrue(
            all(question.next_review < source_questions[0].next_review for question in second_questions)
        )

    def test_an_answer_in_another_language_is_asked_again(self) -> None:
        """The French lesson of 2026-12-24 explained "I = eu, am = estou"."""

        wrong_breakdown = json.loads(combined_lesson_payload())
        wrong_breakdown["phrases"][1]["word_by_word"] = [
            {"en": "My", "pt": "Meu"}, {"en": "name", "pt": "nome"}, {"en": "is", "pt": "é"}, {"en": "Léa", "pt": "Léa"},
        ]
        wrong_example = json.loads(combined_lesson_payload())
        wrong_example["phrases"][2]["example_sentence_en"] = "Thank you so much, mom!"

        for wrong in (wrong_breakdown, wrong_example):
            answers = [json.dumps(wrong), combined_lesson_payload()]
            prompts: list[str] = []

            def provider(**kwargs) -> str:
                prompts.append(kwargs["prompt"])
                return answers.pop(0)

            patches = self._common_patches(provider)
            with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5]:
                response = main.generate_parent_lesson(
                    object(), GenerateLessonRequestSchema(topic="Salutations", quantity=1), self.session
                )
            self.assertEqual(len(prompts), 2)
            self.assertIn('ending in "_en" holds French text', prompts[0])
            pairs = response.lesson.content["phrase_breakdowns"][1]["word_by_word"]
            self.assertEqual([pair["en"] for pair in pairs], ["Je", "m'appelle", "Léa"])
            self.assertEqual(response.lesson.items[2].example_sentence_en, "Merci beaucoup, maman !")

    def test_a_second_answer_in_another_language_saves_nothing(self) -> None:
        wrong = json.loads(combined_lesson_payload())
        wrong["phrases"][0]["word_by_word"] = [{"en": "Hello", "pt": "Olá"}]
        calls = 0

        def provider(**_kwargs) -> str:
            nonlocal calls
            calls += 1
            return json.dumps(wrong)

        patches = self._common_patches(provider)
        with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5]:
            with self.assertRaises(main.HTTPException) as raised:
                main.generate_parent_lesson(
                    object(), GenerateLessonRequestSchema(topic="Salutations", quantity=1), self.session
                )
            self.assertEqual(calls, 2)
            # A slow first answer leaves no time for a second one.
            with patch("services.phrase_generator_service.WRONG_LANGUAGE_RETRY_WINDOW_SECONDS", -1):
                with self.assertRaises(main.HTTPException):
                    main.generate_parent_lesson(
                        object(), GenerateLessonRequestSchema(topic="Salutations", quantity=1), self.session
                    )
            self.assertEqual(calls, 3)

        self.assertEqual(raised.exception.status_code, 502)
        self.assertIn("outro idioma", raised.exception.detail)
        self.assertEqual(self.session.exec(select(Lesson)).all(), [])

    def test_the_quiz_stays_in_the_language_studied(self) -> None:
        self.session.add(Lesson(id=1, title="Dia 1", theme="t", objective="o", content={}, target_language="English"))
        self.session.add(
            LessonItem(lesson_id=1, word_en="Hello!", word_pt="Oi!", example_sentence_en="", example_sentence_pt="")
        )
        self.session.commit()
        patches = self._common_patches(lambda **_kwargs: combined_lesson_payload())
        with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5]:
            lesson = main.auto_generate_lesson_for_child(self.session, self.child)
        for question in lesson.content["quiz_questions"]:
            self.assertTrue(question["question"].endswith(" em francês?"), question["question"])
            self.assertNotIn("Hello!", question["options"])

    def test_invalid_question_batch_rolls_back_lesson_items_and_questions(self) -> None:
        calls = 0

        def provider(**_kwargs) -> str:
            nonlocal calls
            calls += 1
            return combined_lesson_payload(valid=False)

        patches = self._common_patches(provider)
        with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5]:
            with self.assertRaises(main.HTTPException) as raised:
                main.generate_parent_lesson(
                    object(), GenerateLessonRequestSchema(topic="Salutations", quantity=1), self.session
                )

        self.assertEqual(raised.exception.status_code, 502)
        self.assertEqual(calls, 1)
        self.assertEqual(self.session.exec(select(Lesson)).all(), [])
        self.assertEqual(self.session.exec(select(LessonItem)).all(), [])
        self.assertEqual(self.session.exec(select(LessonQuestion)).all(), [])

    def test_provider_question_fronts_without_question_marks_are_normalized(self) -> None:
        def provider(**_kwargs) -> str:
            return combined_lesson_payload().replace(
                '"Comment dit-on bonjour en portugais ?"',
                '"Translate: Bonjour"',
            )

        patches = self._common_patches(provider)
        with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5]:
            response = main.generate_parent_lesson(
                object(), GenerateLessonRequestSchema(topic="Salutations", quantity=1), self.session
            )

        self.assertEqual(response.lesson.questions[0].front, "Translate: Bonjour?")
        persisted = self.session.exec(
            select(LessonQuestion).where(
                LessonQuestion.child_id == (self.child.id or 0),
                LessonQuestion.lesson_id == response.lesson.id,
            )
        ).all()
        self.assertTrue(all(question.front.endswith("?") for question in persisted))


if __name__ == "__main__":
    unittest.main()
