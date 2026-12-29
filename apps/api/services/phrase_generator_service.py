from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass
from typing import Any, Callable

import requests

from services.demo_account import DemoBlockedError, demo_request
from services.tls import get_requests_verify

from schemas.schemas import GeneratedLessonDraftSchema
from services.audience import audience_note, content_rule
from services.language_question_service import (
    ALLOWED_LANGUAGE_QUESTION_TYPES,
    validate_language_question_batch,
)


@dataclass(frozen=True)
class AIProviderConfig:
    provider: str
    api_key: str
    model: str
    base_url: str | None = None
    # Invoked once the provider has actually answered, so the caller can meter a
    # generation it really got. Kept as a callback rather than a return value
    # because every generation funnels through generate_json_text, which is the
    # only place that knows the call succeeded.
    on_success: Callable[[], None] | None = None
    # Invoked right before the provider is called: the metered key takes its
    # credit here and raises when there is none, so simultaneous requests cannot
    # all pass a balance check and spend more than the account has. on_failure
    # gives it back when no answer came. Both take the session to bill on, for a
    # caller whose own session must not commit; by default it is the request's.
    on_start: Callable[..., None] | None = None
    on_failure: Callable[..., None] | None = None


AI_PROVIDER_DEFAULT_MODELS = {
    "gemini": "gemini-3.1-flash-lite",
    "openai": "gpt-4o-mini",
    "anthropic": "claude-3-5-haiku-latest",
    "openrouter": "openrouter/auto",
    "groq": "llama-3.1-8b-instant",
    "mistral": "mistral-small-latest",
}


OPENAI_COMPATIBLE_BASE_URLS = {
    "openai": "https://api.openai.com/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "groq": "https://api.groq.com/openai/v1",
    "mistral": "https://api.mistral.ai/v1",
}

ANTHROPIC_BASE_URL = "https://api.anthropic.com/v1"
MAX_INITIAL_LANGUAGE_PROMPT_CHARS = 40_000


MAX_PROVIDER_ERROR_DETAIL_CHARS = 300


def _provider_error_detail(response: requests.Response) -> str:
    detail = ""
    try:
        payload = response.json()
        error = payload.get("error") if isinstance(payload, dict) else None
        if isinstance(error, dict):
            detail = str(error.get("message") or "").strip()
    except Exception:
        detail = ""

    if not detail:
        try:
            detail = response.text.strip()
        except Exception:
            detail = ""
    return " ".join(detail.split())[:MAX_PROVIDER_ERROR_DETAIL_CHARS]


def format_provider_request_error(provider_label: str, exc: requests.RequestException) -> str:
    """Name the cause in words a parent can act on.

    The exception itself never reaches the text: for a connection error requests
    renders hosts, retry counts and the full URL, which is noise to a parent and
    would expose a key the day a provider takes it as a query parameter (every
    provider here uses a header today). The provider's own explanation is appended
    when it sent one, because "API key not valid" beats any paraphrase of it.
    """

    response = getattr(exc, "response", None)
    if response is None:
        if isinstance(exc, requests.Timeout):
            return f"{provider_label} demorou demais para responder. Tente de novo em instantes."
        return (
            f"Não foi possível falar com {provider_label} agora (provedor fora do ar ou sem "
            "conexão). Tente de novo em instantes."
        )

    status = response.status_code
    detail = _provider_error_detail(response)
    if status in (401, 403) or (status == 400 and "api key" in detail.casefold()):
        summary = f"{provider_label} recusou a chave de API. Confira a chave em Configurações."
    elif status == 429:
        summary = (
            f"{provider_label} atingiu o limite de uso desta chave. Aguarde alguns minutos "
            "ou confira a cota no provedor."
        )
    elif status >= 500:
        summary = f"{provider_label} está instável no momento. Tente de novo em instantes."
    else:
        summary = f"{provider_label} recusou o pedido (HTTP {status})."
    return f"{summary} Detalhe: {detail}" if detail else summary


WRONG_LANGUAGE_RETRY_WINDOW_SECONDS = 10


def _words(text: str) -> set[str]:
    return set(re.findall(r"[^\W\d_]+", text.casefold()))


