"""Morphology: lemmatising a word and inflecting a synonym into the same form.

Ukrainian / Russian use pymorphy3 (with its uk / ru dictionaries),
English uses lemminflect. Everything runs offline.
"""
from __future__ import annotations

import warnings
from functools import lru_cache

from .textutils import normalize_apostrophe

warnings.filterwarnings("ignore")

CASES = {"nomn", "gent", "datv", "accs", "ablt", "loct", "voct", "gen2", "acc2", "loc2", "gen1", "loc1"}
INFLECT_GRAMS = CASES | {"sing", "plur", "masc", "femn", "neut", "1per", "2per", "3per",
                         "past", "pres", "futr", "indc", "impr", "infn", "COMP", "Supr"}
CONTENT_POS_SLAVIC = {"NOUN", "ADJF", "ADJS", "VERB", "INFN", "ADVB", "GRND", "PRTF", "PRTS"}


class SlavicMorph:
    def __init__(self, lang: str):
        import pymorphy3

        self.lang = lang
        self.m = pymorphy3.MorphAnalyzer(lang=lang)

    @lru_cache(maxsize=50000)
    def parses(self, word: str):
        return tuple(self.m.parse(normalize_apostrophe(word.lower())))

    def is_known(self, word: str) -> bool:
        return all(self.m.word_is_known(normalize_apostrophe(w.lower())) for w in word.split())

    def analyse(self, word: str):
        """Best parse or None for words we should not touch (function words, unknown)."""
        ps = self.parses(word)
        if not ps:
            return None
        p = ps[0]
        if not self.m.word_is_known(normalize_apostrophe(word.lower())):
            return None
        if p.tag.POS not in CONTENT_POS_SLAVIC:
            return None
        if {"Name", "Surn", "Patr", "Geox", "Orgn", "Abbr", "Apro", "Anum"} & set(p.tag.grammemes):
            return None
        return p

    def lemma(self, word: str) -> str | None:
        p = self.analyse(word)
        return p.normal_form if p else None

    @staticmethod
    def _pos(tag) -> str:
        pos = tag.POS
        if pos == "INFN":
            return "VERB"
        if pos == "ADJS":
            return "ADJF"
        return pos

    def inflect_like(self, cand: str, word: str) -> str | None:
        """Put synonym `cand` (a dictionary form) into the same form as `word`.

        Returns None when the form is ambiguous or agreement could break.
        """
        word_parses = [p for p in self.parses(word) if p.score > 0.05] or list(self.parses(word))[:1]
        if not word_parses:
            return None
        base = word_parses[0]
        same = [p for p in word_parses if p.normal_form == base.normal_form and self._pos(p.tag) == self._pos(base.tag)]
        cand_words = cand.split()
        if len(cand_words) > 1:
            return self._inflect_phrase(cand_words, base, word)
        common: set[str] | None = None
        first = None
        for wp in same:
            forms = self._forms_like(cand, wp)
            if not forms:
                return None
            if first is None:
                first = forms[0]
            common = set(forms) if common is None else common & set(forms)
        if not common:
            return None  # the original form is ambiguous and the synonym's forms differ
        return first if first in common else sorted(common)[0]

    def _forms_like(self, cand: str, wp) -> list[str]:
        """All forms of `cand` that carry the same grammemes as parse `wp` (preferred first)."""
        main = self._inflect_single(cand, wp)
        if main is None:
            return []
        forms = [main]
        target = {g for g in wp.tag.grammemes if g in INFLECT_GRAMS} - {"masc", "femn", "neut"}
        if self._pos(wp.tag) != "NOUN":
            target = {g for g in wp.tag.grammemes if g in INFLECT_GRAMS}
        cps = [p for p in self.parses(cand) if self._pos(p.tag) == self._pos(wp.tag)]
        if cps and target:
            for f in cps[0].lexeme:
                g = set(f.tag.grammemes)
                if target <= g and ("plur" in g) == ("plur" in wp.tag.grammemes) and f.word not in forms:
                    forms.append(f.word)
        return forms

    def _inflect_single(self, cand: str, wp) -> str | None:
        target_pos = self._pos(wp.tag)
        cps = [p for p in self.parses(cand) if self._pos(p.tag) == target_pos]
        if not cps:
            return None
        cp = cps[0]
        if target_pos == "NOUN":
            # different gender / animacy would break agreement with adjectives & verbs
            if "plur" not in wp.tag.grammemes and wp.tag.gender != cp.tag.gender:
                return None
            if wp.tag.animacy and cp.tag.animacy and wp.tag.animacy != cp.tag.animacy:
                return None
            if ("Pltm" in cp.tag.grammemes) != ("Pltm" in wp.tag.grammemes):
                return None
        if target_pos in ("VERB", "GRND", "PRTF", "PRTS"):
            if wp.tag.aspect and cp.tag.aspect and wp.tag.aspect != cp.tag.aspect:
                return None
            if wp.tag.transitivity and cp.tag.transitivity and wp.tag.transitivity != cp.tag.transitivity:
                return None
        target = {g for g in wp.tag.grammemes if g in INFLECT_GRAMS}
        if target_pos == "NOUN":
            target -= {"masc", "femn", "neut"}
        if wp.tag.POS == "INFN" or "infn" in wp.tag.grammemes:
            return cp.word if (cp.tag.POS == "INFN" or "infn" in cp.tag.grammemes) else self._to_infinitive(cp)
        if wp.tag.POS != cp.tag.POS and wp.tag.POS in ("ADJS",):
            target.add("ADJS")
        try:
            res = cp.inflect(target) if target else cp
        except Exception:  # pymorphy can raise on odd tag sets
            res = None
        if res is None:
            return None
        if ("plur" in wp.tag.grammemes) != ("plur" in res.tag.grammemes):
            return None
        if wp.tag.case and res.tag.case and wp.tag.case != res.tag.case:
            return None
        return res.word

    def _to_infinitive(self, cp):
        try:
            res = cp.inflect({"INFN"}) if self.lang == "ru" else cp.inflect({"infn"})
            return res.word if res else None
        except Exception:
            return None

    def _inflect_phrase(self, words: list[str], base, original: str) -> str | None:
        # A multi-word synonym is safe when the original is already in dictionary form,
        # or when the phrase starts with a verb we can inflect ("брати участь").
        if normalize_apostrophe(original.lower()) == base.normal_form:
            return " ".join(words)
        if self._pos(base.tag) == "VERB":
            first = self._inflect_single(words[0], base)
            if first:
                return " ".join([first] + words[1:])
        return None


