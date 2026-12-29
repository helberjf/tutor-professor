"""Only what an adult chose to publish is public, reports work, and nothing personal leaks."""
from __future__ import annotations

import asyncio
import os
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TMP = Path(tempfile.mkdtemp(prefix="tutor-public-disciplines-"))
os.environ.update({
    "DATABASE_URL": f"sqlite:///{(TMP / 'public.sqlite').as_posix()}", "APP_ENV": "test", "SIGNUP_MODE": "open",
    "SESSION_SECRET": "test-session-secret-for-public-disciplines", "TTS_PROVIDER": "none",
    "AUDIO_CACHE_DIR": str(TMP / "audio"), "GEMINI_API_KEY": "", "ADMIN_EMAIL": "admin@example.com",
})
os.environ.pop("TERMS_VERSION", None)
sys.path.insert(0, str(ROOT / "apps" / "api"))
sys.path.insert(0, str(ROOT / "scripts"))

import httpx  # noqa: E402
from sqlmodel import Session, select  # noqa: E402

import main  # noqa: E402
import models.database as m  # noqa: E402
from account_approval_support import approve_all_accounts, enable_all_modules  # noqa: E402

PASSWORD = "Senha@Forte123"
CPFS = ["52998224725", "11144477735", "39053344705", "15350946056", "98765432100"]
REPO = "/api/general/repository"


def require(condition: bool, message: object) -> None:
    if not condition:
        raise AssertionError(message)


async def account(client, number: int, email: str) -> dict[str, str]:
    created = await client.post("/api/auth/register", json={
        "first_name": "Marina", "last_name": f"Sobrenome{'abcde'[number]}", "email": email, "cpf": CPFS[number],
        "password": PASSWORD})
    require(created.status_code == 201, created.text)
    approve_all_accounts(main)
    enable_all_modules(main)
    login = await client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    return {"Authorization": f"Bearer {login.json()['token']}"}


def lesson(session: Session, subject: m.ProgrammingSubject, title: str, body: str = "Texto da aula.") -> None:
    def quiz(i: int) -> dict:
        return {"question": f"{title}: pergunta {i}?", "options": ["um", "dois", "três", "quatro"],
                "correct_option": "um", "explanation": "Porque sim."}
    topic = m.ProgrammingTopic(subject_id=subject.id, title=title, notes="ANOTAÇÃO SECRETA", ai_content={
        "title": title, "sections": [{"title": f"Parte {i}", "body": body, "code_example": ""} for i in range(3)],
        "quiz": [{"id": i + 1, **quiz(i)} for i in range(5)],
        "flashcards": [{"front": f"{title} {i}?", "back": "v", "code_example": ""} for i in range(5)]})
    session.add(topic)
    session.flush()
    session.add(m.ProgrammingQuestion(topic_id=topic.id, subject_id=subject.id, child_id=subject.child_id,
                                      question_key=title, attempt_count=7, **quiz(0)))
    session.add_all([
        m.ProgrammingFlashcard(topic_id=topic.id, subject_id=subject.id, child_id=subject.child_id, front="Ok?", back="v"),
        m.ProgrammingFlashcard(topic_id=topic.id, subject_id=subject.id, child_id=subject.child_id,
                               front="Meu contato?", back="marina@gmail.com")])


