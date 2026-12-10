from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from pydantic import ValidationError
from sqlmodel import Session, select

from models.database import CodingDeckConfig, CodingReviewItem, ProgrammingFlashcard, ProgrammingTopic
from schemas.schemas import CodingReviewCardSchema, TopicAIContentSchema
from services import fsrs_service
from services.fsrs_service import CardState, DeckOptions, parse_steps
from services.phrase_generator_service import AIProviderConfig, PhraseGenerationService
from services.ai_flashcard_service import (
    ValidatedCard,
    normalize_front,
    sanitize_context,
    validate_card_batch,
)

_phrase_service = PhraseGenerationService()

VALID_TOPIC_STATUSES = {"not_started", "studied", "mastered"}
MAX_ADDITIONAL_FLASHCARD_PROMPT_CHARS = 40_000
MAX_EXISTING_FLASHCARD_FRONTS = 100
MAX_ADDITIONAL_QUESTION_PROMPT_CHARS = 40_000
MAX_EXISTING_QUESTION_PROMPTS = 150
MAX_READING_DEEPEN_PROMPT_CHARS = 24_000
MAX_TOPIC_SUMMARY_PROMPT_CHARS = 24_000
MAX_TOPIC_SUMMARY_DIGEST_CHARS = 20_000
# A topic sheet is one screen: six bullets and the classic traps. The subject
# sheet is the join of these, so keeping each one short is what keeps the
# whole revision readable.
MAX_TOPIC_SUMMARY_CHARS = 4_000
SUMMARY_MAX_BULLETS = 6
SUMMARY_MAX_WORDS_PER_BULLET = 20
SUMMARY_MAX_TRAPS = 3


@dataclass(frozen=True)
class ValidatedProgrammingQuestion:
    question: str
    options: list[str]
    correct_option: str
    explanation: str
    question_key: str


# ── SM-2 helpers ──────────────────────────────────────────────────────────────

def compute_coding_review_priority(item: CodingReviewItem, now: datetime | None = None) -> float:
    now = now or datetime.utcnow()
    overdue_hours = 0.0
    if item.next_review <= now:
        overdue_hours = (now - item.next_review).total_seconds() / 3600
    return (
        item.difficulty_score * 5
        + item.error_count * 1.8
        + max(item.attempt_count - item.correct_count, 0) * 0.5
        + min(overdue_hours, 12)
        - item.streak * 0.35
    )


_REVIEW_SCHEDULE_HOURS = [4, 12, 24, 72, 168]


def register_coding_review_attempt(
    session: Session,
    child_id: int,
    review_item_id: int,
    correct: bool = True,
    rating: str | None = None,
) -> CodingReviewItem:
    item = session.get(CodingReviewItem, review_item_id)
    if item is None or item.child_id != child_id:
        raise ValueError(f"CodingReviewItem {review_item_id} not found for child {child_id}")
    now = datetime.utcnow()
    item.last_reviewed = now
    item.attempt_count += 1
    effective = rating or ("knew" if correct else "unknown")
    if effective == "knew":
        item.correct_count += 1
        item.streak += 1
        item.difficulty_score = max(
            0.1,
            item.difficulty_score - 0.12 - min(item.streak, 3) * 0.03,
        )
        base_hours = _REVIEW_SCHEDULE_HOURS[min(item.streak - 1, len(_REVIEW_SCHEDULE_HOURS) - 1)]
        spacing_multiplier = max(0.5, 1.15 - item.difficulty_score)
        item.next_review = now + timedelta(hours=base_hours * spacing_multiplier)
    elif effective == "partial":
        # Parcial/dúvida: não zera o streak nem conta acerto; fica um pouco
        # mais difícil e volta cedo (~1/3 do intervalo de quem sabia).
        item.difficulty_score = min(1.0, item.difficulty_score + 0.08)
        base_hours = _REVIEW_SCHEDULE_HOURS[min(max(item.streak, 1) - 1, len(_REVIEW_SCHEDULE_HOURS) - 1)]
        item.next_review = now + timedelta(hours=max(2.0, base_hours * 0.35))
    else:
        item.error_count += 1
        item.streak = 0
        item.difficulty_score = min(1.0, item.difficulty_score + 0.25)
        retry_minutes = 5 if item.error_count >= 3 else 15
        item.next_review = now + timedelta(minutes=retry_minutes)
    session.add(item)
    return item


def build_coding_review_cards(
    session: Session,
    child_id: int,
    subject_id: int | None = None,
    limit: int = 20,
) -> list[CodingReviewCardSchema]:
    now = datetime.utcnow()
    items = session.exec(
        select(CodingReviewItem).where(
            CodingReviewItem.child_id == child_id,
            CodingReviewItem.next_review <= now,
        )
    ).all()
    if subject_id is not None:
        filtered = []
        for item in items:
            fc = session.get(ProgrammingFlashcard, item.flashcard_id)
            if fc and fc.subject_id == subject_id:
                filtered.append(item)
        items = filtered
    items_sorted = sorted(items, key=lambda i: compute_coding_review_priority(i, now), reverse=True)
    cards: list[CodingReviewCardSchema] = []
    for item in items_sorted[:limit]:
        fc = session.get(ProgrammingFlashcard, item.flashcard_id)
        if fc is None:
            continue
        cards.append(
            CodingReviewCardSchema(
                review_item_id=item.id or 0,
                flashcard_id=fc.id or 0,
                subject_id=fc.subject_id,
                front=fc.front,
                back=fc.back,
                code_example=fc.code_example,
                difficulty_score=item.difficulty_score,
                error_count=item.error_count,
            )
        )
    return cards


def count_due_coding_items(session: Session, child_id: int, subject_id: int | None = None) -> int:
    return len(build_coding_review_cards(session, child_id, subject_id=subject_id, limit=10_000))


def seed_coding_review_item(session: Session, child_id: int, flashcard_id: int) -> CodingReviewItem:
    existing = session.exec(
        select(CodingReviewItem).where(
            CodingReviewItem.child_id == child_id,
            CodingReviewItem.flashcard_id == flashcard_id,
        )
    ).first()
    if existing:
        return existing
    item = CodingReviewItem(
        flashcard_id=flashcard_id,
        child_id=child_id,
        next_review=datetime.utcnow(),
    )
    session.add(item)
    return item


# ── Flashcard deck (Anki-style FSRS scheduling) ────────────────────────────────

RATING_TO_GRADE = {"again": 1, "hard": 2, "good": 3, "easy": 4}


def get_or_create_deck_config(session: Session, child_id: int, subject_id: int) -> CodingDeckConfig:
    config = session.exec(
        select(CodingDeckConfig).where(
            CodingDeckConfig.child_id == child_id,
            CodingDeckConfig.subject_id == subject_id,
        )
    ).first()
    if config is None:
        config = CodingDeckConfig(child_id=child_id, subject_id=subject_id)
        session.add(config)
        session.flush()
    return config


def reset_daily_counters(config: CodingDeckConfig, today: date | None = None) -> CodingDeckConfig:
    today = today or date.today()
    if config.counter_date != today:
        config.counter_date = today
        config.new_done_today = 0
        config.reviews_done_today = 0
    return config


