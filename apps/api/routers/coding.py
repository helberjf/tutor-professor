"""Programming and general-curriculum study: /api/coding.

Subjects, topics, reading, questions, flashcards, review, decks and LeetCode
methods. Extracted from main.py unchanged; shared helpers come from deps.py and
learning.py, never from main, so there is no import cycle.
"""

import json
import re
from datetime import datetime
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import ValidationError
from sqlalchemy import case, func
from sqlalchemy.exc import IntegrityError
from sqlmodel import select, Session

from deps import (
    _generation_lock,
    _get_user_ai_config,
    activity_today,
    CONTENT_DIR,
    get_requested_child,
    get_session,
    require_parent_session,
    to_nonnegative_int,
)
from learning import (
    _DEFAULT_CODING_SUBJECTS,
    _delete_study_log_entry,
    _delete_subject_tree,
    _QUESTION_OPTION_LABEL_ONLY_RE,
    _source_log_entry,
    add_daily_activity,
    GENERAL_CURRICULUM_PREFIX,
    get_study_day_record,
    subject_track,
    sync_study_log_activity,
)
from services.review_schedule import schedule_answer, utc_due
from models.database import (
    ChildProfile,
    CodingDay,
    CodingDeckConfig,
    CodingReviewItem,
    LeetCodeMethod,
    ProgrammingFlashcard,
    ProgrammingQuestion,
    ProgrammingSubject,
    ProgrammingTopic,
    SharedCourse,
    StudyDay,
    StudyDiscipline,
    StudyLogEntry,
)
from schemas.schemas import (
    CodingReviewAttemptSchema,
    CodingReviewResultSchema,
    CodingReviewSessionSchema,
    CreateDeckCardSchema,
    CreateProgrammingFlashcardSchema,
    CreateProgrammingSubjectSchema,
    CreateProgrammingTopicSchema,
    DeckAttemptResultSchema,
    DeckAttemptSchema,
    DeckCardSchema,
    DeckConfigSchema,
    DeckOverviewSchema,
    DeckStatsSchema,
    DeckStudyCardSchema,
    DeckStudySessionSchema,
    DeepenCodingReadingRequestSchema,
    DeepenCodingReadingResponseSchema,
    GenerateAdditionalFlashcardsSchema,
    GenerateCourseOutlineSchema,
    GenerateLeetCodeMethodRequestSchema,
    GenerateProgrammingQuestionsSchema,
    GenerateProgrammingTopicContentSchema,
    LeetCodeMethodSchema,
    PendingSummaryTopicSchema,
    ProgrammingFlashcardSchema,
    ProgrammingQuestionAttemptResultSchema,
    ProgrammingQuestionAttemptSchema,
    ProgrammingQuestionSchema,
    ProgrammingSubjectPageSchema,
    ProgrammingSubjectSchema,
    ProgrammingTopicSchema,
    SharedCourseSchema,
    SubjectSummaryResponseSchema,
    SuggestedSubjectSchema,
    SuggestSubjectRequestSchema,
    TopicAIContentSchema,
    TopicReadingProgressSchema,
    TopicSummarySchema,
    UpdateDeckConfigSchema,
    UpdateProgrammingFlashcardSchema,
    UpdateProgrammingSubjectSchema,
    UpdateProgrammingTopicSchema,
    UpdateTopicSummarySchema,
)
from services import demo_account, fsrs_service, shared_collection_service as shared, study_log_service
from services.ai_flashcard_service import sanitize_context
from services.coding_service import (
    apply_deck_attempt,
    build_coding_review_cards,
    build_deck_queue,
    build_summary_digest,
    build_topic_history_context,
    compute_deck_stats,
    count_due_coding_items,
    deepen_coding_reading_step,
    GENERAL_TRACK,
    generate_additional_topic_flashcards,
    generate_additional_topic_questions,
    generate_leetcode_method,
    generate_topic_ai_content,
    get_or_create_deck_config,
    join_topic_summaries,
    preview_for_item,
    programming_question_key,
    PROGRAMMING_TRACK,
    register_coding_review_attempt,
    reset_daily_counters,
    seed_coding_review_item,
    subject_topics_with_lessons,
    suggest_course_outline,
    suggest_next_subject,
    summarize_topic_essentials,
    VALID_TOPIC_STATUSES,
    validate_additional_topic_flashcards,
    validate_initial_topic_content,
    validate_programming_question_batch,
)

router = APIRouter(prefix="/api/coding", tags=["coding"])


# The topic statuses worth a line in the day's log, and how to say them. Going
# back to "not_started" is a correction, not study, so it is absent here.
TOPIC_STATUS_PROGRESS_LABELS = {
    "studied": "Tópico estudado",
    "mastered": "Tópico dominado",
}


def review_rating_score(rating: str | None = None, correct: bool | None = None) -> float:
    if rating == "knew":
        return 100.0
    if rating == "partial":
        return 50.0
    if rating == "unknown":
        return 0.0
    if correct is not None:
        return 100.0 if correct else 0.0
    return 0.0


def deck_rating_score(rating: str) -> float:
    return {
        "again": 0.0,
        "hard": 50.0,
        "good": 80.0,
        "easy": 100.0,
    }.get(rating, 0.0)


# One "Próximo" press moves one part; a debounced save can carry a few. A jump
# across the whole lesson from the parts list is not reading, so it is capped.
MAX_READING_PARTS_PER_SAVE = 10


def record_reading_parts(
    session: Session,
    *,
    child: ChildProfile,
    subject: ProgrammingSubject,
    parts: int,
) -> None:
    """Count lesson parts read for the first time today towards the daily goal.

    Crossing the goal writes one study event, so a day spent only reading keeps
    the streak, the heatmap and the objectives moving like any other study.
    """

    parts = min(parts, MAX_READING_PARTS_PER_SAVE)
    if parts <= 0:
        return
    child_id = child.id or 0
    today = activity_today()
    now = datetime.utcnow()
    day = get_study_day_record(session=session, child_id=child_id, target_date=today)
    if day is None:
        day = StudyDay(child_id=child_id, study_date=today, created_at=now, updated_at=now)
    before = day.reading_parts or 0
    day.reading_parts = before + parts
    day.updated_at = now
    session.add(day)

    goal = child.daily_reading_goal
    if child.daily_reading_goal_unit != "topics" and goal and before < goal <= day.reading_parts:
        add_daily_activity(
            session,
            child_id=child_id,
            activity_type=curriculum_activity_type(subject, "coding_topic"),
            activity_title=f"Leitura do dia: {goal} partes",
            result_details={
                "reading_goal": goal,
                "subject_id": subject.id,
                "subject_name": subject.name,
            },
        )


def _curriculum_discipline_label(session: Session, child: ChildProfile, subject: ProgrammingSubject) -> str:
    """The discipline a curriculum subject sits in, named the way the log names it."""

    if subject_track(subject) == GENERAL_TRACK:
        discipline = session.get(StudyDiscipline, subject.discipline_id) if subject.discipline_id else None
        if discipline is not None and discipline.child_id == child.id:
            return study_log_service.clean_label(discipline.name, study_log_service.MAX_DISCIPLINE_CHARS)
        return study_log_service.clean_label(subject.name, study_log_service.MAX_DISCIPLINE_CHARS)
    return study_log_service.programming_label(child.base_language)


def sync_topic_log_entry(
    session: Session,
    *,
    child: ChildProfile,
    subject: ProgrammingSubject,
    topic: ProgrammingTopic,
) -> None:
    """A studied topic has its entry; a topic set back to "not started" loses it.

    Setting it back is a correction, not study, so the entry goes too. A rename
    reaches the entry while nobody edited its title there.
    """

    entry = _source_log_entry(session, child.id or 0, study_log_service.SOURCE_TOPIC, topic.id)
    if topic.status not in TOPIC_STATUS_PROGRESS_LABELS:
        if entry is not None:
            _delete_study_log_entry(session, entry)
        return
    title = study_log_service.clean_label(topic.title, study_log_service.MAX_TITLE_CHARS) or "?"
    if entry is None:
        session.add(
            StudyLogEntry(
                child_id=child.id or 0,
                studied_on=activity_today(),
                title=title,
                title_is_auto=True,
                discipline=_curriculum_discipline_label(session, child, subject),
                subject=study_log_service.clean_label(subject.name, study_log_service.MAX_SUBJECT_CHARS) or None,
                subject_id=subject.id,
                source=study_log_service.SOURCE_TOPIC,
                source_id=topic.id,
            )
        )
        return
    if entry.title_is_auto and entry.title != title:
        entry.title = title
        entry.updated_at = datetime.utcnow()
        session.add(entry)
        sync_study_log_activity(session, entry, child)


_RESTORED_CODING_SUBJECT_DESCRIPTION = "Migrada do modo coding antigo."
_STATIC_CODING_MODULE_BY_TOPIC: dict[tuple[str, str], str] = {
    ("react", "usestateeuseeffect"): "react-hooks",
    ("react", "componenteseprops"): "react-componentes",
    ("leetcode", "arrayseslidingwindow"): "leetcode-arrays-two-pointers",
    ("leetcode", "stringsedoisponteiros"): "leetcode-arrays-two-pointers",
    ("typescript", "typeseinterfaces"): "typescript-tipos-basicos",
    ("typescript", "generics"): "typescript-interfaces-e-tipos",
    ("typescript", "utilitytypespartialpickomit"): "typescript-interfaces-e-tipos",
    ("typescript", "narrowingeuniesdiscriminadas"): "typescript-narrowing-e-unioes",
    ("typescript", "tiposavanados"): "typescript-tipos-avancados",
    ("typescript", "asyncetratamentodeerros"): "typescript-async-e-erros",
    ("typescript", "nodejscomtypescript"): "typescript-node-com-typescript",
    ("typescript", "eventloopestreams"): "typescript-node-event-loop-e-streams",
    ("typescript", "apihttpcomfastify"): "typescript-node-api-http",
    ("typescript", "filasemnodejs"): "typescript-node-filas-fundamentos",
    ("typescript", "bullmqeredis"): "typescript-node-filas-bullmq",
    ("typescript", "filasavanadas"): "typescript-node-filas-avancadas",
    ("typescript", "testescomnodetest"): "typescript-node-testes",
    ("typescript", "projetofinalapiworker"): "typescript-node-projeto-final",
}
_ADMIN_LEARN_MODULE_CACHE: dict[str, Optional[dict]] = {}


def _coding_seed_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value or "").lower())


def _load_admin_learn_module(slug: str) -> Optional[dict]:
    if slug in _ADMIN_LEARN_MODULE_CACHE:
        return _ADMIN_LEARN_MODULE_CACHE[slug]
    learn_dir = CONTENT_DIR / "admin-learn"
    if not learn_dir.exists():
        _ADMIN_LEARN_MODULE_CACHE[slug] = None
        return None
    for module_file in learn_dir.glob("*/*.json"):
        try:
            data = json.loads(module_file.read_text(encoding="utf-8"))
        except Exception:
            continue
        if data.get("slug") == slug or module_file.stem == slug:
            _ADMIN_LEARN_MODULE_CACHE[slug] = data
            return data
    _ADMIN_LEARN_MODULE_CACHE[slug] = None
    return None


def _first_section_code_example(sections: list[dict]) -> Optional[str]:
    for section in sections:
        code_example = str(section.get("code_example") or "").strip()
        if code_example:
            return code_example[:3000]
    return None


def _flashcards_from_seed_content(content: dict) -> list[dict]:
    sections = [section for section in content.get("sections", []) if isinstance(section, dict)]
    code_example = _first_section_code_example(sections)
    flashcards: list[dict] = []
    for question in content.get("quiz", []):
        if not isinstance(question, dict):
            continue
        front = str(question.get("question") or "").strip()
        correct = str(question.get("correct_option") or "").strip()
        explanation = str(question.get("explanation") or "").strip()
        if not front or not correct:
            continue
        back = f"{correct}\n\n{explanation}".strip()
        flashcards.append({
            "front": front[:500],
            "back": back[:2000],
            "code_example": code_example,
        })
    if flashcards:
        return flashcards[:5]
    for section in sections[:5]:
        title = str(section.get("title") or "").strip()
        body = str(section.get("body") or "").strip()
        if title and body:
            flashcards.append({
                "front": title[:500],
                "back": body[:2000],
                "code_example": str(section.get("code_example") or "").strip()[:3000] or None,
            })
    return flashcards


