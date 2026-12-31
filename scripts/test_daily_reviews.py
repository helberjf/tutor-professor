"""Run the real API against the disposable study-session database."""
import asyncio
from datetime import datetime, timedelta

from test_study_session_flow import auth_headers, child_id_of_account, main, httpx, Session
from models.database import (
    ChildProfile, Exam, ExamAttempt, ExamAttemptAnswer, ExamQuestion, StudyQuestion, ReviewItem,
)
from services.daily_reviews import daily_reviews
from services.study_queue_service import count_pending_questions, count_unmastered_questions, select_pending_questions
from services.review_schedule import schedule_answer


async def run():
    main.on_startup()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="http://testserver") as client:
        headers = await auth_headers(client)
        cid = child_id_of_account()
        url = "/api/study/daily-reviews?practice=true"
        now = datetime.utcnow()
        choices = ["Lambda", "SQS", "ECS", "Kinesis"]
        with Session(main.engine) as db:
            q = StudyQuestion(child_id=cid, area="english", question="Queue?", topic_key="aws",
                              topic_title="Queue", question_key="aws", subject_name="AWS",
                              correct_option="SQS", options=choices, explanation="Messages")
            db.add(q)
            exam = Exam(name="DVA", code="DVA", child_id=cid, question_count=1)
            db.add(exam)
            db.flush()
            eq = ExamQuestion(exam_id=exam.id, question="Select two", question_key="two",
                              domain="Messages", options=choices, correct_options=["SQS", "Kinesis"],
                              response_type="multiple", explanation="Messages", next_review=now)
            attempt = ExamAttempt(exam_id=exam.id, child_id=cid, question_count=1)
            db.add_all([eq, attempt])
            db.flush()
            db.add(ExamAttemptAnswer(attempt_id=attempt.id, exam_question_id=eq.id, order_index=0,
                                     selected_options=["SQS", "ECS"], correct=False, answered_at=now))
            qid, eid, aid = q.id, eq.id, attempt.id
            db.commit()

        assert (await client.get(url, headers=headers)).json()["cards"] == []
        payload = dict(exam_question_id=eid, selected_options=["Kinesis", "SQS"])
        assert (await client.post("/api/exams/review", headers=headers, json=payload)).status_code == 404
        for _ in range(2):
            response = await client.post(f"/api/exams/attempts/{aid}/finish", headers=headers)
            assert response.status_code == 200, response.text
            assert response.json()["attempt"]["score_percent"] == 0
        for right in (1, 2):
            result = await client.post(f"/api/study/questions/{qid}/attempt", headers=headers,
                                       json={"selected_option": "SQS"})
            assert result.status_code == 200 and result.json()["next_review"].endswith("Z"), result.text
            with Session(main.engine) as db:
                q = db.get(StudyQuestion, qid)
                # Scheduled for later, but one right answer is not mastery: the topic
                # still has this question and must not ask the AI for another batch.
                assert not count_pending_questions(db, cid)
                topic = (q.area, q.subject_name, q.topic_key)
                assert count_unmastered_questions(db, cid, topic=topic) == 2 - right
        with Session(main.engine) as db:
            q = db.get(StudyQuestion, qid)
            assert not count_pending_questions(db, cid)
            assert select_pending_questions([q], now=q.next_review) == [q]
            assert count_pending_questions(db, cid, now=q.next_review) == 1
            eq = db.get(ExamQuestion, eid)
            assert eq.review_state["reps"] == 1
            eq.next_review = now - timedelta(days=2)
            q.next_review = now + timedelta(days=7)
            db.commit()
        data = (await client.get(url, headers=headers)).json()
        assert data["overdue"] == 1 and data["available"] == 1, data
        assert len(data["forecast"]) == 7 and data["forecast"][-1]["count"] == 1
        assert len(data["retention"]) == 2 and len(data["hardest"]) == 2
        assert data["cards"][0]["choose"] == 2 and "correct" not in data["cards"][0]
        response = await client.post("/api/exams/review", headers=headers, json=payload)
        assert response.status_code == 200, response.text
        assert (await client.post("/api/exams/review", headers=headers, json=payload)).status_code == 409
        assert (await client.get(url, headers=headers)).json()["available"] == 0
        with Session(main.engine) as db:
            assert db.get(ExamAttempt, aid).score_percent == 0
            assert db.get(ExamQuestion, eid).review_state["reps"] == 2
            child = db.get(ChildProfile, cid)
            fixed = now.replace(hour=15, minute=0, second=0, microsecond=0)
            for minutes in (-10, 60, 8 * 1440):
                item = ReviewItem(child_id=cid, word_en="word", word_pt="palavra", attempt_count=1)
                schedule_answer(item, True, fixed + timedelta(minutes=minutes - 10))
                db.add(item)
            db.flush()
            stats = daily_reviews(db, child, dict(coding=False, diverse=False, exams=False), now=fixed)
            assert stats["today"] == stats["later"] == 1, stats
            assert stats["available"] == 1
    print("Daily review API, exam isolation, FSRS and queue checks passed")


if __name__ == "__main__":
    asyncio.run(run())
