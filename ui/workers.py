"""Background threads, so the window never freezes."""
from __future__ import annotations

import traceback

from PySide6.QtCore import QThread, Signal

from humanizer.result import Cancelled


class HumanizeWorker(QThread):
    progress = Signal(int, str)
    done = Signal(object)
    failed = Signal(str)
    cancelled_sig = Signal()

    def __init__(self, engine, text: str, lang: str, style: str, intensity: int):
        super().__init__()
        self.engine, self.text, self.lang, self.style, self.intensity = engine, text, lang, style, intensity
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def run(self):
        try:
            result = self.engine.humanize(
                self.text, self.lang, self.style, self.intensity,
                progress=lambda pct, msg="": self.progress.emit(int(pct), msg),
                cancelled=lambda: self._cancel,
            )
            self.done.emit(result)
        except Cancelled:
            self.cancelled_sig.emit()
        except Exception as e:  # shown to the user in a dialog
            traceback.print_exc()
            self.failed.emit(str(e) or e.__class__.__name__)


class CallWorker(QThread):
    """Run any function in the background and return its result."""
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, fn, *args):
        super().__init__()
        self.fn, self.args = fn, args

    def run(self):
        try:
            self.done.emit(self.fn(*self.args))
        except Exception as e:
            traceback.print_exc()
            self.failed.emit(str(e) or e.__class__.__name__)


class PullWorker(QThread):
    """Download an Ollama model in the background."""
    progress = Signal(float, float)
    done = Signal()
    failed = Signal(str)

    def __init__(self, name: str):
        super().__init__()
        self.name = name
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def run(self):
        from humanizer.engine_llm import pull_model

        try:
            pull_model(self.name, lambda d, t, s: self.progress.emit(float(d), float(t)), lambda: self._cancel)
            self.done.emit()
        except Cancelled:
            pass
        except Exception as e:
            traceback.print_exc()
            self.failed.emit(str(e) or e.__class__.__name__)