def _topic_content_from_admin_module(subject_name: str, topic_title: str) -> Optional[dict]:
    module_slug = _STATIC_CODING_MODULE_BY_TOPIC.get(
        (_coding_seed_key(subject_name), _coding_seed_key(topic_title))
    )
    if not module_slug:
        return None
    module = _load_admin_learn_module(module_slug)
    if not module:
        return None
    sections = [
        {
            "title": str(section.get("title") or "").strip(),
            "body": str(section.get("body") or "").strip(),
            "code_example": str(section.get("code_example") or "").strip() or None,
        }
        for section in module.get("sections", [])
        if isinstance(section, dict)
    ]
    quiz = [
        {
            "id": int(question.get("id") or index + 1),
            "question": str(question.get("question") or "").strip(),
            "options": [
                str(option).strip()
                for option in question.get("options", [])
                if str(option).strip()
            ],
            "correct_option": str(question.get("correct_option") or "").strip(),
            "explanation": str(question.get("explanation") or "").strip(),
        }
        for index, question in enumerate(module.get("quiz", []))
        if isinstance(question, dict)
    ]
    content = {
        "title": str(module.get("title") or topic_title).strip(),
        "sections": [section for section in sections if section["title"] and section["body"]],
        "quiz": [
            question
            for question in quiz
            if question["question"] and question["options"] and question["correct_option"] in question["options"]
        ],
    }
    content["flashcards"] = _flashcards_from_seed_content(content)
    validated = TopicAIContentSchema.model_validate(content)
    return validated.model_dump(exclude_none=True)


def _fallback_topic_seed_content(subject_name: str, topic_title: str) -> dict:
    title = topic_title.strip() or "Tópico"
    subject = subject_name.strip() or "Programação"
    code_example = (
        "const studyChecklist = [\n"
        f"  'Defina {title}',\n"
        "  'Explique quando usar',\n"
        "  'Pratique com um exemplo pequeno',\n"
        "];"
    )
    content = {
        "title": f"{subject}: {title}",
        "sections": [
            {
                "title": "Visao geral",
                "body": (
                    f"{title} é um tema importante em {subject}. Comece entendendo qual problema "
                    "ele resolve, em quais situações aparece e quais sinais mostram que esta técnica "
                    "deve ser usada."
                ),
                "code_example": code_example,
            },
            {
                "title": "Como praticar",
                "body": (
                    "Estude em três passos: escreva uma definição curta, crie um exemplo mínimo e "
                    "explique em voz alta o que muda no código. Depois compare com um caso real do seu projeto."
                ),
            },
            {
                "title": "Armadilhas comuns",
                "body": (
                    "Não decore apenas a sintaxe. Foque no motivo da técnica existir, nos erros comuns "
                    "e em como testar se a solução realmente funciona."
                ),
            },
        ],
        "quiz": [
            {
                "id": 1,
                "question": f"Qual deve ser o primeiro passo ao estudar {title}?",
                "options": [
                    "Entender qual problema o conceito resolve",
                    "Copiar uma solução sem testar",
                    "Ignorar exemplos pequenos",
                    "Usar apenas decoração de sintaxe",
                ],
                "correct_option": "Entender qual problema o conceito resolve",
                "explanation": "Entender o problema torna mais fácil reconhecer quando aplicar o conceito.",
            },
            {
                "id": 2,
                "question": "Por que criar um exemplo mínimo ajuda?",
                "options": [
                    "Porque revela a ideia central sem distrações",
                    "Porque substitui todos os testes",
                    "Porque evita estudar conceitos relacionados",
                    "Porque sempre tem a mesma resposta",
                ],
                "correct_option": "Porque revela a ideia central sem distrações",
                "explanation": "Um exemplo pequeno deixa o comportamento principal visível antes de ir para casos maiores.",
            },
            {
                "id": 3,
                "question": "O que fazer depois de entender a teoria?",
                "options": [
                    "Praticar, testar e explicar com suas palavras",
                    "Marcar como dominado sem exercício",
                    "Apagar as anotacoes",
                    "Estudar outro tema sem revisar",
                ],
                "correct_option": "Praticar, testar e explicar com suas palavras",
                "explanation": "A combinação de prática, teste e explicação consolida o aprendizado.",
            },
        ],
    }
    content["flashcards"] = _flashcards_from_seed_content(content)
    validated = TopicAIContentSchema.model_validate(content)
    return validated.model_dump(exclude_none=True)


def _seed_content_for_restored_topic(
    session: Session,
    *,
    child_id: int,
    subject: ProgrammingSubject,
    topic: ProgrammingTopic,
) -> bool:
    if topic.ai_content:
        return False

    content = _topic_content_from_admin_module(subject.name, topic.title)
    if content is None:
        content = _fallback_topic_seed_content(subject.name, topic.title)

    topic.ai_content = content
    topic.updated_at = datetime.utcnow()
    session.add(topic)
    session.flush()

    existing_flashcards = session.exec(
        select(ProgrammingFlashcard).where(ProgrammingFlashcard.topic_id == topic.id)
    ).all()
    if not existing_flashcards:
        for draft in content.get("flashcards", []):
            if not isinstance(draft, dict):
                continue
            front = str(draft.get("front") or "").strip()
            back = str(draft.get("back") or "").strip()
            if not front or not back:
                continue
            flashcard = ProgrammingFlashcard(
                topic_id=topic.id or 0,
                subject_id=subject.id or 0,
                child_id=child_id,
                front=front[:500],
                back=back[:2000],
                code_example=str(draft.get("code_example") or "").strip()[:3000] or None,
                created_at=datetime.utcnow(),
            )
            session.add(flashcard)
            session.flush()
            seed_coding_review_item(session, child_id, flashcard.id or 0)

    return True


def _legacy_coding_subject_name(subject_key: str) -> str:
    mapped_names = {
        "react": "React",
        "leetcode": "LeetCode",
        "typescript": "TypeScript",
        "nextjs": "Next.js",
        "python": "Python",
    }
    key = str(subject_key or "").strip()
    if not key:
        return "Programação"
    normalized_key = key.lower().replace(" ", "").replace("-", "")
    return mapped_names.get(normalized_key, key[:100])


def _legacy_coding_topic_title(topic: object) -> str:
    if isinstance(topic, dict):
        value = topic.get("topic") or topic.get("title") or topic.get("name") or ""
    else:
        value = topic
    return str(value or "").strip()[:200]


def _legacy_coding_topic_done(topic: object) -> bool:
    if not isinstance(topic, dict):
        return False
    return bool(topic.get("done") or topic.get("completed") or topic.get("is_completed"))


def _legacy_coding_subjects_for_child(session: Session, child_id: int) -> dict:
    legacy_day = session.exec(
        select(CodingDay)
        .where(CodingDay.child_id == child_id)
        .order_by(CodingDay.study_date.desc(), CodingDay.updated_at.desc())
    ).first()
    if legacy_day is not None and legacy_day.subjects:
        return legacy_day.subjects
    return _DEFAULT_CODING_SUBJECTS


def _materialize_legacy_coding_curriculum(session: Session, child_id: int) -> list[ProgrammingSubject]:
    existing_subjects = session.exec(
        select(ProgrammingSubject).where(ProgrammingSubject.child_id == child_id).order_by(ProgrammingSubject.id)
    ).all()
    if existing_subjects:
        return existing_subjects

    legacy_subjects = _legacy_coding_subjects_for_child(session, child_id)
    if not isinstance(legacy_subjects, dict) or not legacy_subjects:
        return []

    now = datetime.utcnow()
    for subject_key, raw_topics in legacy_subjects.items():
        subject_name = _legacy_coding_subject_name(str(subject_key))
        if not subject_name:
            continue
        subject = ProgrammingSubject(
            child_id=child_id,
            name=subject_name,
            description=_RESTORED_CODING_SUBJECT_DESCRIPTION,
            created_at=now,
        )
        session.add(subject)
        session.flush()

        topics = raw_topics if isinstance(raw_topics, list) else []
        for index, raw_topic in enumerate(topics):
            topic_title = _legacy_coding_topic_title(raw_topic)
            if not topic_title:
                continue
            done = _legacy_coding_topic_done(raw_topic)
            topic = ProgrammingTopic(
                subject_id=subject.id or 0,
                title=topic_title,
                order_index=index,
                status="studied" if done else "not_started",
                created_at=now,
                updated_at=now,
            )
            session.add(topic)
            if done:
                session.flush()
                child = session.get(ChildProfile, child_id)
                if child is not None:
                    sync_topic_log_entry(session, child=child, subject=subject, topic=topic)

    session.commit()
    return session.exec(
        select(ProgrammingSubject).where(ProgrammingSubject.child_id == child_id).order_by(ProgrammingSubject.id)
    ).all()


def _validate_topic_lesson_content(ai_content: object) -> dict:
    if (
        not isinstance(ai_content, dict)
        or not isinstance(ai_content.get("sections"), list)
        or not ai_content["sections"]
    ):
        raise HTTPException(
            status_code=422,
            detail="O tópico precisa ter seções válidas de conteúdo antes de gerar flashcards.",
        )
    try:
        validated = TopicAIContentSchema.model_validate(ai_content)
    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail="O conteúdo da aula está malformado e precisa ser regenerado.",
        ) from exc
    if any(not section.title.strip() or not section.body.strip() for section in validated.sections):
        raise HTTPException(
            status_code=422,
            detail="As seções da aula precisam ter título e conteúdo válidos.",
        )
    return validated.model_dump(exclude_none=True)


def _topic_question_generation_content(topic: ProgrammingTopic) -> dict:
    if isinstance(topic.ai_content, dict):
        try:
            return TopicAIContentSchema.model_validate(topic.ai_content).model_dump(exclude_none=True)
        except ValidationError:
            pass
    fallback_body = " ".join(((topic.notes or "").strip() or topic.title).split())
    return {
        "sections": [
            {
                "title": topic.title,
                "body": fallback_body,
                "code_example": None,
            }
        ]
    }


def _programming_topic_schema(session: Session, topic: ProgrammingTopic) -> ProgrammingTopicSchema:
    status = getattr(topic.status, "value", topic.status)
    flashcard_count = len(
        session.exec(select(ProgrammingFlashcard).where(ProgrammingFlashcard.topic_id == topic.id)).all()
    )
    return ProgrammingTopicSchema(
        id=topic.id or 0,
        subject_id=topic.subject_id,
        title=topic.title,
        order_index=topic.order_index,
        status=str(status),
        ai_content=topic.ai_content,
        notes=topic.notes,
        created_at=topic.created_at,
        updated_at=topic.updated_at,
        flashcard_count=flashcard_count,
        has_summary=bool((topic.summary or "").strip()),
        reading_progress=_topic_reading_progress(topic),
    )


def _topic_reading_progress(topic: ProgrammingTopic) -> Optional[TopicReadingProgressSchema]:
    # A malformed stored value must not break the whole topic response; the
    # reader simply starts over.
    try:
        return TopicReadingProgressSchema.model_validate(topic.reading_progress) if topic.reading_progress else None
    except ValueError:
        return None


def _programming_question_schema(question: ProgrammingQuestion) -> ProgrammingQuestionSchema:
    return ProgrammingQuestionSchema(
        id=question.id or 0,
        topic_id=question.topic_id,
        subject_id=question.subject_id,
        question=question.question,
        options=list(question.options or []),
        correct_option=question.correct_option,
        explanation=question.explanation,
        attempt_count=question.attempt_count,
        correct_count=question.correct_count,
        error_count=question.error_count,
        last_selected_option=question.last_selected_option,
        last_answered_at=question.last_answered_at,
        next_review=utc_due(question.next_review),
        created_at=question.created_at,
    )


