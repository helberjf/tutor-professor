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
from datetime import date, datetime, timedelta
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
from sqlmodel import Session as DbSession  # noqa: E402

import main  # noqa: E402
from routers import coding as coding_routes  # noqa: E402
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
        # A goal in parts, from before the app counted topics, reads as topics.
        for parts, topics in ((3, 1), (5, 1), (10, 2), (12, 3), (30, 6)):
            goal = (await client.put("/api/study/motivation/goal", headers=headers, json={"daily_reading_goal": parts})).json()
            require(
                (goal["daily_reading_goal"], goal["daily_reading_goal_unit"]) == (topics, "topics"),
                f"{parts} parts should read as {topics} topics: {goal}",
            )
        await client.put("/api/study/motivation/goal", headers=headers, json={"daily_reading_goal": 3})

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
            state["reading_parts_today"] == 2 + coding_routes.MAX_READING_PARTS_PER_SAVE,
            f"jump not capped: {state['reading_parts_today']}",
        )
        require(not state["goal_met_today"], "turning pages is not finishing a topic")
        require(state["studied_today"] and state["study_streak_count"] == 1, f"reading must keep the streak: {state}")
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

        # Topic mode counts distinct completed topics, never page turns.
        response = await client.put('/api/study/motivation/goal', headers=headers,
            json={'daily_reading_goal': 2, 'daily_reading_goal_unit': 'topics'})
        require(response.status_code == 200, response.text)
        require(response.json().get('daily_reading_goal_unit') == 'topics', 'topic goal unit must be saved')
        require(response.json().get('topics_completed_today') == 0, 'parts are not completed topics')
        require(not response.json()['goal_met_today'], 'page turns must not satisfy a topic goal')
        await client.put(f'/api/coding/topics/{topic_ids[1]}', headers=headers, json={'status': 'studied'})
        await client.put(f'/api/coding/topics/{topic_ids[1]}', headers=headers, json={'status': 'mastered'})
        state = (await client.get('/api/study/motivation', headers=headers)).json()
        require(state['topics_completed_today'] == 1 and not state['goal_met_today'], 'one topic must count once')
        await client.put(f'/api/coding/topics/{topic_ids[1]}', headers=headers, json={'status': 'not_started'})
        await client.put(f'/api/coding/topics/{topic_ids[1]}', headers=headers, json={'status': 'studied'})
        state = (await client.get('/api/study/motivation', headers=headers)).json()
        require(state['topics_completed_today'] == 1, 'resetting status must not duplicate the same topic today')
        await client.put(f'/api/coding/topics/{topic_ids[2]}', headers=headers, json={'status': 'studied'})
        state = (await client.get('/api/study/motivation', headers=headers)).json()
        require(state['topics_completed_today'] == 2 and state['goal_met_today'], 'two different topics meet the goal')
        invalid = await client.put('/api/study/motivation/goal', headers=headers,
            json={'daily_reading_goal': 2, 'daily_reading_goal_unit': 'invalid'})
        require(invalid.status_code == 422, 'unknown units must be rejected')
        # Revisions count on a new day without resetting a topic's status.
        with DbSession(main.engine) as db:
            for record in db.exec(main.select(main.DailyActivity)).all():
                record.activity_date = TODAY - timedelta(days=1)
                db.add(record)
            db.commit()
        state = (await client.get('/api/study/motivation', headers=headers)).json()
        require(state['topics_completed_today'] == 0, 'daily topics reset on a new day')
        for tid in topic_ids[1:3]:
            for _ in range(2):
                completed = await client.put(f'/api/coding/topics/{tid}', headers=headers,
                    json={'reading_completed': True, 'reading_progress': {'step_index': 4, 'favorites': []}})
                require(completed.status_code == 200, completed.text)
        state = (await client.get('/api/study/motivation', headers=headers)).json()
        require(state['topics_completed_today'] == 2 and state['goal_met_today'], 'revisions count once per topic and day')

        # Activity metadata is free-form; unrelated/malformed notes cannot break goals.
        with DbSession(main.engine) as db:
            child_id = db.exec(main.select(main.ChildProfile)).first().id
            note = main.DailyActivity(child_id=child_id, activity_date=TODAY,
                activity_type="note", activity_title="Metadata test",
                result_details={"subject_id": subject["id"], "topic_id": [], "status": [], "previous_status": "not_started"})
            db.add(note)
            db.commit()
        state = (await client.get('/api/study/motivation', headers=headers)).json()
        require(state['topics_completed_today'] == 2, 'unrelated activity metadata must not count as a topic')

        # A finished language lesson is a topic too, once per lesson and day.
        with DbSession(main.engine) as db:
            for lesson_id in (901, 901, 902):
                db.add(main.DailyActivity(child_id=child_id, activity_date=TODAY, activity_type="lesson",
                    activity_title="Lesson", activity_id=lesson_id))
            db.commit()
        state = (await client.get('/api/study/motivation', headers=headers)).json()
        require(state['topics_completed_today'] == 4, f"lessons must count once each: {state['topics_completed_today']}")
        with DbSession(main.engine) as db:
            for record in db.exec(main.select(main.DailyActivity).where(main.DailyActivity.activity_type == "lesson")).all():
                db.delete(record)
            db.commit()

        # Restore the exam fixture and a goal saved in parts.
        for tid in topic_ids[1:3]:
            await client.put(f'/api/coding/topics/{tid}', headers=headers, json={'status': 'not_started'})
        legacy = await client.put('/api/study/motivation/goal', headers=headers, json={'daily_reading_goal': 3})
        require(legacy.json()['daily_reading_goal_unit'] == 'topics', 'the goal is always told in topics')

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
        # The home lists first what was studied last.
        used = await client.post(f"/api/coding/subjects/{subject['id']}/use", headers=headers)
        require(used.status_code == 200, used.text)
        listed = (await client.get("/api/study/motivation", headers=headers)).json()["subjects"][0]
        require(listed["last_used_at"] == used.json()["last_used_at"], f"last use missing: {listed}")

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

        await focus_sessions(client, headers)
        await readiness(client, headers, subject["id"], topic_ids)

    streak_freeze()
    print("Study motivation checks passed.")


