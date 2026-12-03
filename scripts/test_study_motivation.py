"""Exam countdown, daily reading goal and heatmap, through real HTTP requests.

Pins what the motivation panel promises: paging back and forth does not count
the same parts twice, crossing the goal keeps the streak alive, and the exam
countdown asks for the honest pace (remaining topics over remaining days).
"""

from __future__ import annotations

import asyncio
import os
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
API_DIR = REPO_ROOT / "apps" / "api"
TMP_DIR = Path(tempfile.mkdtemp(prefix="tutor-motivation-"))

os.environ["DATABASE_URL"] = f"sqlite:///{(TMP_DIR / 'test.sqlite').as_posix()}"
os.environ["APP_ENV"] = "test"
os.environ["SESSION_SECRET"] = "test-session-secret-for-motivation"
os.environ["TTS_PROVIDER"] = "none"
os.environ["AUDIO_CACHE_DIR"] = str(TMP_DIR / "audio")
os.environ["GEMINI_API_KEY"] = ""

sys.path.insert(0, str(API_DIR))

import httpx  # noqa: E402

import main  # noqa: E402
from account_approval_support import approve_all_accounts, enable_all_modules  # noqa: E402

VALID_CPF = "52998224725"
TODAY = main.activity_today()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


async def auth_headers(client: httpx.AsyncClient) -> dict[str, str]:
    await client.post(
        "/api/auth/register",
        json={
            "first_name": "Teste",
            "last_name": "Motivacao",
            "email": "motivacao@example.com",
            "cpf": VALID_CPF,
            "password": "Senha@Forte123",
        },
    )
    approve_all_accounts(main)
    enable_all_modules(main)
    login = await client.post(
        "/api/auth/login",
        json={"email": "motivacao@example.com", "password": "Senha@Forte123"},
    )
    require(login.status_code == 200, f"login failed: {login.text}")
    return {"Authorization": f"Bearer {login.json()['token']}"}


async def read_to(client, headers, topic_id: int, step: int) -> None:
    response = await client.put(
        f"/api/coding/topics/{topic_id}",
        headers=headers,
        json={"reading_progress": {"step_index": step, "favorites": []}},
    )
    require(response.status_code == 200, f"saving reading progress failed: {response.text}")


async def run() -> None:
    main.on_startup()
    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        headers = await auth_headers(client)

        empty = (await client.get("/api/study/motivation", headers=headers)).json()
        require(empty["daily_reading_goal"] is None, "no goal is set by default")
        require(empty["reading_parts_today"] == 0 and empty["heatmap"] == [], f"fresh account: {empty}")
        require(not empty["studied_today"] and empty["study_streak_count"] == 0, f"fresh streak: {empty}")

        subject = (await client.post("/api/coding/subjects", headers=headers, json={"name": "DVA-C02"})).json()
        topic_ids = []
        for title in ("IAM", "Lambda", "DynamoDB", "SQS"):
            created = await client.post(
                f"/api/coding/subjects/{subject['id']}/topics", headers=headers, json={"title": title}
            )
            require(created.status_code == 201, f"creating a topic failed: {created.text}")
            topic_ids.append(created.json()["id"])

        bad_goal = await client.put("/api/study/motivation/goal", headers=headers, json={"daily_reading_goal": 0})
        require(bad_goal.status_code == 422, "a goal of zero parts is rejected")
        goal = await client.put("/api/study/motivation/goal", headers=headers, json={"daily_reading_goal": 3})
        require(goal.json()["daily_reading_goal"] == 3, f"goal not saved: {goal.text}")

        # Two parts forward, back one, forward again: only the new part counts.
        await read_to(client, headers, topic_ids[0], 2)
        await read_to(client, headers, topic_ids[0], 1)
        await read_to(client, headers, topic_ids[0], 2)
        state = (await client.get("/api/study/motivation", headers=headers)).json()
        require(state["reading_parts_today"] == 2, f"rereading counted twice: {state['reading_parts_today']}")
        require(not state["goal_met_today"] and not state["studied_today"], f"goal met too early: {state}")

        # A jump across a long lesson is capped instead of counted in full.
        await read_to(client, headers, topic_ids[1], 40)
        state = (await client.get("/api/study/motivation", headers=headers)).json()
        require(
            state["reading_parts_today"] == 2 + main.MAX_READING_PARTS_PER_SAVE,
            f"jump not capped: {state['reading_parts_today']}",
        )
        require(state["goal_met_today"], "the goal is met once the parts reach it")
        require(state["studied_today"] and state["study_streak_count"] == 1, f"goal must keep the streak: {state}")
        today_cell = [day for day in state["heatmap"] if day["date"] == TODAY.isoformat()]
        require(
            today_cell and today_cell[0]["activities"] == 1 and today_cell[0]["reading_parts"] == 12,
            f"heatmap today: {today_cell}",
        )

        # Reading past the goal again today does not log a second goal event.
        await read_to(client, headers, topic_ids[2], 3)
        state = (await client.get("/api/study/motivation", headers=headers)).json()
        today_cell = [day for day in state["heatmap"] if day["date"] == TODAY.isoformat()][0]
        require(today_cell["activities"] == 1, f"goal logged twice: {today_cell}")

        # Exam countdown: 1 of 4 topics studied, 3 left over 2 days -> 2 per day.
        await client.put(f"/api/coding/topics/{topic_ids[0]}", headers=headers, json={"status": "studied"})
        exam_day = TODAY + timedelta(days=2)
        dated = await client.put(
            f"/api/study/subjects/{subject['id']}/exam-date",
            headers=headers,
            json={"exam_date": exam_day.isoformat()},
        )
        require(dated.status_code == 200, f"setting the exam date failed: {dated.text}")
        exams = dated.json()["exams"]
        require(len(exams) == 1, f"one exam expected: {exams}")
        exam = exams[0]
        require(exam["days_left"] == 2 and exam["topics_total"] == 4 and exam["topics_done"] == 1, f"{exam}")
        require(exam["topics_per_day"] == 2, f"pace must round up: {exam}")
        require(dated.json()["subjects"][0]["exam_date"] == exam_day.isoformat(), "subject keeps the date")

        # A past exam leaves the countdown; clearing the date removes it too.
        past = await client.put(
            f"/api/study/subjects/{subject['id']}/exam-date",
            headers=headers,
            json={"exam_date": (TODAY - timedelta(days=1)).isoformat()},
        )
        require(past.json()["exams"] == [], "a past exam is not counted down")
        cleared = await client.put(
            f"/api/study/subjects/{subject['id']}/exam-date", headers=headers, json={"exam_date": None}
        )
        require(cleared.json()["subjects"][0]["exam_date"] is None, "the date can be cleared")

        missing = await client.put(
            "/api/study/subjects/999999/exam-date", headers=headers, json={"exam_date": None}
        )
        require(missing.status_code == 404, "another subject cannot be dated")

    print("Study motivation checks passed.")


if __name__ == "__main__":
    asyncio.run(run())
