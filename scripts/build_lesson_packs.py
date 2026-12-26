"""Write the curated lesson packs into apps/api/content/lessons.

    python scripts/build_lesson_packs.py            # write the files
    python scripts/build_lesson_packs.py --check    # fail if they are stale

The lesson data lives in the `*_pack_data.py` files listed in PACKS; this only
turns it into the JSON shape `scripts/init_db.py` seeds. Generating rather than
hand-writing three hundred files is what keeps them all in the same shape.

The word-by-word breakdown is written next to each phrase, as
"chunk=meaning | chunk=meaning", and one whose chunks do not add up to the
phrase is refused.

No file carries an `id`. Ids belong to the database, which assigns the next free
one, and a seed file claiming an id is how a lesson gets overwritten by accident.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from english_advanced_pack_data import LESSONS as ENGLISH_ADVANCED_LESSONS  # noqa: E402
from english_core_pack_data import LESSONS as ENGLISH_CORE_LESSONS  # noqa: E402
from english_more_pack_data import LESSONS as ENGLISH_MORE_LESSONS  # noqa: E402
from french_core_pack_data import LESSONS as FRENCH_LESSONS  # noqa: E402
from french_more_pack_data import LESSONS as FRENCH_MORE_LESSONS  # noqa: E402

LESSONS_DIR = REPO_ROOT / "apps" / "api" / "content" / "lessons"
PACKS: list[tuple[str, list[dict]]] = [
    ("English", ENGLISH_CORE_LESSONS),
    ("English", ENGLISH_ADVANCED_LESSONS),
    ("English", ENGLISH_MORE_LESSONS),
    ("French", FRENCH_LESSONS),
    ("French", FRENCH_MORE_LESSONS),
]


def _letters(text: str) -> str:
    """The text without spaces, hyphens or punctuation, to compare two spellings.

    Apostrophes stay: "J'ai" and "Jai" are not the same word.
    """

    return re.sub(r"[\s\-!?.,:;]", "", text).casefold()


def written_breakdown(phrase: str, breakdown: str) -> list[dict[str, str]]:
    """Parse "chunk=meaning | chunk=meaning", refusing one that misses a word."""

    pairs: list[dict[str, str]] = []
    for part in breakdown.split("|"):
        chunk, separator, meaning = (piece.strip() for piece in part.partition("="))
        if not separator or not chunk or not meaning:
            raise ValueError(f"{phrase!r}: {part.strip()!r} is not chunk=meaning")
        pairs.append({"en": chunk, "pt": meaning})
    if _letters("".join(pair["en"] for pair in pairs)) != _letters(phrase):
        raise ValueError(f"{phrase!r}: the breakdown does not add up to the phrase: {breakdown}")
    return pairs


def build_lesson(entry: dict, language: str = "English") -> dict:
    return {
        "title": entry["title"],
        "theme": entry["theme"],
        "objective": entry["objective"],
        "level": entry["level"],
        "target_language": language,
        "content": {
            "daily_goal": f"{len(entry['items'])} frases para praticar",
            "phrase_breakdowns": [
                {
                    "phrase_en": phrase,
                    "phrase_pt": phrase_pt,
                    "word_by_word": written_breakdown(phrase, breakdown),
                }
                for phrase, phrase_pt, _example, _example_pt, breakdown in entry["items"]
            ],
        },
        "items": [
            {
                # The columns are named after English, whatever the language is.
                "word_en": phrase,
                "word_pt": phrase_pt,
                "example_sentence_en": example,
                "example_sentence_pt": example_pt,
            }
            for phrase, phrase_pt, example, example_pt, _breakdown in entry["items"]
        ],
    }


def render(entry: dict, language: str = "English") -> str:
    return json.dumps(build_lesson(entry, language), ensure_ascii=False, indent=2) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the curated lesson packs.")
    parser.add_argument("--check", action="store_true", help="Only report whether the files are current.")
    args = parser.parse_args()

    entries = [(language, entry) for language, lessons in PACKS for entry in lessons]
    stale: list[str] = []
    phrases = 0

    for language, entry in entries:
        path = LESSONS_DIR / f"{entry['slug']}.json"
        payload = render(entry, language)
        phrases += len(entry["items"])

        current = path.read_text(encoding="utf-8") if path.exists() else ""
        if current == payload:
            continue
        stale.append(path.name)
        if not args.check:
            path.write_text(payload, encoding="utf-8", newline="\n")

    print(f"{len(entries)} lessons, {phrases} phrases.")

    if args.check and stale:
        print(f"Out of date: {', '.join(stale)}. Run python scripts/build_lesson_packs.py")
        return 1
    if stale:
        print(f"Wrote {len(stale)} file(s).")
    else:
        print("Everything already up to date.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