def streak_freeze() -> None:
    """One missed day a week is bridged; two in a row, or two in a week, end it."""

    monday = date(2026, 11, 30)  # a Monday
    day = lambda offset: monday + timedelta(days=offset)  # noqa: E731

    # Mon, Tue, (Wed missed), Thu: Wednesday is frozen, the streak is 3.
    streak = main.walk_study_streak({day(0), day(1), day(3)}, day(3))
    require(streak.days == 3 and streak.frozen_days == [day(2)], f"one gap is bridged: {streak}")

    # Two missed days in a row end it.
    streak = main.walk_study_streak({day(0), day(3)}, day(3))
    require(streak.days == 1 and streak.frozen_days == [], f"two in a row break it: {streak}")

    # A second gap in the same week ends it at the second gap.
    streak = main.walk_study_streak({day(0), day(2), day(4)}, day(4))
    require(streak.days == 2 and streak.frozen_days == [day(3)], f"second gap in a week: {streak}")

    # Gaps in different weeks are both bridged (Sun of last week, Wed of this).
    streak = main.walk_study_streak({day(-2), day(0), day(1), day(3)}, day(3))
    require(streak.days == 4 and len(streak.frozen_days) == 2, f"one per week: {streak}")

    # Today unstudied is not a miss; yesterday missed is frozen while today lasts.
    alive = main.active_study_streak({day(0), day(1)}, day(3))
    require(alive.days == 2 and alive.frozen_days == [day(2)], f"yesterday is forgiven: {alive}")
    dead = main.active_study_streak({day(0), day(2)}, day(4))
    require(dead.days == 0, f"a second miss this week ends it: {dead}")
    gone = main.active_study_streak({day(0)}, day(3))
    require(gone.days == 0, f"two missed days end it: {gone}")


