"""Parse and validate the AWS simulados kept as plain-text files.

Each paper lives in scripts/content/<exam>_simulados/simulado-N.md:

    # DVA-C03 — Simulado N
    @ 1.1.4 | medium | apigateway/latest/developerguide/page.html
    Q: scenario and question
    - wrong option :: why it is wrong
    + correct option :: why it is correct
    E: the concept behind the question

The first field of "@" is the task of the official exam guide, followed by the
skill number in guides that number their skills (DVA-C03). Its first digit gives
the domain. The URL is relative to docs.aws.amazon.com unless it is absolute.
Two "+" options make a "Selecione DUAS respostas." item.
"""
from __future__ import annotations

import random
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

CONTENT_ROOT = Path(__file__).resolve().parent / "content"
DOCS = "https://docs.aws.amazon.com/"


@dataclass(frozen=True)
class ExamSpec:
    code: str
    content_dir: Path
    papers: int
    duration_minutes: int
    passing_percent: int
    # First digit of the task -> name, weight in the official guide, questions per paper.
    domains: dict[str, tuple[str, float, int]]
    # Task -> how many numbered skills the guide lists (0: the guide has no numbers).
    skills: dict[str, int]

    @property
    def question_count(self) -> int:
        return sum(count for _, _, count in self.domains.values())

    def blueprint(self) -> list[dict]:
        return [{"name": name, "weight": weight} for name, weight, _ in self.domains.values()]

    def every_skill(self) -> set[str]:
        return {f"{task}.{n}" if n else task
                for task, total in self.skills.items() for n in (range(1, total + 1) if total else [0])}


DVA_C03 = ExamSpec(
    code="DVA-C03", content_dir=CONTENT_ROOT / "dva_c03_simulados", papers=3, duration_minutes=130, passing_percent=72,
    domains={
        "1": ("Development with AWS Services", 0.30, 20),
        "2": ("Security", 0.26, 17),
        "3": ("Testing and Deployment", 0.22, 14),
        "4": ("Troubleshooting and Optimization", 0.22, 14),
    },
    skills={"1.1": 10, "1.2": 4, "1.3": 4, "2.1": 7, "2.2": 7, "2.3": 5,
            "3.1": 5, "3.2": 5, "3.3": 9, "4.1": 5, "4.2": 5, "4.3": 6},
)
CLF_C02 = ExamSpec(
    code="CLF-C02", content_dir=CONTENT_ROOT / "clf_c02_simulados", papers=3, duration_minutes=90, passing_percent=70,
    domains={
        "1": ("Cloud Concepts", 0.24, 16),
        "2": ("Security and Compliance", 0.30, 19),
        "3": ("Cloud Technology and Services", 0.34, 22),
        "4": ("Billing, Pricing, and Support", 0.12, 8),
    },
    skills={task: 0 for task in ("1.1", "1.2", "1.3", "1.4", "2.1", "2.2", "2.3", "2.4",
                                 "3.1", "3.2", "3.3", "3.4", "3.5", "3.6", "3.7", "3.8", "4.1", "4.2", "4.3")},
)
TWO_ANSWERS = "Selecione DUAS respostas."

_HEAD_RE = re.compile(r"^@ (\d\.\d(?:\.\d+)?) \| (easy|medium|hard) \| (\S+)$")
_LETTER_REF_RE = re.compile(r"(^|[\s(])[A-F][\.\)](\s|$)|\b(alternativa|opção|letra) [A-F]\b")


class SimuladoError(ValueError):
    pass


