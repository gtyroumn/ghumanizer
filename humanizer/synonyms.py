"""Offline synonym search: thesaurus lookup + morphology + language purity + ranking."""
from __future__ import annotations

import gzip
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from wordfreq import zipf_frequency

from .morph import get_morph
from .purity import is_foreign
from .textutils import match_case, normalize_apostrophe, word_fits_language

DATA = Path(__file__).resolve().parent.parent / "data"

# minimal word frequency (Zipf scale) a synonym must have to count as a living word
MIN_ZIPF = {"uk": 2.3, "ru": 2.6, "en": 2.8}
UPOS = {"noun": "NOUN", "verb": "VERB", "adj": "ADJ", "adv": "ADV"}


@lru_cache(maxsize=1)
def _extra() -> dict:
    path = DATA / "extra_synonyms.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=3)
def load_thesaurus(lang: str) -> dict:
    path = DATA / f"thesaurus_{lang}.json.gz"
    thes: dict = {}
    if path.exists():
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            thes = json.load(fh)
    # curated groups go first with a "k" (curated) tag
    for group in _extra().get(lang, []):
        for head in group:
            key = normalize_apostrophe(head.lower())
            words = [[w, "k"] for w in group if w != head]
            thes.setdefault(key, [])
            thes[key] = [{"p": "", "w": words}] + thes[key]
    return thes


@lru_cache(maxsize=3)
def blacklist(lang: str) -> frozenset:
    return frozenset(w.lower() for w in _extra().get("blacklist", {}).get(lang, []))


@dataclass
class Candidate:
    form: str        # inflected and case-matched form, ready to insert
    lemma: str
    score: float
    confident: bool  # curated or mutual synonym: safe for automatic replacement


def _syn_set(thes: dict, lemma: str) -> set[str]:
    out = set()
    for sense in thes.get(lemma, []):
        out.update(normalize_apostrophe(w.lower()) for w, _ in sense["w"])
    return out


def _freq_score(style: str, z: float, z_orig: float) -> float:
    if style == "colloquial":
        return z * 0.9
    if style == "neutral":
        return 3.5 + 0.4 * z - 0.6 * abs(z - z_orig)
    # academic / official: keep the register close to the original, slightly more bookish
    return 4.0 - 0.8 * abs(z - (z_orig - 0.4))


def _banned(cand: str, lang: str) -> bool:
    bl = blacklist(lang)
    low = cand.lower()
    return low in bl or any(part in bl for part in low.split())


# forms of one word class that pymorphy tags separately
_POS_GROUP = {"ADJS": "ADJF", "PRTF": "ADJF", "PRTS": "ADJF", "INFN": "VERB", "GRND": "VERB"}


def find_synonyms(word: str, lang: str, style: str = "neutral",
                  context: list[str] | None = None, limit: int = 8,
                  apostrophe: str = "’") -> list[Candidate]:
    """Ranked, correctly inflected synonyms of `word` that keep the text in `lang`."""
    morph = get_morph(lang)
    thes = load_thesaurus(lang)
    analysis = morph.analyse(word)
    if analysis is None:
        return []
    lw = word.lower()
    z_orig = zipf_frequency(lw, lang)
    ctx = {normalize_apostrophe(c.lower()) for c in (context or [])}

    if lang == "en":
        readings = {(upos, lem) for upos, lem, _ in analysis}
        word_pos = next(iter(readings))[0] if len({u for u, _ in readings}) == 1 else "AMBIG"
    else:
        readings = {(None, analysis.normal_form)}
        word_pos = str(analysis.tag.POS)
        # a form that is also another part of speech ("правила": rules / she ruled) is never replaced
        # automatically; the context would decide, and we cannot see it reliably
        parses = morph.parses(word)
        top = max((p.score for p in parses), default=0)
        kinds = {_POS_GROUP.get(str(p.tag.POS), str(p.tag.POS)) for p in parses
                 if p.tag.POS and p.score >= top * 0.5}
        if len(kinds) > 1:
            word_pos = "AMBIG"

    for a in ("’", "ʼ", "'"):
        if a in word:
            apostrophe = a
    results: dict[str, Candidate] = {}
    for upos, lemma in readings:
        lemma_key = normalize_apostrophe(lemma)
        senses = thes.get(lemma_key)
        if not senses:
            continue
        for s_idx, sense in enumerate(senses):
            if upos and sense["p"] and UPOS.get(sense["p"]) != upos:
                continue
            sense_words = {normalize_apostrophe(w.lower()) for w, _ in sense["w"]}
            overlap = len(sense_words & ctx)
            for cand, tag in sense["w"]:
                if tag == "c" and style in ("academic", "official"):
                    continue
                if _banned(cand, lang) or any(is_foreign(x, lang) for x in cand.split()):
                    continue
                cl = normalize_apostrophe(cand.lower())
                if lang != "en" and not morph.is_known(cl):
                    continue
                if lang == "en" and upos == "ADV" and lw.endswith("ly") and not cl.endswith("ly"):
                    continue
                zs = [zipf_frequency(w, lang) for w in cl.split()]
                z = min(zs) if zs else 0
                if z < MIN_ZIPF[lang] and tag != "k":
                    continue
                form = morph.inflect_like(cand, lw, upos) if lang == "en" else morph.inflect_like(cl, lw)
                if not form or form.lower() == lw or not word_fits_language(form, lang):
                    continue
                if _banned(form, lang):
                    continue
                if lang != "en":
                    form = form.replace("'", apostrophe)
                mutual = lemma_key in _syn_set(thes, cl)
                score = _freq_score(style, z, z_orig)
                score += 1.5 if mutual else 0
                score += 0.7 * overlap
                score -= (0.6 if lang == "en" else 0.25) * s_idx
                if tag == "k":
                    score += 2.5
                elif tag == "l":
                    score -= 1.2
                elif tag == "f":
                    score += 0.8 if style in ("academic", "official") else (-0.8 if style == "colloquial" else 0)
                elif tag == "c" and style == "colloquial":
                    score += 0.8
                if " " in cand:
                    score -= 0.2 if style == "colloquial" else 0.6
                # Automatic replacement only for safe choices: curated groups, or (uk/ru)
                # frequent two-way thesaurus synonyms of non-nouns (nouns change sense too easily)
                confident = word_pos != "AMBIG" and (tag == "k" or (
                    lang != "en" and mutual and tag == "" and s_idx == 0 and z >= 3.3
                    and word_pos not in ("NOUN",)))
                key = form.lower()
                if key not in results or results[key].score < score:
                    results[key] = Candidate(match_case(word, form), cand, score, confident)
    ranked = sorted(results.values(), key=lambda c: -c.score)
    return ranked[:limit]
