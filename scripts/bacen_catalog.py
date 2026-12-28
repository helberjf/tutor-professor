"""Parse and validate the Banco Central (FGV) courses kept as plain text.

Each subject of an exam notice is a folder of scripts/content/<course> and each topic is a file NN-slug.md, in the order of the notice:

    # 01. Topic title
    @ the items of the notice this topic covers
    ## Section title
    body lines...
    ## Questões
    Q: scenario and question, on one line (a literal \\n breaks the line, for I/II/III items)
    - wrong option :: why it is wrong
    + correct option :: why it is correct
    E: the concept behind the question
    ## Flashcards
    F: front
    V: back

FGV items have five options and one answer. The app shuffles the options and shows
no letters, so the comment names each option by its first words.
"""
from __future__ import annotations

import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from dva_c02_v3_catalog import (
    _LETTER_REF_RE,
    _MARKDOWN_RE,
    _TITLE_RE,
    CatalogError,
    Lesson,
    _parse_cards,
    _split_code,
    default_normalize,
)

CONTENT_ROOT = Path(__file__).resolve().parent / "content"
OPTIONS = 5
MIN_SECTIONS = 3
MIN_QUESTIONS = 6
MIN_CARDS = 4
MAX_SECTION_CHARS = 2600


@dataclass(frozen=True)
class SubjectSpec:
    folder: str
    name: str
    emoji: str
    relevance: int
    description: str
    course: str = "bacen_auditor_p3"

    @property
    def content_dir(self) -> Path:
        return CONTENT_ROOT / self.course / self.folder


# In study order: the owner's weak subjects first, then the ones to keep warm.
AUDITOR = (
    SubjectSpec(
        "estatistica", "Probabilidade, Estatística e Econometria", "📊", 5,
        "Conhecimentos Específicos, 10 das 60 questões. Prioridade 1 de estudo. Tópicos na ordem do edital nº 1/2026.",
    ),
    SubjectSpec(
        "legislacao_etica", "Legislação e Ética", "⚖️", 5,
        "Conhecimentos Gerais, 6 das 30 questões. Prioridade 2 de estudo. Tópicos na ordem do edital nº 1/2026.",
    ),
    SubjectSpec(
        "portugues", "Língua Portuguesa", "📝", 5,
        "Conhecimentos Gerais, 10 das 30 questões. Prioridade 3 de estudo. Tópicos na ordem do edital nº 1/2026.",
    ),
    SubjectSpec(
        "governanca", "Governança, Privacidade, Segurança e Ética", "🛡️", 5,
        "Conhecimentos Específicos, 6 das 60 questões. Prioridade 4 de estudo. Tópicos na ordem do edital nº 1/2026.",
    ),
    SubjectSpec(
        "decisao", "Inteligência de Decisão e Setor Público", "🧭", 5,
        "Conhecimentos Específicos, 6 das 60 questões. Prioridade 5 de estudo. Tópicos na ordem do edital nº 1/2026.",
    ),
    SubjectSpec(
        "rlm", "Raciocínio Lógico-Matemático", "🧩", 5,
        "Conhecimentos Gerais, 6 das 30 questões. Tópicos na ordem do edital nº 1/2026.",
    ),
    SubjectSpec(
        "analise_bi", "Análise, BI e Visualização de Dados", "📊", 5,
        "Conhecimentos Específicos, 6 das 60 questões. Tópicos na ordem do edital nº 1/2026.",
    ),
    SubjectSpec(
        "bancos_dados", "Bancos de Dados, Modelagem e Arquitetura", "🗄️", 5,
        "Conhecimentos Específicos, 10 das 60 questões. Revisão: mais questões e menos teoria. Tópicos na ordem do edital nº 1/2026.",
    ),
    SubjectSpec(
        "programacao", "Programação e Engenharia de Software", "💻", 4,
        "Conhecimentos Específicos, 6 das 60 questões. Revisão: mais questões e menos teoria. Tópicos na ordem do edital nº 1/2026.",
    ),
    SubjectSpec(
        "engenharia_dados", "Engenharia e Processamento de Dados", "⚙️", 4,
        "Conhecimentos Específicos, 8 das 60 questões. Revisão: mais questões e menos teoria. Tópicos na ordem do edital nº 1/2026.",
    ),
    SubjectSpec(
        "ml_ia", "Machine Learning, Ciência de Dados e IA", "🤖", 4,
        "Conhecimentos Específicos, 8 das 60 questões. Revisão: mais questões e menos teoria. Tópicos na ordem do edital nº 1/2026.",
    ),
    SubjectSpec(
        "ingles", "Língua Inglesa", "🇬🇧", 4,
        "Conhecimentos Gerais, 8 das 30 questões. Revisão: textos curtos e questões no estilo da FGV. Tópicos na ordem do edital nº 1/2026.",
    ),
    SubjectSpec(
        "discursiva", "Prova Discursiva", "✍️", 5,
        "Duas questões de até 30 linhas, 20 pontos cada, mínimo de 10 em cada uma. Seis propostas inéditas com resposta modelo e grade de correção.",
    ),
)