def deck_options(config: CodingDeckConfig) -> DeckOptions:
    return DeckOptions(
        learning_steps=parse_steps(config.learning_steps, (1.0, 10.0)),
        relearning_steps=parse_steps(config.relearning_steps, (10.0,)),
        graduating_interval=config.graduating_interval,
        easy_interval=config.easy_interval,
        desired_retention=config.desired_retention,
        maximum_interval=config.maximum_interval,
    )


def deck_weights(config: CodingDeckConfig) -> list[float] | None:
    return fsrs_service.parse_weights(getattr(config, "fsrs_parameters", "") or "")


def _card_state(item: CodingReviewItem) -> CardState:
    return CardState(
        state=item.fsrs_state or "new",
        stability=item.stability or 0.0,
        difficulty=item.fsrs_difficulty or 0.0,
        reps=item.reps or 0,
        lapses=item.lapses or 0,
        learning_step=item.learning_step or 0,
        scheduled_days=item.scheduled_days or 0,
        last_reviewed=item.last_reviewed,
    )


def _apply_state(item: CodingReviewItem, result: fsrs_service.ScheduleResult) -> None:
    state = result.state
    item.fsrs_state = state.state
    item.stability = state.stability
    item.fsrs_difficulty = state.difficulty
    item.reps = state.reps
    item.lapses = state.lapses
    item.learning_step = state.learning_step
    item.scheduled_days = state.scheduled_days
    item.next_review = result.due
    item.last_reviewed = result.state.last_reviewed or datetime.utcnow()


def _interval_label(item: CodingReviewItem, now: datetime) -> str:
    minutes = max((item.next_review - now).total_seconds() / 60.0, 0.0)
    return fsrs_service.format_interval(minutes)


def _subject_review_items(session: Session, child_id: int, subject_id: int):
    """Return (flashcard, topic, review_item) tuples for every card in a subject."""
    flashcards = session.exec(
        select(ProgrammingFlashcard).where(
            ProgrammingFlashcard.child_id == child_id,
            ProgrammingFlashcard.subject_id == subject_id,
        )
    ).all()
    rows = []
    topic_cache: dict[int, ProgrammingTopic | None] = {}
    for fc in flashcards:
        item = seed_coding_review_item(session, child_id, fc.id or 0)
        if fc.topic_id not in topic_cache:
            topic_cache[fc.topic_id] = session.get(ProgrammingTopic, fc.topic_id)
        rows.append((fc, topic_cache[fc.topic_id], item))
    return rows


def compute_deck_stats(rows, config: CodingDeckConfig, now: datetime | None = None) -> dict:
    now = now or datetime.utcnow()
    total = len(rows)
    new = learning = review_due = 0
    for _fc, _topic, item in rows:
        if getattr(item, "suspended", False):
            continue
        state = item.fsrs_state or "new"
        if state == "new" or (item.reps or 0) == 0:
            new += 1
        elif state in ("learning", "relearning"):
            learning += 1
        elif item.next_review <= now:
            review_due += 1
    new_left = max(0, config.new_per_day - config.new_done_today)
    reviews_left = max(0, config.max_reviews_per_day - config.reviews_done_today)
    return {
        "total": total,
        "new": new,
        "learning": learning,
        "review_due": review_due,
        "new_left_today": new_left,
        "reviews_left_today": reviews_left,
    }


def build_deck_queue(session: Session, child_id: int, subject_id: int, config: CodingDeckConfig, limit: int = 50):
    """Build a study queue respecting daily caps and learning steps (Anki-style)."""
    now = datetime.utcnow()
    rows = _subject_review_items(session, child_id, subject_id)
    new_left = max(0, config.new_per_day - config.new_done_today)
    reviews_left = max(0, config.max_reviews_per_day - config.reviews_done_today)

    learning_due, reviews, news = [], [], []
    for fc, topic, item in rows:
        if getattr(item, "suspended", False):
            continue
        state = item.fsrs_state or "new"
        if state == "new" or (item.reps or 0) == 0:
            news.append((fc, topic, item))
        elif state in ("learning", "relearning"):
            if item.next_review <= now:
                learning_due.append((fc, topic, item))
        elif item.next_review <= now:
            reviews.append((fc, topic, item))

    learning_due.sort(key=lambda r: r[2].next_review)
    reviews.sort(key=lambda r: compute_coding_review_priority(r[2], now), reverse=True)
    if getattr(config, "insertion_order", "sequential") == "random":
        import random
        random.shuffle(news)
    else:
        news.sort(key=lambda r: r[0].id or 0)

    # When new cards must respect the review limit, stop introducing them once
    # the daily review budget is exhausted (Anki "new cards ignore review limit").
    if not getattr(config, "new_cards_ignore_review_limit", False) and reviews_left <= 0:
        new_left = 0

    queue = learning_due + reviews[:reviews_left] + news[:new_left]
    return queue[:limit], rows


def preview_for_item(item: CodingReviewItem, config: CodingDeckConfig, now: datetime | None = None) -> dict:
    return fsrs_service.preview_intervals(_card_state(item), deck_options(config), now=now, w=deck_weights(config))


def apply_deck_attempt(
    session: Session, child_id: int, review_item_id: int, rating: str, config: CodingDeckConfig
) -> CodingReviewItem:
    item = session.get(CodingReviewItem, review_item_id)
    if item is None or item.child_id != child_id:
        raise ValueError(f"CodingReviewItem {review_item_id} not found for child {child_id}")
    grade = RATING_TO_GRADE.get(rating)
    if grade is None:
        raise ValueError(f"Invalid rating: {rating}")
    now = datetime.utcnow()
    pre_state = item.fsrs_state or "new"
    was_new = pre_state == "new" or (item.reps or 0) == 0

    result = fsrs_service.schedule(_card_state(item), grade, deck_options(config), now=now, w=deck_weights(config))
    _apply_state(item, result)
    # keep legacy fields roughly in sync for the old "Revisar" view
    item.attempt_count += 1
    item.last_rating = rating
    if rating == "again":
        item.error_count += 1
        item.streak = 0
    else:
        item.correct_count += 1
        item.streak += 1

    # Leech detection: a card lapsing too often gets tagged or suspended (Anki-style).
    threshold = getattr(config, "leech_threshold", 0) or 0
    if threshold > 0 and item.lapses >= threshold and not item.is_leech:
        item.is_leech = True
        if getattr(config, "leech_action", "tag") == "suspend":
            item.suspended = True

    reset_daily_counters(config, now.date())
    if was_new:
        config.new_done_today += 1
    elif pre_state == "review":
        config.reviews_done_today += 1
    config.updated_at = now
    session.add(item)
    session.add(config)
    return item


# ── AI generation ─────────────────────────────────────────────────────────────

_SYSTEM_TEXT = (
    "You are an expert programming educator. "
    "Return ONLY valid JSON with no markdown fences, no commentary, and no extra keys. "
    "The JSON must match the schema exactly."
)