def text_in_another_language(draft: GeneratedLessonDraftSchema) -> bool:
    """Whether the breakdown or the example left the language of the phrase.

    The JSON fields are called "en" whatever the student studies, and a model
    took that literally: a French lesson was saved explaining "I = eu, am =
    estou" under "Je suis en train de...". Comparing words needs no language
    detection, because both fields are built from the words of the phrase.
    """

    for phrase in draft.phrases:
        words = _words(phrase.phrase_en)
        if any(not _words(pair.en) <= words for pair in phrase.word_by_word):
            return True
        if not words & _words(phrase.example_sentence_en):
            return True
    return False


class PhraseGenerationService:
    def __init__(self) -> None:
        self.api_key = os.getenv("GEMINI_API_KEY", "").strip()
        self.model = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite").strip() or "gemini-3.1-flash-lite"
        self.api_base_url = os.getenv("GEMINI_API_BASE_URL", "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
        self.timeout_seconds = int(os.getenv("GEMINI_REQUEST_TIMEOUT_SECONDS", "45"))

    def is_configured(self, ai_config: AIProviderConfig | None = None) -> bool:
        config = self._resolve_config(ai_config)
        return bool(config.api_key)

    def generate_lesson_draft(
        self,
        *,
        next_day: int,
        age_group: str,
        existing_phrases: list[str],
        topic: str | None = None,
        level: int = 1,
        target_language: str = "English",
        base_language: str = "Portuguese",
        ai_config: AIProviderConfig | None = None,
    ) -> GeneratedLessonDraftSchema:
        config = self._resolve_config(ai_config)
        provider_label = self._provider_label(config.provider)
        system_text = (
            f"You create {str(target_language).strip()[:40]} lessons for "
            f"{str(base_language).strip()[:40]} speakers, written for the learner described "
            "in the prompt. "
            "Always return valid JSON only, with no markdown fences, no commentary, and no extra keys."
        )
        prompt = self._build_prompt(
            next_day=next_day,
            age_group=age_group,
            existing_phrases=existing_phrases,
            topic=topic,
            level=level,
            target_language=target_language,
            base_language=base_language,
        )

        started = time.monotonic()
        for _attempt in range(2):
            response_text = self.generate_json_text(
                system_text=system_text,
                prompt=prompt,
                temperature=0.8,
                ai_config=config,
            )
            try:
                draft_payload = json.loads(self._strip_code_fences(response_text))
            except json.JSONDecodeError as exc:
                raise RuntimeError(f"{provider_label} returned invalid JSON for the lesson draft.") from exc

            draft = GeneratedLessonDraftSchema.model_validate(draft_payload)
            self._validate_draft(draft)
            if not text_in_another_language(draft):
                return draft
            # One more try, and only when the first answer was quick: the host
            # ends the request at 60 seconds and a call may take 45 of them.
            if time.monotonic() - started > WRONG_LANGUAGE_RETRY_WINDOW_SECONDS:
                break
        raise RuntimeError("A IA respondeu em outro idioma. Tente gerar a lição de novo.")

    def generate_json_text(
        self,
        *,
        system_text: str,
        prompt: str,
        temperature: float,
        ai_config: AIProviderConfig | None = None,
        timeout_seconds: int | None = None,
        max_output_tokens: int | None = None,
    ) -> str:
        # The public demo must never spend the owner's AI budget, whatever route got here.
        if demo_request.get():
            raise DemoBlockedError()

        config = self._resolve_config(ai_config)
        if not config.api_key:
            raise RuntimeError(f"{self._provider_label(config.provider)} API key não está configurada.")

        timeout = timeout_seconds or self.timeout_seconds
        provider = config.provider
        if provider == "gemini":
            generate = self._generate_gemini_json_text
        elif provider == "anthropic":
            generate = self._generate_anthropic_json_text
        elif provider in OPENAI_COMPATIBLE_BASE_URLS:
            generate = self._generate_openai_compatible_json_text
        else:
            raise RuntimeError(f"Provedor de IA não suportado: {config.provider}")

        budget = {} if max_output_tokens is None else {"max_output_tokens": max_output_tokens}
        if max_output_tokens is not None and not 1 <= max_output_tokens <= 16000:
            raise ValueError("max_output_tokens must be between 1 and 16000")
        if config.on_start is not None:
            config.on_start()
        try:
            text = generate(
                system_text=system_text,
                prompt=prompt,
                temperature=temperature,
                config=config,
                timeout_seconds=timeout,
                **budget,
            )
        except Exception:
            if config.on_failure is not None:
                config.on_failure()
            raise
        # Only after the provider answered: a refused or failed call costs nothing.
        if config.on_success is not None:
            config.on_success()
        return text

    def _resolve_config(self, ai_config: AIProviderConfig | None = None) -> AIProviderConfig:
        if ai_config is None:
            return AIProviderConfig(
                provider="gemini",
                api_key=self.api_key,
                model=self.model,
                base_url=self.api_base_url,
            )

        provider = (ai_config.provider or "gemini").strip().lower()
        model = (ai_config.model or AI_PROVIDER_DEFAULT_MODELS.get(provider, "")).strip()
        return AIProviderConfig(
            provider=provider,
            api_key=(ai_config.api_key or "").strip(),
            model=model or AI_PROVIDER_DEFAULT_MODELS.get(provider, ""),
            base_url=(ai_config.base_url or "").strip() or None,
            # Carried through: generate_lesson_draft resolves first and then hands
            # the resolved config back to generate_json_text, so dropping it here
            # would silently stop metering every lesson draft.
            on_success=ai_config.on_success,
            on_start=ai_config.on_start,
            on_failure=ai_config.on_failure,
        )

    def _generate_gemini_json_text(
        self,
        *,
        system_text: str,
        prompt: str,
        temperature: float,
        config: AIProviderConfig,
        timeout_seconds: int,
        max_output_tokens: int | None = None,
    ) -> str:
        payload = {
            "system_instruction": {"parts": [{"text": system_text}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "responseMimeType": "application/json",
            },
        }
        base_url = (config.base_url or self.api_base_url).rstrip("/")
        if max_output_tokens is not None:
            payload["generationConfig"]["maxOutputTokens"] = max_output_tokens
        url = f"{base_url}/models/{config.model}:generateContent"
        try:
            response = requests.post(
                url,
                headers={
                    "x-goog-api-key": config.api_key,
                    "Content-Type": "application/json",
                },
                json=payload,
                verify=get_requests_verify(),
                timeout=timeout_seconds,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise RuntimeError(format_provider_request_error("Gemini", exc)) from exc

        return self._extract_response_text(response.json(), provider_label="Gemini")

    def _generate_openai_compatible_json_text(
        self,
        *,
        system_text: str,
        prompt: str,
        temperature: float,
        config: AIProviderConfig,
        timeout_seconds: int,
        max_output_tokens: int | None = None,
    ) -> str:
        base_url = (config.base_url or OPENAI_COMPATIBLE_BASE_URLS[config.provider]).rstrip("/")
        payload = {
            "model": config.model,
            "messages": [
                {"role": "system", "content": system_text},
                {"role": "user", "content": prompt},
            ],
            "temperature": temperature,
            "response_format": {"type": "json_object"},
        }
        if max_output_tokens is not None:
            token_field = "max_completion_tokens" if config.provider == "openai" else "max_tokens"
            payload[token_field] = max_output_tokens
        headers = {
            "Authorization": f"Bearer {config.api_key}",
            "Content-Type": "application/json",
        }
        if config.provider == "openrouter":
            headers["X-Title"] = "Tutor and Professor"

        try:
            response = requests.post(
                f"{base_url}/chat/completions",
                headers=headers,
                json=payload,
                verify=get_requests_verify(),
                timeout=timeout_seconds,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise RuntimeError(format_provider_request_error(self._provider_label(config.provider), exc)) from exc

        data = response.json()
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError(f"{self._provider_label(config.provider)} returned an unexpected response.") from exc
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError(f"{self._provider_label(config.provider)} returned no text content.")
        return content

    def _generate_anthropic_json_text(
        self,
        *,
        system_text: str,
        prompt: str,
        temperature: float,
        config: AIProviderConfig,
        timeout_seconds: int,
        max_output_tokens: int | None = None,
    ) -> str:
        base_url = (config.base_url or ANTHROPIC_BASE_URL).rstrip("/")
        payload = {
            "model": config.model,
            "max_tokens": max_output_tokens if max_output_tokens is not None else 4000,
            "temperature": temperature,
            "system": system_text,
            "messages": [{"role": "user", "content": prompt}],
        }
        try:
            response = requests.post(
                f"{base_url}/messages",
                headers={
                    "x-api-key": config.api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                json=payload,
                verify=get_requests_verify(),
                timeout=timeout_seconds,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise RuntimeError(format_provider_request_error("Anthropic", exc)) from exc

        data = response.json()
        blocks = data.get("content") or []
        for block in blocks:
            if isinstance(block, dict) and block.get("type") == "text":
                text = block.get("text")
                if isinstance(text, str) and text.strip():
                    return text
        raise RuntimeError("Anthropic returned no text content.")

    @staticmethod
    def _provider_label(provider: str) -> str:
        labels = {
            "gemini": "Gemini",
            "openai": "OpenAI",
            "anthropic": "Anthropic",
            "openrouter": "OpenRouter",
            "groq": "Groq",
            "mistral": "Mistral",
        }
        return labels.get(provider, provider)

    def _build_prompt(
        self,
        *,
        next_day: int,
        age_group: str,
        existing_phrases: list[str],
        topic: str | None,
        level: int = 1,
        target_language: str = "English",
        base_language: str = "Portuguese",
    ) -> str:
        topic_text = topic.strip()[:80] if topic else ""
        recent_phrase_list = existing_phrases[-24:] if len(existing_phrases) > 24 else existing_phrases
        existing_text = (
            "\n".join(f"- {str(phrase).strip()[:160]}" for phrase in recent_phrase_list)
            or "- none yet"
        )
        safe_target_language = str(target_language or "English").strip()[:40] or "English"
        safe_base_language = str(base_language or "Portuguese").strip()[:40] or "Portuguese"
        safe_age_group = str(age_group or "").strip()[:40]

        topic_instruction = (
            f'Theme preference: "{topic_text}". Keep the three phrases connected to that theme.\n'
            if topic_text
            else "Theme preference: choose one practical daily-life theme for this learner.\n"
        )

        # Map level (1-10) to difficulty guidance
        clamped = max(1, min(10, level))
        if clamped <= 2:
            difficulty_note = (
                "Difficulty: BEGINNER (level 1-2). Use very simple words only: greetings, colors, numbers, "
                "single-word or 2-word phrases (e.g. 'Hello', 'Good morning', 'Red ball'). "
                "The phrases should be so easy a complete beginner could repeat them."
            )
        elif clamped <= 4:
            difficulty_note = (
                "Difficulty: ELEMENTARY (level 3-4). Use short phrases of 3-5 words covering everyday "
                "objects, feelings and actions (e.g. 'I like cats', 'Where is my bag?')."
            )
        elif clamped <= 6:
            difficulty_note = (
                "Difficulty: INTERMEDIATE (level 5-6). Use complete simple sentences with a subject, "
                "verb and object. Include present-simple and present-continuous tenses "
                "(e.g. 'She is reading a book', 'Can I have some water?')."
            )
        elif clamped <= 8:
            difficulty_note = (
                "Difficulty: UPPER-INTERMEDIATE (level 7-8). Use compound sentences, past tense and "
                "common everyday idioms "
                "(e.g. 'I went to the park yesterday', 'It is raining cats and dogs')."
            )
        else:
            difficulty_note = (
                "Difficulty: ADVANCED (level 9-10). Use richer vocabulary, varied tenses and natural "
                "idiomatic expressions suitable for a confident learner "
                "(e.g. 'If you practice every day, you will improve quickly')."
            )

        prompt = (
            f"Create the content for {safe_target_language} for today - Day {next_day}.\n"
            f"{audience_note(safe_age_group)}\n"
            f"{difficulty_note}\n"
            f"{topic_instruction}"
            f"Native/base language for translations and explanations: {safe_base_language}.\n"
            "Rules:\n"
            f"- Generate exactly 3 short, useful {safe_target_language} phrases for one day of study.\n"
            f"- Make them practical and useful for this learner. {content_rule(safe_age_group)}\n"
            "- Do not reuse or closely paraphrase any existing phrase listed below.\n"
            f"- Keep the output suitable for a {safe_base_language} speaker.\n"
            f"- Each phrase must include a natural {safe_base_language} translation of the {safe_target_language} phrase.\n"
            f"- The field names are fixed: every field called \"en\" or ending in \"_en\" holds {safe_target_language} text "
            f"and every field called \"pt\" or ending in \"_pt\" holds {safe_base_language} text, whatever the name suggests.\n"
            f"- Each phrase must include a word_by_word array in the same order as the phrase: \"en\" is a word or chunk "
            f"copied from phrase_en exactly as written there, \"pt\" is its meaning in {safe_base_language}.\n"
            f"- example_sentence_en must be a new {safe_target_language} sentence that uses the words of phrase_en, and "
            f"example_sentence_pt its {safe_base_language} translation.\n"
            "- Keep example sentences simple and under 18 words when possible.\n"
            "- Generate exactly 5 unique study questions about these same phrases in the same response.\n"
            "- Every question front must end with a question mark and must not repeat another front.\n"
            "- Use at least 3 different question types from: "
            f"{', '.join(ALLOWED_LANGUAGE_QUESTION_TYPES)}.\n"
            "- Vary vocabulary, translation, completion, grammar, comprehension, and contextual usage as appropriate.\n"
            "- Keep each question tied directly to this lesson and suitable for an exam or oral assessment.\n"
            f"- Each question must include front_translation: a natural {safe_base_language} translation of the "
            f"question front (repeat the front unchanged when it is already fully in {safe_base_language}).\n"
            f"- Each question must include supporting_example_translation: the {safe_base_language} translation of "
            "supporting_example, or null when supporting_example is null.\n"
            "- Return JSON only using this exact shape:\n"
            "{\n"
            '  "phrases": [\n'
            "    {\n"
            '      "phrase_en": "string",\n'
            '      "phrase_pt": "string",\n'
            '      "example_sentence_en": "string",\n'
            '      "example_sentence_pt": "string",\n'
            '      "word_by_word": [\n'
            '        { "en": "string", "pt": "string" }\n'
            "      ]\n"
            "    }\n"
            "  ],\n"
            '  "questions": [\n'
            "    {\n"
            '      "front": "string ending with ?",\n'
            '      "back": "string",\n'
            '      "question_type": "vocabulary|translation|sentence_completion|grammar|comprehension|contextual_usage",\n'
            '      "supporting_example": "string or null",\n'
            '      "front_translation": "string",\n'
            '      "supporting_example_translation": "string or null"\n'
            "    }\n"
            "  ]\n"
            "}\n"
            "Existing phrases to avoid:\n"
            f"{existing_text}\n"
        )
        return prompt[:MAX_INITIAL_LANGUAGE_PROMPT_CHARS]

    def _extract_response_text(self, payload: dict[str, Any], provider_label: str = "Gemini") -> str:
        candidates = payload.get("candidates") or []
        for candidate in candidates:
            content = candidate.get("content") or {}
            parts = content.get("parts") or []
            for part in parts:
                text = part.get("text")
                if isinstance(text, str) and text.strip():
                    return text

        prompt_feedback = payload.get("promptFeedback") or {}
        block_reason = prompt_feedback.get("blockReason")
        if block_reason:
            raise RuntimeError(f"{provider_label} blocked the request: {block_reason}")

        raise RuntimeError(f"{provider_label} returned no text content.")

    def _strip_code_fences(self, text: str) -> str:
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else cleaned
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
        return cleaned.strip()

    def _validate_draft(self, draft: GeneratedLessonDraftSchema) -> None:
        if len(draft.phrases) != 3:
            raise RuntimeError("Gemini must return exactly 3 phrases.")

        seen_phrases: set[str] = set()
        for phrase in draft.phrases:
            normalized = phrase.phrase_en.strip().lower()
            if normalized in seen_phrases:
                raise RuntimeError("AI provider returned duplicate English phrases.")
            seen_phrases.add(normalized)

            if not phrase.word_by_word:
                raise RuntimeError("Each generated phrase must include word-by-word translations.")

        try:
            validate_language_question_batch(
                [question.model_dump() for question in draft.questions],
                [],
            )
        except ValueError as exc:
            raise RuntimeError(f"AI provider returned invalid lesson questions: {exc}") from exc