def _tecnico(folder: str, name: str, emoji: str, relevance: int, share: str) -> SubjectSpec:
    return SubjectSpec(folder, name, emoji, relevance, f"{share} Tópicos na ordem do edital nº 2/2026.", "bacen_tecnico")


# In the order of the notice.
TECNICO = (
    # Both notices print the same Portuguese programme, so the lessons are shared.
    SubjectSpec("portugues", "Língua Portuguesa", "📝", 5,
                "Conhecimentos Gerais, 10 das 30 questões. Tópicos na ordem do edital nº 2/2026."),
    _tecnico("rlm", "Raciocínio Lógico Matemático", "🧩", 4, "Conhecimentos Gerais, 6 das 30 questões."),
    _tecnico("letramento", "Letramento em Tecnologia", "💻", 5, "Conhecimentos Gerais, 10 das 30 questões."),
    _tecnico("cidadania", "Cidadania", "🤝", 4, "Conhecimentos Gerais, 4 das 30 questões."),
    _tecnico("direito", "Noções de Direito Constitucional e Administrativo", "⚖️", 5,
             "Conhecimentos Específicos, 10 das 50 questões."),
    _tecnico("gestao_publica", "Gestão Pública", "🏛️", 5, "Conhecimentos Específicos, 8 das 50 questões."),
    _tecnico("gestao_pessoas", "Gestão de Pessoas", "👥", 5, "Conhecimentos Específicos, 8 das 50 questões."),
    _tecnico("logistica", "Gestão Logística e Patrimonial", "📦", 5, "Conhecimentos Específicos, 8 das 50 questões."),
    _tecnico("orcamento", "Gestão Orçamentária e Financeira", "💰", 5, "Conhecimentos Específicos, 8 das 50 questões."),
    _tecnico("seguranca", "Segurança Institucional", "🛡️", 5, "Conhecimentos Específicos, 8 das 50 questões."),
    _tecnico("redacao", "Redação", "✍️", 5, "Uma redação de 20 a 30 linhas, 60 pontos, mínimo de 30."),
)
COURSES = {"auditor": AUDITOR, "tecnico": TECNICO}


def _label(option: str, options: list[str]) -> str:
    """The shortest run of first words that no other option starts with."""
    words = option.split()
    for size in range(min(6, len(words)), len(words)):
        start = " ".join(words[:size])
        if sum(other.startswith(start) for other in options) == 1:
            return start.rstrip(",;:.") + "…"
    return option.rstrip(".")


def _comment(concept: str, options: list[str], correct: str, reasons: dict[str, str]) -> str:
    lines = [concept, "", f"✔ “{_label(correct, options)}”: {reasons[correct]}"]
    lines += [f"✘ “{_label(o, options)}”: {reasons[o]}" for o in options if o != correct]
    return "\n".join(lines)


def _parse_quiz(lines: list[str], where: str) -> list[dict]:
    items: list[dict] = []
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if line.startswith("Q: "):
            items.append({"question": line[3:].strip().replace("\\n", "\n"), "options": [], "correct": [], "reasons": {}, "concept": ""})
        elif not items:
            raise CatalogError(f"{where}: text before the first question")
        elif line.startswith(("- ", "+ ")):
            option, separator, reason = line[2:].partition(" :: ")
            option, reason = " ".join(option.split()), reason.strip()
            if not separator or not option or not reason:
                raise CatalogError(f"{where}: every option needs ' :: reason': {line[:60]}")
            items[-1]["options"].append(option)
            items[-1]["reasons"][option] = reason
            if line[0] == "+":
                items[-1]["correct"].append(option)
        elif line.startswith("E: ") and not items[-1]["concept"]:
            items[-1]["concept"] = line[3:].strip()
        else:
            raise CatalogError(f"{where}: unexpected line: {line[:60]}")
    result = []
    for number, item in enumerate(items, start=1):
        ctx, options = f"{where} question {number}", item["options"]
        if len(options) != OPTIONS or len({default_normalize(o) or o for o in options}) != OPTIONS:
            raise CatalogError(f"{ctx}: needs {OPTIONS} distinct options")
        if len(item["correct"]) != 1:
            raise CatalogError(f"{ctx}: mark exactly one correct option with '+'")
        if not item["concept"]:
            raise CatalogError(f"{ctx}: needs the 'E:' line")
        comment = _comment(item["concept"], options, item["correct"][0], item["reasons"])
        if _LETTER_REF_RE.search(comment):
            raise CatalogError(f"{ctx}: the comment names an option by letter")
        if len(item["question"]) > 1000 or len(comment) > 2000 or any(len(o) > 500 for o in options):
            raise CatalogError(f"{ctx}: longer than the database columns "
                               f"(question {len(item['question'])}, comment {len(comment)})")
        result.append({"question": item["question"], "options": options,
                       "correct_option": item["correct"][0], "explanation": comment})
    return result


