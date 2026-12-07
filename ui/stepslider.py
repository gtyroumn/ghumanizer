"""A small stepped slider drawn by hand, so it looks the same and stays crisp in every theme
(the stock QSlider handle gets clipped by style sheets and shows no steps)."""
from __future__ import annotations

from PySide6.QtCore import Property, QEasingCurve, QPointF, QPropertyAnimation, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget


class StepSlider(QWidget):
    valueChanged = Signal(int)

    HANDLE = 16.0   # handle diameter
    TRACK = 4.0     # track thickness
    DOT = 7.0       # step mark diameter

    def __init__(self, steps: int = 3, parent=None):
        super().__init__(parent)
        self._steps = max(2, steps)
        self._value = 0
        self._pos = 0.0          # handle position in steps (animated, may be fractional)
        self._drag = False
        self._hover = False
        self._colors = {"accent": "#6d5dfc", "accent2": "#a855f7", "track": "#e3e5ef",
                        "handle": "#ffffff", "dot": "#ffffff", "faint": "#a0a4b8", "focus": "#e6e3ff"}
        self._anim = QPropertyAnimation(self, b"pos_", self)
        self._anim.setDuration(140)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.PointingHandCursor)
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.setFixedHeight(28)

    # ------------------------------------------------------------ API like QSlider
    def value(self) -> int:
        return self._value

    def setValue(self, v: int, animate: bool = False):
        v = max(0, min(self._steps - 1, int(v)))
        changed = v != self._value
        self._value = v
        if animate and self.isVisible():
            self._anim.stop()
            self._anim.setStartValue(self._pos)
            self._anim.setEndValue(float(v))
            self._anim.start()
        else:
            self._set_pos(float(v))
        if changed:
            self.valueChanged.emit(v)

    def set_theme(self, t: dict):
        self._colors = {"accent": t["accent"], "accent2": t["accent2"], "track": t["border"],
                        "handle": t["card"], "dot": t["accent_text"], "faint": t["faint"],
                        "focus": t["accent_soft"]}
        self.update()

    def sizeHint(self):
        return QSize(132, 28)

    # ------------------------------------------------------------ animated position
    def _get_pos(self):
        return self._pos

    def _set_pos(self, p):
        self._pos = p
        self.update()

    pos_ = Property(float, _get_pos, _set_pos)

    # ------------------------------------------------------------ geometry
    def _span(self):
        pad = self.HANDLE / 2 + 3
        return pad, self.width() - pad

    def _x_for(self, step: float) -> float:
        a, b = self._span()
        return a + (b - a) * step / (self._steps - 1)

    def _step_for(self, x: float) -> float:
        a, b = self._span()
        return max(0.0, min(self._steps - 1.0, (x - a) / max(b - a, 1) * (self._steps - 1)))

    # ------------------------------------------------------------ painting
    def paintEvent(self, _):
        c = {k: QColor(v) for k, v in self._colors.items()}
        enabled = self.isEnabled()
        if not enabled:
            c["accent"] = c["accent2"] = c["faint"]
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cy = self.height() / 2
        a, b = self._span()
        hx = self._x_for(self._pos)
        t = self.TRACK

        p.setPen(Qt.NoPen)
        p.setBrush(c["track"])
        p.drawRoundedRect(QRectF(a, cy - t / 2, b - a, t), t / 2, t / 2)
        if hx > a:
            g = QLinearGradient(a, 0, b, 0)
            g.setColorAt(0, c["accent"])
            g.setColorAt(1, c["accent2"])
            p.setBrush(g)
            p.drawRoundedRect(QRectF(a, cy - t / 2, hx - a, t), t / 2, t / 2)

        # step marks: small rings on the part not yet reached (the filled part stays a clean line)
        p.setBrush(c["handle"])
        p.setPen(QPen(c["faint"], 1.2))
        for i in range(self._steps):
            x = self._x_for(i)
            if x > hx + self.HANDLE / 2:
                p.drawEllipse(QPointF(x, cy), self.DOT / 2, self.DOT / 2)

        # focus / hover halo, then the handle itself
        r = self.HANDLE / 2
        if (self.hasFocus() or self._hover or self._drag) and enabled:
            halo = QColor(c["focus"])
            p.setPen(Qt.NoPen)
            p.setBrush(halo)
            p.drawEllipse(QPointF(hx, cy), r + 4, r + 4)
        p.setPen(QPen(c["accent"], 2.0))
        p.setBrush(c["handle"])
        p.drawEllipse(QPointF(hx, cy), r - 1, r - 1)
        p.setPen(Qt.NoPen)
        p.setBrush(c["accent"])
        p.drawEllipse(QPointF(hx, cy), 3, 3)
        p.end()

    # ------------------------------------------------------------ input
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._drag = True
            self._anim.stop()
            self._set_pos(self._step_for(e.position().x()))

    def mouseMoveEvent(self, e):
        if self._drag:
            self._set_pos(self._step_for(e.position().x()))
        else:
            hover = abs(e.position().x() - self._x_for(self._pos)) <= self.HANDLE
            if hover != self._hover:
                self._hover = hover
                self.update()

    def mouseReleaseEvent(self, e):
        if self._drag:
            self._drag = False
            self.setValue(round(self._pos), animate=True)

    def leaveEvent(self, _):
        self._hover = False
        self.update()

    def keyPressEvent(self, e):
        k = e.key()
        if k in (Qt.Key_Left, Qt.Key_Down):
            self.setValue(self._value - 1, animate=True)
        elif k in (Qt.Key_Right, Qt.Key_Up):
            self.setValue(self._value + 1, animate=True)
        elif k == Qt.Key_Home:
            self.setValue(0, animate=True)
        elif k == Qt.Key_End:
            self.setValue(self._steps - 1, animate=True)
        else:
            super().keyPressEvent(e)

    def wheelEvent(self, e):
        if not self.hasFocus():  # don't change the setting while the page is being scrolled
            e.ignore()
            return
        step = 1 if e.angleDelta().y() > 0 else -1
        self.setValue(self._value + step, animate=True)

    def focusInEvent(self, e):
        self.update()
        super().focusInEvent(e)

    def focusOutEvent(self, e):
        self.update()
        super().focusOutEvent(e)

    def changeEvent(self, e):
        self.update()
        super().changeEvent(e)
