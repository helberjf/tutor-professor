"""HTTP integration for economical exams and durable, reviewed competition papers."""
from __future__ import annotations

import asyncio
import json
import unittest
from unittest.mock import patch

import test_exam_from_subject as fixture
from sqlmodel import Session, select

main = fixture.main
from models.database import Exam, ExamAttempt, ExamAttemptAnswer, ExamQuestion, ProgrammingSubject, ProgrammingTopic
from services.phrase_generator_service import AIProviderConfig

CONFIG = AIProviderConfig(provider="gemini", api_key="not-a-real-key", model="test")


def generated_question(domain, serial):
    options = [f"Resposta segura {serial}", "Expor a senha", "Remover TLS", "Eliminar auditoria", "Publicar o segredo"]
    return dict(domain=domain, question=f"Qual solução protege o cenário {serial}?", options=options,
                correct_options=[options[0]], response_type="single", difficulty="hard",
                explanation="TLS protege os dados em trânsito.",
                option_explanations={o: f"Justificativa de {o}" for o in options},
                source_excerpt="TLS protege os dados em trânsito.")


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ids = asyncio.run(fixture.seed())
        with Session(main.engine) as session:
            _, user = fixture.child_and_user(session)
            user.ai_unlimited = True
            session.add(user)
            session.commit()

    def setUp(self):
        with Session(main.engine) as session:
            subject = ProgrammingSubject(child_id=self.ids["child"], name=f"Segurança {self._testMethodName}")
            session.add(subject)
            session.flush()
            session.add(ProgrammingTopic(subject_id=subject.id, title="Redes", summary="TLS protege os dados em trânsito. Nunca exponha senhas."))
            exam = Exam(child_id=self.ids["child"], subject_id=subject.id, name=subject.name,
                        code="general", question_count=2, duration_minutes=4)
            session.add(exam)
            session.flush()
            q = generated_question("Redes", "salvo")
            for extra in ("option_explanations", "source_excerpt"):
                q.pop(extra)
            session.add(ExamQuestion(exam_id=exam.id, question_key=fixture.key(q["question"]), **q))
            session.commit()
            self.exam_id = exam.id

    def test_normal_exam_does_not_call_ai(self):
        async def run():
            with patch.object(main, "_get_user_ai_config", side_effect=AssertionError("paid config accessed")):
                async with fixture.api_client() as client:
                    response = await client.post(f"/api/exams/{self.exam_id}/attempts")
            self.assertEqual(response.status_code, 201, response.text)
            self.assertEqual(response.json()["attempt"].get("mode"), "standard")
            self.assertNotIn("correct_options", response.text)
        asyncio.run(run())

    def test_paper_is_reviewed_resumable_and_separate_from_normal_pool(self):
        calls = []
        def provider(**kwargs):
            calls.append(kwargs["prompt"])
            if "ITEMS_JSON:" in kwargs["prompt"]:
                blind = json.loads(kwargs["prompt"].split("ITEMS_JSON:\n")[1])
                return json.dumps(dict(reviews=[dict(index=q["index"], approved=True,
                    correct_options=[q["options"][0]]) for q in blind]))
            return json.dumps(dict(questions=[generated_question("Redes", str(i)) for i in range(2)]))
        async def run():
            async with fixture.api_client() as client:
                with patch.object(main, "_get_user_ai_config", return_value=CONFIG):
                    planned = await client.post(f"/api/exams/{self.exam_id}/papers", json=dict(count=2, context=""))
                    self.assertEqual(planned.status_code, 201, planned.text)
                    paper = planned.json()
                    self.assertEqual(paper["generated_count"], 0)
                    self.assertEqual(calls, [])
                    premature = await client.post(f"/api/exams/{self.exam_id}/papers/{paper['id']}/attempts")
                    self.assertEqual(premature.status_code, 409)
                    with patch("services.exam_question_generation_service._service.generate_json_text", side_effect=provider):
                        step = await client.post(f"/api/exams/{self.exam_id}/papers/{paper['id']}/advance")
                    self.assertEqual(step.status_code, 200, step.text)
                    self.assertEqual(step.json()["status"], "ready")
                    self.assertEqual(len(calls), 2)
                    self.assertNotIn("correct_options", step.text)
                    again = await client.post(f"/api/exams/{self.exam_id}/papers/{paper['id']}/advance")
                    self.assertEqual(again.json()["generated_count"], 2)
                overview = (await client.get("/api/exams")).json()
                self.assertEqual(next(x for x in overview if x["exam"]["id"] == self.exam_id)["pool_size"], 1)
                started = await client.post(f"/api/exams/{self.exam_id}/papers/{paper['id']}/attempts")
                self.assertEqual(started.status_code, 201, started.text)
                payload = started.json()
                self.assertEqual(payload["attempt"]["mode"], "competition")
                self.assertEqual(len(payload["questions"]), 2)
                self.assertEqual(payload["attempt"]["duration_minutes"], 6)
                self.assertNotIn("correct_options", started.text)
                normal = await client.post(f"/api/exams/{self.exam_id}/attempts")
                self.assertEqual(normal.status_code, 409, "mode changes must not discard a running paper")
                resumed = await client.post(f"/api/exams/{self.exam_id}/papers/{paper['id']}/attempts")
                self.assertEqual(resumed.json()["attempt"]["id"], payload["attempt"]["id"])
                finish = await client.post(f"/api/exams/attempts/{payload['attempt']['id']}/finish")
                self.assertEqual(finish.status_code, 200, finish.text)
                self.assertTrue(finish.json()["review"][0]["question"]["option_explanations"])
        asyncio.run(run())

    def test_invalid_review_keeps_preparation_incomplete_without_publishing(self):
        def provider(**kwargs):
            if "ITEMS_JSON:" in kwargs["prompt"]:
                return json.dumps(dict(reviews=[dict(index=0, approved=False, correct_options=[])]))
            return json.dumps(dict(questions=[generated_question("Redes", "rejeitada")]))
        async def run():
            async with fixture.api_client() as client:
                with patch.object(main, "_get_user_ai_config", return_value=CONFIG):
                    planned = await client.post(f"/api/exams/{self.exam_id}/papers", json=dict(count=1))
                    self.assertEqual(planned.status_code, 201, planned.text)
                    with patch("services.exam_question_generation_service._service.generate_json_text", side_effect=provider):
                        step = await client.post(f"/api/exams/{self.exam_id}/papers/{planned.json()['id']}/advance")
                    self.assertEqual(step.status_code, 200, step.text)
                    self.assertEqual(step.json()["status"], "incomplete")
                    self.assertEqual(step.json()["generated_count"], 0)
                    self.assertTrue(step.json()["error"])
        asyncio.run(run())

    def test_error_generation_cannot_use_a_different_exam_attempt(self):
        with Session(main.engine) as session:
            other = Exam(child_id=self.ids["child"], name="Outra preparação", code="test")
            session.add(other)
            session.flush()
            attempt = ExamAttempt(exam_id=other.id, child_id=self.ids["child"], status="finished")
            session.add(attempt)
            session.commit()
            attempt_id = attempt.id
        async def run():
            async with fixture.api_client() as client:
                with patch.object(main, "_get_user_ai_config", return_value=CONFIG):
                    response = await client.post(f"/api/exams/{self.exam_id}/questions/generate",
                        json=dict(mode="mistakes", count=1, attempt_id=attempt_id))
                self.assertEqual(response.status_code, 404, response.text)
        asyncio.run(run())

    def test_generation_requires_saved_errors_and_exact_count(self):
        async def run():
            async with fixture.api_client() as client:
                with patch.object(main, "_get_user_ai_config", return_value=CONFIG):
                    response = await client.post(f"/api/exams/{self.exam_id}/questions/generate",
                        json=dict(mode="mistakes", count=1))
                    self.assertEqual(response.status_code, 422, response.text)
                    with patch("services.exam_question_generation_service._service.generate_json_text",
                               return_value=json.dumps(dict(questions=[]))):
                        response = await client.post(f"/api/exams/{self.exam_id}/questions/generate",
                            json=dict(mode="new", count=1))
                    self.assertEqual(response.status_code, 502, response.text)
        asyncio.run(run())

    def test_new_questions_are_added_atomically_and_duplicates_are_rejected(self):
        async def run():
            async with fixture.api_client() as client:
                with patch.object(main, "_get_user_ai_config", return_value=CONFIG):
                    with patch("services.exam_question_generation_service._service.generate_json_text",
                               return_value=json.dumps(dict(questions=[generated_question("Redes", "nova")]))):
                        created = await client.post(f"/api/exams/{self.exam_id}/questions/generate", json=dict(mode="new", count=1))
                        self.assertEqual(created.status_code, 200, created.text)
                        self.assertEqual(created.json(), dict(created=1, pool_size=2))
                        repeated = await client.post(f"/api/exams/{self.exam_id}/questions/generate", json=dict(mode="new", count=1))
                        self.assertEqual(repeated.status_code, 502, repeated.text)
                with Session(main.engine) as session:
                    self.assertEqual(len(main._exam_pool(session, self.exam_id)), 2)
        asyncio.run(run())

    def test_paper_rejects_missing_topics_and_cross_profile_access(self):
        with Session(main.engine) as session:
            exam = session.get(Exam, self.exam_id)
            session.add(ProgrammingTopic(subject_id=exam.subject_id, title="Sem material"))
            current_child = session.get(fixture.ChildProfile, self.ids["child"])
            stranger = fixture.ChildProfile(user_id=current_child.user_id, name="Outro perfil", age_group=current_child.age_group)
            session.add(stranger)
            session.flush()
            other = Exam(child_id=stranger.id, name="Privado", code="other")
            session.add(other)
            session.commit()
            other_id = other.id
        async def run():
            async with fixture.api_client() as client:
                response = await client.post(f"/api/exams/{self.exam_id}/papers", json=dict(count=2))
                self.assertEqual(response.status_code, 422, response.text)
                self.assertIn("Sem material", response.text)
                for url in (f"/api/exams/{other_id}/papers", f"/api/exams/{other_id}/papers/1/advance"):
                    result = await client.post(url, json=dict(count=2))
                    self.assertEqual(result.status_code, 404, result.text)
        asyncio.run(run())

    def test_each_paid_call_requires_credit_before_provider_is_called(self):
        calls = []
        def provider(**kwargs):
            calls.append(kwargs)
            kwargs["ai_config"].on_success()
            return json.dumps(dict(questions=[generated_question("Redes", "credito")]))
        with Session(main.engine) as session:
            _, user = fixture.child_and_user(session)
            user.ai_unlimited = False
            user.ai_credits = 1
            user.ai_credits_used_today = 0
            user.ai_daily_credit_limit = 100
            user.ai_credits_reset_date = main.activity_today()
            session.add(user)
            session.commit()
        async def run():
            async with fixture.api_client() as client:
                planned = await client.post(f"/api/exams/{self.exam_id}/papers", json=dict(count=1))
                self.assertEqual(planned.status_code, 201, planned.text)
                with patch.object(main, "_get_user_ai_config", return_value=CONFIG), patch(
                        "services.exam_question_generation_service._service.generate_json_text", side_effect=provider):
                    result = await client.post(f"/api/exams/{self.exam_id}/papers/{planned.json()['id']}/advance")
                self.assertEqual(result.status_code, 402, result.text)
                self.assertEqual(len(calls), 1, "no reviewer request after the last credit has been consumed")
                saved = (await client.get(f"/api/exams/{self.exam_id}/papers")).json()[0]
                self.assertEqual(saved["status"], "incomplete")
                self.assertEqual(saved["generated_count"], 0)
            with Session(main.engine) as session:
                _, user = fixture.child_and_user(session)
                self.assertEqual(user.ai_credits, 0)
                self.assertEqual(user.ai_credits_used_today, 1)
        try:
            asyncio.run(run())
        finally:
            with Session(main.engine) as session:
                _, user = fixture.child_and_user(session)
                user.ai_unlimited = True
                session.add(user)
                session.commit()

    def test_two_topic_paper_covers_canonical_names_and_freezes_sources(self):
        with Session(main.engine) as session:
            exam = session.get(Exam, self.exam_id)
            session.add(ProgrammingTopic(subject_id=exam.subject_id, title="  Banco  de dados  ",
                summary="TLS protege os dados em trânsito. Proteja as conexões do banco."))
            session.commit()
        seen_sources = []
        def provider(**kwargs):
            prompt = kwargs["prompt"]
            if "ITEMS_JSON:" in prompt:
                items = json.loads(prompt.split("ITEMS_JSON:\n")[1])
                return json.dumps(dict(reviews=[dict(index=q["index"], approved=True,
                    correct_options=[q["options"][0]]) for q in items]))
            source = json.loads(prompt.split("SOURCE: ", 1)[1].split("\nEXISTING", 1)[0])
            seen_sources.append(source)
            return json.dumps(dict(questions=[generated_question(source["domain"].lower(), source["domain"])]))
        async def run():
            async with fixture.api_client() as client:
                planned = await client.post(f"/api/exams/{self.exam_id}/papers", json=dict(count=2))
                self.assertEqual(planned.status_code, 201, planned.text)
                paper_id = planned.json()["id"]
                with Session(main.engine) as session:
                    subject_id = session.get(Exam, self.exam_id).subject_id
                    topic = session.exec(select(ProgrammingTopic).where(ProgrammingTopic.title == "Redes",
                        ProgrammingTopic.subject_id == subject_id)).one()
                    topic.summary = "Conteúdo alterado depois do plano, que não deve substituir a fonte congelada."
                    session.add(topic)
                    session.commit()
                with patch.object(main, "_get_user_ai_config", return_value=CONFIG), patch(
                        "services.exam_question_generation_service._service.generate_json_text", side_effect=provider):
                    first = await client.post(f"/api/exams/{self.exam_id}/papers/{paper_id}/advance")
                    self.assertEqual(first.json()["status"], "planned", first.text)
                    self.assertEqual(first.json()["generated_count"], 1)
                    second = await client.post(f"/api/exams/{self.exam_id}/papers/{paper_id}/advance")
                    self.assertEqual(second.json()["status"], "ready", second.text)
                    self.assertEqual(second.json()["generated_count"], 2)
                self.assertEqual({s["domain"] for s in seen_sources}, {"Redes", "Banco de dados"})
                self.assertTrue(all("Conteúdo alterado" not in s["content"] for s in seen_sources))
        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