def _programming_question_has_usable_options(question: ProgrammingQuestion) -> bool:
    options = [" ".join(str(option or "").split()) for option in list(question.options or [])]
    # The AI writes four options; imported exam banks (FGV) have five.
    if len(options) not in (4, 5):
        return False
    if any(not option or _QUESTION_OPTION_LABEL_ONLY_RE.fullmatch(option) for option in options):
        return False
    if len({option.casefold() for option in options}) != len(options):
        return False
    return question.correct_option in options


def _persist_programming_questions(
    session: Session,
    *,
    child_id: int,
    subject_id: int,
    topic_id: int,
    raw_questions: list[object],
    existing_questions: list[str],
    expected_count: int = 5,
) -> list[ProgrammingQuestion]:
    validated_questions = validate_programming_question_batch(
        raw_questions,
        expected_count=expected_count,
        existing_questions=existing_questions,
    )
    now = datetime.utcnow()
    created: list[ProgrammingQuestion] = []
    for question in validated_questions:
        record = ProgrammingQuestion(
            topic_id=topic_id,
            subject_id=subject_id,
            child_id=child_id,
            question=question.question,
            question_key=programming_question_key(question.question),
            options=question.options,
            correct_option=question.correct_option,
            explanation=question.explanation,
            created_at=now,
        )
        session.add(record)
        session.flush()
        created.append(record)
    return created


def request_curriculum_track(request: Request) -> str:
    if request.url.path.startswith(GENERAL_CURRICULUM_PREFIX):
        return GENERAL_TRACK
    return PROGRAMMING_TRACK


def curriculum_activity_type(subject: ProgrammingSubject | None, programming_type: str) -> str:
    """Studying a general subject counts for "Outras matérias", not for programming."""
    return "diverse" if subject_track(subject) == GENERAL_TRACK else programming_type


def request_discipline_id(request: Request, session: Session, child_id: int) -> int | None:
    """The discipline a general-list request is scoped to, checked against the child.

    Programming is a discipline of its own and never carries one. A general
    request without ``discipline_id`` reaches the subjects that have none, which
    only a database that skipped migration 0035 still holds.
    """
    if request_curriculum_track(request) != GENERAL_TRACK:
        return None
    raw = request.query_params.get("discipline_id")
    if raw in (None, ""):
        return None
    try:
        discipline_id = int(raw)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Disciplina inválida.") from exc
    discipline = session.get(StudyDiscipline, discipline_id)
    if discipline is None or discipline.child_id != child_id:
        raise HTTPException(status_code=404, detail="Disciplina não encontrada.")
    return discipline_id


def curriculum_scope(track: str, discipline_id: int | None):
    """The WHERE clauses that pick one list of subjects: programming or one discipline."""
    clauses = [ProgrammingSubject.track == track]
    if track == GENERAL_TRACK:
        clauses.append(
            ProgrammingSubject.discipline_id == discipline_id
            if discipline_id is not None
            else ProgrammingSubject.discipline_id.is_(None)
        )
    return clauses


def curriculum_ai_subject_name(session: Session, subject: ProgrammingSubject) -> str:
    """How a subject is named to the AI: "Francês: Gramática", not just "Gramática".

    A general subject is one part of its discipline; without the discipline the
    model cannot tell French grammar from Portuguese grammar.
    """
    if subject_track(subject) == GENERAL_TRACK and subject.discipline_id:
        discipline = session.get(StudyDiscipline, subject.discipline_id)
        if discipline is not None and discipline.name.casefold() != subject.name.casefold():
            return f"{discipline.name}: {subject.name}"
    return subject.name


CODING_SUBJECT_PAGE_SIZE = 10
CodingSubjectSort = Literal["last_used", "created_at", "alphabetical", "relevance"]


def _coding_subject_metrics(
    session: Session,
    child_id: int,
    subject_ids: list[int],
) -> dict[int, tuple[int, int, int]]:
    """Load card counters in two grouped queries instead of one query per card."""

    if not subject_ids:
        return {}

    topic_rows = session.exec(
        select(
            ProgrammingTopic.subject_id,
            func.count(ProgrammingTopic.id),
            func.coalesce(
                func.sum(
                    case(
                        (ProgrammingTopic.status.in_(("studied", "mastered")), 1),
                        else_=0,
                    )
                ),
                0,
            ),
        )
        .where(ProgrammingTopic.subject_id.in_(subject_ids))
        .group_by(ProgrammingTopic.subject_id)
    ).all()
    due_rows = session.exec(
        select(ProgrammingFlashcard.subject_id, func.count(CodingReviewItem.id))
        .select_from(CodingReviewItem)
        .join(
            ProgrammingFlashcard,
            ProgrammingFlashcard.id == CodingReviewItem.flashcard_id,
        )
        .where(
            CodingReviewItem.child_id == child_id,
            CodingReviewItem.next_review <= datetime.utcnow(),
            CodingReviewItem.suspended.is_(False),
            ProgrammingFlashcard.subject_id.in_(subject_ids),
        )
        .group_by(ProgrammingFlashcard.subject_id)
    ).all()

    topic_by_subject = {
        int(subject_id): (int(topic_count or 0), int(studied_count or 0))
        for subject_id, topic_count, studied_count in topic_rows
    }
    due_by_subject = {
        int(subject_id): int(due_count or 0)
        for subject_id, due_count in due_rows
    }
    return {
        subject_id: (
            topic_by_subject.get(subject_id, (0, 0))[0],
            topic_by_subject.get(subject_id, (0, 0))[1],
            due_by_subject.get(subject_id, 0),
        )
        for subject_id in subject_ids
    }


def _coding_subject_schema(
    subject: ProgrammingSubject,
    metrics: tuple[int, int, int] = (0, 0, 0),
) -> ProgrammingSubjectSchema:
    topic_count, studied_count, due_review_count = metrics
    return ProgrammingSubjectSchema(
        id=subject.id or 0,
        child_id=subject.child_id,
        name=subject.name,
        description=subject.description,
        context=subject.context,
        icon_emoji=subject.icon_emoji,
        relevance=subject.relevance,
        last_used_at=subject.last_used_at,
        track=subject_track(subject),
        discipline_id=subject.discipline_id,
        created_at=subject.created_at,
        topic_count=topic_count,
        studied_count=studied_count,
        due_review_count=due_review_count,
    )


def _coding_subject_schemas(
    session: Session,
    child_id: int,
    subjects: list[ProgrammingSubject],
) -> list[ProgrammingSubjectSchema]:
    ids = [subject.id or 0 for subject in subjects]
    metrics = _coding_subject_metrics(session, child_id, ids)
    return [
        _coding_subject_schema(subject, metrics.get(subject.id or 0, (0, 0, 0)))
        for subject in subjects
    ]


def _coding_subject_totals(
    session: Session, child_id: int, track: str = PROGRAMMING_TRACK, discipline_id: int | None = None
) -> tuple[int, int, int]:
    topic_count, studied_count = session.exec(
        select(
            func.count(ProgrammingTopic.id),
            func.coalesce(
                func.sum(
                    case(
                        (ProgrammingTopic.status.in_(("studied", "mastered")), 1),
                        else_=0,
                    )
                ),
                0,
            ),
        )
        .select_from(ProgrammingTopic)
        .join(
            ProgrammingSubject,
            ProgrammingSubject.id == ProgrammingTopic.subject_id,
        )
        .where(ProgrammingSubject.child_id == child_id, *curriculum_scope(track, discipline_id))
    ).one()
    due_review_count = session.exec(
        select(func.count(CodingReviewItem.id))
        .select_from(CodingReviewItem)
        .join(
            ProgrammingFlashcard,
            ProgrammingFlashcard.id == CodingReviewItem.flashcard_id,
        )
        .join(
            ProgrammingSubject,
            ProgrammingSubject.id == ProgrammingFlashcard.subject_id,
        )
        .where(
            CodingReviewItem.child_id == child_id,
            CodingReviewItem.next_review <= datetime.utcnow(),
            CodingReviewItem.suspended.is_(False),
            ProgrammingFlashcard.child_id == child_id,
            *curriculum_scope(track, discipline_id),
        )
    ).one()
    return int(topic_count or 0), int(studied_count or 0), int(due_review_count or 0)


def _ensure_coding_subjects(session: Session, child_id: int, track: str = PROGRAMMING_TRACK) -> None:
    # Only the programming list has a legacy per-date shape to rebuild from.
    if track != PROGRAMMING_TRACK:
        return
    existing = session.exec(
        select(ProgrammingSubject.id).where(
            ProgrammingSubject.child_id == child_id,
            ProgrammingSubject.track == PROGRAMMING_TRACK,
        ).limit(1)
    ).first()
    if existing is None:
        _materialize_legacy_coding_curriculum(session, child_id)