_TOPIC_PROMPT_TEMPLATE = """\
Create educational content for a programming topic.

Subject: {subject_name}
Topic request: {topic_request}

Return a JSON object with exactly this schema:
{{
  "title": "string (concise programming topic title)",
  "sections": [
    {{ "title": "string", "body": "string (markdown-style text OK)", "code_example": "string or null" }}
  ],
  "quiz": [
    {{
      "id": 1,
      "question": "string",
      "options": ["Usar AWS X-Ray para rastreamento distribuído", "Guardar logs apenas no console local", "Desativar tracing para reduzir métricas", "Usar uma única chave IAM root"],
      "correct_option": "exact text of the correct option",
      "explanation": "string"
    }}
  ],
  "flashcards": [
    {{ "front": "string (technical interview question, max 120 chars)", "back": "string (explanation, max 400 chars)", "code_example": "nonblank string copied from a section" }}
  ]
}}

Rules:
- When no explicit topic title is supplied, choose a concise, progressive title based on the subject and study continuity
- When an explicit topic title is supplied, return that exact title
- sections: 3 to 5 items (introduction, key concepts, code examples, when to use, common pitfalls)
- quiz: exactly 5 questions with 4 options each
- Quiz options must be complete answer texts, never only labels such as "A", "B", "C", or "D"
- Quiz correct_option must be the exact complete answer text, never only the option letter
- flashcards: exactly 5 flashcards covering key concepts
- Every flashcard front must be phrased as a technical interview question
- Flashcards must test concepts taught in sections from this same JSON response
- Every flashcard must contain a nonblank code_example
- Reuse relevant code: copy the exact code_example excerpt from one of the sections for every flashcard
- A flashcard code_example must contain at least 4 non-whitespace characters including a letter or number
- Prefer reasoning, trade-offs, debugging, common pitfalls, and practical application over definitions
- All explanatory text in Portuguese (Brazil); code and technical identifiers stay in English
- code_example uses the programming language of the subject
{previous_context}"""

# "Outras matérias" (français, direito penal, uma certificação) are studied the
# same way as programming, but a lesson about the passé composé has no code to
# copy into every flashcard. These variants keep the same JSON contract and
# only drop the code requirements.
GENERAL_TRACK = "general"
PROGRAMMING_TRACK = "programming"
CURRICULUM_TRACKS = (PROGRAMMING_TRACK, GENERAL_TRACK)

_GENERAL_SYSTEM_TEXT = (
    "You are an expert teacher who prepares students for exams. "
    "Return ONLY valid JSON with no markdown fences, no commentary, and no extra keys. "
    "The JSON must match the schema exactly."
)

_GENERAL_TOPIC_PROMPT_TEMPLATE = """\
Create educational content for one topic of a study subject.

Subject: {subject_name}
Topic request: {topic_request}

Return a JSON object with exactly this schema:
{{
  "title": "string (concise topic title)",
  "sections": [
    {{ "title": "string", "body": "string (markdown-style text OK)", "code_example": "string or null (a short literal example shown apart)" }}
  ],
  "quiz": [
    {{
      "id": 1,
      "question": "string",
      "options": ["complete answer text", "complete answer text", "complete answer text", "complete answer text"],
      "correct_option": "exact text of the correct option",
      "explanation": "string"
    }}
  ],
  "flashcards": [
    {{ "front": "string (question, max 120 chars)", "back": "string (explanation, max 400 chars)", "code_example": "string or null" }}
  ]
}}

Rules:
- The topics of a subject form a course: when no explicit topic title is supplied, choose the next lesson of that course in a logical study order, fundamentals first, each lesson building on the previous ones
- Keep the suggested title, sections, quiz and flashcards strictly within the subject and its parent discipline named above
- Teach the discipline itself. Never turn a non-programming subject into a programming lesson, even through examples or analogies
- Ignore unrelated topics in the study history when choosing the next lesson; they do not change the subject or discipline
- When an explicit topic title is supplied, return that exact title
- sections: 3 to 5 items (introduction, key concepts, examples, how it is applied or tested, common mistakes)
- code_example is optional: use it only for a short literal example that reads better apart (a sentence in the language being studied, a formula, a legal provision); otherwise null. Never write programming code unless the subject is about programming
- quiz: exactly 5 questions with 4 options each
- Quiz options must be complete answer texts, never only labels such as "A", "B", "C", or "D"
- Quiz correct_option must be the exact complete answer text, never only the option letter
- flashcards: exactly 5 flashcards covering key concepts taught in the sections
- Every flashcard front must be phrased as a question ending with "?"
- Prefer understanding, application, comparisons, and common mistakes over bare definitions
- All explanatory text in Portuguese (Brazil); when the subject is a foreign language, examples stay in that language with a Portuguese translation
{previous_context}"""

_GENERAL_ADDITIONAL_FLASHCARDS_PROMPT_TEMPLATE = """\
Create exactly five additional flashcards for the saved lesson below.

Subject: {subject_name}
Topic: {topic_title}

Saved lesson content:
{ai_content}

Existing flashcard fronts (do not repeat or paraphrase these):
{existing_fronts}

User instructions:
{user_context}

Return a JSON object with exactly this schema:
{{
  "flashcards": [
    {{ "front": "string", "back": "string", "code_example": "string or null" }}
  ]
}}

Rules:
- Return exactly 5 flashcards
- Every front must be phrased as a question ending with "?"
- Test concepts taught in the saved lesson, not unrelated material
- code_example is optional: a short literal example from the lesson, or null
- Prioritize understanding, application, comparisons, and common mistakes over definitions
- All explanatory text must be in Portuguese (Brazil)
"""

_SUBJECT_SUGGESTION_PROMPT_TEMPLATE = """\
Suggest the NEXT subject this student should study.

Area: {area}
Subjects the student already has, oldest first, with progress:
{existing_subjects}

Extra wish from the student:
{user_context}

Return a JSON object with exactly this schema:
{{
  "name": "string (short subject name, max 60 chars)",
  "description": "string (one sentence on what it covers, max 200 chars)",
  "icon_emoji": "string (one emoji)",
  "reason": "string (one sentence on why it comes next in the study order, max 240 chars)"
}}

Rules:
- Follow a logical study order: when the list is empty, suggest the most fundamental starting subject for the area; otherwise the natural next step after what is there
- Never repeat or rename a subject already in the list
- {area_rule}
- All text in Portuguese (Brazil), except proper names
"""

_COURSE_OUTLINE_PROMPT_TEMPLATE = """\
Plan the next lessons of a course.

Subject: {subject_name}
Student notes about the subject: {subject_context}
Lessons the course already has, in order:
{existing_topics}

Extra wish for these lessons:
{user_context}

Return a JSON object with exactly this schema:
{{
  "topics": ["string (lesson title, max 120 chars)"]
}}

Rules:
- Return exactly {count} lesson titles, in the order they should be studied
- Continue from the lessons already in the course; when there are none, start from the very fundamentals
- Each lesson builds on the previous ones, like the syllabus of a good course
- Each title names one focused lesson (not a whole module) and never repeats or rephrases an existing lesson
- {area_rule}
- Titles in Portuguese (Brazil), except proper names and terms of the subject itself
"""

