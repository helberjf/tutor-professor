"""Offline worker integration. No external Redis, AI, SMTP or Supabase calls."""
import asyncio
from datetime import datetime, timedelta
import os
from unittest.mock import patch

os.environ.update(JOBS_ENABLED="false", JOB_RUNNER_SECRET="test-" + "x" * 40,
                  EMAIL_PROVIDER="console", AI_ENCRYPTION_KEY="isolated-test-key",
                  PARENT_COOKIE_SECURE="false", PARENT_COOKIE_SAMESITE="lax")
import test_study_session_flow as fx
import httpx
from sqlmodel import Session, select
from models.database import User, WorkItem, UserSession, StudyDay
from services import jobs, redis_store, dashboard_cache
from services.rate_limit import RateLimitRule, RedisWindowRateLimiter, SlidingWindowRateLimiter
from services.tts_service import TTSService

main = fx.main
worker = "/api/internal/jobs/run"
secret = {"Authorization": "Bearer " + os.environ["JOB_RUNNER_SECRET"]}


async def run():
    main.on_startup()
    lesson_id = fx.seed_lesson("Test")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="http://testserver") as client:
        headers = await fx.auth_headers(client)
        assert (await client.post(worker, headers=secret)).status_code == 404
        os.environ["JOBS_ENABLED"] = "true"
        assert (await client.post(worker, headers=headers)).status_code == 404
        cid = fx.child_id_of_account()
        with Session(main.engine) as db:
            user = db.exec(select(User).where(User.email == fx.EMAIL)).one()
            uid = user.id
            sid = db.exec(select(UserSession.id).where(UserSession.user_id == uid)).first()
            main.send_password_reset_email(user, db)
            mail = db.exec(select(WorkItem)).one()
            assert mail.lane == "critical" and "token=" not in mail.payload
            assert fx.EMAIL not in mail.payload
        with patch.object(main.email_service, "send", return_value=True) as send:
            assert (await client.post(worker, headers=secret)).json()["state"] == "done"
            assert send.call_count == 1 and "token=" in send.call_args.args[0].body
        assert (await client.post(worker, headers=secret)).json()["state"] == "idle"

        period = {"start": "2026-03-01", "end": "2026-03-07"}
        with patch("routers.study_log.run_report", return_value={"title": "Weekly"}) as report:
            url = "/api/study-log/analyses?background=1"
            submitted = await client.post(url, headers=headers, json=period)
            assert submitted.status_code == 202, submitted.text
            assert (await client.post(url, headers=headers, json=period)).json() == submitted.json()
            path = "/api/jobs/" + submitted.json()["task_id"]
            assert not report.called
            assert (await client.post(worker, headers=secret)).json()["state"] == "done"
            assert report.call_count == 1
            assert (await client.get(path, headers=headers)).json()["result"] == {"title": "Weekly"}

        body = dict(area="english", subject_name=main.ENGLISH_QUESTION_SUBJECT,
                    topic_key=f"grammar:{lesson_id}", topic_title="Grammar", threshold=5)
        with patch.object(main, "_prefetch_study_questions_job") as generate:
            for _ in range(2):
                result = await client.post("/api/study/questions/prefetch", json=body, headers=headers)
                assert result.json()["scheduled"], result.text
            assert not generate.called
            assert (await client.post(worker, headers=secret)).json()["state"] == "done"
            assert generate.call_count == 1
            assert (await client.post(worker, headers=secret)).json()["state"] == "idle"

        with Session(main.engine) as db:
            task = jobs.enqueue(db, "exam", uid, cid, dict(session_id=sid, module="exams", exam_id=1, paper_id=2))
            db.commit()
        path = "/api/jobs/" + task
        assert (await client.get(path, headers={**headers, "x-child-id":"99999"})).status_code == 404
        assert (await client.get(path, headers=headers)).json()["state"] == "pending"
        with patch("routers.exams.run_exam_batch") as step:
            from types import SimpleNamespace
            step.return_value = SimpleNamespace(status="planned", generated_count=5)
            assert (await client.post(worker, headers=secret)).json()["state"] == "pending"
            assert (await client.get(path, headers=headers)).json()["result"]["generated_count"] == 5
            assert (await client.post(path+"/stop", headers=headers)).json()["state"] == "cancelled"
            assert (await client.post(worker, headers=secret)).json()["state"] == "idle"

        with Session(main.engine) as db:
            task = jobs.enqueue(db, "objective", uid, cid, dict(session_id=sid))
            db.commit()
        first = jobs.claim(main.engine)
        assert first.id == task and not jobs.claim(main.engine)
        with Session(main.engine) as db:
            row = db.get(WorkItem, task)
            row.available_at = datetime.utcnow() - timedelta(seconds=1)
            db.add(row)
            db.commit()
        second = jobs.claim(main.engine)
        assert jobs.finish(main.engine, first) == "stale"
        assert jobs.finish(main.engine, second, code=503, retry=True) == "pending"
        assert jobs.claim(main.engine) is None
        for _ in range(2):
            with Session(main.engine) as db:
                row = db.get(WorkItem, task)
                row.available_at = datetime.utcnow()
                db.add(row)
                db.commit()
            state = jobs.finish(main.engine, jobs.claim(main.engine), code=503, retry=True)
        assert state == "dead"
        assert (await client.get("/api/jobs/" + task, headers=headers)).status_code == 503

        cache = {}
        def fake(command, key, *args):
            if command == "GET":
                return cache.get(key)
            assert command == "SET"
            cache[key] = args[0]
            return "OK"
        with patch.object(redis_store, "configured", return_value=True), patch.object(redis_store, "command", fake):
            endpoint = "/api/study/dashboard"
            one = await client.get(endpoint, headers=headers)
            assert one.status_code == 200, one.text
            assert len(cache) > 0
            assert (await client.get(endpoint, headers=headers)).json() == one.json()
            with Session(main.engine) as db:
                db.add(StudyDay(child_id=cid, study_date=main.activity_today(), studied_text="Novo"))
                db.commit()
            assert dashboard_cache._version(cid) in cache
            assert (await client.get(endpoint, headers=headers)).json() != one.json()
        with patch.object(redis_store, "configured", return_value=True), patch.object(
            redis_store, "command", side_effect=redis_store.Unavailable
        ):
            assert (await client.get(endpoint, headers=headers)).status_code == 200
            limiter = RedisWindowRateLimiter(SlidingWindowRateLimiter())
            rule = RateLimitRule("test", 1, 60)
            assert limiter.check(rule, "test").allowed
            assert not limiter.check(rule, "test").allowed
        with patch.object(redis_store, "command", return_value=[1, 2]):
            assert not limiter.check(rule, "test", now=61).allowed

        speech = TTSService(cache_dir=fx.TMP_DIR/"voice")
        with patch.object(speech, "_request_audio", return_value=b"voice") as speak:
            paths = await asyncio.gather(*(speech.generate_speech("Hi") for _ in range(6)))
            assert len(set(paths)) == 1 and paths[0] and speak.call_count == 1
        assert not speech._inflight
    print("PASS durable queue, worker, encrypted email, job access, cancellation, retry, cache, audio")


if __name__ == "__main__":
    asyncio.run(run())