EN_SKIP_LEMMAS = {
    "be", "have", "do", "will", "would", "can", "could", "shall", "should", "may", "might", "must",
    "get", "make", "go", "say", "also", "not", "very", "just", "so", "then", "there", "here", "such",
    "other", "more", "most", "many", "much", "some", "any", "each", "every", "well", "only", "even",
}
UPOS_MAP = {"noun": "NOUN", "verb": "VERB", "adj": "ADJ", "adv": "ADV"}


class EnglishMorph:
    lang = "en"

    def __init__(self):
        import lemminflect

        self.li = lemminflect

    @lru_cache(maxsize=50000)
    def forms(self, word: str):
        """[(upos, lemma, penn_tag)] describing how `word` can be read."""
        w = word.lower()
        out = []
        lemmas = self.li.getAllLemmas(w)
        for upos, lems in lemmas.items():
            if upos not in ("NOUN", "VERB", "ADJ", "ADV"):
                continue
            for lem in lems:
                infl = self.li.getAllInflections(lem, upos=upos)
                for tag, fs in infl.items():
                    if w in fs:
                        out.append((upos, lem, tag))
        return tuple(out)

    def is_known(self, word: str) -> bool:
        from wordfreq import zipf_frequency

        return all(zipf_frequency(w, "en") > 1.5 for w in word.split())

    def analyse(self, word: str):
        fs = self.forms(word)
        if not fs:
            return None
        if any(lem in EN_SKIP_LEMMAS for _, lem, _ in fs):
            return None
        return fs

    def lemma(self, word: str) -> str | None:
        fs = self.analyse(word)
        return fs[0][1] if fs else None

    def inflect_like(self, cand: str, word: str, upos: str | None = None) -> str | None:
        fs = [f for f in self.forms(word) if upos is None or f[0] == upos]
        if not fs:
            return None
        results = set()
        for f_upos, lem, tag in fs:
            parts = cand.split()
            head = parts[0] if f_upos == "VERB" else parts[-1]
            if f_upos in ("ADJ", "ADV") and tag in ("JJ", "RB"):
                results.add(cand)
                continue
            if lem == word.lower() and tag in ("NN", "VB", "JJ", "RB"):
                results.add(cand)
                continue
            infl = self.li.getInflection(head, tag=tag)
            if not infl:
                return None
            new_head = infl[0]
            if f_upos == "VERB":
                results.add(" ".join([new_head] + parts[1:]))
            else:
                results.add(" ".join(parts[:-1] + [new_head]))
        if len(results) != 1:
            return None
        return results.pop()


_CACHE: dict[str, object] = {}


def get_morph(lang: str):
    if lang not in _CACHE:
        _CACHE[lang] = EnglishMorph() if lang == "en" else SlavicMorph(lang)
    return _CACHE[lang]
