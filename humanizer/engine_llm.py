"""High-quality engine: a local language model served by Ollama (https://ollama.com).

Everything runs on this computer: no cloud API, no key, no payment. The app talks to
Ollama's local server at http://127.0.0.1:11434.
"""
from __future__ import annotations

import difflib
import json
import re
import urllib.error
import urllib.request

from .engine_offline import OfflineEngine
from .purity import foreign_words, is_foreign
from .result import Cancelled, Change, HumanizeResult
from .synonyms import find_synonyms
from .textutils import WORD_RE, count_words, match_case

OLLAMA_URL = "http://127.0.0.1:11434"
# Presets offered in the app and the installer
MODEL_PRESETS = [
    {"name": "gemma3:4b", "tier": "light", "size": "3.3 GB", "bytes": 3_340_000_000},
    {"name": "gemma3:12b", "tier": "powerful", "size": "8.1 GB", "bytes": 8_150_000_000},
]
RECOMMENDED_MODELS = [m["name"] for m in MODEL_PRESETS]

# Prompts are written in the target language itself: it keeps the model in that language.
PROMPTS = {
    "uk": {
        "system": (
            "Ти — досвідчений редактор української мови. Ти перефразовуєш тексти так, щоб вони "
            "звучали природно, ніби їх написала людина. Пиши ВИКЛЮЧНО українською літературною мовою: "
            "жодного російського чи англійського слова, жодних суржикових конструкцій і русизмів. "
            "Власні назви, назви програм, формули, числа, коди та терміни латиницею, які є в оригіналі, "
            "залишай без змін. Зберігай зміст, факти, числа й послідовність думок. Нічого не додавай від себе, "
            "не пиши пояснень, вступів чи коментарів — лише готовий текст."
        ),
        "styles": {
            "academic": "Стиль: академічний — точна наукова лексика, чіткі логічні зв’язки, безособові конструкції, без розмовних слів.",
            "official": "Стиль: офіційно-діловий — стримано, лаконічно, нейтральна ділова лексика, без емоцій і розмовних слів.",
            "neutral": "Стиль: нейтральний і прозорий — прості, зрозумілі речення, без канцеляризмів і зайвих ускладнень.",
            "colloquial": "Стиль: природний розмовний — жива мова, як у звичайній розмові, різна довжина речень, але без вульгаризмів.",
        },
        "task": "Перефразуй текст нижче. Змінюй будову речень і лексику, чергуй короткі й довгі речення, уникай шаблонних фраз. Збережи поділ на абзаци.",
        "strength": ["Зміни лише частину слів і зворотів, загальна будова тексту має залишитися близькою до оригіналу.",
                     "Помірно перебудуй речення та заміни значну частину слів.",
                     "Глибоко переформулюй кожне речення, зберігаючи лише зміст."],
        "text": "Текст:",
        "fix": "У твоїй відповіді є слова не українською мовою: {words}. Перепиши текст повністю українською, замінивши їх українськими відповідниками.",
        "syn": ("Речення: «{sentence}»\nДобери 6 синонімів до слова «{word}», які підходять саме в цьому реченні "
                "і стоять у тій самій граматичній формі. Лише українською мовою. Виведи тільки слова, кожне з нового рядка."),
    },
    "ru": {
        "system": (
            "Ты — опытный редактор русского языка. Ты перефразируешь тексты так, чтобы они звучали "
            "естественно, будто их написал человек. Пиши ТОЛЬКО на русском литературном языке: ни одного "
            "украинского или английского слова. Имена собственные, названия программ, формулы, числа, коды и "
            "термины латиницей из оригинала оставляй без изменений. Сохраняй смысл, факты, числа и порядок мыслей. "
            "Ничего не добавляй от себя, не пиши пояснений, вступлений или комментариев — только готовый текст."
        ),
        "styles": {
            "academic": "Стиль: академический — точная научная лексика, чёткие логические связи, безличные конструкции, без разговорных слов.",
            "official": "Стиль: официально-деловой — сдержанно, лаконично, нейтральная деловая лексика, без эмоций и разговорных слов.",
            "neutral": "Стиль: нейтральный и ясный — простые понятные предложения, без канцелярита и лишних усложнений.",
            "colloquial": "Стиль: естественный разговорный — живая речь, как в обычном разговоре, разная длина предложений, без вульгаризмов.",
        },
        "task": "Перефразируй текст ниже. Меняй строение предложений и лексику, чередуй короткие и длинные предложения, избегай шаблонных фраз. Сохрани деление на абзацы.",
        "strength": ["Измени только часть слов и оборотов, общее строение текста должно остаться близким к оригиналу.",
                     "Умеренно перестрой предложения и замени значительную часть слов.",
                     "Глубоко переформулируй каждое предложение, сохраняя только смысл."],
        "text": "Текст:",
        "fix": "В твоём ответе есть слова не на русском языке: {words}. Перепиши текст полностью по-русски, заменив их русскими соответствиями.",
        "syn": ("Предложение: «{sentence}»\nПодбери 6 синонимов к слову «{word}», которые подходят именно в этом предложении "
                "и стоят в той же грамматической форме. Только на русском языке. Выведи только слова, каждое с новой строки."),
    },
    "en": {
        "system": (
            "You are an experienced English editor. You paraphrase texts so they read naturally, as if written "
            "by a person. Write ONLY in English: no words from any other language. Keep proper names, product "
            "names, formulas, numbers and codes exactly as in the original. Preserve the meaning, facts, numbers and "
            "the order of ideas. Do not add anything of your own and do not write explanations, introductions or "
            "comments - output only the finished text."
        ),
        "styles": {
            "academic": "Style: academic - precise scholarly vocabulary, clear logical links, impersonal constructions, no colloquialisms.",
            "official": "Style: official and professional - restrained, concise, neutral business vocabulary, no emotion or slang.",
            "neutral": "Style: neutral and transparent - plain, clear sentences without jargon or needless complexity.",
            "colloquial": "Style: natural and conversational - lively everyday language, contractions, varied sentence length, no vulgarity.",
        },
        "task": "Paraphrase the text below. Change sentence structure and vocabulary, mix short and long sentences, avoid cliches. Keep the paragraph breaks.",
        "strength": ["Change only some words and phrases; the overall structure should stay close to the original.",
                     "Moderately restructure sentences and replace a good share of the words.",
                     "Thoroughly rephrase every sentence, keeping only the meaning."],
        "text": "Text:",
        "fix": "Your answer contains words that are not English: {words}. Rewrite the text entirely in English, replacing them with English equivalents.",
        "syn": ("Sentence: \"{sentence}\"\nGive 6 synonyms for the word \"{word}\" that fit this exact sentence and keep the "
                "same grammatical form. English only. Output only the words, one per line."),
    },
}


