"""Convert the LibreOffice MyThes thesauri (data/raw/*.dat) into compact
per-language JSON files used by the app (data/thesaurus_<lang>.json.gz).

Run via:  python tools/fetch_data.py  (downloads the raw files, then builds)

Output format: {lemma: [sense, ...]}, sense = {"p": pos, "w": [[word, tag], ...]}
tag: ""  - normal synonym
     "c" - colloquial (розм.)
     "f" - bookish / formal (книжн.)
     "l" - low priority (similar/compare/context-restricted)
"""
from __future__ import annotations

import gzip
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data"

# Ukrainian labels that make a synonym unsuitable for automatic replacement
UK_DROP = {
    "обл.", "заст.", "рідк.", "фам.", "знев.", "лайл.", "вульг.", "фольк.", "міф.",
    "поез.", "ірон.", "пестл.", "перен.", "образно", "підсил.", "сильніше",
    "в образній мові", "жарт.", "зневажл.", "діал.", "церк.", "грубо", "лише докон.",
}
UK_COLLOQ = {"розм."}
UK_FORMAL = {"книжн.", "офіц."}
UK_LOW = {"рідше", "пор.", "див. ще"}

PAREN = re.compile(r"\(([^)]*)\)")


def read_mythes(path: Path):
    """Yield (headword, [(pos_label, [items...]), ...])."""
    with path.open("rb") as fh:
        enc = fh.readline().decode("ascii", "ignore").strip().lstrip("\ufeff") or "UTF-8"
        lines = fh.read().decode(enc.replace("\ufeff", ""), "replace").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        i += 1
        if not line or "|" not in line:
            continue
        head, _, cnt = line.rpartition("|")
        try:
            n = int(cnt)
        except ValueError:
            continue
        senses = []
        for _ in range(n):
            if i >= len(lines):
                break
            parts = lines[i].split("|")
            i += 1
            senses.append((parts[0].strip(), [p.strip() for p in parts[1:] if p.strip()]))
        yield head.strip(), senses


def clean_word(w: str) -> str:
    w = PAREN.sub("", w).strip(" ,;.")
    return re.sub(r"\s+", " ", w)


def build_uk():
    raw = {}
    for head, senses in read_mythes(RAW / "th_uk_UA.dat"):
        items = []
        for _pos, words in senses:
            for w in words:
                labels = [l.strip() for l in PAREN.findall(w)]
                word = clean_word(w)
                if not word:
                    continue
                if labels and labels[0] in ("див.", "див. ще"):
                    items.append(("ref", word, "l" if labels[0] == "див. ще" else ""))
                    continue
                if any(l in UK_DROP for l in labels):
                    continue
                tag = ""
                if any(l in UK_COLLOQ for l in labels):
                    tag = "c"
                elif any(l in UK_FORMAL for l in labels):
                    tag = "f"
                elif labels:  # comparisons, context restrictions ("про людину") etc.
                    tag = "l"
                items.append(("w", word, tag))
        raw[head.lower()] = items

    result = {}
    for head, items in raw.items():
        words = []
        for kind, word, tag in items:
            if kind == "ref":
                words.append([word, tag])
                for k2, w2, t2 in raw.get(word.lower(), []):
                    if k2 == "w":
                        words.append([w2, t2 or tag])
            else:
                words.append([word, tag])
        words = dedupe(words, head)
        if words:
            result[head] = [{"p": "", "w": words}]
    return result


def build_ru():
    result = {}
    for head, senses in read_mythes(RAW / "th_ru_RU_M_aot_and_v2.dat"):
        out = []
        for label, words in senses:
            if "антоним" in label or "связанный" in label:
                continue
            tag = "l" if "сходный" in label else ""
            ws = dedupe([[clean_word(w), tag] for w in words], head)
            if ws:
                out.append({"p": "", "w": ws})
        if out:
            result[head.lower()] = out
    return result


def build_en():
    result = {}
    for head, senses in read_mythes(RAW / "th_en_US_v2.dat"):
        if not head.isascii() or not re.fullmatch(r"[A-Za-z][A-Za-z' -]*", head):
            continue
        out = []
        for label, words in senses:
            pos = label.strip("()")
            ws = []
            for w in words:
                if "(antonym)" in w or "(related term)" in w or "(generic term)" in w:
                    continue
                tag = "l" if "(similar term)" in w else ""
                ws.append([clean_word(w), tag])
            ws = dedupe(ws, head)
            if ws:
                out.append({"p": pos, "w": ws})
        if out:
            result.setdefault(head.lower(), []).extend(out)
    return result


def dedupe(words, head):
    seen = {head.lower()}
    out = []
    for w, t in words:
        k = w.lower()
        if not w or k in seen or len(w.split()) > 3:
            continue
        seen.add(k)
        out.append([w, t])
    return out


def main():
    for lang, fn in (("uk", build_uk), ("ru", build_ru), ("en", build_en)):
        data = fn()
        path = OUT / f"thesaurus_{lang}.json.gz"
        with gzip.open(path, "wt", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
        print(f"{lang}: {len(data)} headwords -> {path.name} ({path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
