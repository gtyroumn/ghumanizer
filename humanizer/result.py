from __future__ import annotations

from dataclasses import dataclass, field


class Cancelled(Exception):
    """Raised inside an engine when the user presses Cancel."""


@dataclass
class Change:
    start: int
    end: int
    original: str
    alternatives: list[str]
    kind: str = "word"   # "word" | "phrase" | "rewrite"


@dataclass
class HumanizeResult:
    text: str
    changes: list[Change] = field(default_factory=list)
    lang: str = "uk"
    engine: str = "offline"
    warnings: list[str] = field(default_factory=list)