async def focus_sessions(client, headers) -> None:
    created = await client.post(
        "/api/study/focus-sessions", headers=headers, json={"goal": "  Terminar IAM  ", "planned_seconds": 1500}
    )
    require(created.status_code == 201, f"creating a focus session failed: {created.text}")
    focus = created.json()
    require(focus["goal"] == "Terminar IAM" and focus["ended_at"] is None, f"{focus}")

    before = (await client.get("/api/study/motivation", headers=headers)).json()
    updated = await client.put(
        f"/api/study/focus-sessions/{focus['id']}",
        headers=headers,
        json={"leave_count": 3, "away_seconds": 90, "thoughts": ["responder e-mail", "  "]},
    )
    require(updated.json()["thoughts"] == ["responder e-mail"], f"blank thoughts are dropped: {updated.text}")
    too_long = await client.put(
        f"/api/study/focus-sessions/{focus['id']}", headers=headers, json={"thoughts": ["x" * 301]}
    )
    require(too_long.status_code == 422, "an overlong thought is rejected")
    ended = await client.put(
        f"/api/study/focus-sessions/{focus['id']}", headers=headers, json={"outcome": "done", "ended": True}
    )
    require(ended.json()["ended_at"] and ended.json()["outcome"] == "done", f"{ended.text}")
    # Ending twice does not log the pomodoro twice.
    await client.put(f"/api/study/focus-sessions/{focus['id']}", headers=headers, json={"ended": True})

    after = (await client.get("/api/study/motivation", headers=headers)).json()
    week = after["this_week"]
    require(week["focus_sessions"] == 1 and week["focus_goals_met"] == 1 and week["focus_leaves"] == 3, f"{week}")
    require(
        week["activities"] == before["this_week"]["activities"] + 1,
        f"a finished focus pomodoro is one study event: {before['this_week']} -> {week}",
    )
    require(after["last_week"]["focus_sessions"] == 0, f"{after['last_week']}")
    require(after["freeze_available_this_week"], "nothing was frozen this week")

    listed = (await client.get("/api/study/focus-sessions", headers=headers)).json()
    require([item["id"] for item in listed] == [focus["id"]], f"{listed}")
    missing = await client.put("/api/study/focus-sessions/999999", headers=headers, json={"ended": True})
    require(missing.status_code == 404, "another learner's session is not reachable")


async def readiness(client, headers, subject_id: int, topic_ids: list[int]) -> None:
    # No exam date and no mock exam: the subject is not assessed.
    state = (await client.get("/api/study/motivation", headers=headers)).json()
    require(state["readiness"] == [], f"no exam, no readiness: {state['readiness']}")

    await client.put(
        f"/api/study/subjects/{subject_id}/exam-date",
        headers=headers,
        json={"exam_date": (TODAY + timedelta(days=30)).isoformat()},
    )
    with DbSession(main.engine) as db:
        child_id = db.get(main.ProgrammingSubject, subject_id).child_id
        # Lambda: 1 of 4 right, the weakest; DynamoDB: 4 of 5.
        for topic_id, attempts, correct in ((topic_ids[1], 4, 1), (topic_ids[2], 5, 4)):
            db.add(main.ProgrammingQuestion(
                topic_id=topic_id, subject_id=subject_id, child_id=child_id, question="Q?",
                question_key=f"k{topic_id}", options=["a", "b"], correct_option="a", explanation="e",
                attempt_count=attempts, correct_count=correct, error_count=attempts - correct,
            ))
        exam = main.Exam(child_id=child_id, subject_id=subject_id, code="DVA-C02", name="Simulado DVA", passing_percent=72)
        db.add(exam)
        db.commit()
        db.refresh(exam)
        db.add(main.ExamAttempt(
            exam_id=exam.id, child_id=child_id, status="finished", finished_at=datetime.utcnow(),
            question_count=10, correct_count=6, score_percent=60, passed=False,
            domain_breakdown={"Security": {"total": 4, "correct": 1}, "Development": {"total": 6, "correct": 5}},
        ))
        db.commit()

    state = (await client.get("/api/study/motivation", headers=headers)).json()
    require(len(state["readiness"]) == 1, f"{state['readiness']}")
    ready = state["readiness"][0]
    require(ready["coverage_percent"] == 25, f"1 of 4 topics studied: {ready}")
    require(ready["practice_answers"] == 9 and ready["practice_accuracy_percent"] == 56, f"{ready}")
    require(ready["last_exam_score"] == 60 and ready["passing_percent"] == 72 and ready["exam_attempts"] == 1, f"{ready}")
    require([domain["name"] for domain in ready["domains"]] == ["Security", "Development"], "weakest domain first")
    require(ready["next_topics"][0]["topic_id"] == topic_ids[1], f"weakest topic first: {ready['next_topics']}")
    require(topic_ids[0] not in [topic["topic_id"] for topic in ready["next_topics"]], "a studied topic is not next")
    # 0.5*60/72 + 0.3*56/72 + 0.2*0.25 = 0.4167 + 0.2333 + 0.05 = 0.70
    require(ready["score"] == 70, f"blended score: {ready['score']}")


if __name__ == "__main__":
    asyncio.run(run())