_ADDITIONAL_FLASHCARDS_PROMPT_TEMPLATE = """\
Create exactly five additional flashcards for the saved programming lesson below.

Subject: {subject_name}
Topic: {topic_title}

Saved lesson content (including relevant code):
{ai_content}

Existing flashcard fronts (do not repeat or paraphrase these):
{existing_fronts}

User instructions:
{user_context}

Return a JSON object with exactly this schema:
{{
  "flashcards": [
    {{ "front": "string", "back": "string", "code_example": "nonblank string copied from the saved lesson" }}
  ]
}}

Rules:
- Return exactly 5 flashcards
- Every front must be phrased as a technical interview question
- Test concepts taught in the saved lesson, not unrelated material
- Every flashcard must contain a nonblank code_example copied exactly from the saved lesson
- Prioritize reasoning, trade-offs, debugging, common pitfalls, and practical application over definitions
- All explanatory text must be in Portuguese (Brazil); code and technical identifiers stay in English
"""

_ADDITIONAL_QUESTIONS_PROMPT_TEMPLATE = """\
Create exactly five additional multiple-choice questions for the saved {topic_kind} below.

Subject: {subject_name}
Topic: {topic_title}

Saved topic content:
{ai_content}

Existing question prompts (do not repeat or paraphrase these):
{existing_questions}

User instructions:
{user_context}

Return a JSON object with exactly this schema:
{{
  "questions": [
    {{
      "question": "string",
      "options": ["Usar AWS X-Ray para rastreamento distribuído", "Guardar logs apenas no console local", "Desativar tracing para reduzir métricas", "Usar uma única chave IAM root"],
      "correct_option": "exact text of the correct option",
      "explanation": "string"
    }}
  ]
}}

Rules:
- Return exactly 5 questions
- Each question must have exactly 4 options
- Each option must be a complete answer text, never only a label such as "A", "B", "C", or "D"
- correct_option must exactly match one of the complete option texts, never only the option letter
- Test concepts taught in the saved topic whenever content is available
- Avoid existing prompts and close paraphrases
- Prefer reasoning, trade-offs, debugging, common pitfalls, and exam-style recall
- All explanatory text must be in Portuguese (Brazil); code and technical identifiers stay in English
"""

_READING_DEEPEN_PROMPT_TEMPLATE = """\
Você vai aprofundar uma etapa de leitura de {lesson_kind}.

Matéria: {subject_name}
Tópico: {topic_title}

Etapa atual:
{step_payload}

Dúvida ou contexto do usuário:
{user_question}

Responda em Markdown pronto para copiar no Notion.

Regras:
- Escreva em português do Brasil
- Comece com um título curto em Markdown
- Ensine os conceitos importantes da etapa de forma resumida e objetiva
- Apresente exemplos de cada conceito
- {example_rule}
- {focus_rule}
- Responda diretamente a dúvida do usuário quando ela existir
- Não salve nada, não mencione banco de dados, e não adicione comentários fora do Markdown

Retorne somente JSON válido neste formato:
{{"content": "markdown"}}
"""


_TOPIC_SUMMARY_PROMPT_TEMPLATE = """Você vai escrever a folha de revisão de UM tópico de estudo, para a véspera da prova.

Matéria: {subject_name}
Tópico: {topic_title}
Contexto da matéria: {subject_context}

Conteúdo da aula (seções e questões já praticadas):
{topic_digest}

Objetivo: o MENOR texto possível que ainda cubra o que esse tópico cobra na prova.

Regras:
- Escreva em português do Brasil, em Markdown pronto para copiar no Notion
- NÃO escreva título e não repita o nome do tópico: comece direto no primeiro bullet
- No máximo {max_bullets} bullets, cada um com no máximo {max_words} palavras
- Guarde só o que cai em prova: definições, limites, números, quando usar cada
  conceito ou serviço e diferenças entre alternativas parecidas
- Corte introdução, motivação, história, analogias, exemplos longos e frases de ligação
- Nada de blocos de código, exceto uma linha única quando a sintaxe exata for cobrada
- Se houver pegadinhas clássicas, feche com "### Pegadinhas" e no máximo {max_traps} bullets
- Sem saudação, sem conclusão e sem comentários fora do Markdown

Retorne somente JSON válido neste formato:
{{"content": "markdown"}}
"""


def _normalized_code(value: object) -> str:
    return "".join(str(value or "").split())


def programming_question_key(value: object) -> str:
    normalized = normalize_front(value)
    return hashlib.sha1(normalized.encode("utf-8")).hexdigest()


_OPTION_LABEL_ONLY_RE = re.compile(r"^[A-Da-d][\).:\-]?$")
_OPTION_WITH_LABEL_RE = re.compile(r"^\s*([A-Da-d])[\).:\-]\s+(.+)$")


def _clean_question_text(value: object, *, max_length: int = 500) -> str:
    return " ".join(str(value or "").split())[:max_length].rstrip()


def _option_label(value: object) -> str | None:
    text = _clean_question_text(value)
    if _OPTION_LABEL_ONLY_RE.fullmatch(text):
        return text[:1].upper()
    match = _OPTION_WITH_LABEL_RE.match(text)
    if match:
        return match.group(1).upper()
    return None


def _option_text_without_label(value: object) -> str:
    text = _clean_question_text(value)
    match = _OPTION_WITH_LABEL_RE.match(text)
    if match:
        return _clean_question_text(match.group(2))
    return text


def _normalize_multiple_choice_options(
    raw_options: object,
    raw_correct_option: object,
    *,
    context: str,
) -> tuple[list[str], str]:
    if not isinstance(raw_options, list) or len(raw_options) != 4:
        raise ValueError(f"{context} must have exactly four options")

    label_to_option: dict[str, str] = {}
    options: list[str] = []
    for raw_option in raw_options:
        option = _option_text_without_label(raw_option)
        if not option:
            raise ValueError(f"{context} options must not be empty")
        if _OPTION_LABEL_ONLY_RE.fullmatch(option):
            raise ValueError(f"{context} options must contain answer text, not only labels")
        label = _option_label(raw_option)
        if label:
            label_to_option[label] = option
        options.append(option)

    option_keys = [normalize_front(option) for option in options]
    if len(set(option_keys)) != 4:
        raise ValueError(f"{context} options must be unique")

    correct_option = _option_text_without_label(raw_correct_option)
    correct_label = _option_label(raw_correct_option)
    if correct_label and correct_label in label_to_option:
        correct_option = label_to_option[correct_label]
    if not correct_option or _OPTION_LABEL_ONLY_RE.fullmatch(correct_option):
        raise ValueError(f"{context} correct_option must contain the full answer text")
    if correct_option not in options:
        raise ValueError(f"{context} correct_option must match one option")
    return options, correct_option


def _question_record(raw_question: object) -> Mapping[str, object]:
    if isinstance(raw_question, Mapping):
        return raw_question
    model_dump = getattr(raw_question, "model_dump", None)
    if callable(model_dump):
        dumped = model_dump(mode="python")
        if isinstance(dumped, Mapping):
            return dumped
    raise ValueError("Each programming question must be a JSON object")