@router.get("/subjects", response_model=list[ProgrammingSubjectSchema])
def list_coding_subjects(request: Request, session: Session = Depends(get_session)) -> list[ProgrammingSubjectSchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    track = request_curriculum_track(request)
    discipline_id = request_discipline_id(request, session, child_id)
    _ensure_coding_subjects(session, child_id, track)
    subjects = session.exec(
        select(ProgrammingSubject)
        .where(ProgrammingSubject.child_id == child_id, *curriculum_scope(track, discipline_id))
        .order_by(ProgrammingSubject.id)
    ).all()
    return _coding_subject_schemas(session, child_id, list(subjects))


@router.get("/subjects/page", response_model=ProgrammingSubjectPageSchema)
def page_coding_subjects(
    request: Request,
    page: int = Query(default=1, ge=1),
    sort: CodingSubjectSort = Query(default="last_used"),
    search: str = Query(default="", max_length=100),
    session: Session = Depends(get_session),
) -> ProgrammingSubjectPageSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    track = request_curriculum_track(request)
    discipline_id = request_discipline_id(request, session, child_id)
    _ensure_coding_subjects(session, child_id, track)

    scope = [ProgrammingSubject.child_id == child_id, *curriculum_scope(track, discipline_id)]
    subject_count = int(session.exec(select(func.count(ProgrammingSubject.id)).where(*scope)).one() or 0)
    total = subject_count
    wanted = shared.fold(search)
    if wanted:
        # Folded here because the databases do not ignore accents the same way.
        named = session.exec(select(ProgrammingSubject.id, ProgrammingSubject.name).where(*scope)).all()
        found = [subject_id for subject_id, name in named if wanted in shared.fold(name)]
        total = len(found)
        scope.append(ProgrammingSubject.id.in_(found))
    total_pages = max(1, (total + CODING_SUBJECT_PAGE_SIZE - 1) // CODING_SUBJECT_PAGE_SIZE)
    page = min(page, total_pages)

    query = select(ProgrammingSubject).where(*scope)
    if sort == "alphabetical":
        query = query.order_by(func.lower(ProgrammingSubject.name), ProgrammingSubject.id)
    elif sort == "created_at":
        query = query.order_by(ProgrammingSubject.created_at.desc(), ProgrammingSubject.id.desc())
    elif sort == "relevance":
        query = query.order_by(
            ProgrammingSubject.relevance.desc(),
            ProgrammingSubject.last_used_at.is_(None),
            ProgrammingSubject.last_used_at.desc(),
            func.lower(ProgrammingSubject.name),
        )
    else:
        query = query.order_by(
            ProgrammingSubject.last_used_at.is_(None),
            ProgrammingSubject.last_used_at.desc(),
            ProgrammingSubject.created_at.desc(),
            ProgrammingSubject.id.desc(),
        )

    subjects = session.exec(
        query.offset((page - 1) * CODING_SUBJECT_PAGE_SIZE).limit(CODING_SUBJECT_PAGE_SIZE)
    ).all()
    topic_count, studied_count, due_review_count = _coding_subject_totals(session, child_id, track, discipline_id)
    return ProgrammingSubjectPageSchema(
        items=_coding_subject_schemas(session, child_id, list(subjects)),
        page=page,
        page_size=CODING_SUBJECT_PAGE_SIZE,
        total=total,
        total_pages=total_pages,
        subject_count=subject_count,
        topic_count=topic_count,
        studied_count=studied_count,
        due_review_count=due_review_count,
    )


@router.get("/subjects/{subject_id}", response_model=ProgrammingSubjectSchema)
def get_coding_subject(
    subject_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingSubjectSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = session.get(ProgrammingSubject, subject_id)
    # A deep link opens a subject by id; it must not pull one list's subject
    # into the other list's screen.
    if (
        subject is None
        or subject.child_id != child.id
        or subject_track(subject) != request_curriculum_track(request)
    ):
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")
    metrics = _coding_subject_metrics(session, child.id or 0, [subject_id])
    return _coding_subject_schema(subject, metrics.get(subject_id, (0, 0, 0)))


@router.post("/subjects", response_model=ProgrammingSubjectSchema, status_code=201)
def create_coding_subject(
    payload: CreateProgrammingSubjectSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingSubjectSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    discipline_id = request_discipline_id(request, session, child.id or 0)
    subject = ProgrammingSubject(
        child_id=child.id or 0,
        discipline_id=discipline_id,
        name=payload.name.strip(),
        description=(payload.description or "").strip() or None,
        context=(payload.context or "").strip() or None,
        icon_emoji=(payload.icon_emoji or "").strip() or None,
        track=request_curriculum_track(request),
        created_at=datetime.utcnow(),
    )
    session.add(subject)
    session.flush()
    # The same subject is already published: it arrives with its lessons, unless
    # the student wrote instructions of their own for it.
    course = None if subject.context else shared.find_course(session, shared.subject_scope(session, subject))
    if course is not None and course.listed:
        _fill_from_course(session, course, subject)
    session.commit()
    session.refresh(subject)
    return _coding_subject_schemas(session, subject.child_id, [subject])[0]


def _fill_from_course(session: Session, course, subject: ProgrammingSubject) -> None:
    subject.description = subject.description or course.description
    subject.icon_emoji = subject.icon_emoji or course.icon_emoji
    subject.relevance = course.relevance
    subject.exam_date = course.exam_date
    session.add(subject)
    shared.copy_course(session, course, subject)


@router.get("/shared-courses", response_model=list[SharedCourseSchema])
def list_shared_courses(request: Request, session: Session = Depends(get_session)) -> list[SharedCourseSchema]:
    """The ready subjects any account can add without spending AI."""
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    track = request_curriculum_track(request)
    owned = {
        shared.course_key(shared.subject_scope(session, subject))
        for subject in session.exec(
            select(ProgrammingSubject).where(
                ProgrammingSubject.child_id == child.id, ProgrammingSubject.track == track
            )
        ).all()
    }
    return [
        SharedCourseSchema(
            id=course.id or 0,
            discipline_name=course.discipline_name,
            discipline_emoji=course.discipline_emoji,
            subject_name=course.subject_name,
            description=course.description,
            icon_emoji=course.icon_emoji,
            topic_count=len(course.titles),
            question_count=course.question_count,
            flashcard_count=course.flashcard_count,
            added=course.course_key in owned,
        )
        for course in shared.listed_courses(session, track)
    ]


@router.post("/shared-courses/{course_id}/use", response_model=ProgrammingSubjectSchema, status_code=201)
def use_shared_course(
    course_id: int, request: Request, session: Session = Depends(get_session)
) -> ProgrammingSubjectSchema:
    """Copy a ready subject, lessons included, into the student's own list."""
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    course = session.get(SharedCourse, course_id)
    if course is None or not course.listed or course.track != request_curriculum_track(request):
        raise HTTPException(status_code=404, detail="Matéria pronta não encontrada.")
    scope = (course.track, course.discipline_name, course.subject_name)
    if shared.owned_subject(session, child_id, scope) is not None:
        raise HTTPException(status_code=409, detail="Você já tem esta matéria.")
    subject = ProgrammingSubject(
        child_id=child_id,
        discipline_id=shared.discipline_for_course(session, course, child_id),
        name=course.subject_name,
        track=course.track,
    )
    session.add(subject)
    session.flush()
    _fill_from_course(session, course, subject)
    session.commit()
    session.refresh(subject)
    return _coding_subject_schemas(session, child_id, [subject])[0]


@router.post("/subjects/suggest", response_model=SuggestedSubjectSchema)
def suggest_coding_subject(
    request: Request,
    payload: SuggestSubjectRequestSchema | None = None,
    session: Session = Depends(get_session),
) -> SuggestedSubjectSchema:
    """Propose the next subject in a logical study order. Nothing is saved.

    The reader sees the proposal in the "Nova matéria" form and decides; the AI
    only looks at what is already on this list and how far each subject went.
    """
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    child_id = child.id or 0
    track = request_curriculum_track(request)
    discipline_id = request_discipline_id(request, session, child_id)
    discipline = session.get(StudyDiscipline, discipline_id) if discipline_id else None
    discipline_name = discipline.name if discipline else ""
    subjects = list(
        session.exec(
            select(ProgrammingSubject)
            .where(ProgrammingSubject.child_id == child_id, *curriculum_scope(track, discipline_id))
            .order_by(ProgrammingSubject.created_at, ProgrammingSubject.id)
        ).all()
    )
    metrics = _coding_subject_metrics(session, child_id, [subject.id or 0 for subject in subjects])
    existing = []
    for subject in subjects:
        topic_count, studied_count, _ = metrics.get(subject.id or 0, (0, 0, 0))
        existing.append(
            {
                "name": subject.name,
                "progress": f"{studied_count} de {topic_count} tópicos estudados",
            }
        )
    user_context = sanitize_context(payload.context if payload else "")
    if discipline_name and not user_context:
        owned = {
            shared.course_key(shared.subject_scope(session, subject)) for subject in subjects
        }
        for course in shared.listed_courses(session, track):
            if (
                shared.course_key((track, discipline_name, course.subject_name)) == course.course_key
                and course.course_key not in owned
            ):
                return SuggestedSubjectSchema(
                    name=course.subject_name,
                    description=course.description or "",
                    icon_emoji=course.icon_emoji,
                    reason="É a próxima matéria pronta desta disciplina e já vem com as aulas.",
                )
    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.",
        )
    session.rollback()
    try:
        suggestion = suggest_next_subject(
            track=track,
            existing_subjects=existing,
            user_context=user_context,
            ai_config=ai_config,
            discipline_name=discipline_name,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return SuggestedSubjectSchema(**suggestion)


@router.put("/subjects/{subject_id}", response_model=ProgrammingSubjectSchema)
def update_coding_subject(
    subject_id: int,
    payload: UpdateProgrammingSubjectSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingSubjectSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = session.get(ProgrammingSubject, subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")
    if payload.name is not None:
        subject.name = payload.name.strip()
    if payload.description is not None:
        subject.description = payload.description.strip() or None
    if payload.context is not None:
        subject.context = payload.context.strip() or None
    if payload.icon_emoji is not None:
        subject.icon_emoji = payload.icon_emoji.strip() or None
    if payload.relevance is not None:
        subject.relevance = payload.relevance
    session.add(subject)
    session.commit()
    session.refresh(subject)
    topics = session.exec(select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject.id)).all()
    return ProgrammingSubjectSchema(
        id=subject.id or 0, child_id=subject.child_id, name=subject.name,
        description=subject.description, context=subject.context, icon_emoji=subject.icon_emoji,
        relevance=subject.relevance, last_used_at=subject.last_used_at,
        track=subject_track(subject),
        discipline_id=subject.discipline_id,
        created_at=subject.created_at,
        topic_count=len(topics),
        studied_count=sum(1 for t in topics if t.status in ("studied", "mastered")),
        due_review_count=count_due_coding_items(session, child.id or 0, subject_id=subject.id),
    )


@router.post("/subjects/{subject_id}/use", response_model=ProgrammingSubjectSchema)
def mark_coding_subject_used(
    subject_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingSubjectSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = session.get(ProgrammingSubject, subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")
    subject.last_used_at = datetime.utcnow()
    session.add(subject)
    session.commit()
    session.refresh(subject)
    metrics = _coding_subject_metrics(session, child.id or 0, [subject_id])
    return _coding_subject_schema(subject, metrics.get(subject_id, (0, 0, 0)))


@router.delete("/subjects/{subject_id}", status_code=204)
def delete_coding_subject(
    subject_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> None:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = session.get(ProgrammingSubject, subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")
    _delete_subject_tree(session, subject)
    session.commit()


@router.get("/subjects/{subject_id}/topics", response_model=list[ProgrammingTopicSchema])
def list_coding_topics(
    subject_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> list[ProgrammingTopicSchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = session.get(ProgrammingSubject, subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")
    topics = sorted(
        session.exec(select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject_id)).all(),
        key=lambda t: t.order_index,
    )
    if subject.description == _RESTORED_CODING_SUBJECT_DESCRIPTION:
        seeded_any = False
        child_id = child.id or 0
        for topic in topics:
            seeded_any = _seed_content_for_restored_topic(
                session,
                child_id=child_id,
                subject=subject,
                topic=topic,
            ) or seeded_any
        if seeded_any:
            session.commit()
            topics = sorted(
                session.exec(select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject_id)).all(),
                key=lambda t: t.order_index,
            )
    return [_programming_topic_schema(session, t) for t in topics]


@router.post("/subjects/{subject_id}/topics/generate", response_model=ProgrammingTopicSchema, status_code=201)
def generate_coding_subject_topic(
    subject_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingTopicSchema:
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = session.get(ProgrammingSubject, subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")

    existing_topics = sorted(
        session.exec(select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject_id)).all(),
        key=lambda t: t.order_index,
    )
    existing_titles = [topic.title for topic in existing_topics]
    scope = shared.subject_scope(session, subject)
    personal = bool((subject.context or "").strip())
    course = None if personal else shared.find_course(session, scope)
    pending = shared.next_titles(course, existing_titles, 1)
    if pending and shared.find_lesson(session, scope, pending[0]) is not None:
        topic = shared.add_topics(session, subject, scope, pending, len(existing_topics))[0]
        session.commit()
        session.refresh(topic)
        return _programming_topic_schema(session, topic)
    planned_title = pending[0] if pending else ""
    shareable = (
        not personal
        and not (subject.description or "").strip()
        and shared.follows_course(course, existing_titles)
    )

    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.",
        )

    history_context = build_topic_history_context(existing_topics)
    try:
        content = generate_topic_ai_content(
            subject_name=curriculum_ai_subject_name(session, subject),
            # Follow the lesson the shared course plans next, so the result can be reused.
            topic_title=planned_title,
            ai_config=ai_config,
            previous_context=(
                history_context
                or "- No topics exist yet; choose the first fundamental topic for this subject"
            ),
            user_context="\n".join(
                part for part in (
                    f"Subject description: {subject.description}" if subject.description else "",
                    subject.context or "",
                ) if part
            ),
            track=subject_track(subject),
        )
        content = validate_initial_topic_content(
            content,
            require_title=not planned_title,
            require_code=subject_track(subject) == PROGRAMMING_TRACK,
        )
        title = planned_title or content.title or ""
        existing_normalized = {topic.title.casefold().strip() for topic in existing_topics}
        if title.casefold() in existing_normalized:
            raise ValueError("AI suggested a topic title that already exists")
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    now = datetime.utcnow()
    topic = ProgrammingTopic(
        subject_id=subject_id,
        title=title,
        order_index=len(existing_topics),
        status="not_started",
        ai_content=content.model_dump(exclude_none=True),
        created_at=now,
        updated_at=now,
    )
    session.add(topic)
    session.flush()
    for fc_draft in content.flashcards:
        fc = ProgrammingFlashcard(
            topic_id=topic.id or 0,
            subject_id=subject_id,
            child_id=child.id or 0,
            front=fc_draft.front[:500],
            back=fc_draft.back[:2000],
            code_example=(fc_draft.code_example or "")[:3000] or None,
            created_at=now,
        )
        session.add(fc)
        session.flush()
        seed_coding_review_item(session, child.id or 0, fc.id or 0)
    _persist_programming_questions(
        session,
        child_id=child.id or 0,
        subject_id=subject_id,
        topic_id=topic.id or 0,
        raw_questions=list(content.quiz),
        existing_questions=[],
    )
    session.commit()
    if shareable and shared.trusted_provider(ai_config):
        _share_new_lesson(session, scope, topic)
        shared.remember_titles(session, scope, [topic.title])
    session.refresh(topic)
    return _programming_topic_schema(session, topic)


def _share_new_lesson(session: Session, scope: tuple[str, str, str], topic: ProgrammingTopic) -> None:
    """Keep a lesson the AI just wrote so the next student with the same topic copies it."""
    shared.remember_lesson(
        session,
        scope,
        topic,
        session.exec(select(ProgrammingQuestion).where(ProgrammingQuestion.topic_id == topic.id)).all(),
        session.exec(select(ProgrammingFlashcard).where(ProgrammingFlashcard.topic_id == topic.id)).all(),
    )


@router.post(
    "/subjects/{subject_id}/topics/generate-outline",
    response_model=list[ProgrammingTopicSchema],
    status_code=201,
)
def generate_coding_course_outline(
    subject_id: int,
    request: Request,
    payload: GenerateCourseOutlineSchema | None = None,
    session: Session = Depends(get_session),
) -> list[ProgrammingTopicSchema]:
    """Add the next lessons of the subject as a course, in study order.

    One AI call plans the titles; each lesson's content is written later, when
    the student opens it, so a ten-lesson course does not cost ten generations
    up front and the later lessons can build on what was actually studied.
    """
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = session.get(ProgrammingSubject, subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")
    from services import jobs
    payload = payload or GenerateCourseOutlineSchema()
    if jobs.requested(request):
        module = "diverse" if request.url.path.startswith("/api/general/") else "coding"
        return jobs.submit(session, "course", user_session, child,
                           dict(subject_id=subject_id, payload=payload), module=module)
    return run_course(session, user_session, subject, payload)


def run_course(session, user_session, subject, payload):
    subject_id = subject.id
    existing_topics = sorted(
        session.exec(select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject_id)).all(),
        key=lambda item: item.order_index,
    )
    subject_name = curriculum_ai_subject_name(session, subject)
    subject_context = subject.context or ""
    track = subject_track(subject)
    existing_titles = [topic.title for topic in existing_topics]
    scope = shared.subject_scope(session, subject)
    personal = bool(subject_context.strip() or (payload.context or "").strip())
    course = None if personal else shared.find_course(session, scope)
    pending = shared.next_titles(course, existing_titles, payload.count)
    if pending:
        first_index = max((topic.order_index for topic in existing_topics), default=-1) + 1
        ready = shared.add_topics(session, subject, scope, pending, first_index)
        session.commit()
        for topic in ready:
            session.refresh(topic)
        return [_programming_topic_schema(session, topic) for topic in ready]
    shareable = not personal and shared.follows_course(course, existing_titles)
    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.",
        )

    # Close the read transaction before the external provider call.
    session.rollback()
    try:
        titles = suggest_course_outline(
            subject_name=subject_name,
            subject_context=subject_context,
            existing_titles=existing_titles,
            count=payload.count,
            user_context=payload.context or "",
            track=track,
            ai_config=ai_config,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    current = session.exec(select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject_id)).all()
    next_index = max((topic.order_index for topic in current), default=-1) + 1
    known = {topic.title.casefold().strip() for topic in current}
    now = datetime.utcnow()
    created: list[ProgrammingTopic] = []
    for title in titles:
        if title.casefold().strip() in known:
            continue
        topic = ProgrammingTopic(
            subject_id=subject_id,
            title=title,
            order_index=next_index,
            status="not_started",
            created_at=now,
            updated_at=now,
        )
        session.add(topic)
        created.append(topic)
        next_index += 1
    session.commit()
    if shareable and shared.trusted_provider(ai_config):
        shared.remember_titles(session, scope, titles)
    for topic in created:
        session.refresh(topic)
    return [_programming_topic_schema(session, topic) for topic in created]


@router.post("/subjects/{subject_id}/topics", response_model=ProgrammingTopicSchema, status_code=201)
def create_coding_topic(
    subject_id: int,
    payload: CreateProgrammingTopicSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingTopicSchema:
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = session.get(ProgrammingSubject, subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")
    existing_topics = sorted(
        session.exec(
            select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject_id)
        ).all(),
        key=lambda item: item.order_index,
    )
    existing_count = len(existing_topics)
    order_index = payload.order_index if payload.order_index is not None else existing_count
    now = datetime.utcnow()
    content: TopicAIContentSchema | None = None
    ai_config = None
    scope = shared.subject_scope(session, subject)
    personal = bool((subject.context or "").strip() or (payload.context or "").strip())
    ready = (
        shared.find_lesson(session, scope, payload.title)
        if payload.generate_ai and not personal
        else None
    )
    shareable = not personal and shared.follows_course(
        shared.find_course(session, scope), [item.title for item in existing_topics]
    )
    if payload.generate_ai and ready is None:
        ai_config = _get_user_ai_config(user_session, session)
        if ai_config:
            try:
                topic_context = sanitize_context(payload.context)
                context_text = "\n".join(
                    part
                    for part in ((subject.context or "").strip(), topic_context)
                    if part
                )
                content = generate_topic_ai_content(
                    subject_name=curriculum_ai_subject_name(session, subject),
                    topic_title=payload.title.strip(),
                    ai_config=ai_config,
                    previous_context=build_topic_history_context(existing_topics),
                    user_context=context_text,
                    track=subject_track(subject),
                )
                content = validate_initial_topic_content(
                    content,
                    require_code=subject_track(subject) == PROGRAMMING_TRACK,
                )
            except (RuntimeError, ValueError) as exc:
                session.rollback()
                raise HTTPException(status_code=502, detail=str(exc)) from exc

    topic = ProgrammingTopic(
        subject_id=subject_id,
        title=payload.title.strip(),
        order_index=order_index,
        status="not_started",
        ai_content=content.model_dump(exclude_none=True) if content is not None else None,
        created_at=now,
        updated_at=now,
    )
    try:
        session.add(topic)
        session.flush()
        if ready is not None:
            shared.copy_lesson(session, ready, topic, child.id or 0)
        if content is not None:
            for fc_draft in content.flashcards:
                fc = ProgrammingFlashcard(
                    topic_id=topic.id or 0,
                    subject_id=subject_id,
                    child_id=child.id or 0,
                    front=fc_draft.front[:500],
                    back=fc_draft.back[:2000],
                    code_example=(fc_draft.code_example or "")[:3000] or None,
                    created_at=now,
                )
                session.add(fc)
                session.flush()
                seed_coding_review_item(session, child.id or 0, fc.id or 0)
            _persist_programming_questions(
                session,
                child_id=child.id or 0,
                subject_id=subject_id,
                topic_id=topic.id or 0,
                raw_questions=list(content.quiz),
                existing_questions=[],
            )
        session.commit()
        session.refresh(topic)
    except Exception:
        session.rollback()
        raise
    if content is not None and shareable and shared.trusted_provider(ai_config):
        _share_new_lesson(session, scope, topic)
        session.refresh(topic)
    return _programming_topic_schema(session, topic)


@router.put("/topics/{topic_id}", response_model=ProgrammingTopicSchema)
def update_coding_topic(
    topic_id: int,
    payload: UpdateProgrammingTopicSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingTopicSchema:
    require_parent_session(request, session)
    if demo_account.is_topic_edit_refused(payload.model_fields_set):
        raise HTTPException(status_code=403, detail=demo_account.DEMO_BLOCKED_DETAIL)
    child = get_requested_child(request=request, session=session)
    topic = session.get(ProgrammingTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    if payload.title is not None:
        topic.title = payload.title.strip()
    if payload.order_index is not None:
        topic.order_index = payload.order_index
    previous_status = topic.status
    if payload.status is not None:
        if payload.status not in VALID_TOPIC_STATUSES:
            raise HTTPException(status_code=422, detail="Status inválido. Use: not_started, studied, mastered.")
        topic.status = payload.status
    if payload.reading_completed and topic.status == "not_started":
        topic.status = "studied"
    if payload.notes is not None:
        topic.notes = payload.notes
    if payload.ai_content is not None:
        topic.ai_content = payload.ai_content
    if payload.reading_progress is not None:
        progress = payload.reading_progress
        previous_progress = topic.reading_progress if isinstance(topic.reading_progress, dict) else {}
        previous_max = to_nonnegative_int(
            previous_progress.get("max_step", previous_progress.get("step_index", 0))
        )
        topic.reading_progress = {
            "step_index": 0 if payload.reading_completed else progress.step_index,
            "favorites": sorted(set(progress.favorites)),
            # The furthest part ever reached, kept server side so paging back and
            # forth does not count the same parts twice towards the daily goal.
            "max_step": max(previous_max, progress.step_index),
        }
        record_reading_parts(
            session,
            child=child,
            subject=subject,
            parts=progress.step_index - previous_max,
        )
    # Turning a page is not editing the topic, so it must not reorder "recent".
    if payload.model_dump(exclude_unset=True).keys() - {"reading_progress"}:
        topic.updated_at = datetime.utcnow()
    session.add(topic)

    # Saying "já estudei isto" is a deliberate act of studying, and it used to
    # leave no trace at all: the day's log and the heatmap stayed empty for it.
    # Only forward moves are logged, so correcting a status back does not write
    # a second event.
    if payload.reading_completed or (topic.status != previous_status and topic.status in TOPIC_STATUS_PROGRESS_LABELS):
        add_daily_activity(
            session,
            child_id=child.id or 0,
            activity_type=curriculum_activity_type(subject, "coding_topic"),
            activity_title=(
                f"{TOPIC_STATUS_PROGRESS_LABELS[topic.status]}: {topic.title}"
            ),
            activity_id=topic.id,
            result_details={
                "subject_id": subject.id,
                "subject_name": subject.name,
                "topic_id": topic.id,
                "topic_name": topic.title,
                "status": topic.status,
                "previous_status": previous_status,
                "reading_completed": payload.reading_completed,
            },
        )
    # The "Controle de estudos" lists every studied topic, so it follows the
    # status (and the title) from here.
    if topic.status != previous_status or payload.title is not None:
        sync_topic_log_entry(session, child=child, subject=subject, topic=topic)
    session.commit()
    session.refresh(topic)
    return _programming_topic_schema(session, topic)


@router.post("/topics/{topic_id}/reading/deepen", response_model=DeepenCodingReadingResponseSchema)
def deepen_coding_topic_reading(
    topic_id: int,
    payload: DeepenCodingReadingRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> DeepenCodingReadingResponseSchema:
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = session.get(ProgrammingTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.",
        )

    step_payload = payload.model_dump(exclude_none=True)
    user_question = sanitize_context(payload.user_question)
    subject_name = curriculum_ai_subject_name(session, subject)
    track = subject_track(subject)
    topic_title = topic.title

    # The deepening answer is intentionally ephemeral: close any read
    # transaction before the external provider call and do not write afterward.
    session.rollback()
    try:
        content = deepen_coding_reading_step(
            subject_name=subject_name,
            topic_title=topic_title,
            step_payload=step_payload,
            user_question=user_question,
            ai_config=ai_config,
            track=track,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return DeepenCodingReadingResponseSchema(content=content)


def _topic_for_child(session: Session, topic_id: int, child) -> ProgrammingTopic:
    topic = session.get(ProgrammingTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    return topic


@router.post("/topics/{topic_id}/summary", response_model=TopicSummarySchema)
def summarize_coding_topic(
    topic_id: int,
    request: Request,
    regenerate: bool = False,
    session: Session = Depends(get_session),
) -> TopicSummarySchema:
    """The revision sheet of one topic, generated once and then reused.

    The subject sheet is the join of these, so a stored sheet is returned as it
    is: adding a topic later costs one call for that topic instead of redoing
    the whole subject, and an edited sheet is never silently overwritten.
    """
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = _topic_for_child(session, topic_id, child)
    stored = (topic.summary or "").strip()
    if stored and not regenerate:
        return TopicSummarySchema(
            topic_id=topic.id or 0,
            title=topic.title,
            content=stored,
            updated_at=topic.summary_updated_at,
        )

    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.",
        )
    subject = session.get(ProgrammingSubject, topic.subject_id)
    digest = build_summary_digest([topic])
    if not digest:
        raise HTTPException(
            status_code=422,
            detail="Este tópico ainda não tem aula gerada para resumir.",
        )
    subject_name = curriculum_ai_subject_name(session, subject) if subject else ""
    subject_context = (subject.context if subject else "") or ""
    topic_title = topic.title

    # Close the read transaction before the external provider call.
    session.rollback()
    try:
        content = summarize_topic_essentials(
            subject_name=subject_name,
            topic_title=topic_title,
            subject_context=subject_context,
            topic_digest=digest,
            ai_config=ai_config,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    topic = session.get(ProgrammingTopic, topic_id)
    topic.summary = content
    topic.summary_updated_at = datetime.utcnow()
    session.add(topic)
    session.commit()
    session.refresh(topic)
    return TopicSummarySchema(
        topic_id=topic.id or 0,
        title=topic.title,
        content=content,
        updated_at=topic.summary_updated_at,
    )


@router.put("/topics/{topic_id}/summary", response_model=TopicSummarySchema)
def update_coding_topic_summary(
    topic_id: int,
    payload: UpdateTopicSummarySchema,
    request: Request,
    session: Session = Depends(get_session),
) -> TopicSummarySchema:
    """Save the reader's own wording. The subject sheet joins whatever is stored."""
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = _topic_for_child(session, topic_id, child)
    content = payload.content.strip()
    if not content:
        raise HTTPException(status_code=422, detail="O resumo não pode ficar vazio.")
    topic.summary = content
    topic.summary_updated_at = datetime.utcnow()
    session.add(topic)
    session.commit()
    session.refresh(topic)
    return TopicSummarySchema(
        topic_id=topic.id or 0,
        title=topic.title,
        content=content,
        updated_at=topic.summary_updated_at,
    )


@router.get("/subjects/{subject_id}/summary", response_model=SubjectSummaryResponseSchema)
def get_coding_subject_summary(
    subject_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> SubjectSummaryResponseSchema:
    """The subject sheet: the topic sheets joined in study order.

    Nothing is generated here. Topics still missing a sheet come back in
    `pending`, so the caller can fill exactly those - a newly added topic costs
    one call, not a rewrite of the whole subject.
    """
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = session.get(ProgrammingSubject, subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")

    topics = session.exec(
        select(ProgrammingTopic)
        .where(ProgrammingTopic.subject_id == subject_id)
        .order_by(ProgrammingTopic.order_index, ProgrammingTopic.id)
    ).all()
    summarisable = subject_topics_with_lessons(topics)
    entries = [(topic.title, topic.summary) for topic in summarisable if (topic.summary or "").strip()]
    pending = [
        PendingSummaryTopicSchema(topic_id=topic.id or 0, title=topic.title)
        for topic in summarisable
        if not (topic.summary or "").strip()
    ]
    return SubjectSummaryResponseSchema(
        content=join_topic_summaries(subject.name, entries) if entries else "",
        topic_count=len(summarisable),
        summarized_count=len(entries),
        pending=pending,
        estimated_credits=len(pending),
    )


@router.get("/subjects/{subject_id}/questions/mistakes", response_model=list[ProgrammingQuestionSchema])
def list_subject_mistakes(
    subject_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> list[ProgrammingQuestionSchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = _require_owned_subject(session, child, subject_id)
    if subject_track(subject) != request_curriculum_track(request):
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")

    # A later correct answer clears a mistake without erasing historical errors.
    questions = session.exec(
        select(ProgrammingQuestion)
        .join(ProgrammingTopic, ProgrammingTopic.id == ProgrammingQuestion.topic_id)
        .where(
            ProgrammingTopic.subject_id == subject_id,
            ProgrammingQuestion.subject_id == subject_id,
            ProgrammingQuestion.child_id == child.id,
            ProgrammingQuestion.attempt_count > 0,
            ProgrammingQuestion.last_selected_option != "",
            ProgrammingQuestion.last_selected_option != ProgrammingQuestion.correct_option,
        )
    ).all()
    return [_programming_question_schema(q) for q in questions if _programming_question_has_usable_options(q)]


@router.get("/topics/{topic_id}/questions", response_model=list[ProgrammingQuestionSchema])
def list_topic_questions(
    topic_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> list[ProgrammingQuestionSchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = session.get(ProgrammingTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    questions = session.exec(
        select(ProgrammingQuestion)
        .where(ProgrammingQuestion.topic_id == topic_id)
        .order_by(ProgrammingQuestion.id)
    ).all()
    questions = [question for question in questions if _programming_question_has_usable_options(question)]
    return [_programming_question_schema(question) for question in questions]


@router.post("/questions/{question_id}/attempt", response_model=ProgrammingQuestionAttemptResultSchema)
def submit_topic_question_attempt(
    question_id: int,
    payload: ProgrammingQuestionAttemptSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingQuestionAttemptResultSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    question = session.get(ProgrammingQuestion, question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Questão não encontrada.")
    subject = session.get(ProgrammingSubject, question.subject_id)
    if subject is None or subject.child_id != child.id or question.child_id != child.id:
        raise HTTPException(status_code=404, detail="Questão não encontrada.")
    if not _programming_question_has_usable_options(question):
        raise HTTPException(status_code=422, detail="Questão sem alternativas completas. Gere novas questões para este tópico.")

    selected_option = " ".join(payload.selected_option.split())
    if not selected_option:
        raise HTTPException(status_code=422, detail="Selecione uma alternativa.")
    if selected_option not in list(question.options or []):
        raise HTTPException(status_code=422, detail="Alternativa inválida para esta questão.")

    answered_at = datetime.utcnow()
    correct = selected_option == question.correct_option
    question.attempt_count = (question.attempt_count or 0) + 1
    if correct:
        question.correct_count = (question.correct_count or 0) + 1
    else:
        question.error_count = (question.error_count or 0) + 1
    question.last_selected_option = selected_option
    question.last_answered_at = answered_at
    schedule_answer(question, correct, answered_at)
    topic = session.get(ProgrammingTopic, question.topic_id)
    add_daily_activity(
        session,
        child_id=child.id or 0,
        activity_type="question",
        activity_title=f"Questão: {topic.title if topic else subject.name}",
        activity_id=question.id,
        result_score=100.0 if correct else 0.0,
        result_details={
            "area": "diverse" if subject_track(subject) == GENERAL_TRACK else "coding",
            "subject_id": subject.id,
            "subject_name": subject.name,
            "topic_id": question.topic_id,
            "question_id": question.id,
            "question": question.question,
            "selected_option": selected_option,
            "correct": correct,
        },
    )
    session.add(question)
    session.commit()
    session.refresh(question)
    return ProgrammingQuestionAttemptResultSchema(
        question_id=question.id or 0,
        correct=correct,
        attempt_count=question.attempt_count,
        correct_count=question.correct_count,
        error_count=question.error_count,
        last_selected_option=question.last_selected_option or selected_option,
        last_answered_at=question.last_answered_at or answered_at,
        next_review=utc_due(question.next_review),
    )


@router.post("/topics/{topic_id}/questions/generate", response_model=list[ProgrammingQuestionSchema])
def generate_topic_questions(
    topic_id: int,
    payload: GenerateProgrammingQuestionsSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> list[ProgrammingQuestionSchema]:
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = session.get(ProgrammingTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")

    existing_questions = session.exec(
        select(ProgrammingQuestion)
        .where(ProgrammingQuestion.topic_id == topic_id)
        .order_by(ProgrammingQuestion.id)
    ).all()
    existing_prompts = [question.question for question in existing_questions]
    user_context = sanitize_context(payload.context)
    child_id = child.id or 0
    subject_id = subject.id or 0
    subject_name = curriculum_ai_subject_name(session, subject)
    track = subject_track(subject)
    topic_title = topic.title
    ai_content = _topic_question_generation_content(topic)

    scope = shared.subject_scope(session, subject)
    personal = bool((subject.context or "").strip() or user_context)
    lesson = None if personal else shared.find_lesson(session, scope, topic_title)
    ready = shared.pooled_questions(session, lesson, topic, child_id, existing_prompts)
    if ready:
        try:
            session.commit()
        except IntegrityError:
            # The same request ran twice: fall through to what the first one saved.
            session.rollback()
            raise HTTPException(status_code=409, detail="Estas questões já foram adicionadas. Atualize a página.") from None
        for question in ready:
            session.refresh(question)
        return [_programming_question_schema(question) for question in ready]
    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.",
        )

    session.rollback()
    try:
        raw_questions = generate_additional_topic_questions(
            subject_name=subject_name,
            topic_title=topic_title,
            ai_content=ai_content,
            existing_questions=existing_prompts,
            user_context=user_context,
            ai_config=ai_config,
            track=track,
        )
        validate_programming_question_batch(
            raw_questions,
            expected_count=5,
            existing_questions=existing_prompts,
        )
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    created: list[ProgrammingQuestion] = []
    with _generation_lock(session, "topic_question", topic_id):
        try:
            current_topic = session.get(ProgrammingTopic, topic_id)
            if current_topic is None:
                raise HTTPException(status_code=404, detail="Tópico não encontrado.")
            current_subject = session.get(ProgrammingSubject, current_topic.subject_id)
            if (
                current_subject is None
                or current_subject.id != subject_id
                or current_subject.child_id != child_id
            ):
                raise HTTPException(status_code=404, detail="Tópico não encontrado.")
            current_questions = session.exec(
                select(ProgrammingQuestion)
                .where(ProgrammingQuestion.topic_id == topic_id)
                .order_by(ProgrammingQuestion.id)
            ).all()
            created = _persist_programming_questions(
                session,
                child_id=child_id,
                subject_id=subject_id,
                topic_id=topic_id,
                raw_questions=raw_questions,
                existing_questions=[question.question for question in current_questions],
            )
            session.commit()
        except ValueError as exc:
            session.rollback()
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        except IntegrityError as exc:
            session.rollback()
            raise HTTPException(status_code=409, detail="A IA tentou repetir uma questão deste tópico. Tente gerar novamente.") from exc
        except HTTPException:
            session.rollback()
            raise
        except Exception:
            session.rollback()
            raise

    if not personal and shared.trusted_provider(ai_config):
        shared.remember_questions(
            session,
            shared.find_lesson(session, scope, topic_title),
            session.get(ProgrammingTopic, topic_id),
            existing_prompts,
            created,
        )
    for question in created:
        session.refresh(question)
    return [_programming_question_schema(question) for question in created]


@router.delete("/topics/{topic_id}", status_code=204)
def delete_coding_topic(
    topic_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> None:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = session.get(ProgrammingTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    questions = session.exec(select(ProgrammingQuestion).where(ProgrammingQuestion.topic_id == topic_id)).all()
    for question in questions:
        session.delete(question)
    flashcards = session.exec(select(ProgrammingFlashcard).where(ProgrammingFlashcard.topic_id == topic_id)).all()
    for fc in flashcards:
        for ri in session.exec(select(CodingReviewItem).where(CodingReviewItem.flashcard_id == fc.id)).all():
            session.delete(ri)
        session.delete(fc)
    session.delete(topic)
    session.commit()


@router.post("/topics/{topic_id}/generate", response_model=ProgrammingTopicSchema)
def generate_coding_topic_content(
    topic_id: int,
    request: Request,
    payload: GenerateProgrammingTopicContentSchema | None = None,
    session: Session = Depends(get_session),
) -> ProgrammingTopicSchema:
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = session.get(ProgrammingTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    scope = shared.subject_scope(session, subject)
    personal = bool((subject.context or "").strip() or ((payload.context if payload else "") or "").strip())
    first_time = not topic.ai_content
    # Only the first writing is reused: "generate again" asks for a different lesson.
    ready = shared.find_lesson(session, scope, topic.title) if first_time and not personal else None
    if ready is not None:
        shared.copy_lesson(session, ready, topic, child.id or 0)
        session.commit()
        session.refresh(topic)
        return _programming_topic_schema(session, topic)
    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(status_code=422, detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.")
    try:
        context_text = re.sub(r"\s+", " ", ((payload.context if payload else "") or "").strip())[:1000]
        # The subject-level context always applies; per-request instructions refine it.
        context_text = "\n".join(part for part in ((subject.context or "").strip(), context_text) if part)
        sibling_topics = sorted(
            session.exec(select(ProgrammingTopic).where(ProgrammingTopic.subject_id == topic.subject_id)).all(),
            key=lambda t: t.order_index,
        )
        previous_topics = [t for t in sibling_topics if t.order_index < topic.order_index]
        content = generate_topic_ai_content(
            subject_name=curriculum_ai_subject_name(session, subject),
            topic_title=topic.title,
            ai_config=ai_config,
            previous_context=build_topic_history_context(previous_topics, exclude_topic_id=topic.id),
            user_context=context_text,
            track=subject_track(subject),
        )
        content = validate_initial_topic_content(
            content,
            require_code=subject_track(subject) == PROGRAMMING_TRACK,
        )
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    topic.ai_content = content.model_dump(exclude_none=True)
    # New content means new steps: an old position or star would point elsewhere.
    topic.reading_progress = None
    topic.updated_at = datetime.utcnow()
    session.add(topic)
    existing_fcs = session.exec(select(ProgrammingFlashcard).where(ProgrammingFlashcard.topic_id == topic_id)).all()
    for fc in existing_fcs:
        for ri in session.exec(select(CodingReviewItem).where(CodingReviewItem.flashcard_id == fc.id)).all():
            session.delete(ri)
        session.delete(fc)
    session.flush()
    for fc_draft in content.flashcards:
        fc = ProgrammingFlashcard(
            topic_id=topic_id,
            subject_id=subject.id or 0,
            child_id=child.id or 0,
            front=fc_draft.front[:500],
            back=fc_draft.back[:2000],
            code_example=(fc_draft.code_example or "")[:3000] or None,
            created_at=datetime.utcnow(),
        )
        session.add(fc)
        session.flush()
        seed_coding_review_item(session, child.id or 0, fc.id or 0)
    session.commit()
    if (
        first_time
        and not personal
        and shared.trusted_provider(ai_config)
        and shared.follows_course(shared.find_course(session, scope), [item.title for item in previous_topics])
    ):
        _share_new_lesson(session, scope, topic)
    session.refresh(topic)
    return _programming_topic_schema(session, topic)


@router.get("/topics/{topic_id}/flashcards", response_model=list[ProgrammingFlashcardSchema])
def list_topic_flashcards(
    topic_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> list[ProgrammingFlashcardSchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = session.get(ProgrammingTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    flashcards = session.exec(select(ProgrammingFlashcard).where(ProgrammingFlashcard.topic_id == topic_id)).all()
    return [
        ProgrammingFlashcardSchema(
            id=fc.id or 0, topic_id=fc.topic_id, subject_id=fc.subject_id,
            front=fc.front, back=fc.back, code_example=fc.code_example,
            created_at=fc.created_at,
        )
        for fc in flashcards
    ]


@router.post("/topics/{topic_id}/flashcards/generate", response_model=list[ProgrammingFlashcardSchema])
def generate_additional_coding_flashcards(
    topic_id: int,
    payload: GenerateAdditionalFlashcardsSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> list[ProgrammingFlashcardSchema]:
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = session.get(ProgrammingTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    ai_content = _validate_topic_lesson_content(topic.ai_content)

    existing_fcs = session.exec(
        select(ProgrammingFlashcard).where(ProgrammingFlashcard.topic_id == topic_id)
    ).all()
    existing_fronts = [flashcard.front for flashcard in existing_fcs]
    user_context = sanitize_context(payload.context)
    child_id = child.id or 0
    subject_id = subject.id or 0
    subject_name = curriculum_ai_subject_name(session, subject)
    track = subject_track(subject)
    topic_title = topic.title

    scope = shared.subject_scope(session, subject)
    personal = bool((subject.context or "").strip() or user_context)
    lesson = None if personal else shared.find_lesson(session, scope, topic_title)
    ready = shared.pooled_flashcards(session, lesson, topic, child_id, existing_fronts)
    if ready:
        session.commit()
        for flashcard in ready:
            session.refresh(flashcard)
        return [ProgrammingFlashcardSchema.model_validate(flashcard) for flashcard in ready]
    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(
            status_code=422,
            detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.",
        )

    # Do not keep a database transaction open during the external AI call.
    session.rollback()
    try:
        raw_flashcards = generate_additional_topic_flashcards(
            subject_name=subject_name,
            topic_title=topic_title,
            ai_content=ai_content,
            existing_fronts=existing_fronts,
            user_context=user_context,
            ai_config=ai_config,
            track=track,
        )
        validate_additional_topic_flashcards(
            raw_flashcards,
            existing_fronts=existing_fronts,
            ai_content=ai_content,
            require_code=track == PROGRAMMING_TRACK,
        )
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    created: list[ProgrammingFlashcard] = []
    with _generation_lock(session, "topic_flashcard", topic_id):
        try:
            current_topic = session.get(ProgrammingTopic, topic_id)
            if current_topic is None:
                raise HTTPException(status_code=404, detail="Tópico não encontrado.")
            current_subject = session.get(ProgrammingSubject, current_topic.subject_id)
            if (
                current_subject is None
                or current_subject.id != subject_id
                or current_subject.child_id != child_id
            ):
                raise HTTPException(status_code=404, detail="Tópico não encontrado.")
            current_ai_content = _validate_topic_lesson_content(current_topic.ai_content)
            current_fcs = session.exec(
                select(ProgrammingFlashcard).where(
                    ProgrammingFlashcard.topic_id == topic_id
                )
            ).all()
            current_fronts = [flashcard.front for flashcard in current_fcs]
            validated_flashcards = validate_additional_topic_flashcards(
                raw_flashcards,
                existing_fronts=current_fronts,
                ai_content=current_ai_content,
                require_code=track == PROGRAMMING_TRACK,
            )

            now = datetime.utcnow()
            for card in validated_flashcards:
                flashcard = ProgrammingFlashcard(
                    topic_id=topic_id,
                    subject_id=subject_id,
                    child_id=child_id,
                    front=card.front,
                    back=card.back,
                    code_example=card.code_example,
                    created_at=now,
                )
                session.add(flashcard)
                session.flush()
                seed_coding_review_item(session, child_id, flashcard.id or 0)
                created.append(flashcard)
            session.commit()
        except ValueError as exc:
            session.rollback()
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        except HTTPException:
            session.rollback()
            raise
        except Exception:
            session.rollback()
            raise

    if not personal and shared.trusted_provider(ai_config):
        shared.remember_flashcards(
            session,
            shared.find_lesson(session, scope, topic_title),
            session.get(ProgrammingTopic, topic_id),
            existing_fronts,
            created,
        )
    for flashcard in created:
        session.refresh(flashcard)
    return [ProgrammingFlashcardSchema.model_validate(flashcard) for flashcard in created]


@router.post("/topics/{topic_id}/flashcards", response_model=ProgrammingFlashcardSchema, status_code=201)
def create_topic_flashcard(
    topic_id: int,
    payload: CreateProgrammingFlashcardSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingFlashcardSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    topic = session.get(ProgrammingTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    subject = session.get(ProgrammingSubject, topic.subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    fc = ProgrammingFlashcard(
        topic_id=topic_id,
        subject_id=topic.subject_id,
        child_id=child.id or 0,
        front=payload.front.strip(),
        back=payload.back.strip(),
        code_example=(payload.code_example or "").strip() or None,
        created_at=datetime.utcnow(),
    )
    session.add(fc)
    session.flush()
    seed_coding_review_item(session, child.id or 0, fc.id or 0)
    session.commit()
    session.refresh(fc)
    return ProgrammingFlashcardSchema(
        id=fc.id or 0, topic_id=fc.topic_id, subject_id=fc.subject_id,
        front=fc.front, back=fc.back, code_example=fc.code_example,
        created_at=fc.created_at,
    )


@router.put("/flashcards/{flashcard_id}", response_model=ProgrammingFlashcardSchema)
def update_coding_flashcard(
    flashcard_id: int,
    payload: UpdateProgrammingFlashcardSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingFlashcardSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    fc = session.get(ProgrammingFlashcard, flashcard_id)
    if fc is None or fc.child_id != child.id:
        raise HTTPException(status_code=404, detail="Flashcard não encontrado.")
    if payload.front is not None:
        fc.front = payload.front.strip()
    if payload.back is not None:
        fc.back = payload.back.strip()
    if payload.code_example is not None:
        fc.code_example = payload.code_example.strip() or None
    session.add(fc)
    session.commit()
    session.refresh(fc)
    return ProgrammingFlashcardSchema(
        id=fc.id or 0, topic_id=fc.topic_id, subject_id=fc.subject_id,
        front=fc.front, back=fc.back, code_example=fc.code_example,
        created_at=fc.created_at,
    )


@router.delete("/flashcards/{flashcard_id}", status_code=204)
def delete_coding_flashcard(
    flashcard_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> None:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    fc = session.get(ProgrammingFlashcard, flashcard_id)
    if fc is None or fc.child_id != child.id:
        raise HTTPException(status_code=404, detail="Flashcard não encontrado.")
    for ri in session.exec(select(CodingReviewItem).where(CodingReviewItem.flashcard_id == flashcard_id)).all():
        session.delete(ri)
    session.delete(fc)
    session.commit()


@router.get("/review", response_model=CodingReviewSessionSchema)
def get_coding_review(
    request: Request,
    subject_id: Optional[int] = None,
    limit: int = 20,
    session: Session = Depends(get_session),
) -> CodingReviewSessionSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    if subject_id is not None:
        cards = build_coding_review_cards(session, child.id or 0, subject_id=subject_id, limit=limit)
    else:
        track_subject_ids = set(
            session.exec(
                select(ProgrammingSubject.id).where(
                    ProgrammingSubject.child_id == child.id,
                    *curriculum_scope(
                        request_curriculum_track(request),
                        request_discipline_id(request, session, child.id or 0),
                    ),
                )
            ).all()
        )
        cards = [
            card
            for card in build_coding_review_cards(session, child.id or 0, limit=10_000)
            if card.subject_id in track_subject_ids
        ][:limit]
    return CodingReviewSessionSchema(total_due=len(cards), items=cards)


@router.post("/review/attempt", response_model=CodingReviewResultSchema)
def submit_coding_review_attempt(
    payload: CodingReviewAttemptSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> CodingReviewResultSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    if payload.rating is None and payload.correct is None:
        raise HTTPException(status_code=422, detail="Informe rating (knew/partial/unknown) ou correct.")
    try:
        item = register_coding_review_attempt(
            session=session,
            child_id=child.id or 0,
            review_item_id=payload.review_item_id,
            correct=bool(payload.correct),
            rating=payload.rating,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    flashcard = session.get(ProgrammingFlashcard, item.flashcard_id)
    topic = session.get(ProgrammingTopic, flashcard.topic_id) if flashcard is not None else None
    subject = session.get(ProgrammingSubject, flashcard.subject_id) if flashcard is not None else None
    resolved_rating = payload.rating or ("knew" if payload.correct else "unknown")
    add_daily_activity(
        session,
        child_id=child.id or 0,
        activity_type=curriculum_activity_type(subject, "coding_review"),
        activity_title=(
            f"Revisão de {subject.name if subject_track(subject) == GENERAL_TRACK else 'programação'}: "
            f"{flashcard.front if flashcard else 'card'}"
        ),
        activity_id=item.id,
        result_score=review_rating_score(resolved_rating, payload.correct),
        result_details={
            "review_item_id": item.id,
            "flashcard_id": flashcard.id if flashcard else None,
            "subject_id": flashcard.subject_id if flashcard else None,
            "subject_name": subject.name if subject else None,
            "topic_id": flashcard.topic_id if flashcard else None,
            "topic_title": topic.title if topic else None,
            "rating": resolved_rating,
            "correct": payload.correct,
        },
    )
    session.commit()
    session.refresh(item)
    return CodingReviewResultSchema(
        review_item_id=item.id or 0,
        difficulty_score=item.difficulty_score,
        next_review=item.next_review,
        error_count=item.error_count,
        correct_count=item.correct_count,
    )


def _require_owned_subject(session: Session, child, subject_id: int) -> ProgrammingSubject:
    subject = session.get(ProgrammingSubject, subject_id)
    if subject is None or subject.child_id != child.id:
        raise HTTPException(status_code=404, detail="Matéria não encontrada.")
    return subject


def _deck_config_schema(config: CodingDeckConfig) -> DeckConfigSchema:
    return DeckConfigSchema(
        new_per_day=config.new_per_day,
        max_reviews_per_day=config.max_reviews_per_day,
        learning_steps=config.learning_steps,
        relearning_steps=config.relearning_steps,
        graduating_interval=config.graduating_interval,
        easy_interval=config.easy_interval,
        desired_retention=config.desired_retention,
        maximum_interval=config.maximum_interval,
        insertion_order=config.insertion_order,
        new_cards_ignore_review_limit=config.new_cards_ignore_review_limit,
        leech_threshold=config.leech_threshold,
        leech_action=config.leech_action,
        # show actual weights in the UI; fall back to defaults when unset
        fsrs_parameters=config.fsrs_parameters or fsrs_service.DEFAULT_W_STR,
    )


@router.get("/subjects/{subject_id}/deck", response_model=DeckOverviewSchema)
def get_deck_overview(
    subject_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> DeckOverviewSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    subject = _require_owned_subject(session, child, subject_id)
    config = get_or_create_deck_config(session, child.id or 0, subject_id)
    reset_daily_counters(config)
    now = datetime.utcnow()
    rows = []
    topic_cache: dict[int, ProgrammingTopic | None] = {}
    flashcards = session.exec(
        select(ProgrammingFlashcard).where(
            ProgrammingFlashcard.child_id == child.id,
            ProgrammingFlashcard.subject_id == subject_id,
        )
    ).all()
    for fc in flashcards:
        item = seed_coding_review_item(session, child.id or 0, fc.id or 0)
        if fc.topic_id not in topic_cache:
            topic_cache[fc.topic_id] = session.get(ProgrammingTopic, fc.topic_id)
        rows.append((fc, topic_cache[fc.topic_id], item))
    session.commit()

    stats = compute_deck_stats(rows, config, now)
    cards = [
        DeckCardSchema(
            review_item_id=item.id or 0,
            flashcard_id=fc.id or 0,
            topic_id=fc.topic_id,
            topic_title=(topic.title if topic else "—"),
            front=fc.front,
            back=fc.back,
            code_example=fc.code_example,
            state=item.fsrs_state or "new",
            due=item.next_review,
            interval_label=("novo" if (item.reps or 0) == 0 else fsrs_service.format_interval(
                max((item.next_review - now).total_seconds() / 60.0, 0.0)
            )),
            reps=item.reps or 0,
            lapses=item.lapses or 0,
            suspended=bool(getattr(item, "suspended", False)),
            is_leech=bool(getattr(item, "is_leech", False)),
        )
        for fc, topic, item in rows
    ]
    return DeckOverviewSchema(
        subject_id=subject_id,
        subject_name=subject.name,
        config=_deck_config_schema(config),
        stats=DeckStatsSchema(**stats),
        cards=cards,
    )


@router.put("/subjects/{subject_id}/deck/config", response_model=DeckConfigSchema)
def update_deck_config(
    subject_id: int,
    payload: UpdateDeckConfigSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> DeckConfigSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    _require_owned_subject(session, child, subject_id)
    config = get_or_create_deck_config(session, child.id or 0, subject_id)
    # No setting can be empty: null means "leave it as it is".
    data = payload.model_dump(exclude_none=True)
    for key, value in data.items():
        setattr(config, key, value)
    config.updated_at = datetime.utcnow()
    session.add(config)
    session.commit()
    session.refresh(config)
    return _deck_config_schema(config)


@router.get("/subjects/{subject_id}/deck/study", response_model=DeckStudySessionSchema)
def get_deck_study(
    subject_id: int,
    request: Request,
    limit: int = 50,
    session: Session = Depends(get_session),
) -> DeckStudySessionSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    _require_owned_subject(session, child, subject_id)
    config = get_or_create_deck_config(session, child.id or 0, subject_id)
    reset_daily_counters(config)
    now = datetime.utcnow()
    queue, rows = build_deck_queue(session, child.id or 0, subject_id, config, limit=limit)
    session.commit()
    stats = compute_deck_stats(rows, config, now)
    items = []
    for fc, topic, item in queue:
        items.append(
            DeckStudyCardSchema(
                review_item_id=item.id or 0,
                flashcard_id=fc.id or 0,
                topic_title=(topic.title if topic else "—"),
                front=fc.front,
                back=fc.back,
                code_example=fc.code_example,
                state=item.fsrs_state or "new",
                previews=preview_for_item(item, config, now),
            )
        )
    return DeckStudySessionSchema(stats=DeckStatsSchema(**stats), items=items)


@router.post("/deck/attempt", response_model=DeckAttemptResultSchema)
def submit_deck_attempt(
    payload: DeckAttemptSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> DeckAttemptResultSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    item = session.get(CodingReviewItem, payload.review_item_id)
    if item is None or item.child_id != child.id:
        raise HTTPException(status_code=404, detail="Card não encontrado.")
    fc = session.get(ProgrammingFlashcard, item.flashcard_id)
    if fc is None:
        raise HTTPException(status_code=404, detail="Card não encontrado.")
    config = get_or_create_deck_config(session, child.id or 0, fc.subject_id)
    reset_daily_counters(config)
    try:
        item = apply_deck_attempt(session, child.id or 0, payload.review_item_id, payload.rating, config)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    topic = session.get(ProgrammingTopic, fc.topic_id)
    subject = session.get(ProgrammingSubject, fc.subject_id)
    add_daily_activity(
        session,
        child_id=child.id or 0,
        activity_type=curriculum_activity_type(subject, "flashcard"),
        activity_title=f"Flashcard: {fc.front}",
        activity_id=fc.id,
        result_score=deck_rating_score(payload.rating),
        result_details={
            "review_item_id": item.id,
            "flashcard_id": fc.id,
            "subject_id": fc.subject_id,
            "subject_name": subject.name if subject else None,
            "topic_id": fc.topic_id,
            "topic_title": topic.title if topic else None,
            "rating": payload.rating,
            "state": item.fsrs_state,
        },
    )
    session.commit()
    session.refresh(item)
    session.refresh(config)
    now = datetime.utcnow()
    rows = []
    flashcards = session.exec(
        select(ProgrammingFlashcard).where(
            ProgrammingFlashcard.child_id == child.id,
            ProgrammingFlashcard.subject_id == fc.subject_id,
        )
    ).all()
    for f in flashcards:
        ri = seed_coding_review_item(session, child.id or 0, f.id or 0)
        rows.append((f, None, ri))
    stats = compute_deck_stats(rows, config, now)
    return DeckAttemptResultSchema(
        review_item_id=item.id or 0,
        state=item.fsrs_state or "new",
        next_review=item.next_review,
        interval_label=fsrs_service.format_interval(max((item.next_review - now).total_seconds() / 60.0, 0.0)),
        stats=DeckStatsSchema(**stats),
    )


@router.post("/subjects/{subject_id}/deck/cards", response_model=ProgrammingFlashcardSchema, status_code=201)
def create_deck_card(
    subject_id: int,
    payload: CreateDeckCardSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ProgrammingFlashcardSchema:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    _require_owned_subject(session, child, subject_id)
    topic: ProgrammingTopic | None = None
    if payload.topic_id is not None:
        topic = session.get(ProgrammingTopic, payload.topic_id)
        if topic is None or topic.subject_id != subject_id:
            raise HTTPException(status_code=404, detail="Tópico não encontrado.")
    if topic is None:
        # Attach to (or create) a default "Cards avulsos" topic for this subject.
        topics = session.exec(
            select(ProgrammingTopic).where(ProgrammingTopic.subject_id == subject_id)
        ).all()
        topic = next((t for t in topics if t.title == "Cards avulsos"), None)
        if topic is None:
            now = datetime.utcnow()
            topic = ProgrammingTopic(
                subject_id=subject_id,
                title="Cards avulsos",
                order_index=len(topics),
                created_at=now,
                updated_at=now,
            )
            session.add(topic)
            session.flush()
    fc = ProgrammingFlashcard(
        topic_id=topic.id or 0,
        subject_id=subject_id,
        child_id=child.id or 0,
        front=payload.front.strip(),
        back=payload.back.strip(),
        code_example=(payload.code_example or "").strip() or None,
        created_at=datetime.utcnow(),
    )
    session.add(fc)
    session.flush()
    seed_coding_review_item(session, child.id or 0, fc.id or 0)
    session.commit()
    session.refresh(fc)
    return ProgrammingFlashcardSchema(
        id=fc.id or 0, topic_id=fc.topic_id, subject_id=fc.subject_id,
        front=fc.front, back=fc.back, code_example=fc.code_example,
        created_at=fc.created_at,
    )


def _build_leetcode_method_schema(m: LeetCodeMethod) -> LeetCodeMethodSchema:
    return LeetCodeMethodSchema(
        id=m.id or 0, name=m.name, category=m.category, language=m.language,
        explanation=m.explanation, code_example=m.code_example,
        example_output=m.example_output, complexity_time=m.complexity_time,
        complexity_space=m.complexity_space, order_index=m.order_index,
        created_at=m.created_at,
    )


@router.get("/leetcode", response_model=list[LeetCodeMethodSchema])
def list_leetcode_methods(
    request: Request,
    session: Session = Depends(get_session),
) -> list[LeetCodeMethodSchema]:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    methods = sorted(
        session.exec(select(LeetCodeMethod).where(LeetCodeMethod.child_id == child.id)).all(),
        key=lambda m: m.order_index,
    )
    return [_build_leetcode_method_schema(m) for m in methods]


@router.post("/leetcode/generate", response_model=LeetCodeMethodSchema, status_code=201)
def generate_leetcode_method_endpoint(
    payload: GenerateLeetCodeMethodRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> LeetCodeMethodSchema:
    user_session = require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    ai_config = _get_user_ai_config(user_session, session)
    if ai_config is None:
        raise HTTPException(status_code=422, detail="Configuração de IA não encontrada. Configure sua chave de API em Configurações.")
    existing = sorted(
        session.exec(select(LeetCodeMethod).where(LeetCodeMethod.child_id == child.id)).all(),
        key=lambda m: m.order_index,
    )
    try:
        data = generate_leetcode_method(
            existing_names=[m.name for m in existing],
            hint=payload.hint,
            language=payload.language,
            ai_config=ai_config,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    method = LeetCodeMethod(
        child_id=child.id or 0,
        name=data["name"],
        category=data["category"],
        language=payload.language,
        explanation=data["explanation"],
        code_example=data["code_example"],
        example_output=data["example_output"],
        complexity_time=data["complexity_time"],
        complexity_space=data["complexity_space"],
        order_index=len(existing),
        created_at=datetime.utcnow(),
    )
    session.add(method)
    session.flush()
    add_daily_activity(
        session,
        child_id=child.id or 0,
        activity_type="leetcode",
        activity_title=f"LeetCode: {method.name}",
        activity_id=method.id,
        result_details={
            "action": "method_generated",
            "language": method.language,
            "category": method.category,
        },
    )
    session.commit()
    session.refresh(method)
    return _build_leetcode_method_schema(method)


@router.delete("/leetcode/{method_id}", status_code=204)
def delete_leetcode_method(
    method_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> None:
    require_parent_session(request, session)
    child = get_requested_child(request=request, session=session)
    method = session.get(LeetCodeMethod, method_id)
    if method is None or method.child_id != child.id:
        raise HTTPException(status_code=404, detail="Método não encontrado.")
    session.delete(method)
    session.commit()
