"""Run the real API with guards installed BEFORE loading application modules."""
import os
from pathlib import Path
import shutil
import socket
import sys
import threading

from safety import validate_database, validate_workspace

root = validate_workspace(os.environ["E2E_WORKSPACE"], os.environ["E2E_RUN_ID"])
validate_database(os.environ["DATABASE_URL"], str(root), os.environ["E2E_RUN_ID"])
if os.environ.get("APP_ENV") != "test":
    raise RuntimeError("E2E: APP_ENV=test obrigatório.")


internal = threading.local()
original_socketpair = socket.socketpair


def internal_socketpair(*args, **kwargs):
    # asyncio on Windows creates a private loopback wake-up pipe on a random port.
    internal.socketpair = True
    try:
        return original_socketpair(*args, **kwargs)
    finally:
        internal.socketpair = False


socket.socketpair = internal_socketpair


def audit(event, args):
    if event in {"socket.connect", "socket.getaddrinfo"}:
        address = args[1] if event == "socket.connect" else (args[0], args[1])
        if isinstance(address, tuple):
            host, port = address[:2]
            if host not in {"127.0.0.1", "localhost", "::1"} or (
                    int(port) not in {3100, 8100} and not getattr(internal, "socketpair", False)):
                raise PermissionError("E2E: rede externa recusada pela API de teste.")
    if event == "sqlite3.connect":
        database = Path(os.fsdecode(args[0])).resolve()
        if database != root / "e2e.sqlite":
            raise PermissionError("E2E: acesso a outro banco SQLite recusado.")


sys.addaudithook(audit)
import dotenv  # noqa: E402
dotenv.load_dotenv = lambda *args, **kwargs: False
api_dir = Path(__file__).resolve().parents[2] / "apps" / "api"
sys.path.insert(0, str(api_dir))
import main  # noqa: E402
from seed import seed  # noqa: E402
from datetime import date, datetime, timedelta
from typing import Literal
from fastapi import Header, HTTPException
from pydantic import BaseModel
from sqlmodel import Session
from models.database import User, UserAISettings, ChildProfile

# The admin editor writes files: even those writes belong to this disposable run.
shutil.copytree(api_dir / "content", root / "content")
main.ADMIN_LEARN_DIR = root / "content" / "admin-learn"
try:
    main.on_startup()
except Exception as error:
    # Only synthetic configuration exists in this process; reveal chained cause
    # for harness diagnostics when the production bootstrap redacts its message.
    cause = error.__context__
    if cause is not None:
        print(f"E2E bootstrap cause: {type(cause).__name__}: {cause}", file=sys.stderr)
    raise
seed(main)

# ── A deterministic AI provider ───────────────────────────────────────────────
# Opt-in per account: everybody else keeps running without an AI key, and no
# request leaves the process. Only the provider's HTTP call is replaced, so the
# real balance check, metering, validation and storage still run.
import itertools  # noqa: E402
import json  # noqa: E402
import time  # noqa: E402
import deps  # noqa: E402

AI_CALLS: dict[str, int] = {}
AI_FAILS: set[str] = set()
ai_serial = itertools.count(1)
original_global_config = deps._get_global_ai_config


def synthetic_key(user_id: int) -> str:
    return f"synthetic-ai-{user_id}"


def global_config(record=None):
    key = synthetic_key(record.user_id) if record is not None else ""
    if key not in AI_CALLS:
        return original_global_config(record)
    return deps.AIProviderConfig(provider="gemini", api_key=key, model="synthetic")


def synthetic_provider(_service, *, config, **_kwargs) -> str:
    AI_CALLS[config.api_key] += 1
    # Long enough for a second tab to arrive while this one is still waiting.
    time.sleep(2)
    if config.api_key in AI_FAILS:
        raise RuntimeError("Falha sintética do provedor de IA.")
    return json.dumps({"questions": [
        {"question": f"Pergunta sintética {next(ai_serial)}: qual frase está correta?",
         "options": ["I am here.", "I is here.", "I are here.", "I be here."],
         "correct_option": "I am here.", "explanation": "O sujeito I usa am."}
        for _ in range(5)
    ]})


