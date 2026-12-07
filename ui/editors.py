"""Input editor (paste / drag-and-drop files) and the result editor with
clickable highlighted words for selective rephrasing."""
from __future__ import annotations

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QAction, QColor, QTextCharFormat, QTextCursor, QTextFormat
from PySide6.QtWidgets import QMenu, QPlainTextEdit, QTextEdit

from humanizer.files import SUPPORTED
from humanizer.result import Change
from humanizer.textutils import WORD_RE

PROP_ID = QTextFormat.UserProperty + 1
PROP_STATE = QTextFormat.UserProperty + 2   # 1 = changed by engine, 2 = chosen by user
PROP_GAP = QTextFormat.UserProperty + 3     # space between two highlighted words (colour only)


class InputEdit(QPlainTextEdit):
    fileDropped = Signal(str)

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)

    def _file(self, event):
        md = event.mimeData()
        if md.hasUrls():
            for url in md.urls():
                path = url.toLocalFile()
                if path.lower().endswith(SUPPORTED + (".doc",)):
                    return path
        return None

    def dragEnterEvent(self, e):
        if self._file(e):
            e.acceptProposedAction()
        else:
            super().dragEnterEvent(e)

    def dragMoveEvent(self, e):
        if self._file(e):
            e.acceptProposedAction()
        else:
            super().dragMoveEvent(e)

    def dropEvent(self, e):
        path = self._file(e)
        if path:
            e.acceptProposedAction()
            self.fileDropped.emit(path)
        else:
            super().dropEvent(e)


