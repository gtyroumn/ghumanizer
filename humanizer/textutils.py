"""Tokenizing, language detection and alphabet ("language purity") checks."""
from __future__ import annotations

import re
from dataclasses import dataclass

WORD_RE = re.compile(r"[^\W\d_]+(?:[’'ʼ\-][^\W\d_]+)*")
# URLs, e-mails, file names, code-like tokens: never touched
PROTECTED_RE = re.compile(
    r"(?:https?://|www\.)\S+|[\w.+-]+@[\w-]+\.[\w.]+|\b\w+\.(?:pdf|docx?|txt|py|exe|html?)\b",
    re.IGNORECASE,
)
SENT_SPLIT_RE = re.compile(r"(?<=[.!?…])[\"»”)]*\s+(?=[\"«“(]?[A-ZА-ЯІЇЄҐЁ0-9])")

UK_ONLY = set("іїєґІЇЄҐ")
RU_ONLY = set("ыэъёЫЭЪЁ")
CYR = re.compile(r"[а-яёіїєґА-ЯЁІЇЄҐ]")
LAT = re.compile(r"[A-Za-z]")

UK_MARKERS = {"і", "та", "що", "це", "як", "для", "не", "на", "який", "яка", "які", "також",
              "буде", "було", "від", "або", "щоб", "вже", "тому", "його", "їх", "ця", "цей"}
RU_MARKERS = {"и", "что", "это", "как", "для", "не", "на", "который", "которая", "также",
              "будет", "было", "от", "или", "чтобы", "уже", "поэтому", "его", "их", "эта", "этот"}

LANG_NAMES = {"uk": "Українська", "ru": "Русский", "en": "English"}


@dataclass
class Token:
    text: str
    is_word: bool
    protected: bool = False


def tokenize(text: str) -> list[Token]:
    """Split text into word / non-word tokens; concatenating them restores the text."""
    tokens: list[Token] = []
    pos = 0
    protected_spans = [(m.start(), m.end()) for m in PROTECTED_RE.finditer(text)]
    for start, end in protected_spans + [(len(text), len(text))]:
        chunk = text[pos:start]
        last = 0
        for m in WORD_RE.finditer(chunk):
            if m.start() > last:
                tokens.append(Token(chunk[last:m.start()], False))
            tokens.append(Token(m.group(), True))
            last = m.end()
        if last < len(chunk):
            tokens.append(Token(chunk[last:], False))
        if end > start:
            tokens.append(Token(text[start:end], False, protected=True))
        pos = end
    return tokens


def split_sentences(paragraph: str) -> list[str]:
    """Split a paragraph into sentences keeping the separating whitespace at the end."""
    parts = []
    last = 0
    for m in SENT_SPLIT_RE.finditer(paragraph):
        parts.append(paragraph[last:m.end()])
        last = m.end()
    if last < len(paragraph):
        parts.append(paragraph[last:])
    return parts


def detect_language(text: str) -> str:
    sample = text[:20000]
    cyr = len(CYR.findall(sample))
    lat = len(LAT.findall(sample))
    if lat > cyr:
        return "en"
    uk = sum(sample.count(c) for c in UK_ONLY)
    ru = sum(sample.count(c) for c in RU_ONLY)
    words = [w.lower() for w in WORD_RE.findall(sample)]
    uk += sum(1 for w in words if w in UK_MARKERS and w not in RU_MARKERS)
    ru += sum(1 for w in words if w in RU_MARKERS and w not in UK_MARKERS)
    return "ru" if ru > uk else "uk"


def word_fits_language(word: str, lang: str) -> bool:
    """True if every letter of the word belongs to the alphabet of `lang`."""
    letters = [c for c in word if c.isalpha()]
    if not letters:
        return True
    if lang == "en":
        return all("a" <= c.lower() <= "z" for c in letters)
    if any(LAT.match(c) for c in letters):
        return False
    if lang == "uk":
        return not any(c in RU_ONLY for c in letters)
    if lang == "ru":
        return not any(c in UK_ONLY for c in letters)
    return True


def match_case(template: str, word: str) -> str:
    if template.isupper() and len(template) > 1:
        return word.upper()
    if template[:1].isupper():
        return word[:1].upper() + word[1:]
    return word


def normalize_apostrophe(word: str) -> str:
    return word.replace("’", "'").replace("ʼ", "'")


def count_words(text: str) -> int:
    return len(WORD_RE.findall(text))