async def run() -> None:
    main.on_startup()
    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        author, reader, third, fourth = [await account(client, i, f"conta{i}@example.com") for i in range(4)]
        admin = await account(client, 4, "admin@example.com")

        async def names(headers, q="") -> list[str]:
            answer = (await client.get(REPO, headers=headers, params={"q": q})).json()
            return [item["name"] for item in answer["items"]]

        async def create(name: str, **extra):
            return await client.post("/api/general/disciplines", headers=author, json={"name": name, **extra})

        # Private unless the student says otherwise.
        quiet = await create("Direito calado")
        require(quiet.status_code == 201 and quiet.json()["is_public"] is False, quiet.text)
        named = await create("Resumos de Marina Sobrenomea", is_public=True)
        require(named.status_code == 422, named.text)
        surname = await create("Sobrenomea elétricos", is_public=True)
        require(surname.status_code == 201, "a surname alone is an ordinary word")
        spoken = (await create("História do Brasil", is_public=True, description="Do início ao fim")).json()
        require(spoken["is_public"] is True, spoken)

        with Session(main.engine) as session:
            child_id = session.get(m.StudyDiscipline, spoken["id"]).child_id
            for discipline_id, name, context in (
                    (spoken["id"], "Colônia", None), (spoken["id"], "Império", "minha escola é a X"),
                    (quiet.json()["id"], "Penal", None)):
                subject = m.ProgrammingSubject(child_id=child_id, discipline_id=discipline_id, track="general",
                                               name=name, context=context)
                session.add(subject)
                session.flush()
                lesson(session, subject, f"{name} 1")
                if name == "Colônia":
                    lesson(session, subject, "Colônia 2", "Fale comigo: (32) 99999-1234")
                    colony = subject.id
            session.commit()

        require(await names(reader) == ["História do Brasil"], await names(reader))
        require(await names(reader, "historia") == ["História do Brasil"], "search ignores accents")
        require(await names(reader, "colonia") == ["História do Brasil"], "search looks at subjects")
        require(await names(reader, "penal") == [], "private disciplines are never found")
        require(await names(author) == [], "nobody is offered their own")
        outline = (await client.get(f"{REPO}/{spoken['id']}", headers=reader)).json()
        require([(s["name"], [x["title"] for x in s["lessons"]]) for s in outline] == [("Colônia", ["Colônia 1"])], outline)
        seen = (await client.put(f"/api/general/disciplines/{spoken['id']}/visibility", headers=author,
                                 json={"is_public": True})).json()
        require(seen["withheld_lessons"] == 2, seen)
        stranger = await client.put(f"/api/general/disciplines/{spoken['id']}/visibility", headers=reader,
                                    json={"is_public": False})
        require(stranger.status_code == 404, "only the author decides")

        # Taking it gives the reader rows of their own, without notes, scores or contacts.
        use = f"{REPO}/{spoken['id']}/subjects/{colony}/use"
        taken = await client.post(use, headers=reader)
        require(taken.status_code == 201, taken.text)
        require((await client.post(use, headers=reader)).status_code == 409, "never twice")
        require((await client.post(use, headers=author)).status_code == 409, "it is already the author's")
        with Session(main.engine) as session:
            topics = session.exec(select(m.ProgrammingTopic).where(
                m.ProgrammingTopic.subject_id == taken.json()["id"])).all()
            require([(t.title, t.notes) for t in topics] == [("Colônia 1", None)], topics)
            rows = session.exec(select(m.ProgrammingQuestion).where(
                m.ProgrammingQuestion.subject_id == taken.json()["id"])).all()
            require(len(rows) == 1 and rows[0].attempt_count == 0, "scores stay with the author")
            cards = session.exec(select(m.ProgrammingFlashcard.front).where(
                m.ProgrammingFlashcard.subject_id == taken.json()["id"])).all()
            require(cards == ["Ok?"], cards)

        # Renaming cannot smuggle a name into a public discipline.
        renamed = await client.put(f"/api/general/disciplines/{spoken['id']}", headers=author,
                                   json={"description": "chame no marina@gmail.com"})
        require(renamed.status_code == 422, renamed.text)

        # A minor neither publishes nor browses, even when the profile changes later.
        def born(user_number: int, day: date | None) -> None:
            with Session(main.engine) as session:
                user = session.exec(select(m.User).where(m.User.email == f"conta{user_number}@example.com")).one()
                child = session.exec(select(m.ChildProfile).where(m.ChildProfile.user_id == user.id)).one()
                child.birth_date = day
                session.add(child)
                session.commit()

        young = date(date.today().year - 10, 1, 1)
        born(0, young)
        require(await names(reader) == [], "a minor's discipline leaves the repository")
        require((await client.post(use, headers=third)).status_code == 404, "and cannot be taken")
        require((await create("Outra", is_public=True)).status_code == 403, "nor published")
        require((await create("Só minha")).status_code == 201, "but may be created")
        born(0, None)
        born(2, young)
        minor = (await client.get(REPO, headers=third)).json()
        require(minor == {"can_browse": False, "can_publish": False, "items": [], "page": 1, "total": 0,
                          "total_pages": 1}, minor)
        require((await client.post(use, headers=third)).status_code == 403, "a minor cannot take it")
        born(2, None)

        # Reports: one per account; three hide it; the administrator decides.
        async def report(headers, kind="discipline", target=spoken["id"], reason="wrong"):
            return await client.post(f"{REPO}/reports", headers=headers, json={
                "kind": kind, "target_id": target, "reason": reason, "details": "Data errada."})

        require((await report(reader)).status_code == 202 and (await report(reader)).status_code == 202, "report")
        require((await report(reader, target=quiet.json()["id"])).status_code == 404, "private content is not confirmed")
        require((await report(reader, reason="porque sim")).status_code == 422, "known reasons only")
        require((await client.get("/api/admin/reports", headers=reader)).status_code == 403, "admin only")
        open_reports = (await client.get("/api/admin/reports", headers=admin)).json()
        require(len(open_reports) == 1 and not open_reports[0]["hidden"], open_reports)
        require("reporter_user_id" not in open_reports[0], "the author of a report is not exposed")
        require(await names(third) == ["História do Brasil"], "one report does not hide")
        await report(third)
        await report(fourth)
        require(await names(third) == [], "three accounts hide it until review")
        row = (await client.get("/api/admin/reports", headers=admin)).json()[0]
        content = (await client.get(f"/api/admin/reports/{row['id']}/content", headers=admin)).json()
        require("Texto da aula." in content[0]["lessons"][0]["text"], content)

        async def resolve(action: str) -> None:
            answer = await client.post(f"/api/admin/reports/{row['id']}/resolve", headers=admin, json={"action": action})
            require(answer.status_code == 204, answer.text)

        await resolve("keep")
        require(await names(third) == ["História do Brasil"], "the administrator may put it back")
        require((await client.get("/api/admin/reports", headers=admin)).json() == [], "and settles every report")
        await resolve("remove")
        require(await names(third) == [], "or take it down")
        again = await client.put(f"/api/general/disciplines/{spoken['id']}/visibility", headers=author,
                                 json={"is_public": True})
        require(again.status_code == 409, "the author cannot undo moderation")
        mine = (await client.get("/api/general/disciplines", headers=author)).json()
        require(any(item["is_blocked"] for item in mine), "and is told about it")
        await resolve("keep")

        with Session(main.engine) as session:
            course = m.SharedCourse(course_key="k", track="general", listed=True, discipline_name="D", subject_name="S")
            session.add(course)
            session.commit()
            course_id = course.id
        require((await report(reader, "course", course_id)).status_code == 202, "ready subjects can be reported")
        row = (await client.get("/api/admin/reports", headers=admin)).json()[0]
        await resolve("remove")
        with Session(main.engine) as session:
            require(session.get(m.SharedCourse, course_id).listed is False, "and taken down")

        # Private again: gone at once, while the reader's copy stays.
        await client.put(f"/api/general/disciplines/{spoken['id']}/visibility", headers=author, json={"is_public": False})
        require(await names(third) == [], "private again")
        kept = (await client.get("/api/general/disciplines", headers=reader)).json()
        require([item["name"] for item in kept] == ["História do Brasil"] and not kept[0]["is_public"], kept)

        # Pages of ten, in alphabetical order whatever the accents and the order of publishing.
        with Session(main.engine) as session:
            for name in ["Zoologia", "Ética", *(f"Matéria {letter}" for letter in "JIHGFEDCBA")]:
                discipline = m.StudyDiscipline(child_id=child_id, name=name)
                session.add(discipline)
                session.flush()
                session.add(m.DisciplinePublication(discipline_id=discipline.id, terms_version="x"))
                subject = m.ProgrammingSubject(child_id=child_id, discipline_id=discipline.id, track="general", name="Base")
                session.add(subject)
                session.flush()
                lesson(session, subject, f"{name} 1")
            session.commit()

        async def page(number: int, q: str = "") -> dict:
            return (await client.get(REPO, headers=third, params={"page": number, "q": q})).json()

        first, second = await page(1), await page(2)
        require([item["name"] for item in first["items"]] == ["Ética", *(f"Matéria {letter}" for letter in "ABCDEFGHI")], first)
        require([item["name"] for item in second["items"]] == ["Matéria J", "Zoologia"], second)
        require((first["total"], first["total_pages"], second["page"]) == (12, 2, 2), first)
        require((await page(99))["page"] == 2 and (await page(0))["page"] == 1, "pages out of range are clamped")
        require((await page(1, "zoo"))["total_pages"] == 1, "a search has its own pages")

        # New terms: told once, recorded when accepted.
        with Session(main.engine) as session:
            user = session.exec(select(m.User).where(m.User.email == "conta1@example.com")).one()
            user.terms_version = "2026-12-24"
            session.add(user)
            session.commit()
        require((await client.get("/api/auth/me", headers=reader)).json()["terms_outdated"] is True, "terms changed")
        require((await client.post("/api/account/terms", headers=reader)).status_code == 204, "accept")
        require((await client.get("/api/auth/me", headers=reader)).json()["terms_outdated"] is False, "recorded")

        # Deleting a published discipline, and an account with one, leaves nothing behind.
        await client.put(f"/api/general/disciplines/{spoken['id']}/visibility", headers=author, json={"is_public": True})
        exported = await client.get("/api/account/export", headers=reader)
        require(exported.status_code != 200 or "content_reports" in exported.text, "the export lists reports")
        gone = await client.delete(f"/api/general/disciplines/{spoken['id']}", headers=author)
        require(gone.status_code == 204, gone.text)
        await create("Pública", is_public=True)
        for headers in (author, reader):
            removed = await client.post("/api/account/delete", headers=headers, json={"password": PASSWORD, "confirm": "APAGAR"})
            require(removed.status_code == 200, removed.text)
        with Session(main.engine) as session:
            require(not session.exec(select(m.DisciplinePublication)).all(), "no publication outlives the account")


if __name__ == "__main__":
    asyncio.run(run())
    print("PASS public disciplines")
