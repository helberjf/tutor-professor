"""Content written once is copied by the next account, and nothing personal is ever shared."""
from __future__ import annotations

import asyncio
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
TMP = Path(tempfile.mkdtemp(prefix="tutor-shared-collection-"))
os.environ.update({
    "DATABASE_URL": f"sqlite:///{(TMP / 'shared.sqlite').as_posix()}", "APP_ENV": "test", "SIGNUP_MODE": "open",
    "SESSION_SECRET": "test-session-secret-for-shared-collection", "TTS_PROVIDER": "none",
    "AUDIO_CACHE_DIR": str(TMP / "audio"), "GEMINI_API_KEY": "", "ADMIN_EMAIL": "shared-admin@example.com",
})
sys.path.insert(0, str(ROOT / "apps" / "api"))
sys.path.insert(0, str(ROOT / "scripts"))

import httpx  # noqa: E402
from sqlmodel import Session, select  # noqa: E402

import main  # noqa: E402
import routers.coding as coding  # noqa: E402
from account_approval_support import approve_all_accounts, enable_all_modules  # noqa: E402
from models.database import (  # noqa: E402
    CodingReviewItem, ProgrammingQuestion, ProgrammingTopic, SharedCourse, SharedLesson,
)
from publish_shared_courses import publish  # noqa: E402
from schemas.schemas import TopicAIContentSchema  # noqa: E402
from services.phrase_generator_service import AIProviderConfig  # noqa: E402

PASSWORD = "Senha@Forte123"
calls: list[str] = []
config: AIProviderConfig | None = AIProviderConfig("gemini", "key", "model")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def question(text: str) -> dict:
    return {"question": text, "options": ["certa opção", "outra opção", "mais uma opção", "última opção"],
            "correct_option": "certa opção", "explanation": "Porque sim."}


def fake_lesson(**kwargs):
    calls.append("lesson")
    number = len(calls)
    title = kwargs["topic_title"] or f"Aula inventada {number}"
    return TopicAIContentSchema.model_validate({
        "title": title,
        "sections": [{"title": f"Parte {i}", "body": f"Texto {number}.{i}", "code_example": "x = 1"} for i in range(3)],
        "quiz": [{"id": i + 1, **question(f"{title}: pergunta {number}.{i}?")} for i in range(5)],
        "flashcards": [{"front": f"{title} frente {number}.{i}?", "back": "verso", "code_example": "x = 1"} for i in range(5)],
    })


def fake_outline(**kwargs):
    calls.append("outline")
    return [f"Aula {i}" for i in range(1, kwargs["count"] + 1)]


def fake_questions(**kwargs):
    calls.append("questions")
    return [question(f"Extra {len(calls)}.{i}?") for i in range(5)]


def fake_cards(**kwargs):
    calls.append("cards")
    return [{"front": f"Cartão extra {len(calls)}.{i}?", "back": "x = 1", "code_example": "x = 1"} for i in range(5)]


async def account(client, email: str, cpf: str) -> dict[str, str]:
    created = await client.post("/api/auth/register", json={
        "first_name": "Conta", "last_name": "Teste", "email": email, "cpf": cpf, "password": PASSWORD})
    require(created.status_code == 201, created.text)
    approve_all_accounts(main)
    enable_all_modules(main)
    login = await client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    return {"Authorization": f"Bearer {login.json()['token']}"}


