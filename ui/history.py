"""Recent results, kept only on this computer (%APPDATA%\\GHumanizer\\history.json)."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

LIMIT = 30


def data_dir() -> Path:
    return Path(os.environ.get("APPDATA", str(Path.home()))) / "GHumanizer"


def _path() -> Path:
    return data_dir() / "history.json"


def load() -> list[dict]:
    try:
        items = json.loads(_path().read_text(encoding="utf-8"))
        return [i for i in items if isinstance(i, dict) and "src" in i and "out" in i]
    except (OSError, ValueError):
        return []


def add(src: str, out: str, lang: str, style: str, engine: str) -> None:
    items = [i for i in load() if i.get("src") != src or i.get("out") != out]
    items.insert(0, {"time": time.time(), "src": src, "out": out, "lang": lang, "style": style, "engine": engine})
    _write(items[:LIMIT])


def clear() -> None:
    _write([])


def _write(items: list[dict]) -> None:
    try:
        _path().parent.mkdir(parents=True, exist_ok=True)
        tmp = _path().with_suffix(".tmp")
        tmp.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
        tmp.replace(_path())
    except OSError:
        pass