class OllamaError(RuntimeError):
    pass


def _request(path: str, payload: dict | None = None, timeout: float = 600):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(OLLAMA_URL + path, data=data,
                                 headers={"Content-Type": "application/json"} if data else {})
    return urllib.request.urlopen(req, timeout=timeout)


def list_models(timeout: float = 1.5) -> list[str] | None:
    """Installed Ollama models, or None if Ollama is not running."""
    try:
        with _request("/api/tags", timeout=timeout) as r:
            return sorted(m["name"] for m in json.load(r).get("models", []))
    except (urllib.error.URLError, OSError, ValueError):
        return None


class LlmEngine:
    name = "llm"

    def __init__(self, model: str):
        self.model = model

    def _generate(self, system: str, prompt: str, expect_chars: int, on_progress, cancelled,
                  temperature: float = 0.75) -> str:
        payload = {
            "model": self.model, "system": system, "prompt": prompt, "stream": True,
            "options": {"temperature": temperature, "top_p": 0.9, "repeat_penalty": 1.1,
                        "num_ctx": 8192},
            "keep_alive": "15m",
        }
        out = []
        try:
            with _request("/api/generate", payload) as r:
                for line in r:
                    if cancelled():
                        raise Cancelled()
                    if not line.strip():
                        continue
                    msg = json.loads(line)
                    if msg.get("error"):
                        raise OllamaError(msg["error"])
                    out.append(msg.get("response", ""))
                    on_progress(min(1.0, sum(len(x) for x in out) / max(expect_chars, 1)))
                    if msg.get("done"):
                        break
        except urllib.error.HTTPError as e:
            raise OllamaError(f"Ollama: {e.code} {e.read().decode(errors='ignore')[:200]}") from e
        except urllib.error.URLError as e:
            raise OllamaError("err.ollama_connect") from e
        return _clean_answer("".join(out))

    @staticmethod
    def _chunks(text: str, limit: int = 1400) -> list[str]:
        """Group paragraphs into chunks of about `limit` characters (keeps separators)."""
        parts = re.split(r"(\n\s*\n)", text)
        chunks, cur = [], ""
        for p in parts:
            if len(cur) + len(p) > limit and cur.strip():
                chunks.append(cur)
                cur = ""
            cur += p
        if cur:
            chunks.append(cur)
        return chunks

    def humanize(self, text: str, lang: str, style: str, intensity: int = 1,
                 progress=None, cancelled=None) -> HumanizeResult:
        progress = progress or (lambda pct, msg="": None)
        cancelled = cancelled or (lambda: False)
        P = PROMPTS[lang]
        system = P["system"] + "\n" + P["styles"][style]
        chunks = self._chunks(text)
        total = sum(len(c) for c in chunks) or 1
        done = 0
        outputs, warnings = [], []
        progress(1, "msg.loading_model")
        for idx, chunk in enumerate(chunks):
            if not chunk.strip():
                outputs.append(chunk)
                done += len(chunk)
                continue
            lead = chunk[:len(chunk) - len(chunk.lstrip())]
            trail = chunk[len(chunk.rstrip()):]
            body = chunk.strip()
            prompt = f"{P['task']} {P['strength'][intensity]}\n\n{P['text']}\n{body}"

            def on_progress(frac, base=done, size=len(chunk), i=idx):
                progress(min(99, 2 + int(97 * (base + frac * size) / total)),
                         f"msg.llm_chunk|{i + 1}|{len(chunks)}")

            answer = self._generate(system, prompt, len(body), on_progress, cancelled)
            bad = foreign_words(answer, body, lang)
            if bad:
                fix = P["fix"].format(words=", ".join(bad[:15]))
                answer = self._generate(system, f"{prompt}\n\n{fix}", len(body), on_progress, cancelled, 0.4)
                bad = foreign_words(answer, body, lang)
            if bad or not answer.strip() or count_words(answer) < 0.4 * count_words(body):
                # the model failed to keep the language (or returned too little): offline fallback
                fallback = OfflineEngine().humanize(body, lang, style, intensity, cancelled=cancelled)
                answer = fallback.text
                warnings.append(f"warn.fallback_mixed|{idx + 1}|{', '.join(bad[:5])}" if bad else
                                f"warn.fallback|{idx + 1}")
            outputs.append(lead + fix_punctuation(answer, lang) + trail)
            done += len(chunk)
        result_text = "".join(outputs)
        changes = diff_changes(text, result_text)
        return HumanizeResult(result_text, changes, lang, self.name, warnings)

    def suggest(self, word: str, sentence: str, lang: str, cancelled=lambda: False) -> list[str]:
        """Context-aware synonyms for one word (used by the click menu)."""
        P = PROMPTS[lang]
        answer = self._generate(P["system"], P["syn"].format(word=word, sentence=sentence.strip()),
                                60, lambda f: None, cancelled, temperature=0.5)
        out = []
        for line in answer.splitlines():
            w = re.sub(r"^[\s\-–•*\d.)]+", "", line).strip(" .,;\"«»'")
            if not w or len(w.split()) > 3 or any(is_foreign(x, lang) for x in w.split()):
                continue
            if not word[:1].isupper() and not (w.isupper() and len(w) > 1):
                w = w[:1].lower() + w[1:]
            w = match_case(word, w)
            if w.lower() != word.lower() and w not in out:
                out.append(w)
        return out[:8]