def validate_programming_question_batch(
    raw_questions: list[object],
    *,
    expected_count: int,
    existing_questions: list[str],
) -> list[ValidatedProgrammingQuestion]:
    if not isinstance(raw_questions, list) or len(raw_questions) != expected_count:
        raise ValueError(f"Exactly {expected_count} programming questions are required")

    existing_keys = {programming_question_key(question) for question in existing_questions}
    batch_keys: set[str] = set()
    validated: list[ValidatedProgrammingQuestion] = []
    for raw_question in raw_questions:
        record = _question_record(raw_question)
        question = " ".join(str(record.get("question") or "").split())[:1000].rstrip()
        explanation = " ".join(str(record.get("explanation") or "").split())[:2000].rstrip()
        raw_options = record.get("options")
        if not question or not explanation:
            raise ValueError("Programming questions and explanations must not be empty")
        options, correct_option = _normalize_multiple_choice_options(
            raw_options,
            record.get("correct_option"),
            context="Programming question",
        )
        question_key = programming_question_key(question)
        if not question_key or question_key in existing_keys or question_key in batch_keys:
            raise ValueError("Programming questions must be unique for the topic")
        batch_keys.add(question_key)
        validated.append(
            ValidatedProgrammingQuestion(
                question=question,
                options=options,
                correct_option=correct_option,
                explanation=explanation,
                question_key=question_key,
            )
        )

    return validated


def validate_initial_topic_content(
    value: object, *, require_title: bool = False, require_code: bool = True
) -> TopicAIContentSchema:
    """Validate the strict, single-response lesson contract used for new AI topics.

    ``require_code`` is off for general subjects: their flashcards may carry a
    short example, but a lesson on French grammar has no code to point at.
    """
    try:
        if isinstance(value, TopicAIContentSchema):
            content = value
        else:
            content = TopicAIContentSchema.model_validate(value)
    except ValidationError as exc:
        raise ValueError("AI topic content does not match the required schema") from exc

    title = str(content.title or "").strip()
    if require_title and not title:
        raise ValueError("AI topic content must contain a suggested title")
    if len(title) > 200:
        raise ValueError("AI topic title must contain at most 200 characters")
    content.title = title or None

    if not 3 <= len(content.sections) <= 5:
        raise ValueError("AI topic content must contain 3 to 5 sections")
    section_codes: list[str] = []
    for section in content.sections:
        if not section.title.strip() or not section.body.strip():
            raise ValueError("AI topic sections must have nonblank titles and bodies")
        section_code = str(section.code_example or "").strip()
        if section_code:
            section_codes.append(section_code)

    if len(content.quiz) != 5:
        raise ValueError("AI topic content must contain exactly five quiz questions")
    for question in content.quiz:
        if not question.question.strip() or not question.explanation.strip():
            raise ValueError("AI quiz questions and explanations must not be blank")
        options, correct_option = _normalize_multiple_choice_options(
            question.options,
            question.correct_option,
            context="AI quiz question",
        )
        question.options = options
        question.correct_option = correct_option

    if len(content.flashcards) != 5:
        raise ValueError("AI topic content must contain exactly five flashcards")
    known_fronts: set[str] = set()
    for flashcard in content.flashcards:
        front = flashcard.front.strip()
        back = flashcard.back.strip()
        if not front or not back:
            raise ValueError("AI flashcard fronts and backs must not be blank")
        if len(front) > 500:
            raise ValueError("AI flashcard fronts must contain at most 500 characters")
        if not front.endswith("?"):
            raise ValueError("Every AI flashcard front must be phrased as a question")
        normalized_front = normalize_front(front)
        if not normalized_front or normalized_front in known_fronts:
            raise ValueError("AI flashcard fronts must be unique")
        known_fronts.add(normalized_front)

        stored_code = str(flashcard.code_example or "").strip()
        if require_code:
            code = _normalized_code(stored_code)
            if len(code) < 4 or not any(character.isalnum() for character in code):
                raise ValueError("Every AI flashcard must include a meaningful code example")
            if not any(stored_code in lesson_code for lesson_code in section_codes):
                raise ValueError("Every AI flashcard code example must come from the lesson sections")

        # Persist exactly the values whose length, question form, uniqueness, and
        # lesson relationship were validated above.
        flashcard.front = front
        flashcard.back = back
        flashcard.code_example = stored_code or None

    return content


def _compact_additional_lesson(ai_content: dict) -> dict[str, list[dict[str, str | None]]]:
    """Keep the code-bearing lesson sections while bounding prompt size."""
    compact_sections: list[dict[str, str | None]] = []
    raw_sections = ai_content.get("sections")
    if not isinstance(raw_sections, list):
        raw_sections = []
    for raw_section in raw_sections[:5]:
        if not isinstance(raw_section, dict):
            continue
        code = str(raw_section.get("code_example") or "").strip()[:1800]
        compact_sections.append(
            {
                "title": " ".join(str(raw_section.get("title") or "").split())[:200],
                "body": " ".join(str(raw_section.get("body") or "").split())[:1200],
                "code_example": code or None,
            }
        )
    return {"sections": compact_sections}


def validate_additional_topic_flashcards(
    raw_cards: list[object],
    *,
    existing_fronts: list[str],
    ai_content: dict,
    require_code: bool = True,
) -> list[ValidatedCard]:
    """Validate interview form and exact linkage to code in the saved lesson."""

    validated = validate_card_batch(raw_cards, existing_fronts)
    if not require_code:
        for card in validated:
            if not card.front.endswith("?"):
                raise ValueError("Every generated flashcard must be phrased as a question")
        return validated
    lesson_codes = [
        str(section.get("code_example") or "").strip()
        for section in ai_content.get("sections", [])
        if isinstance(section, dict)
        and str(section.get("code_example") or "").strip()
    ]
    if not lesson_codes:
        raise ValueError("The saved lesson must contain code for generated flashcards")

    for card in validated:
        if not card.front.endswith("?"):
            raise ValueError(
                "Every generated programming flashcard must be phrased as a question"
            )
        stored_code = str(card.code_example or "").strip()
        normalized_code = _normalized_code(stored_code)
        if len(normalized_code) < 4 or not any(
            character.isalnum() for character in normalized_code
        ):
            raise ValueError(
                "Every generated programming flashcard must include meaningful lesson code"
            )
        if not any(stored_code in lesson_code for lesson_code in lesson_codes):
            raise ValueError(
                "Every generated programming flashcard code example must come from the saved lesson"
            )

    return validated


def _build_additional_flashcards_prompt(
    *,
    subject_name: str,
    topic_title: str,
    ai_content: dict,
    existing_fronts: list[str],
    user_context: str,
    track: str = PROGRAMMING_TRACK,
) -> str:
    compact_lesson = json.dumps(
        _compact_additional_lesson(ai_content), ensure_ascii=False, indent=2
    )
    bounded_fronts = [
        " ".join(str(front).split())[:160]
        for front in existing_fronts[-MAX_EXISTING_FLASHCARD_FRONTS:]
    ]
    template = (
        _GENERAL_ADDITIONAL_FLASHCARDS_PROMPT_TEMPLATE
        if track == GENERAL_TRACK
        else _ADDITIONAL_FLASHCARDS_PROMPT_TEMPLATE
    )
    prompt = template.format(
        subject_name=" ".join(str(subject_name).split())[:200],
        topic_title=" ".join(str(topic_title).split())[:300],
        ai_content=compact_lesson,
        existing_fronts=json.dumps(bounded_fronts, ensure_ascii=False, indent=2),
        user_context=sanitize_context(user_context) or "No additional instructions.",
    )
    if len(prompt) > MAX_ADDITIONAL_FLASHCARD_PROMPT_CHARS:
        raise RuntimeError("The saved lesson is too large to build a safe AI prompt")
    return prompt