def parse_topic(path: Path) -> Lesson:
    lines = path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    title = lines[0][2:].strip()
    if not lines[0].startswith("# ") or not _TITLE_RE.match(title):
        raise CatalogError(f"{path.name}: first line must be '# NN. Title'")
    if len(lines) < 2 or not lines[1].startswith("@ "):
        raise CatalogError(f"{path.name}: second line must be '@ items of the notice'")
    topic = Lesson(order=int(title[:2]), title=title, path=path)
    topic.sections.append({"title": "O que o edital cobra", "body": lines[1][2:].strip(), "code_example": None})
    blocks: list[tuple[str, list[str]]] = []
    in_code = False
    for line in lines[2:]:
        if line.startswith("```"):
            in_code = not in_code
        if not in_code and line.startswith("## "):
            blocks.append((line[3:].strip(), []))
        elif blocks:
            blocks[-1][1].append(line)
        elif line.strip():
            raise CatalogError(f"{path.name}: text before the first section")
    for heading, body in blocks:
        where = f"{path.name} [{heading}]"
        if heading == "Questões":
            topic.quiz = _parse_quiz(body, where)
        elif heading == "Flashcards":
            topic.flashcards = _parse_cards(body, where)
        else:
            text, code = _split_code(body, where)
            if not text or len(text) > MAX_SECTION_CHARS or _MARKDOWN_RE.search(text):
                raise CatalogError(f"{where}: needs 1-{MAX_SECTION_CHARS} characters of plain text, found {len(text)}")
            topic.sections.append({"title": heading, "body": text, "code_example": code})
    for label, found, minimum in (("sections", len(topic.sections) - 1, MIN_SECTIONS),
                                  ("questions", len(topic.quiz), MIN_QUESTIONS),
                                  ("flashcards", len(topic.flashcards), MIN_CARDS)):
        if found < minimum:
            raise CatalogError(f"{path.name}: needs at least {minimum} {label}, found {found}")
    return topic


def load_subject(spec: SubjectSpec) -> list[Lesson]:
    topics = [parse_topic(path) for path in sorted(spec.content_dir.glob("[0-9][0-9]-*.md"))]
    if not topics or [t.order for t in topics] != list(range(1, len(topics) + 1)):
        raise CatalogError(f"{spec.folder}: topics must be numbered 01..N without gaps")
    if any(not t.path.name.startswith(f"{t.order:02d}-") for t in topics):
        raise CatalogError(f"{spec.folder}: a file prefix differs from its title number")
    keys = Counter(default_normalize(q["question"]) for t in topics for q in t.quiz)
    repeated = [key[:60] for key, count in keys.items() if count > 1]
    if repeated:
        raise CatalogError(f"{spec.folder}: repeated questions {repeated}")
    return topics


def length_rank(topics: list[Lesson]) -> dict[int, float]:
    """Where the answer falls when options are sorted by length (0 = shortest).

    Options of equal length give no hint, so a tie is shared among its ranks.
    """
    rank = dict.fromkeys(range(5), 0.0)
    for question in (q for t in topics for q in t.quiz):
        lengths = sorted(map(len, question["options"]))
        size = len(question["correct_option"])
        tied = [i for i, length in enumerate(lengths) if length == size]
        for i in tied:
            rank[i] += 1 / len(tied)
    return {i: round(count, 1) for i, count in rank.items()}


if __name__ == "__main__":
    # python scripts/bacen_catalog.py [folder ...] checks only the named subjects.
    wanted = set(sys.argv[1:])
    for spec in dict.fromkeys(spec for subjects in COURSES.values() for spec in subjects):
        if wanted and spec.folder not in wanted:
            continue
        topics = load_subject(spec)
        for topic in topics:
            chars = sum(len(s["body"]) for s in topic.sections)
            print(f"{topic.title} | chars={chars} questions={len(topic.quiz)} cards={len(topic.flashcards)}")
        print(f"OK {spec.course} {spec.name}: {len(topics)} topics, {sum(len(t.quiz) for t in topics)} questions, "
              f"answer length rank {length_rank(topics)}")