class OutputEdit(QTextEdit):
    """Shows the result. Highlighted words/phrases can be clicked to choose a
    synonym; right-click on any word offers synonyms as well."""

    # (word, sentence, global position, menu position, change id or -1)
    wordMenuRequested = Signal(str, str, int, QPoint, int)
    rephraseSelectionRequested = Signal(str, int, int)

    def __init__(self):
        super().__init__()
        self.setAcceptRichText(False)
        self.changes: dict[int, Change] = {}
        self.colors = {"changed": QColor("#FFE7A3"), "chosen": QColor("#C9F0D3")}
        self.highlight = True
        self.tr_fn = lambda key: key
        self.cursorPositionChanged.connect(self._plain_typing)

    # ------------------------------------------------------------ content
    def set_colors(self, changed: str, chosen: str):
        self.colors = {"changed": QColor(changed), "chosen": QColor(chosen)}
        self._recolor()

    def set_result(self, text: str, changes: list[Change]):
        self.blockSignals(True)
        self.setPlainText(text)
        self.changes = {}
        for i, ch in enumerate(changes):
            if ch.end <= ch.start:
                continue
            self.changes[i] = ch
            self._format_span(ch.start, ch.end, i, 1)
        # join the highlight of neighbouring changed words so phrases read as one block
        spans = sorted((c.start, c.end) for c in self.changes.values())
        for (_, e1), (s2, _) in zip(spans, spans[1:]):
            if 0 < s2 - e1 <= 2 and not text[e1:s2].strip():
                cur = QTextCursor(self.document())
                cur.setPosition(e1)
                cur.setPosition(s2, QTextCursor.KeepAnchor)
                fmt = QTextCharFormat()
                fmt.setProperty(PROP_GAP, True)
                fmt.setProperty(PROP_STATE, 1)
                if self.highlight:
                    fmt.setBackground(self.colors["changed"])
                cur.mergeCharFormat(fmt)
        self.blockSignals(False)
        self.moveCursor(QTextCursor.Start)

    def _format_span(self, start: int, end: int, cid: int, state: int):
        cur = QTextCursor(self.document())
        cur.setPosition(start)
        cur.setPosition(end, QTextCursor.KeepAnchor)
        fmt = QTextCharFormat()
        fmt.setProperty(PROP_ID, cid)
        fmt.setProperty(PROP_STATE, state)
        if self.highlight:
            fmt.setBackground(self.colors["changed" if state == 1 else "chosen"])
        cur.mergeCharFormat(fmt)

    def set_highlight(self, on: bool):
        self.highlight = on
        self._recolor()

    def _recolor(self):
        block = self.document().begin()
        while block.isValid():
            it = block.begin()
            while not it.atEnd():
                frag = it.fragment()
                fmt = frag.charFormat()
                if fmt.hasProperty(PROP_ID) or fmt.hasProperty(PROP_GAP):
                    cur = QTextCursor(self.document())
                    cur.setPosition(frag.position())
                    cur.setPosition(frag.position() + frag.length(), QTextCursor.KeepAnchor)
                    f = QTextCharFormat()
                    if self.highlight:
                        f.setBackground(self.colors["changed" if fmt.property(PROP_STATE) == 1 else "chosen"])
                    else:
                        f.setBackground(Qt.transparent)
                    cur.mergeCharFormat(f)
                it += 1
            block = block.next()

    def _plain_typing(self):
        # newly typed text must not inherit the highlight of a neighbouring word
        if not self.textCursor().hasSelection():
            self.setCurrentCharFormat(QTextCharFormat())

    # ----------------------------------------------------------- lookup
    def span_at(self, pos: int):
        """(change id, start, end) of the highlighted span containing `pos`, or None."""
        block = self.document().findBlock(pos)
        it = block.begin()
        while not it.atEnd():
            frag = it.fragment()
            if frag.position() <= pos < frag.position() + frag.length():
                fmt = frag.charFormat()
                if fmt.hasProperty(PROP_ID):
                    cid = fmt.property(PROP_ID)
                    return cid, *self._extent(cid, frag.position(), frag.position() + frag.length())
                return None
            it += 1
        return None

    def _extent(self, cid, start, end):
        # neighbouring fragments with the same id belong to the same span
        doc = self.document()
        while start > 0:
            c = QTextCursor(doc)
            c.setPosition(start)
            c.setPosition(start - 1, QTextCursor.KeepAnchor)
            if c.charFormat().property(PROP_ID) == cid and doc.characterAt(start - 1) != "\u2029":
                start -= 1
            else:
                break
        return start, end

    def word_at(self, pos: int):
        """(word, start, end) under position `pos`."""
        block = self.document().findBlock(pos)
        text = block.text()
        rel = pos - block.position()
        for m in WORD_RE.finditer(text):
            if m.start() <= rel <= m.end():
                return m.group(), block.position() + m.start(), block.position() + m.end()
        return None

    def sentence_at(self, pos: int) -> str:
        block = self.document().findBlock(pos)
        text = block.text()
        rel = pos - block.position()
        start = max(text.rfind(c, 0, rel) for c in ".!?…") + 1
        ends = [i for i in (text.find(c, rel) for c in ".!?…") if i != -1]
        end = min(ends) + 1 if ends else len(text)
        return text[start:end].strip()

    # ------------------------------------------------------------ actions
    def replace_span(self, start: int, end: int, new: str, cid: int | None, state: int = 2):
        cur = QTextCursor(self.document())
        cur.setPosition(start)
        cur.setPosition(end, QTextCursor.KeepAnchor)
        cur.beginEditBlock()
        cur.insertText(new, QTextCharFormat())
        cur.endEditBlock()
        if cid is not None:
            self._format_span(start, start + len(new), cid, state)

    def clear_span_format(self, start: int, end: int):
        cur = QTextCursor(self.document())
        cur.setPosition(start)
        cur.setPosition(end, QTextCursor.KeepAnchor)
        cur.setCharFormat(QTextCharFormat())

    def new_change_id(self, change: Change) -> int:
        cid = max(self.changes, default=-1) + 1
        self.changes[cid] = change
        return cid

    # ------------------------------------------------------------- events
    def mouseReleaseEvent(self, e):
        super().mouseReleaseEvent(e)
        if e.button() != Qt.LeftButton or self.textCursor().hasSelection():
            return
        pos = self.cursorForPosition(e.position().toPoint()).position()
        span = self.span_at(pos) or (self.span_at(pos - 1) if pos > 0 else None)
        if span:
            cid, start, end = span
            word = self.toPlainText()[start:end]
            self.wordMenuRequested.emit(word, self.sentence_at(start), start,
                                        self.mapToGlobal(e.position().toPoint()), cid)

    def contextMenuEvent(self, e):
        cur = self.textCursor()
        if cur.hasSelection() and len(cur.selectedText().strip()) > 1:
            menu = self.createStandardContextMenu()
            act = QAction(self.tr_fn("menu.rephrase_sel"), menu)
            s, t = cur.selectionStart(), cur.selectionEnd()
            act.triggered.connect(lambda: self.rephraseSelectionRequested.emit(
                self.toPlainText()[s:t], s, t))
            menu.insertAction(menu.actions()[0], act)
            menu.insertSeparator(menu.actions()[1])
            menu.exec(e.globalPos())
            return
        pos = self.cursorForPosition(e.pos()).position()
        span = self.span_at(pos)
        if span:
            cid, start, end = span
            self.wordMenuRequested.emit(self.toPlainText()[start:end], self.sentence_at(start), start,
                                        e.globalPos(), cid)
            return
        w = self.word_at(pos)
        if w:
            word, start, _end = w
            self.wordMenuRequested.emit(word, self.sentence_at(start), start, e.globalPos(), -1)
            return
        self.createStandardContextMenu().exec(e.globalPos())

    def standard_actions_menu(self) -> QMenu:
        return self.createStandardContextMenu()