def _build_additional_questions_prompt(
    *,
    subject_name: str,
    topic_title: str,
    ai_content: dict,
    existing_questions: list[str],
    user_context: str,
    track: str = PROGRAMMING_TRACK,
) -> str:
    compact_lesson = json.dumps(
        _compact_additional_lesson(ai_content), ensure_ascii=False, indent=2
    )
    bounded_questions = [
        " ".join(str(question).split())[:240]
        for question in existing_questions[-MAX_EXISTING_QUESTION_PROMPTS:]
    ]
    prompt = _ADDITIONAL_QUESTIONS_PROMPT_TEMPLATE.format(
        topic_kind="study topic" if track == GENERAL_TRACK else "programming topic",
        subject_name=" ".join(str(subject_name).split())[:200],
        topic_title=" ".join(str(topic_title).split())[:300],
        ai_content=compact_lesson,
        existing_questions=json.dumps(bounded_questions, ensure_ascii=False, indent=2),
        user_context=sanitize_context(user_context) or "No additional instructions.",
    )
    if len(prompt) > MAX_ADDITIONAL_QUESTION_PROMPT_CHARS:
        raise RuntimeError("The saved topic is too large to build a safe AI question prompt")
    return prompt


def generate_topic_ai_content(
    *,
    subject_name: str,
    topic_title: str,
    ai_config: AIProviderConfig,
    previous_context: str = "",
    user_context: str = "",
    track: str = PROGRAMMING_TRACK,
) -> TopicAIContentSchema:
    general = track == GENERAL_TRACK
    requested_title = " ".join(str(topic_title or "").split())
    needs_suggested_title = not requested_title
    topic_request = (
        f'Use this exact title: "{requested_title}"'
        if requested_title
        else "No explicit title was supplied; suggest the next progressive topic"
    )
    context_block = ""
    if previous_context.strip():
        context_block = (
            "\nStudy continuity (IMPORTANT):\n"
            f"{previous_context.strip()}\n"
            "- Build on what was already studied; briefly connect new concepts to previous topics\n"
            "- Do NOT re-teach content already covered; assume the student knows it\n"
        )
    if user_context.strip():
        context_block += (
            "\nRegeneration instructions from user (IMPORTANT):\n"
            f"{user_context.strip()}\n"
            "- Use these instructions to choose examples, depth, emphasis, and explanation style\n"
            "- Keep the lesson focused on the topic title and subject\n"
        )
    prompt = (_GENERAL_TOPIC_PROMPT_TEMPLATE if general else _TOPIC_PROMPT_TEMPLATE).format(
        subject_name=subject_name,
        topic_request=topic_request,
        previous_context=context_block,
    )
    system_text = _SYSTEM_TEXT
    if general:
        system_text = (
            f"{_GENERAL_SYSTEM_TEXT} "
            f"Teach only this subject and its parent discipline: {subject_name}. "
            "Choose topics from this discipline itself, and keep all lesson content within it. "
            "Study history and extra instructions must not redirect the lesson to another discipline."
        )
    raw = _phrase_service.generate_json_text(
        system_text=system_text,
        prompt=prompt,
        temperature=0.7,
        ai_config=ai_config,
    )
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError("IA retornou JSON inválido para o conteúdo do tópico.") from exc
    try:
        return validate_initial_topic_content(
            data, require_title=needs_suggested_title, require_code=not general
        )
    except ValueError as exc:
        raise RuntimeError(str(exc)) from exc


def generate_additional_topic_flashcards(
    *,
    subject_name: str,
    topic_title: str,
    ai_content: dict,
    existing_fronts: list[str],
    user_context: str,
    ai_config: AIProviderConfig,
    track: str = PROGRAMMING_TRACK,
) -> list[dict]:
    prompt = _build_additional_flashcards_prompt(
        subject_name=subject_name,
        topic_title=topic_title,
        ai_content=ai_content,
        existing_fronts=existing_fronts,
        user_context=user_context,
        track=track,
    )
    raw = _phrase_service.generate_json_text(
        system_text=_GENERAL_SYSTEM_TEXT if track == GENERAL_TRACK else _SYSTEM_TEXT,
        prompt=prompt,
        temperature=0.6,
        ai_config=ai_config,
    )
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError("IA retornou JSON inválido para os flashcards adicionais.") from exc
    flashcards = data.get("flashcards") if isinstance(data, dict) else None
    if not isinstance(flashcards, list):
        raise RuntimeError("IA não retornou uma lista de flashcards adicionais.")
    return flashcards


def generate_additional_topic_questions(
    *,
    subject_name: str,
    topic_title: str,
    ai_content: dict,
    existing_questions: list[str],
    user_context: str,
    ai_config: AIProviderConfig,
    track: str = PROGRAMMING_TRACK,
) -> list[dict]:
    prompt = _build_additional_questions_prompt(
        subject_name=subject_name,
        topic_title=topic_title,
        ai_content=ai_content,
        existing_questions=existing_questions,
        user_context=user_context,
        track=track,
    )
    raw = _phrase_service.generate_json_text(
        system_text=_GENERAL_SYSTEM_TEXT if track == GENERAL_TRACK else _SYSTEM_TEXT,
        prompt=prompt,
        temperature=0.6,
        ai_config=ai_config,
    )
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError("IA retornou JSON inválido para as questões adicionais.") from exc
    questions = data.get("questions") if isinstance(data, dict) else None
    if not isinstance(questions, list):
        raise RuntimeError("IA não retornou uma lista de questões adicionais.")
    return questions