def parse_paper(path: Path, spec: ExamSpec) -> tuple[str, list[dict]]:
    lines = path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    if not lines[0].startswith("# "):
        raise SimuladoError(f"{path.name}: first line must be '# title'")
    title = lines[0][2:].strip()
    rows: list[dict] = []
    for number, line in enumerate(lines[1:], start=2):
        where = f"{path.name}:{number}"
        if not line.strip():
            continue
        head = _HEAD_RE.match(line)
        if head:
            skill, difficulty, url = head.groups()
            if skill not in spec.every_skill():
                raise SimuladoError(f"{where}: skill {skill} is not in the exam guide")
            rows.append({
                "skill": skill, "domain": spec.domains[skill[0]][0], "difficulty": difficulty,
                "reference_url": url if url.startswith("https://") else DOCS + url,
                "question": "", "options": [], "correct_options": [], "option_explanations": {}, "explanation": "",
            })
        elif not rows:
            raise SimuladoError(f"{where}: text before the first question")
        elif line.startswith("Q: ") and not rows[-1]["question"]:
            rows[-1]["question"] = line[3:].strip()
        elif line.startswith(("- ", "+ ")):
            option, separator, reason = line[2:].partition(" :: ")
            option, reason = option.strip(), reason.strip()
            if not separator or not option or not reason:
                raise SimuladoError(f"{where}: every option needs ' :: reason'")
            correct = line[0] == "+"
            rows[-1]["options"].append(option)
            rows[-1]["option_explanations"][option] = f"{'Correta' if correct else 'Incorreta'}: {reason}"
            if correct:
                rows[-1]["correct_options"].append(option)
        elif line.startswith("E: ") and not rows[-1]["explanation"]:
            rows[-1]["explanation"] = line[3:].strip()
        else:
            raise SimuladoError(f"{where}: unexpected line: {line[:60]}")
    for row in rows:
        _check(path.name, row)
        # The runner shows the stored order, so the answer must not sit in a fixed place.
        random.Random(row["question"]).shuffle(row["options"])
    quota = Counter({name: count for name, _, count in spec.domains.values()})
    found = Counter(row["domain"] for row in rows)
    if found != quota:
        raise SimuladoError(f"{path.name}: expected {dict(quota)}, found {dict(found)}")
    return title, rows


def _check(name: str, row: dict) -> None:
    where = f"{name} [{row['question'][:50]}]"
    correct, options = len(row["correct_options"]), len(row["options"])
    if not row["question"] or not row["explanation"]:
        raise SimuladoError(f"{where}: question and explanation are required")
    if (correct, options) not in {(1, 4), (2, 5)}:
        raise SimuladoError(f"{where}: use 1 correct of 4 or 2 of 5, found {correct} of {options}")
    if (correct == 2) != row["question"].endswith(TWO_ANSWERS):
        raise SimuladoError(f"{where}: only two-answer items end with '{TWO_ANSWERS}'")
    row["response_type"] = "multiple" if correct == 2 else "single"
    texts = [row["explanation"], *row["option_explanations"].values()]
    if any(_LETTER_REF_RE.search(text) for text in texts):
        raise SimuladoError(f"{where}: comments must not name options by letter")
    if len(row["question"]) > 1000 or len(row["explanation"]) > 2000 or any(len(o) > 500 for o in row["options"]):
        raise SimuladoError(f"{where}: text longer than the database columns")


def load_simulados(spec: ExamSpec) -> list[tuple[str, list[dict]]]:
    papers = [parse_paper(path, spec) for path in sorted(spec.content_dir.glob("simulado-*.md"))]
    questions = [row["question"] for _, rows in papers for row in rows]
    if len(papers) != spec.papers or len(set(questions)) != len(questions):
        raise SimuladoError(f"expected {spec.papers} papers without repeated questions")
    return papers


if __name__ == "__main__":
    for spec in (DVA_C03, CLF_C02):
        covered = set()
        for title, rows in load_simulados(spec):
            covered.update(row["skill"] for row in rows)
            single = [r for r in rows if r["response_type"] == "single"]
            rank = Counter(sorted(map(len, r["options"])).index(len(r["correct_options"][0])) for r in single)
            place = Counter(r["options"].index(r["correct_options"][0]) for r in single)
            print(title, len(rows), dict(Counter(r["difficulty"] for r in rows)), "multiple:", len(rows) - len(single),
                  "length rank:", sorted(rank.items()), "position:", sorted(place.items()))
        print(spec.code, "skills without questions:", sorted(spec.every_skill() - covered) or "none")
