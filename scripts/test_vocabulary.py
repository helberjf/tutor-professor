"""The word list: counting per language, adding words, and hard words in reviews.

Everything goes through the real HTTP routes, except the two checks about when a
card comes back, which need to choose the dates.
"""
from __future__ import annotations

import asyncio
import os
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
API_DIR = REPO_ROOT / "apps" / "api"
TMP_DIR = Path(tempfile.mkdtemp(prefix="tutor-vocabulary-"))

os.environ["DATABASE_URL"] = f"sqlite:///{(TMP_DIR / 'vocabulary.sqlite').as_posix()}"
os.environ["APP_ENV"] = "test"
os.environ["SIGNUP_MODE"] = "open"
os.environ["SESSION_SECRET"] = "test-session-secret-for-vocabulary"
os.environ["TTS_PROVIDER"] = "none"
os.environ["AUDIO_CACHE_DIR"] = str(TMP_DIR / "audio")
os.environ["GEMINI_API_KEY"] = ""
os.environ["ADMIN_EMAIL"] = "vocabulary-admin@example.com"

sys.path.insert(0, str(API_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import httpx  # noqa: E402
from sqlmodel import Session, select  # noqa: E402

import main  # noqa: E402
from account_approval_support import approve_all_accounts  # noqa: E402
from models.database import ChildProfile, LessonQuestion, ReviewItem, User  # noqa: E402
from services.review_service import (  # noqa: E402
    build_mixed_review_cards,
    get_or_create_review_item,
    register_review_attempt,
)

PASSWORD = "Senha@Forte123"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


async def sign_up(client: httpx.AsyncClient, email: str, cpf: str) -> tuple[dict[str, str], int]:
    created = await client.post(
        "/api/auth/register",
        json={"first_name": "Ana", "last_name": "Teste", "email": email, "cpf": cpf, "password": PASSWORD},
    )
    require(created.status_code == 201, created.text)
    approve_all_accounts(main)
    login = await client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    require(login.status_code == 200, login.text)
    client.cookies.clear()
    with Session(main.engine) as session:
        user = session.exec(select(User).where(User.email == email)).one()
        child = session.exec(select(ChildProfile).where(ChildProfile.user_id == user.id)).first()
        require(child is not None, "the account should own a child profile")
        return {"Authorization": f"Bearer {login.json()['token']}"}, child.id or 0


async def words(client: httpx.AsyncClient, headers: dict[str, str], **params) -> dict:
    response = await client.get("/api/vocabulary", headers=headers, params=params)
    require(response.status_code == 200, response.text)
    return response.json()


async def add(client: httpx.AsyncClient, headers: dict[str, str], expected: int = 201, **body) -> dict:
    response = await client.post("/api/vocabulary", headers=headers, json=body)
    require(response.status_code == expected, f"expected {expected}: {response.status_code} {response.text}")
    return response.json()


async def test_adding_words(client: httpx.AsyncClient, headers: dict[str, str]) -> int:
    empty = await words(client, headers)
    require(empty["languages"] == [] and empty["items"] == [], f"a new list should be empty: {empty}")
    require(empty["study_language"] == "English", empty["study_language"])

    dog = await add(client, headers, word_en="  dog \n", word_pt="cachorro")
    require((dog["word_en"], dog["status"], dog["is_custom"]) == ("dog", "new", True), str(dog))
    await add(client, headers, 409, word_en="DOG", word_pt="cão")
    await add(client, headers, 422, word_en="   ", word_pt="nada")
    await add(client, headers, 422, word_en="cat", word_pt=chr(0))
    await add(client, headers, 422, word_en="nuqneH", word_pt="olá", language="Klingon")
    await add(client, headers, 422, word_en="x" * 121, word_pt="longa")

    # The same spelling is another word in another language.
    await add(client, headers, word_en="dog", word_pt="dogue", language="French", is_hard=True)
    await add(client, headers, word_en="Été", word_pt="verão", language="French")
    await add(client, headers, 409, word_en="été", word_pt="verão", language="French")
    return dog["id"]


async def test_counts_and_filters(client: httpx.AsyncClient, headers: dict[str, str], child_id: int) -> None:
    for correct in (True, True):
        with Session(main.engine) as session:
            register_review_attempt(session, child_id, "dog", "cachorro", correct)
            session.commit()
    counts = {row["language"]: row for row in (await words(client, headers))["languages"]}
    require(counts["English"]["learned"] == 0, "two right answers are not enough")

    review = await client.get("/api/review", headers=headers, params={"vocabulary_only": True})
    card = review.json()["items"][0]
    answer = {"card_type": "vocabulary", "review_item_id": card["review_item_id"]}
    done = await client.post("/api/review/attempt", headers=headers, json={**answer, "correct": True})
    require(done.status_code == 200, done.text)
    body = await words(client, headers)
    counts = {row["language"]: row for row in body["languages"]}
    require(counts["English"] == {"language": "English", "total": 1, "learned": 1, "hard": 0}, str(counts))
    require(counts["French"] == {"language": "French", "total": 2, "learned": 0, "hard": 1}, str(counts))
    require([item["word_en"] for item in body["items"]] == ["dog"], "the list shows the language studied now")
    require(body["items"][0]["status"] == "learned", str(body["items"]))

    only_counts = await words(client, headers, limit=0)
    require(only_counts["items"] == [] and only_counts["total"] == 1, str(only_counts))
    for name, expected in {"all": 2, "hard": 1, "learned": 0, "learning": 2, "custom": 2}.items():
        page = await words(client, headers, language="French", filter=name)
        require(page["total"] == expected, f"{name}: {page}")
    first = await words(client, headers, language="French", limit=1)
    require(first["has_more"] and first["total"] == 2, str(first))
    rest = await words(client, headers, language="French", limit=1, before_id=first["items"][0]["id"])
    require(not rest["has_more"] and rest["items"][0]["id"] != first["items"][0]["id"], str(rest))
    require((await words(client, headers, q="CACHO"))["total"] == 1, "search reads the translation")
    require((await words(client, headers, q="%"))["total"] == 0, "% is text, not a wildcard")

    # One mistake and the word is being learned again.
    await client.post("/api/review/attempt", headers=headers, json={**answer, "correct": False})
    require((await words(client, headers, filter="learned"))["total"] == 0, "a mistake undoes learned")


async def test_editing(
    client: httpx.AsyncClient, headers: dict[str, str], other: dict[str, str], child_id: int, word_id: int
) -> None:
    path = f"/api/vocabulary/{word_id}"
    for response in (
        await client.patch(path, headers=other, json={"is_hard": True}),
        await client.delete(path, headers=other),
    ):
        require(response.status_code == 404, f"another account reached the word: {response.status_code}")
    require((await client.get("/api/vocabulary")).status_code == 401, "the list needs a session")

    edited = await client.patch(path, headers=headers, json={"word_en": "Dog", "word_pt": "cão"})
    require(edited.status_code == 200 and edited.json()["word_pt"] == "cão", edited.text)
    cat = await add(client, headers, word_en="cat", word_pt="gato")
    taken = await client.patch(f"/api/vocabulary/{cat['id']}", headers=headers, json={"word_en": "dog"})
    require(taken.status_code == 409, taken.text)

    with Session(main.engine) as session:
        # A lesson that teaches a word the student typed keeps their translation.
        kept = get_or_create_review_item(session, child_id, "cat", "felino")
        require(kept.word_pt == "gato", kept.word_pt)
        lesson_word = get_or_create_review_item(session, child_id, "Good morning", "Bom dia")
        session.commit()
        lesson_path = f"/api/vocabulary/{lesson_word.id}"
    require((await client.patch(lesson_path, headers=headers, json={"word_pt": "Oi"})).status_code == 409, "edit")
    require((await client.delete(lesson_path, headers=headers)).status_code == 409, "delete")
    marked = await client.patch(lesson_path, headers=headers, json={"is_hard": True})
    require(marked.status_code == 200 and marked.json()["is_hard"], "lesson words can be marked")
    progress = (await client.get("/api/progress", headers=headers)).json()
    require(progress["difficult_words"][0] == "Good morning", str(progress["difficult_words"]))

    require((await client.delete(f"/api/vocabulary/{cat['id']}", headers=headers)).status_code == 204, "delete own")
    require((await words(client, headers, q="cat"))["total"] == 0, "the word should be gone")


async def test_hard_words_come_more_often(client: httpx.AsyncClient, headers: dict[str, str], child_id: int) -> None:
    now = datetime.utcnow()
    with Session(main.engine) as session:
        for item in session.exec(select(ReviewItem).where(ReviewItem.child_id == child_id)).all():
            session.delete(item)
        # A backlog that outranks any fresh word: overdue, and missed many times.
        for index in range(20):
            session.add(ReviewItem(child_id=child_id, word_en=f"late {index}", word_pt=f"atrasada {index}",
                                   error_count=5, difficulty_score=1.0, next_review=now - timedelta(days=3)))
        rested = [ReviewItem(child_id=child_id, word_en=f"rested {index}", word_pt=f"descansada {index}",
                             next_review=now + timedelta(days=5)) for index in range(6)]
        session.add_all(rested)
        session.commit()
        rested_ids = [item.id for item in rested]

    async def asked(limit: int) -> list[str]:
        response = await client.get("/api/review", headers=headers, params={"limit": limit})
        return [card.get("word_en", "") for card in response.json()["items"]]

    require(not any(word.startswith("rested") for word in await asked(8)), "nothing marked yet")
    for word_id in rested_ids:
        await client.patch(f"/api/vocabulary/{word_id}", headers=headers, json={"is_hard": True})
    queue = await asked(8)
    require(sum(word.startswith("rested") for word in queue) == 4, f"half the review is for hard words: {queue}")
    require(sum(word.startswith("late") for word in queue) == 4, f"the other words are still reviewed: {queue}")
    quick = await client.get("/api/review", headers=headers, params={"limit": 8, "vocabulary_only": True})
    require(sum(card["is_hard"] for card in quick.json()["items"]) == 4, "the quick review follows the same rule")
    session_cards = (await client.post("/api/study/session/start", headers=headers)).json()["items"]
    require(any("rested" in card["prompt"] for card in session_cards), "so does the guided session")

    # The same right answer brings a hard word back in half the time.
    waits = {}
    with Session(main.engine) as session:
        for is_hard in (False, True):
            item = ReviewItem(child_id=child_id, word_en=f"wait {is_hard}", word_pt="espera", is_hard=is_hard)
            session.add(item)
            session.flush()
            register_review_attempt(session, child_id, item.word_en, "espera", True, review_item_id=item.id)
            waits[is_hard] = (item.next_review - item.last_reviewed).total_seconds()
        session.rollback()
    require(abs(waits[True] * 2 - waits[False]) < 1, str(waits))

    # Without other cards due, hard words may fill the whole review.
    with Session(main.engine) as session:
        for item in session.exec(select(ReviewItem).where(ReviewItem.word_en.startswith("late"))).all():
            session.delete(item)
        session.flush()
        require(len(build_mixed_review_cards(session, child_id, limit=6)) == 6, "empty places are filled")
        require(session.exec(select(LessonQuestion)).first() is None, "only words take part here")
        session.rollback()


async def run() -> None:
    main.on_startup()
    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        headers, child_id = await sign_up(client, "palavras@example.com", "52998224725")
        other, _ = await sign_up(client, "outra@example.com", "39053344705")
        word_id = await test_adding_words(client, headers)
        await test_counts_and_filters(client, headers, child_id)
        await test_editing(client, headers, other, child_id, word_id)
        await test_hard_words_come_more_often(client, headers, child_id)
    print("vocabulary: all checks passed")


if __name__ == "__main__":
    asyncio.run(run())