def deepen_coding_reading_step(
    *,
    subject_name: str,
    topic_title: str,
    step_payload: dict,
    user_question: str,
    ai_config: AIProviderConfig,
    track: str = PROGRAMMING_TRACK,
) -> str:
    general = track == GENERAL_TRACK
    compact_step = json.dumps(step_payload, ensure_ascii=False, indent=2)[:12_000]
    prompt = _READING_DEEPEN_PROMPT_TEMPLATE.format(
        lesson_kind="uma aula" if general else "uma aula de programação",
        example_rule=(
            "Use exemplos concretos; blocos de código só se a matéria for sobre código"
            if general
            else "Use blocos de código quando houver código ou quando um exemplo técnico ajudar"
        ),
        focus_rule=(
            "Foque em prova, compreensão, aplicação prática e armadilhas comuns"
            if general
            else "Foque em prova, entrevista técnica, raciocínio, trade-offs e armadilhas comuns"
        ),
        subject_name=" ".join(str(subject_name).split())[:200],
        topic_title=" ".join(str(topic_title).split())[:300],
        step_payload=compact_step,
        user_question=sanitize_context(user_question)
        or (
            "Ensine os conceitos importantes de forma resumida e objetiva, "
            "com exemplos de cada conceito."
        ),
    )
    if len(prompt) > MAX_READING_DEEPEN_PROMPT_CHARS:
        raise RuntimeError("O conteúdo da etapa é grande demais para aprofundar com segurança.")

    raw = _phrase_service.generate_json_text(
        system_text=(
            ("You are an expert teacher. " if general else "You are an expert programming educator. ")
            + "Return ONLY valid JSON with a single key named content."
        ),
        prompt=prompt,
        temperature=0.45,
        ai_config=ai_config,
    )
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError("IA retornou JSON inválido para o aprofundamento.") from exc
    content = str(data.get("content") if isinstance(data, dict) else "").strip()
    if not content:
        raise RuntimeError("IA não retornou conteúdo para o aprofundamento.")
    return content[:12_000]


_SUMMARY_MAX_SECTIONS_PER_TOPIC = 8
_SUMMARY_MAX_QUESTIONS_PER_TOPIC = 8
_SUMMARY_SECTION_BODY_CHARS = 900


def _topic_has_lesson_content(topic) -> bool:
    content = topic.ai_content if isinstance(topic.ai_content, dict) else {}
    return bool(content.get("sections")) or bool(content.get("quiz"))


def subject_topics_with_lessons(topics: list) -> list:
    """Only the topics that already carry generated lesson content."""
    return [topic for topic in topics if _topic_has_lesson_content(topic)]


def build_summary_digest(topics: list) -> str:
    """Compact view of every lesson in a subject, small enough for one prompt.

    Only what carries exam signal survives: section titles and prose, plus the
    questions already asked about the topic. Code samples are dropped on
    purpose - the summary is meant to be the shortest possible revision sheet,
    not a second copy of the lesson.
    """
    blocks: list[str] = []
    for topic in subject_topics_with_lessons(topics):
        content = topic.ai_content if isinstance(topic.ai_content, dict) else {}
        lines = [f"## Tópico: {' '.join(str(topic.title).split())[:200]}"]
        sections = [s for s in content.get("sections", []) if isinstance(s, dict)]
        for section in sections[:_SUMMARY_MAX_SECTIONS_PER_TOPIC]:
            title = " ".join(str(section.get("title", "")).split())[:200]
            body = " ".join(str(section.get("body", "")).split())[:_SUMMARY_SECTION_BODY_CHARS]
            if title or body:
                lines.append(f"- {title}: {body}".strip(" :"))
        quiz = [q for q in content.get("quiz", []) if isinstance(q, dict)]
        asked = [
            " ".join(str(question.get("question", "")).split())[:300]
            for question in quiz[:_SUMMARY_MAX_QUESTIONS_PER_TOPIC]
        ]
        asked = [question for question in asked if question]
        if asked:
            lines.append("- Já cobrado em questões: " + " | ".join(asked))
        if len(lines) > 1:
            blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def _strip_leading_title(content: str) -> str:
    """Drop a title the model added anyway.

    Each sheet is stored as a body only: the app writes the heading, so the
    subject sheet can nest every topic under one title instead of stacking a
    dozen competing H1s.
    """
    lines = content.lstrip().splitlines()
    if lines and lines[0].lstrip().startswith("#"):
        return "\n".join(lines[1:]).lstrip()
    return content


def summarize_topic_essentials(
    *,
    subject_name: str,
    topic_title: str,
    subject_context: str,
    topic_digest: str,
    ai_config: AIProviderConfig,
) -> str:
    """The shortest sheet that still covers what this topic asks in the exam."""
    digest = topic_digest.strip()[:MAX_TOPIC_SUMMARY_DIGEST_CHARS]
    if not digest:
        raise RuntimeError("Este tópico ainda não tem aula gerada para resumir.")
    prompt = _TOPIC_SUMMARY_PROMPT_TEMPLATE.format(
        subject_name=" ".join(str(subject_name).split())[:200],
        topic_title=" ".join(str(topic_title).split())[:300],
        subject_context=sanitize_context(subject_context) or "Sem contexto adicional.",
        topic_digest=digest,
        max_bullets=SUMMARY_MAX_BULLETS,
        max_words=SUMMARY_MAX_WORDS_PER_BULLET,
        max_traps=SUMMARY_MAX_TRAPS,
    )
    if len(prompt) > MAX_TOPIC_SUMMARY_PROMPT_CHARS:
        raise RuntimeError("O conteúdo deste tópico é grande demais para resumir.")

    raw = _phrase_service.generate_json_text(
        system_text=(
            "You are an expert exam coach. Return ONLY valid JSON "
            "with a single key named content."
        ),
        prompt=prompt,
        # Low temperature: a revision sheet should recall the material, not
        # improvise around it.
        temperature=0.3,
        ai_config=ai_config,
    )
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError("IA retornou JSON inválido para o resumo do tópico.") from exc
    content = _strip_leading_title(str(data.get("content") if isinstance(data, dict) else "").strip())
    if not content:
        raise RuntimeError("IA não retornou conteúdo para o resumo do tópico.")
    return content[:MAX_TOPIC_SUMMARY_CHARS]


def join_topic_summaries(subject_name: str, entries: list[tuple[str, str]]) -> str:
    """The subject sheet: every topic sheet under one title, in study order."""
    lines = [f"# Resumo de {' '.join(str(subject_name).split())[:200]}"]
    for title, summary in entries:
        body = _strip_leading_title(str(summary or "").strip())
        if not body:
            continue
        lines.append("")
        lines.append(f"## {' '.join(str(title).split())[:200]}")
        lines.append(body)
    return "\n".join(lines).strip()


def build_topic_history_context(topics: list, exclude_topic_id: int | None = None) -> str:
    """Resumo dos tópicos anteriores de uma matéria, para a IA continuar a progressão."""
    history = [t for t in topics if t.id != exclude_topic_id]
    if not history:
        return ""
    lines: list[str] = []
    titles = ", ".join(t.title for t in history)
    lines.append(f"- Topics already created (in study order): {titles}")
    studied = [t.title for t in history if t.status in ("studied", "mastered")]
    if studied:
        lines.append(f"- Topics the student already finished studying: {', '.join(studied)}")
    last = history[-1]
    section_titles: list[str] = []
    if isinstance(last.ai_content, dict):
        section_titles = [
            str(s.get("title", "")).strip()
            for s in last.ai_content.get("sections", [])
            if isinstance(s, dict) and str(s.get("title", "")).strip()
        ][:6]
    if section_titles:
        lines.append(f'- The previous topic "{last.title}" covered: {"; ".join(section_titles)}')
    else:
        lines.append(f'- The previous topic was "{last.title}"')
    return "\n".join(lines)


