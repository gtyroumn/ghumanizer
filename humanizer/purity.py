"""Language purity: make sure the output contains no words of another language.

Ukrainian and Russian share most letters, so an alphabet check alone cannot catch
"очень" in a Ukrainian text. A word therefore counts as foreign when it uses letters
of another alphabet, or when the target language's dictionary does not know it while
the other language's dictionary does.
"""
from __future__ import annotations

from .morph import get_morph
from .textutils import WORD_RE, normalize_apostrophe, word_fits_language

OTHER = {"uk": "ru", "ru": "uk"}


def is_foreign(word: str, lang: str) -> bool:
    if not word_fits_language(word, lang):
        return True
    if lang not in OTHER:
        return False
    w = normalize_apostrophe(word.lower())
    own = get_morph(lang).m
    other = get_morph(OTHER[lang]).m
    parts = w.split("-") if "-" in w else [w]
    for part in parts:
        if part and not own.word_is_known(part) and other.word_is_known(part):
            return True
    return False


def foreign_words(output: str, source: str, lang: str) -> list[str]:
    """Words in `output` that are not in `lang` and were not already in `source`
    (names and terms copied from the original are allowed)."""
    src = {w.lower() for w in WORD_RE.findall(source)}
    bad: list[str] = []
    for w in WORD_RE.findall(output):
        if w.lower() in src or w in bad:
            continue
        if is_foreign(w, lang):
            bad.append(w)
    return bad
