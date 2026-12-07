"""Widgets shared by the app and the installer: a frameless window with its own title bar
buttons, and a selectable option card."""
from __future__ import annotations

import sys

from PySide6.QtCore import QEvent, QObject, QPoint, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QMainWindow, QPushButton, QVBoxLayout, QWidget

from .theme import DEFAULT_THEME, THEMES, icon

GRIP = 5  # invisible border used to resize the window


class _DragFilter(QObject):
    """Drag the window by a widget (the header); double-click maximizes."""

    def __init__(self, window: "FramelessWindow"):
        super().__init__(window)
        self.window = window

    def eventFilter(self, obj, e):
        t = e.type()
        if t == QEvent.MouseButtonPress and e.button() == Qt.LeftButton:
            if obj.childAt(e.position().toPoint()) is None or isinstance(obj.childAt(e.position().toPoint()), QLabel):
                handle = self.window.windowHandle()
                if handle:
                    handle.startSystemMove()
                return True
        elif t == QEvent.MouseButtonDblClick and self.window.resizable:
            self.window.toggle_maximized()
            return True
        return False


class FramelessWindow(QMainWindow):
    """A window without the Windows title bar; the app draws its own header."""

    def __init__(self, resizable: bool = True):
        super().__init__()
        self.resizable = resizable
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint)
        self.setMouseTracking(True)
        self.setAttribute(Qt.WA_Hover, True)
        self._margins(False)
        self._max_btn: QPushButton | None = None
        self._tr = lambda key: key

    # ---------------------------------------------------------------- frame
    def _margins(self, maximized: bool):
        m = 0 if maximized else (GRIP if self.resizable else 1)
        self.setContentsMargins(m, m, m, m)

    def paintEvent(self, e):
        p = QPainter(self)
        t = THEMES[DEFAULT_THEME]
        p.fillRect(self.rect(), QColor(t["bg"]))
        if not self.isMaximized():
            p.setPen(QPen(QColor(t["border"]), 1))
            p.drawRect(self.rect().adjusted(0, 0, -1, -1))
        p.end()

    def changeEvent(self, e):
        if e.type() == QEvent.WindowStateChange:
            self._margins(self.isMaximized())
            if self._max_btn:
                self._update_max_icon()
        super().changeEvent(e)

    def showEvent(self, e):
        super().showEvent(e)
        if sys.platform == "win32":  # keep minimize from the taskbar and Win+arrow snapping
            try:
                import ctypes

                hwnd = int(self.winId())
                gwl_style = -16
                style = ctypes.windll.user32.GetWindowLongW(hwnd, gwl_style)
                extra = 0x00020000 | (0x00010000 if self.resizable else 0)  # WS_MINIMIZEBOX, WS_MAXIMIZEBOX
                ctypes.windll.user32.SetWindowLongW(hwnd, gwl_style, style | extra)
            except Exception:
                pass

    def toggle_maximized(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    # --------------------------------------------------------------- resize
    def _edges(self, pos: QPoint):
        if not self.resizable or self.isMaximized():
            return Qt.Edges()
        x, y, w, h = pos.x(), pos.y(), self.width(), self.height()
        edges = Qt.Edges()
        if x <= GRIP:
            edges |= Qt.LeftEdge
        if x >= w - GRIP:
            edges |= Qt.RightEdge
        if y <= GRIP:
            edges |= Qt.TopEdge
        if y >= h - GRIP:
            edges |= Qt.BottomEdge
        return edges

    def mouseMoveEvent(self, e):
        edges = self._edges(e.position().toPoint())
        if edges in (Qt.LeftEdge | Qt.TopEdge, Qt.RightEdge | Qt.BottomEdge):
            self.setCursor(Qt.SizeFDiagCursor)
        elif edges in (Qt.RightEdge | Qt.TopEdge, Qt.LeftEdge | Qt.BottomEdge):
            self.setCursor(Qt.SizeBDiagCursor)
        elif edges & (Qt.LeftEdge | Qt.RightEdge):
            self.setCursor(Qt.SizeHorCursor)
        elif edges & (Qt.TopEdge | Qt.BottomEdge):
            self.setCursor(Qt.SizeVerCursor)
        else:
            self.unsetCursor()
        super().mouseMoveEvent(e)

    def mousePressEvent(self, e):
        edges = self._edges(e.position().toPoint())
        if e.button() == Qt.LeftButton and edges and self.windowHandle():
            self.windowHandle().startSystemResize(edges)
            return
        super().mousePressEvent(e)

    # -------------------------------------------------------- title buttons
    def make_draggable(self, widget: QWidget):
        widget.installEventFilter(_DragFilter(self))

    def window_buttons(self, tr, maximize: bool = True) -> QWidget:
        """Minimize / maximize / close. `tr(key)` gives tooltips."""
        self._tr = tr
        t = THEMES[DEFAULT_THEME]
        box = QWidget()
        lay = QHBoxLayout(box)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(2)
        self._win_btns = []
        specs = [("min", "Win", self.showMinimized, "win.min")]
        if maximize:
            specs.append(("max", "Win", self.toggle_maximized, "win.max"))
        specs.append(("close", "Close", self.close, "win.close"))
        for name, obj, slot, tip in specs:
            b = QPushButton()
            b.setObjectName(obj)
            b.setIcon(icon(name, t["muted"], 18))
            b.setIconSize(QSize(18, 18))
            b.setFocusPolicy(Qt.NoFocus)
            b.clicked.connect(slot)
            b.setProperty("tip", tip)
            lay.addWidget(b)
            self._win_btns.append(b)
            if name == "max":
                self._max_btn = b
        self.retranslate_window_buttons()
        return box

    def retranslate_window_buttons(self):
        for b in getattr(self, "_win_btns", []):
            b.setToolTip(self._tr(b.property("tip")))
        if self._max_btn:
            self._update_max_icon()

    def _update_max_icon(self):
        t = THEMES[DEFAULT_THEME]
        maxed = self.isMaximized()
        self._max_btn.setIcon(icon("restore" if maxed else "max", t["muted"], 18))
        self._max_btn.setToolTip(self._tr("win.restore" if maxed else "win.max"))


class OptionCard(QFrame):
    """A selectable card: title, description, optional level bars and an optional warning."""

    clicked = Signal()

    def __init__(self, bars: int = 0, parent=None):
        super().__init__(parent)
        self.setObjectName("Option")
        self.setCursor(Qt.PointingHandCursor)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 11)
        lay.setSpacing(2)
        self.title = QLabel()
        self.title.setObjectName("OptionTitle")
        self.desc = QLabel()
        self.desc.setObjectName("OptionDesc")
        self.desc.setWordWrap(True)
        lay.addWidget(self.title)
        lay.addWidget(self.desc)
        self.segs = []
        if bars:
            row = QHBoxLayout()
            row.setContentsMargins(0, 6, 0, 0)
            row.setSpacing(4)
            for i in range(4):
                s = QFrame()
                s.setObjectName("Seg")
                s.setFixedSize(18, 3)
                s.setProperty("on", "true" if i < bars else "false")
                row.addWidget(s)
                self.segs.append(s)
            row.addStretch(1)
            lay.addLayout(row)
        self.warn = QLabel()
        self.warn.setObjectName("Warn")
        self.warn.setWordWrap(True)
        self.warn.hide()
        lay.addSpacing(0)
        lay.addWidget(self.warn)
        self._selected = False

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self.isEnabled():
            self.clicked.emit()

    def set_selected(self, on: bool):
        self._selected = on
        self.setProperty("selected", "true" if on else "false")
        self.style().unpolish(self)
        self.style().polish(self)

    def is_selected(self) -> bool:
        return self._selected


def caption(text: str = "") -> QLabel:
    lbl = QLabel(text)
    lbl.setObjectName("Caption")
    return lbl