async def run() -> None:
    global config
    main.on_startup()
    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        ana = await account(client, "ana@example.com", "52998224725")
        client.cookies.clear()
        bia = await account(client, "bia@example.com", "39053344705")
        client.cookies.clear()

        async def send(who, path, body=None, expect=(200, 201), method="POST"):
            client.cookies.clear()
            answer = await client.request(method, path, headers=who, json=body)
            require(answer.status_code in expect, f"{path}: {answer.status_code} {answer.text}")
            return answer.json() if answer.content else None

        async def subject(who, discipline: str, name: str, **extra) -> dict:
            existing = await send(who, "/api/general/disciplines", method="GET")
            row = next((d for d in existing if d["name"] == discipline), None)
            row = row or await send(who, "/api/general/disciplines", {"name": discipline})
            return await send(who, f"/api/general/subjects?discipline_id={row['id']}", {"name": name, **extra})

        # The first account pays for the plan, a lesson, extra questions and cards.
        first = await subject(ana, "Direito", "Penal")
        planned = await send(ana, f"/api/general/subjects/{first['id']}/topics/generate-outline", {"count": 4})
        lesson = await send(ana, f"/api/general/topics/{planned[0]['id']}/generate", {})
        await send(ana, f"/api/general/topics/{planned[0]['id']}/questions/generate", {})
        with Session(main.engine) as session:
            stored = session.exec(select(SharedLesson)).one()
            require(len(stored.questions) in (5, 10), f"pool has {len(stored.questions)} questions")
            pool = len(stored.questions)
        require(calls == ["outline", "lesson", "questions"], str(calls))

        # The second writes the names another way, has no AI at all, and gets the same course.
        config = None
        calls.clear()
        second = await subject(bia, "direito", "  PENAL ")
        copied = await send(bia, f"/api/general/subjects/{second['id']}/topics/generate-outline", {"count": 4})
        require([t["title"] for t in copied] == [t["title"] for t in planned], "the plan must be reused")
        require(copied[0]["ai_content"] == lesson["ai_content"], "the lesson must be reused")
        require(copied[0]["flashcard_count"] == 5 and copied[1]["ai_content"] is None, "only written lessons are filled")
        questions = await send(bia, f"/api/general/topics/{copied[0]['id']}/questions", method="GET")
        require(len(questions) == pool and all(q["attempt_count"] == 0 for q in questions), "questions come without answers")
        require(not calls, "reuse must not call the AI")
        # What is missing still needs the AI, and says so.
        await send(bia, f"/api/general/topics/{copied[1]['id']}/generate", {}, expect=(422,))

        # Copies are independent.
        await send(bia, f"/api/general/topics/{copied[0]['id']}", {"ai_content": {"sections": [
            {"title": "Minha", "body": "Texto particular da Bia"}]}}, method="PUT")
        kept = await send(ana, f"/api/general/subjects/{first['id']}/topics", method="GET")
        require(kept[0]["ai_content"] == lesson["ai_content"], "editing a copy must not touch the original")

        # Extra questions written for the shared text are served to whoever lacks them.
        config = AIProviderConfig("gemini", "key", "model")
        await send(ana, f"/api/general/topics/{planned[0]['id']}/flashcards/generate", {})
        await send(ana, f"/api/general/topics/{planned[0]['id']}/generate", {})
        require(calls == ["cards", "lesson"], f"'generate again' must write a new lesson: {calls}")
        with Session(main.engine) as session:
            stored = session.exec(select(SharedLesson)).one()
            require(stored.ai_content == lesson["ai_content"], "a rewrite must not replace the shared lesson")
            require(len(stored.flashcards) == 10, "extra cards join the shared lesson")
            require("particular" not in str(stored.model_dump()), "edited text must stay private")

        # Nothing written from personal instructions, private titles or an unknown AI address is stored.
        def total() -> tuple[int, int]:
            with Session(main.engine) as session:
                return len(session.exec(select(SharedLesson)).all()), len(session.exec(select(SharedCourse)).all())

        before = total()
        personal = await subject(ana, "Direito", "Civil", context="Sou a Ana e reprovei na OAB")
        await send(ana, f"/api/general/subjects/{personal['id']}/topics/generate-outline", {"count": 3})
        await send(ana, f"/api/general/subjects/{personal['id']}/topics", {"title": "Contratos", "generate_ai": True})
        plain = await subject(ana, "Direito", "Tributário")
        await send(ana, f"/api/general/subjects/{plain['id']}/topics",
                   {"title": "ICMS", "generate_ai": True, "context": "caso da minha empresa"})
        await send(ana, f"/api/general/subjects/{plain['id']}/topics", {"title": "ISS", "generate_ai": True})
        config = AIProviderConfig("openai", "key", "model", base_url="https://ai.example.com/v1")
        other = await subject(ana, "Direito", "Eleitoral")
        await send(ana, f"/api/general/subjects/{other['id']}/topics", {"title": "Partidos", "generate_ai": True})
        require(total() == before, f"personal content reached the collection: {before} -> {total()}")

        # "Next lesson" follows the same course for everybody.
        config = AIProviderConfig("gemini", "key", "model")
        mine = await subject(ana, "História", "Brasil")
        one = await send(ana, f"/api/general/subjects/{mine['id']}/topics/generate")
        theirs = await subject(bia, "História", "Brasil")
        calls.clear()
        two = await send(bia, f"/api/general/subjects/{theirs['id']}/topics/generate")
        require(two["title"] == one["title"] and not calls, "the next lesson must be reused")

        # Publishing: listed for all, without notes; planned courses are never listed.
        await send(ana, f"/api/general/topics/{one['id']}", {"notes": "anotação secreta"}, method="PUT")
        require(await send(bia, "/api/general/shared-courses", method="GET") == [], "unpublished names must not be listed")
        with Session(main.engine) as session:
            publish(session, email="ana@example.com", child_name=None, discipline="História", subject=None)
            session.commit()
            require("secreta" not in str([row.model_dump() for row in session.exec(select(SharedLesson)).all()]),
                    "notes must not be published")
        client.cookies.clear()
        cleo = await account(client, "cleo@example.com", "11144477735")
        config = None
        calls.clear()
        offers = await send(cleo, "/api/general/shared-courses", method="GET")
        require([(o["subject_name"], o["topic_count"], o["added"]) for o in offers] == [("Brasil", 1, False)], str(offers))
        require(await send(cleo, "/api/coding/shared-courses", method="GET") == [], "programming has its own shelf")
        used = await send(cleo, f"/api/general/shared-courses/{offers[0]['id']}/use")
        require(used["topic_count"] == 1 and used["due_review_count"] == 5, str(used))
        await send(cleo, f"/api/general/shared-courses/{offers[0]['id']}/use", expect=(409,))
        require((await send(cleo, "/api/general/shared-courses", method="GET"))[0]["added"], "added must be marked")
        await send(cleo, "/api/general/shared-courses/9999/use", expect=(404,))
        with Session(main.engine) as session:
            hidden = session.exec(select(SharedCourse).where(SharedCourse.listed.is_(False))).first()
        await send(cleo, f"/api/general/shared-courses/{hidden.id}/use", expect=(404,))

        # Creating by hand a subject that is published brings the lessons along.
        client.cookies.clear()
        davi = await account(client, "davi@example.com", "15350946056")
        disciplines = await send(davi, "/api/general/disciplines", {"name": "historia"})
        hint = await send(davi, f"/api/general/subjects/suggest?discipline_id={disciplines['id']}")
        require(hint["name"] == "Brasil" and not calls, "a ready subject is suggested without AI")
        ready = await subject(davi, "historia", "brasil")
        require(ready["topic_count"] == 1, "a published subject arrives with its lessons")
        with Session(main.engine) as session:
            topic = session.exec(select(ProgrammingTopic).where(ProgrammingTopic.subject_id == ready["id"])).one()
            rows = session.exec(select(ProgrammingQuestion).where(ProgrammingQuestion.topic_id == topic.id)).all()
            require(len(rows) == 5 and {row.child_id for row in rows} == {ready["child_id"]}, "copies belong to the student")
            require(len(session.exec(select(CodingReviewItem).where(
                CodingReviewItem.child_id == ready["child_id"])).all()) == 5, "cards enter the review queue")
        answer = await client.get("/api/general/shared-courses")
        require(answer.status_code == 401, "the collection needs a session")


if __name__ == "__main__":
    with patch.object(coding, "_get_user_ai_config", lambda *_: config), \
            patch.object(coding, "generate_topic_ai_content", fake_lesson), \
            patch.object(coding, "suggest_course_outline", fake_outline), \
            patch.object(coding, "generate_additional_topic_questions", fake_questions), \
            patch.object(coding, "generate_additional_topic_flashcards", fake_cards):
        asyncio.run(run())
    print("PASS shared collection")