deps._get_global_ai_config = global_config
main.PhraseGenerationService._generate_gemini_json_text = synthetic_provider


class FixtureOptions(BaseModel):
    status: Literal["approved", "pending", "rejected"] = "approved"
    onboarding_completed: bool = True
    seed_exam: bool = False
    seed_grammar: bool = False
    seed_discipline: bool = False
    seed_mistakes: bool = False
    old_terms: bool = False
    # Balance on the synthetic provider; None leaves the account without AI.
    ai_credits: int | None = None
    ai_fails: bool = False
    completed_lessons: int = 0


@main.app.post("/__e2e__/fixtures", include_in_schema=False)
def fixture(options: FixtureOptions, x_e2e_run: str = Header(default="")):
    # This endpoint exists ONLY in this wrapper, bound to loopback, after the
    # disposable database guard. Tests seed prerequisites, then use real routes.
    if x_e2e_run != os.environ["E2E_RUN_ID"]:
        raise HTTPException(status_code=403, detail="E2E run mismatch")
    validate_database(main.DATABASE_URL, str(root), x_e2e_run)
    import secrets
    from fastapi import Response
    identity = secrets.token_hex(8)
    with Session(main.engine) as session:
        user = User(first_name="Pessoa", last_name="E2E", email=f"{identity}@e2e.invalid",
                    cpf_hash=f"synthetic:{identity}", password_hash=main.hash_password("E2e!Synthetic123"),
                    status=options.status, email_verified_at=datetime.utcnow(),
                    onboarding_completed_at=datetime.utcnow() if options.onboarding_completed else None,
                    terms_accepted_at=datetime.utcnow(),
                    terms_version="2026-01-01" if options.old_terms else main.TERMS_VERSION)
        session.add(user)
        session.flush()
        child = ChildProfile(name=f"Estudante {identity}", user_id=user.id, age_group="18+",
                             birth_date=date(2000, 1, 1), auto_audio=False)
        session.add(child)
        session.commit()
        session.refresh(child)
        if options.seed_grammar:
            from sqlmodel import select
            from models.database import Lesson, StudyQuestion
            lesson = session.exec(select(Lesson)).first()
            for prompt, choices, correct, explanation in [
                ("Complete: I ___ a student.", ["am", "is", "are", "be"], "am", "O sujeito I usa am no presente do verbo to be."),
                ("Complete: She ___ apples.", ["likes", "like", "liking", "liked"], "likes", "No presente simples, she pede o verbo com s."),
            ]:
                session.add(StudyQuestion(child_id=child.id, area="english", subject_name="Inglês - Gramática",
                    topic_key=f"grammar:{lesson.id}", topic_title=f"Gramática: {lesson.title}", question=prompt,
                    question_key=main.programming_question_key(prompt), options=choices,
                    correct_option=correct, explanation=explanation))
            session.commit()
        if options.seed_discipline:
            from models.database import ProgrammingQuestion, ProgrammingSubject, ProgrammingTopic, StudyDiscipline
            discipline = StudyDiscipline(child_id=child.id, name=f"Botânica {identity}", icon_emoji="🌿")
            session.add(discipline)
            session.flush()
            subject = ProgrammingSubject(child_id=child.id, discipline_id=discipline.id, track="general", name="Folhas")
            session.add(subject)
            session.flush()
            quiz = {"question": "O que a folha faz?", "options": ["Fotossíntese", "Som", "Vento", "Fogo"],
                    "correct_option": "Fotossíntese", "explanation": "A folha usa a luz."}
            topic = ProgrammingTopic(subject_id=subject.id, title="Partes da folha", notes="Minha anotação", ai_content={
                "title": "Partes da folha",
                "sections": [{"title": f"Parte {i}", "body": "Limbo e pecíolo.", "code_example": ""} for i in range(3)],
                "quiz": [{"id": i + 1, **quiz} for i in range(5)],
                "flashcards": [{"front": f"Parte {i}?", "back": "Limbo", "code_example": ""} for i in range(5)]})
            session.add(topic)
            session.flush()
            session.add(ProgrammingQuestion(topic_id=topic.id, subject_id=subject.id, child_id=child.id,
                                            question_key="folha", **quiz))
            session.commit()
        if options.seed_mistakes:
            from models.database import ProgrammingSubject, ProgrammingTopic, ProgrammingQuestion
            subject = ProgrammingSubject(child_id=child.id, name="AWS E2E")
            session.add(subject)
            session.flush()
            for index, (title, correct, previous, errors) in enumerate([
                ("Filas", "SQS", "Lambda", 1),
                ("Funções", "Lambda", "S3", 3),
                ("Objetos", "S3", "S3", 2),
                ("Eventos", "EventBridge", None, 0),
            ]):
                topic = ProgrammingTopic(subject_id=subject.id, title=title, order_index=index)
                session.add(topic)
                session.flush()
                hits = int(previous == correct)
                session.add(ProgrammingQuestion(
                    child_id=child.id, subject_id=subject.id, topic_id=topic.id,
                    question=f"Serviço para {title}?", question_key=f"service-{index}",
                    options=["SQS", "S3", "Lambda", "EventBridge"], correct_option=correct,
                    explanation=f"Use {correct}.", attempt_count=errors + hits, error_count=errors,
                    correct_count=hits, last_selected_option=previous,
                    next_review=datetime.utcnow() - timedelta(days=1) if index == 0 else None,
                ))
            session.commit()
        if options.seed_exam:
            from models.database import Exam, ExamQuestion
            exam = Exam(child_id=child.id, code="E2E", name="Saudações E2E", question_count=2,
                        duration_minutes=5, passing_percent=50)
            session.add(exam)
            session.flush()
            for index, english, correct in [(0, "Good morning", "Bom dia"), (1, "Thank you", "Obrigado")]:
                session.add(ExamQuestion(exam_id=exam.id, domain="Geral", question=f"Traduza: {english}",
                                        question_key=f"synthetic-{index}", options=["Bom dia", "Obrigado", "Até mais", "Por favor"],
                                        correct_options=[correct], explanation=f"{english} significa {correct}."))
            session.commit()
        if options.ai_credits is not None:
            user.ai_credits = options.ai_credits
            user.ai_daily_credit_limit = options.ai_credits
            user.ai_credits_reset_date = main.activity_today()
            session.add(user)
            session.add(UserAISettings(user_id=user.id, provider="gemini", model="synthetic",
                                       api_key_encrypted="", use_global_key=True))
            session.commit()
            AI_CALLS[synthetic_key(user.id)] = 0
            if options.ai_fails:
                AI_FAILS.add(synthetic_key(user.id))
        if options.completed_lessons:
            from models.database import ChildLessonProgress, Lesson, LessonItem
            for number in range(options.completed_lessons):
                lesson = Lesson(title=f"Concluída {number}", theme="Teste", objective="Teste", content={},
                                child_id=child.id, level=1, target_language="English")
                session.add(lesson)
                session.flush()
                session.add(ChildLessonProgress(child_id=child.id, lesson_id=lesson.id, is_completed=True))
                for word in ("one", "two"):
                    session.add(LessonItem(lesson_id=lesson.id, word_en=word, word_pt=word,
                                           example_sentence_en=word, example_sentence_pt=word))
            session.commit()
        response = Response()
        token = main.create_parent_session(response=response, session=session, user_id=user.id)
        return {"id": user.id, "email": user.email, "password": "E2e!Synthetic123",
                "child_id": child.id, "child_name": child.name, "token": token}


@main.app.get("/__e2e__/ai-calls/{user_id}", include_in_schema=False)
def ai_calls(user_id: int):
    return {"calls": AI_CALLS.get(synthetic_key(user_id), 0)}


@main.app.get("/__e2e__/ready", include_in_schema=False)
def ready():
    return {"service": "tutor-e2e", "run_id": os.environ["E2E_RUN_ID"],
            "database": "disposable-sqlite", "external_network": "blocked"}


@main.app.post("/__e2e__/shutdown", include_in_schema=False, status_code=202)
def shutdown(x_e2e_run: str = Header(default="")):
    validate_workspace(str(root), x_e2e_run)
    (root / ".shutdown").write_text(x_e2e_run, encoding="utf8")
    return {"stopping": True}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(main.app, host="127.0.0.1", port=8100, lifespan="off", log_level="warning")
