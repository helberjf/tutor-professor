"""The advanced English pack, the French one and the two "more" packs, phrase by phrase.

`test_english_core_pack.py` covers the A1-A2 English pack. On top of the same
shape checks this pins, for those four:

  - every level of the ladder has lessons, which is why the packs were written;
  - no phrase is repeated within a language, older lessons included, because the
    review queue is keyed by the phrase and would merge the two;
  - the example contains the phrase, so it always becomes a fill-in-the-gap;
  - a breakdown that skips or invents a word is refused by the builder.

And for every lesson file, the hand-written ones included:

  - the breakdown explains the words of the phrase, spelled the same way;
  - foreign text keeps its own accents. Five of the first six French lessons
    were published without any ("Je suis alle au marche"), and a pass that
    restored Portuguese accents had put "há" and "comitê" into the others;
  - the example of a French lesson is French, not a note about it in English.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
API_DIR = REPO_ROOT / "apps" / "api"
LESSONS_DIR = API_DIR / "content" / "lessons"

sys.path.insert(0, str(API_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_lesson_packs import written_breakdown  # noqa: E402
from english_advanced_pack_data import LESSONS as ENGLISH_ADVANCED_LESSONS  # noqa: E402
from english_more_pack_data import LESSONS as ENGLISH_MORE_LESSONS  # noqa: E402
from french_core_pack_data import LESSONS as FRENCH_LESSONS  # noqa: E402
from french_more_pack_data import LESSONS as FRENCH_MORE_LESSONS  # noqa: E402
from services.offline_question_service import (  # noqa: E402
    build_offline_choice_questions,
    build_offline_lesson_questions,
)

PHRASES_PER_LESSON = 8
# language, lessons, lessons at each level
PACKS = [
    ("English", ENGLISH_ADVANCED_LESSONS, {level: 4 for level in range(5, 11)}),
    ("French", FRENCH_LESSONS, {**{level: 6 for level in range(1, 5)}, **{level: 2 for level in range(5, 11)}}),
    ("English", ENGLISH_MORE_LESSONS, {1: 8, 2: 8, 3: 10, 4: 10, 5: 12, 6: 12, 7: 12, 8: 12, 9: 9, 10: 9}),
    ("French", FRENCH_MORE_LESSONS, {1: 10, 2: 10, 3: 10, 4: 10, 5: 12, 6: 12, 7: 11, 8: 11, 9: 8, 10: 8}),
]
BAND_BY_LEVEL = {1: "A1", 2: "A1", 3: "A2", 4: "A2", 5: "B1", 6: "B1", 7: "B2", 8: "B2", 9: "C1", 10: "C2"}
NAME_IN_TITLE = {"English": "Inglês", "French": "Francês"}
# Spellings that do not exist in the language, taken from the ones that shipped.
MISSPELLED = {
    "French": r"etre|ete|passe compose|reunion|decision|comitê|malgre|plait|marche hier|plus tot|fetes|"
    r"capacite|randonnee|reactions|avec ca|a la|reconsiderer",
    "Spanish": r"há|comitê|como estas|mas tarde|mas temprano|deberiamos|reunion|decision|excursion|trafico|"
    r"habria|recibio|lineas|preterito",
    "Italian": r"há|piu|e stat[ao]|non e|capacita|festivita|chiamera|período",
    "German": r"spater|nachste|fruher|zufallig|hatte ich|ware|wahrend|ungewohnlich|bestatigt|fahigkeit|"
    r"umstande|uberdenken",
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def load(slug: str) -> dict:
    path = LESSONS_DIR / f"{slug}.json"
    require(path.exists(), f"{path.name} is missing — run python scripts/build_lesson_packs.py")
    return json.loads(path.read_text(encoding="utf-8"))


def phrase_key(phrase: str) -> str:
    return " ".join(re.sub(r"[!?.,:;]", " ", phrase).split()).casefold()


def test_committed_files_match_the_generator() -> None:
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "build_lesson_packs.py"), "--check"],
        capture_output=True,
        text=True,
    )
    require(
        result.returncode == 0,
        f"the committed packs are out of date with their source: {result.stdout.strip()}{result.stderr.strip()}",
    )


def test_every_level_has_its_lessons() -> None:
    for language, lessons, expected in PACKS:
        per_level = dict(Counter(entry["level"] for entry in lessons))
        require(per_level == expected, f"{language}: expected {expected} lessons per level, found {per_level}")
        for entry in lessons:
            prefix = f"{NAME_IN_TITLE[language]} {BAND_BY_LEVEL[entry['level']]} - "
            require(entry["title"].startswith(prefix), f"{entry['title']!r} is at level {entry['level']}")


def test_every_phrase_is_complete() -> None:
    for language, lessons, _expected in PACKS:
        for entry in lessons:
            slug = entry["slug"]
            data = load(slug)
            require("id" not in data, f"{slug} claims a lesson id; ids belong to the database")
            require(data["target_language"] == language, f"{slug} must be a {language} lesson")
            require(data["level"] == entry["level"], f"{slug} level mismatch")

            items = data["items"]
            breakdowns = data["content"]["phrase_breakdowns"]
            require(len(items) == PHRASES_PER_LESSON, f"{slug} has {len(items)} phrases")
            require(
                [item["word_en"] for item in items] == [breakdown["phrase_en"] for breakdown in breakdowns],
                f"{slug}: the breakdowns do not follow the phrases",
            )
            meanings = {item["word_pt"].casefold() for item in items}
            require(len(meanings) == len(items), f"{slug} translates two phrases the same way")

            for item, breakdown in zip(items, breakdowns):
                phrase = item["word_en"]
                for field, value in item.items():
                    require(value == value.strip() and bool(value), f"{slug}: bad {field} in {phrase!r}")
                bare = phrase.rstrip("!?.").strip().casefold()
                example = item["example_sentence_en"].casefold()
                require(bare in example, f"{slug}: the example does not use {phrase!r}")
                require(phrase_key(example) != phrase_key(phrase), f"{slug}: the example only repeats {phrase!r}")
                # The lesson screen keys each row by the pair.
                pairs = [(pair["en"], pair["pt"]) for pair in breakdown["word_by_word"]]
                require(len(set(pairs)) == len(pairs), f"{slug}: {phrase!r} repeats a pair")


def test_no_phrase_is_repeated_within_a_language() -> None:
    pack_files = {f"{entry['slug']}.json" for _language, lessons, _expected in PACKS for entry in lessons}
    seen: dict[tuple[str, str], str] = {}
    for path in sorted(LESSONS_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for item in data["items"]:
            key = (data.get("target_language", "English"), phrase_key(item["word_en"]))
            # Two older English lessons already share "Hello!"; only a repeat
            # that involves one of these packs is ours to refuse.
            if key in seen and pack_files & {seen[key], path.name}:
                raise AssertionError(f"{item['word_en']!r} is in both {seen[key]} and {path.name}")
            seen.setdefault(key, path.name)


def words(text: str) -> Counter[str]:
    return Counter(re.findall(r"[^\W\d_]+", text.casefold()))


def test_every_breakdown_spells_the_phrase_the_same_way() -> None:
    """Word order is left alone: German explains a split verb as one chunk."""

    for path in sorted(LESSONS_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        breakdowns = data["content"]["phrase_breakdowns"]
        require(
            [(item["word_en"], item["word_pt"]) for item in data["items"]]
            == [(breakdown["phrase_en"], breakdown["phrase_pt"]) for breakdown in breakdowns],
            f"{path.name}: the breakdowns do not follow the phrases",
        )
        for breakdown in breakdowns:
            explained = words(" ".join(pair["en"] for pair in breakdown["word_by_word"]))
            phrase = words(breakdown["phrase_en"])
            require(
                explained == phrase,
                f"{path.name}: {breakdown['phrase_en']!r} is explained with other words: "
                f"{sorted((explained - phrase) + (phrase - explained))}",
            )


def test_foreign_text_keeps_its_own_accents() -> None:
    for path in sorted(LESSONS_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        pattern = MISSPELLED.get(data.get("target_language", "English"))
        if pattern is None:
            continue
        texts = [item[field] for item in data["items"] for field in ("word_en", "example_sentence_en")]
        for text in texts:
            slip = re.search(rf"\b(?:{pattern})\b", text, re.IGNORECASE)
            require(slip is None, f"{path.name}: {slip and slip.group(0)!r} is misspelled in {text!r}")


def test_the_example_is_in_the_language_of_the_phrase() -> None:
    """The first lessons of the other languages carried a grammar note in English there."""

    for path in sorted(LESSONS_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("target_language", "English") == "English":
            continue
        for item in data["items"]:
            phrase = item["word_en"].rstrip("!?.").strip()
            require(
                phrase.casefold() in item["example_sentence_en"].casefold(),
                f"{path.name}: the example does not use {phrase!r}: {item['example_sentence_en']!r}",
            )


def test_french_follows_french_typography() -> None:
    for entry in [*FRENCH_LESSONS, *FRENCH_MORE_LESSONS]:
        for phrase, _phrase_pt, example, _example_pt, _breakdown in entry["items"]:
            for text in (phrase, example):
                require(not re.search(r"\S[!?;:]", text), f"{text!r} needs a space before its punctuation")


def test_each_lesson_fills_an_offline_question_bank() -> None:
    for language, lessons, _expected in PACKS:
        for entry in lessons:
            slug = entry["slug"]
            items = load(slug)["items"]

            review = build_offline_lesson_questions(items)
            require(len(review) >= 8, f"{slug} only yields {len(review)} review questions")
            gaps = [question for question in review if question.question_type == "sentence_completion"]
            require(len(gaps) * 2 == len(review), f"{slug}: an example did not become a fill-in-the-gap")

            choice = build_offline_choice_questions(items, target_language=language)
            require(len(choice) >= 8, f"{slug} only yields {len(choice)} multiple-choice questions")
            for question in choice:
                require(len(set(question.options)) == 4, f"{slug}: {question.question} lacks four options")
                require(question.correct_option in question.options, f"{slug}: {question.question} has no right answer")


def test_the_builder_refuses_a_breakdown_that_misses_a_word() -> None:
    pairs = written_breakdown("Tu viens d'où ?", "Tu viens=você vem | d'où=de onde")
    require(pairs[1] == {"en": "d'où", "pt": "de onde"}, f"unexpected pairs: {pairs}")
    for broken in ("Tu=você | d'où=de onde", "Tu viens=você vem | d'ou=de onde", "Tu viens d'où"):
        try:
            written_breakdown("Tu viens d'où ?", broken)
        except ValueError:
            continue
        raise AssertionError(f"the builder accepted {broken!r}")


def run() -> None:
    test_committed_files_match_the_generator()
    test_every_level_has_its_lessons()
    test_every_phrase_is_complete()
    test_no_phrase_is_repeated_within_a_language()
    test_every_breakdown_spells_the_phrase_the_same_way()
    test_foreign_text_keeps_its_own_accents()
    test_the_example_is_in_the_language_of_the_phrase()
    test_french_follows_french_typography()
    test_each_lesson_fills_an_offline_question_bank()
    test_the_builder_refuses_a_breakdown_that_misses_a_word()
    print("lesson packs: all checks passed")


if __name__ == "__main__":
    run()
