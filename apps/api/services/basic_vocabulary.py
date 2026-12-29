"""Everyday words the chat tutor can translate before any lesson teaches them.

The tutor answers from the student's own lessons. Its suggested questions ask for
colours, which a new account has not studied yet, and it used to dodge them.
"""
from __future__ import annotations

# Portuguese, then the languages the app teaches, in this order.
LANGUAGE_ORDER = ("English", "French", "Spanish", "German", "Italian", "Russian")

_COLOURS = """
azul|blue|bleu|azul|blau|blu|синий
vermelho|red|rouge|rojo|rot|rosso|красный
verde|green|vert|verde|grün|verde|зелёный
amarelo|yellow|jaune|amarillo|gelb|giallo|жёлтый
preto|black|noir|negro|schwarz|nero|чёрный
branco|white|blanc|blanco|weiß|bianco|белый
cinza|gray|gris|gris|grau|grigio|серый
marrom|brown|marron|marrón|braun|marrone|коричневый
laranja|orange|orange|naranja|orange|arancione|оранжевый
rosa|pink|rose|rosa|rosa|rosa|розовый
roxo|purple|violet|morado|lila|viola|фиолетовый
"""

_NUMBERS = """
um|one|un|uno|eins|uno|один
dois|two|deux|dos|zwei|due|два
três|three|trois|tres|drei|tre|три
quatro|four|quatre|cuatro|vier|quattro|четыре
cinco|five|cinq|cinco|fünf|cinque|пять
seis|six|six|seis|sechs|sei|шесть
sete|seven|sept|siete|sieben|sette|семь
oito|eight|huit|ocho|acht|otto|восемь
nove|nine|neuf|nueve|neun|nove|девять
dez|ten|dix|diez|zehn|dieci|десять
"""

_GREETINGS = """
oi|hi|salut|hola|hallo|ciao|привет
bom dia|good morning|bonjour|buenos días|guten Morgen|buongiorno|доброе утро
boa tarde|good afternoon|bon après-midi|buenas tardes|guten Tag|buon pomeriggio|добрый день
boa noite|good evening|bonsoir|buenas noches|guten Abend|buonasera|добрый вечер
obrigado|thank you|merci|gracias|danke|grazie|спасибо
por favor|please|s'il vous plaît|por favor|bitte|per favore|пожалуйста
desculpe|sorry|pardon|perdón|Entschuldigung|scusa|извините
até logo|see you later|à bientôt|hasta luego|bis später|a dopo|до скорого
"""

_EVERYDAY = """
água|water|eau|agua|Wasser|acqua|вода
amigo|friend|ami|amigo|Freund|amico|друг
cachorro|dog|chien|perro|Hund|cane|собака
casa|house|maison|casa|Haus|casa|дом
comida|food|nourriture|comida|Essen|cibo|еда
dia|day|jour|día|Tag|giorno|день
escola|school|école|escuela|Schule|scuola|школа
família|family|famille|familia|Familie|famiglia|семья
gato|cat|chat|gato|Katze|gatto|кот
hoje|today|aujourd'hui|hoy|heute|oggi|сегодня
livro|book|livre|libro|Buch|libro|книга
noite|night|nuit|noche|Nacht|notte|ночь
trabalho|work|travail|trabajo|Arbeit|lavoro|работа
"""


def _rows(block: str) -> list[dict[str, str]]:
    rows = []
    for line in block.strip().splitlines():
        portuguese, *translations = line.split("|")
        rows.append({"Portuguese": portuguese, **dict(zip(LANGUAGE_ORDER, translations, strict=True))})
    return rows


THEMES: dict[str, list[dict[str, str]]] = {
    "cores": _rows(_COLOURS),
    "números": _rows(_NUMBERS),
    "saudações": _rows(_GREETINGS),
}
BASIC_WORDS: list[dict[str, str]] = [row for rows in THEMES.values() for row in rows] + _rows(_EVERYDAY)