def _clean_answer(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```\w*\n?|```$", "", text).strip()
    # drop a "Here is the text:" style first line
    first, _, rest = text.partition("\n")
    if rest and first.rstrip().endswith(":") and len(first) < 80:
        text = rest.strip()
    if len(text) > 1 and text[0] in "«\"“" and text[-1] in "»\"”" and text.count(text[0]) == 1:
        text = text[1:-1]
    return text


# Ukrainian puts no comma after a sentence-opening conjunction ("Проте впровадження…"),
# but models trained mostly on other languages often add one.
UK_NO_COMMA = re.compile(r"(^|[.!?…]\s+|\n)(Проте|Однак|Але|Та|І|А|Тому|Тож|Зате),\s+", re.M)


def fix_punctuation(text: str, lang: str) -> str:
    if lang == "uk":
        text = UK_NO_COMMA.sub(lambda m: f"{m.group(1)}{m.group(2)} ", text)
    return text


def diff_changes(original: str, new: str) -> list[Change]:
    """Word-level diff: spans of `new` that differ from `original`, for highlighting."""
    o_words = [m.group().lower() for m in WORD_RE.finditer(original)]
    n_matches = list(WORD_RE.finditer(new))
    n_words = [m.group().lower() for m in n_matches]
    sm = difflib.SequenceMatcher(a=o_words, b=n_words, autojunk=False)
    o_list = [m.group() for m in WORD_RE.finditer(original)]
    changes = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op in ("replace", "insert") and j2 > j1:
            for j in range(j1, j2):
                m = n_matches[j]
                orig = " ".join(o_list[i1:i2]) if op == "replace" and (i2 - i1) <= 4 else ""
                changes.append(Change(m.start(), m.end(), orig, [], "rewrite"))
    return changes


def offline_alternatives(word: str, lang: str, style: str, sentence: str) -> list[str]:
    ctx = [w.lower() for w in WORD_RE.findall(sentence)]
    return [c.form for c in find_synonyms(word, lang, style, ctx)]


def pull_model(name: str, progress, cancelled=lambda: False) -> None:
    """Download a model through Ollama. progress(done_bytes, total_bytes, status).
    A model comes in several parts (digests); the bytes are summed over all of them."""
    layers: dict[str, tuple[int, int]] = {}
    try:
        with _request("/api/pull", {"model": name, "stream": True}, timeout=3600) as r:
            for line in r:
                if cancelled():
                    raise Cancelled()
                if not line.strip():
                    continue
                msg = json.loads(line)
                if msg.get("error"):
                    raise OllamaError(msg["error"])
                if msg.get("total") and msg.get("digest"):
                    layers[msg["digest"]] = (msg.get("completed", 0), msg["total"])
                done = sum(d for d, _ in layers.values())
                total = sum(t for _, t in layers.values())
                progress(done, total, msg.get("status", ""))
                if msg.get("status") == "success":
                    return
    except urllib.error.URLError as e:
        raise OllamaError("err.ollama_connect") from e


_UNITS = {"en": ("B", "KB", "MB", "GB"), "ru": ("Б", "КБ", "МБ", "ГБ"), "uk": ("Б", "КБ", "МБ", "ГБ")}


def human_size(n: float, lang: str = "en") -> str:
    units = _UNITS.get(lang, _UNITS["en"])
    for i, unit in enumerate(units):
        if n < 1024 or i == 3:
            return f"{n:.1f} {unit}" if i == 3 else f"{n:.0f} {unit}"
        n /= 1024
    return f"{n:.1f} {units[3]}"


# ---------------------------------------------------------------- own model files
def find_ollama() -> str | None:
    import os
    import shutil
    from pathlib import Path

    exe = shutil.which("ollama")
    if exe:
        return exe
    local = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe"
    return str(local) if local.exists() else None


MODEL_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*(:[a-z0-9._-]+)?$")


def model_name_from_file(path: str) -> str:
    from pathlib import Path

    stem = Path(path).stem.lower()
    name = re.sub(r"[^a-z0-9._-]+", "-", stem).strip("-._") or "my-model"
    return name[:60]


def create_from_gguf(path: str, name: str, cancelled=lambda: False) -> str:
    """Register a local .gguf model file in Ollama under `name` (ollama create)."""
    import subprocess
    import tempfile
    from pathlib import Path

    if not MODEL_NAME_RE.match(name):
        raise OllamaError("err.model_name")
    if not Path(path).is_file():
        raise OllamaError("err.model_file")
    exe = find_ollama()
    if not exe or list_models() is None:
        raise OllamaError("err.ollama_connect")
    with tempfile.TemporaryDirectory() as tmp:
        modelfile = Path(tmp) / "Modelfile"
        modelfile.write_text(f'FROM "{Path(path).resolve()}"\n', encoding="utf-8")
        log = Path(tmp) / "out.txt"
        with open(log, "wb") as out:  # a file, not a pipe: progress output can be long
            proc = subprocess.Popen([exe, "create", name, "-f", str(modelfile)], stdout=out,
                                    stderr=subprocess.STDOUT, creationflags=0x08000000)
            while proc.poll() is None:
                if cancelled():
                    proc.kill()
                    proc.wait()
                    raise Cancelled()
                try:
                    proc.wait(timeout=0.5)
                except subprocess.TimeoutExpired:
                    pass
        output = log.read_text(encoding="utf-8", errors="ignore")
    if proc.returncode != 0:
        lines = [ln.strip() for ln in re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", output).splitlines() if ln.strip()]
        raise OllamaError(lines[-1] if lines else f"ollama create: {proc.returncode}")
    return name