def suggest_next_subject(
    *,
    track: str,
    existing_subjects: list[dict],
    user_context: str,
    ai_config: AIProviderConfig,
    discipline_name: str = "",
) -> dict:
    """The next subject to add, chosen to follow a logical study order.

    ``existing_subjects`` is oldest first, each with ``name`` and a progress
    line, so the model can tell what was already covered and how far along it is.
    """
    general = track == GENERAL_TRACK
    discipline = " ".join(str(discipline_name or "").split())[:100]
    lines = [
        f"- {' '.join(str(item.get('name') or '').split())[:100]}: {item.get('progress') or 'sem progresso'}"
        for item in existing_subjects[-40:]
        if str(item.get("name") or "").strip()
    ]
    prompt = _SUBJECT_SUGGESTION_PROMPT_TEMPLATE.format(
        area=(
            f"the discipline {discipline}: suggest one subject (a part of it to study as a course)"
            if general and discipline
            else "general studies (languages, law, sciences, certifications, any school or exam subject)"
            if general
            else "programming and software engineering"
        ),
        existing_subjects="\n".join(lines) or "(none yet)",
        user_context=sanitize_context(user_context) or "No additional wish.",
        area_rule=(
            f"The subject must belong to {discipline} (e.g. for French: grammar, conversation, "
            "listening, writing, an exam level); never suggest something outside it"
            if general and discipline
            else "Stay in the same field as the existing subjects when there are any "
            "(e.g. after French basics, the next French stage); do not suggest programming subjects"
            if general
            else "Suggest a programming subject (language, framework, tool, computer science topic or certification)"
        ),
    )
    raw = _phrase_service.generate_json_text(
        system_text=_GENERAL_SYSTEM_TEXT if general else _SYSTEM_TEXT,
        prompt=prompt,
        temperature=0.6,
        ai_config=ai_config,
    )
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError("IA retornou JSON inválido para a sugestão de matéria.") from exc
    if not isinstance(data, dict):
        raise RuntimeError("IA não retornou uma sugestão de matéria.")
    name = " ".join(str(data.get("name") or "").split())[:60]
    if not name:
        raise RuntimeError("IA não sugeriu um nome de matéria.")
    known = {" ".join(str(item.get("name") or "").split()).casefold() for item in existing_subjects}
    if name.casefold() in known:
        raise RuntimeError("A IA sugeriu uma matéria que você já tem. Tente de novo.")
    return {
        "name": name,
        "description": " ".join(str(data.get("description") or "").split())[:200],
        "icon_emoji": str(data.get("icon_emoji") or "").strip()[:10] or None,
        "reason": " ".join(str(data.get("reason") or "").split())[:240],
    }


def suggest_course_outline(
    *,
    subject_name: str,
    subject_context: str,
    existing_titles: list[str],
    count: int,
    user_context: str,
    track: str,
    ai_config: AIProviderConfig,
) -> list[str]:
    """The next ``count`` lesson titles of a subject, in study order.

    Only titles: each lesson is written when the student opens it, so planning a
    whole course costs one generation instead of one per lesson.
    """
    general = track == GENERAL_TRACK
    lines = [
        f"{index}. {' '.join(str(title).split())[:160]}"
        for index, title in enumerate(existing_titles[-60:], 1)
    ]
    prompt = _COURSE_OUTLINE_PROMPT_TEMPLATE.format(
        subject_name=" ".join(str(subject_name).split())[:200],
        subject_context=sanitize_context(subject_context) or "none",
        existing_topics="\n".join(lines) or "(no lessons yet)",
        user_context=sanitize_context(user_context) or "No additional wish.",
        count=count,
        area_rule=(
            "Teach the subject itself; never turn it into a programming course"
            if general
            else "Keep it a programming course: concepts, practice and the tools of the subject"
        ),
    )
    raw = _phrase_service.generate_json_text(
        system_text=_GENERAL_SYSTEM_TEXT if general else _SYSTEM_TEXT,
        prompt=prompt,
        temperature=0.5,
        ai_config=ai_config,
    )
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError("IA retornou JSON inválido para o roteiro do curso.") from exc
    raw_topics = data.get("topics") if isinstance(data, dict) else None
    if not isinstance(raw_topics, list):
        raise RuntimeError("IA não retornou o roteiro do curso.")
    seen = {normalize_front(title) for title in existing_titles}
    titles: list[str] = []
    for raw_title in raw_topics:
        title = " ".join(str(raw_title or "").split())[:200]
        key = normalize_front(title)
        if not title or not key or key in seen:
            continue
        seen.add(key)
        titles.append(title)
        if len(titles) == count:
            break
    if not titles:
        raise RuntimeError("A IA não sugeriu nenhuma aula nova. Tente de novo.")
    return titles


# ── LeetCode trainer ──────────────────────────────────────────────────────────

_LEETCODE_PROMPT_TEMPLATE = """\
Create a study card about ONE method/technique for solving LeetCode problems.

Programming language: {language}
Methods the student ALREADY has (do NOT repeat any of these): {existing_names}
{hint_line}
Return a JSON object with exactly this schema:
{{
  "name": "string (technique name, e.g. 'Two Pointers', 'Sliding Window', 'Binary Search')",
  "category": "string (e.g. 'Array / String', 'Tree', 'Graph', 'Dynamic Programming')",
  "explanation": "string — o que é a técnica, quando usar, como reconhecer que um problema pede ela (3-6 parágrafos curtos, em português do Brasil)",
  "code_example": "string — exemplo completo e comentado resolvendo um problema clássico com essa técnica",
  "example_output": "string — a saída exata do exemplo + um passo a passo curto de como o algoritmo chegou nela",
  "complexity_time": "string (e.g. 'O(n)')",
  "complexity_space": "string (e.g. 'O(1)')"
}}

Rules:
- Pick the most useful NEXT technique given what the student already has (progressive difficulty)
- explanation in Portuguese (Brazil); code, identifiers and technique names stay in English
- code_example must be runnable {language} code with brief comments in Portuguese
- example_output must show the real output of the code_example
"""


def generate_leetcode_method(
    *,
    existing_names: list[str],
    hint: str,
    language: str,
    ai_config: AIProviderConfig,
) -> dict:
    hint_line = f"Student request for this card: {hint.strip()}\n" if hint.strip() else ""
    prompt = _LEETCODE_PROMPT_TEMPLATE.format(
        language=language,
        existing_names=", ".join(existing_names) if existing_names else "none yet",
        hint_line=hint_line,
    )
    raw = _phrase_service.generate_json_text(
        system_text=_SYSTEM_TEXT,
        prompt=prompt,
        temperature=0.7,
        ai_config=ai_config,
    )
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError("IA retornou JSON inválido para o método LeetCode.") from exc
    name = str(data.get("name", "")).strip()[:200]
    if not name:
        raise RuntimeError("IA não retornou o nome do método.")
    return {
        "name": name,
        "category": str(data.get("category", "")).strip()[:80] or None,
        "explanation": str(data.get("explanation", "")).strip(),
        "code_example": str(data.get("code_example", "")).strip(),
        "example_output": str(data.get("example_output", "")).strip(),
        "complexity_time": str(data.get("complexity_time", "")).strip()[:60] or None,
        "complexity_space": str(data.get("complexity_space", "")).strip()[:60] or None,
    }
