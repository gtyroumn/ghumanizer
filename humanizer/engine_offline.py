"""Built-in offline humanizer: style rules + morphology-aware synonym replacement."""
from __future__ import annotations

import random
import re
from collections import Counter

from .morph import get_morph
from .result import Change, HumanizeResult, Cancelled
from .styles import CONNECTORS, EN_CONTRACT, EN_EXPAND, PHRASES, REPLACE_RATE, SPLIT_AT
from .synonyms import find_synonyms
from .textutils import WORD_RE, match_case, split_sentences, tokenize

# Markers that wrap an already changed fragment: \ue000<id>\ue001<text>\ue002
M_START, M_MID, M_END = "\ue000", "\ue001", "\ue002"
MARK_RE = re.compile(f"{M_START}(\\d+){M_MID}(.*?){M_END}", re.S)
MIN_LEN = {"uk": 4, "ru": 4, "en": 4}


class OfflineEngine:
    name = "offline"

    def __init__(self, seed: int | None = None):
        self.rng = random.Random(seed)

    # ------------------------------------------------------------------ public
    def humanize(self, text: str, lang: str, style: str, intensity: int = 1,
                 progress=None, cancelled=None) -> HumanizeResult:
        progress = progress or (lambda pct, msg="": None)
        cancelled = cancelled or (lambda: False)
        self.changes: list[Change] = []
        self.used_lemmas: Counter = Counter()
        self.lang, self.style, self.intensity = lang, style, intensity
        morph = get_morph(lang)

        progress(1, "msg.analyze")
        self.key_terms = self._key_terms(text, morph)
        self.apostrophe = "'" if text.count("'") > text.count("’") + text.count("ʼ") else ("ʼ" if "ʼ" in text else "’")

        paragraphs = re.split(r"(\n+)", text)
        total = sum(len(p) for p in paragraphs) or 1
        done = 0
        out_parts = []
        for part in paragraphs:
            if cancelled():
                raise Cancelled()
            if not part.strip() or part.startswith("\n"):
                out_parts.append(part)
                done += len(part)
                continue
            sentences = split_sentences(part)
            new_sentences = []
            for sent in sentences:
                if cancelled():
                    raise Cancelled()
                new_sentences.append(self._process_sentence(sent))
                done += len(sent)
                progress(min(99, 2 + int(97 * done / total)), "msg.paraphrase")
            out_parts.append("".join(new_sentences))
        return self._assemble("".join(out_parts), text, lang)

    # --------------------------------------------------------------- pipeline
    def _key_terms(self, text: str, morph) -> set[str]:
        """Nouns repeated often are most likely terms of the topic: keep them unchanged."""
        counts: Counter = Counter()
        words = WORD_RE.findall(text)
        for w in words:
            a = morph.analyse(w)
            if not a:
                continue
            if self.lang == "en":
                if all(upos == "NOUN" for upos, _, _ in a):
                    counts[a[0][1]] += 1
            elif str(a.tag.POS) == "NOUN":
                counts[a.normal_form] += 1
        threshold = max(3, len(words) // 300)
        return {lem for lem, n in counts.items() if n >= threshold}

    def _mark(self, new: str, original: str, alternatives: list[str], kind: str) -> str:
        self.changes.append(Change(0, 0, original, alternatives, kind))
        return f"{M_START}{len(self.changes) - 1}{M_MID}{new}{M_END}"

    def _process_sentence(self, sent: str) -> str:
        s = self._connectors(sent)
        s = self._phrases(s)
        if self.lang == "en":
            s = self._contractions(s)
        s = self._words(s)
        s = self._split_long(s)
        return s

    def _connectors(self, sent: str) -> str:
        lead = len(sent) - len(sent.lstrip())
        body = sent[lead:]
        for _cat, (variants, by_style) in CONNECTORS[self.lang].items():
            for v in sorted(variants, key=len, reverse=True):
                m = re.match(re.escape(v) + r"(?:,\s*|\s+)", body)
                if not m:
                    continue
                options = [o for o in by_style[self.style] if o.strip(" ,:").lower() != v.lower()]
                if not options or self.rng.random() > 0.8:
                    return sent
                choice = self.rng.choice(options)
                rest = body[m.end():]
                # "Отже, " -> "Тож ": the following word stays lowercase as it was
                marked = self._mark(choice.rstrip(), v, [o.rstrip() for o in by_style[self.style]] + [v], "phrase")
                return sent[:lead] + marked + choice[len(choice.rstrip()):] + rest
        return sent

    def _phrases(self, s: str) -> str:
        rules = PHRASES[self.lang]
        for phrase in sorted(rules, key=len, reverse=True):
            alts = rules[phrase].get(self.style) or rules[phrase].get("*")
            if not alts:
                continue
            pattern = re.compile(r"(?<![\w’'])" + re.escape(phrase) + r"(?![\w’'])", re.IGNORECASE)

            def repl(m, alts=alts, phrase=phrase):
                if M_START in s[max(0, m.start() - 12):m.start()]:
                    return m.group()
                options = [a for a in alts if a.lower() != m.group().lower()] or alts
                choice = match_case(m.group(), self.rng.choice(options))
                return self._mark(choice, m.group(), [match_case(m.group(), a) for a in alts], "phrase")

            s = pattern.sub(repl, s)
        # deleting/shortening a phrase can leave "notably, that" style artefacts: tidy spaces
        return re.sub(r" {2,}", " ", s)

    def _contractions(self, s: str) -> str:
        if self.style == "colloquial" or (self.style == "neutral" and self.intensity == 2):
            pairs = EN_CONTRACT
        elif self.style in ("academic", "official"):
            pairs = EN_EXPAND
        else:
            return s
        for a, b in pairs:
            # contract only before another word ("as it is." stays untouched)
            tail = r"(?=\s+[A-Za-z])" if pairs is EN_CONTRACT else r"(?![\w’'])"
            pattern = re.compile(r"(?<![\w’'])" + re.escape(a) + tail, re.IGNORECASE)
            s = pattern.sub(lambda m, b=b: match_case(m.group(), b), s)
        return s

    def _words(self, s: str) -> str:
        # Work only on the text outside markers
        pieces = re.split(f"({M_START}\\d+{M_MID}.*?{M_END})", s)
        rate = REPLACE_RATE[self.style][self.intensity]
        context = [w.lower() for w in WORD_RE.findall(MARK_RE.sub(lambda m: m.group(2), s))]
        out = []
        first_word_seen = False
        for piece in pieces:
            if piece.startswith(M_START):
                out.append(piece)
                first_word_seen = True
                continue
            tokens = tokenize(piece)
            last_changed = -3
            for i, tok in enumerate(tokens):
                if not tok.is_word or tok.protected:
                    continue
                is_first = not first_word_seen
                first_word_seen = True
                w = tok.text
                if len(w) < MIN_LEN[self.lang] or (w[:1].isupper() and not is_first) or (w.isupper() and len(w) > 1):
                    continue
                if i - last_changed < 3 or self.rng.random() > rate:
                    continue
                if self._governs_infinitive(tokens, i):
                    continue
                cands = find_synonyms(w, self.lang, self.style, context, apostrophe=self.apostrophe)
                if not cands:
                    continue
                lem = get_morph(self.lang).lemma(w)
                if lem in self.key_terms:
                    continue
                top = cands[0].score
                pool = [c for c in cands[:3] if c.confident and c.score >= top - 1.5
                        and self.used_lemmas[c.lemma.lower()] < 2]
                if not pool:
                    continue
                choice = pool[0] if len(pool) == 1 or self.rng.random() < 0.55 else self.rng.choice(pool[1:])
                self.used_lemmas[choice.lemma.lower()] += 1
                alts = [c.form for c in cands]
                tok.text = self._mark(choice.form, w, alts, "word")
                last_changed = i
            out.append("".join(t.text for t in tokens))
        result = "".join(out)
        if self.lang == "en":
            result = self._fix_articles(result)
        return result

    def _governs_infinitive(self, tokens, i) -> bool:
        """'допомагають вирішувати', 'help solve': changing such a verb can break the construction."""
        nxt = next((t.text for t in tokens[i + 1:] if t.is_word), None)
        if not nxt:
            return False
        morph = get_morph(self.lang)
        if self.lang == "en":
            return any(u == "VERB" and tag == "VB" for u, _, tag in morph.forms(nxt)) and                 any(u == "VERB" for u, _, _ in morph.forms(tokens[i].text))
        p = morph.parses(nxt)
        return bool(p) and (p[0].tag.POS == "INFN" or "infn" in p[0].tag.grammemes)

    def _fix_articles(self, s: str) -> str:
        def repl(m):
            art, space, word_start = m.group(1), m.group(2), m.group(3)
            nxt = MARK_RE.sub(lambda x: x.group(2), word_start)
            vowel = nxt[:1].lower() in "aeio" or (nxt[:1].lower() == "u" and not nxt.lower().startswith(("uni", "use", "usu")))
            new = "an" if vowel else "a"
            return match_case(art, new) + space + word_start

        return re.sub(rf"\b([Aa]n?)(\s+)({M_START}\d+{M_MID}\w)", repl, s)

    def _split_long(self, s: str) -> str:
        if self.style in ("academic", "official") and self.intensity < 2:
            return s
        plain_len = len(WORD_RE.findall(MARK_RE.sub(lambda m: m.group(2), s)))
        if plain_len < 22:
            return s
        for sep in SPLIT_AT[self.lang]:
            idx = s.find(sep)
            if idx == -1:
                continue
            left, right = s[:idx], s[idx + len(sep):]
            if len(WORD_RE.findall(left)) < 7 or len(WORD_RE.findall(right)) < 7:
                continue
            conj = sep.strip(" ,;")
            conj = conj[:1].upper() + conj[1:]
            if self.lang == "en" and conj.lower() == "however":
                conj = "However,"
            return left + ". " + conj + " " + right
        return s

    # --------------------------------------------------------------- assembly
    def _assemble(self, marked: str, original: str, lang: str) -> HumanizeResult:
        out = []
        pos = 0
        last = 0
        changes = []
        for m in MARK_RE.finditer(marked):
            chunk = marked[last:m.start()]
            out.append(chunk)
            pos += len(chunk)
            ch = self.changes[int(m.group(1))]
            new = m.group(2)
            ch.start, ch.end = pos, pos + len(new)
            changes.append(ch)
            out.append(new)
            pos += len(new)
            last = m.end()
        out.append(marked[last:])
        text = "".join(out)
        return HumanizeResult(text=text, changes=changes, lang=lang, engine=self.name)
