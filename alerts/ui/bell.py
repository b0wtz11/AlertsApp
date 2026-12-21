"""A painted bell that rings, pauses, and glows. No image assets needed."""

import math

from PySide6.QtCore import QPointF, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import (
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget

from . import theme

_PIVOT = QPointF(50, 12)  # the bell swings from its hook, in 100x100 design units


def _bell_path() -> QPainterPath:
    body = QPainterPath()
    body.moveTo(25, 68)
    body.cubicTo(30, 60, 32, 52, 32, 40)
    body.cubicTo(32, 26, 40, 18, 50, 18)
    body.cubicTo(60, 18, 68, 26, 68, 40)
    body.cubicTo(68, 52, 70, 60, 75, 68)
    body.closeSubpath()
    body.addRoundedRect(QRectF(21, 65, 58, 7), 3.5, 3.5)
    body.addEllipse(QPointF(50, 14), 4, 4)
    return body


class BellWidget(QWidget):
    def __init__(self, size: int = 64, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self._t = 0.0
        self._body = _bell_path()
        self._anim = QVariantAnimation(
            self, startValue=0.0, endValue=1.0, duration=3200, loopCount=-1
        )
        self._anim.valueChanged.connect(self._on_tick)

    def showEvent(self, event):
        self._anim.start()
        super().showEvent(event)

    def hideEvent(self, event):
        self._anim.stop()
        super().hideEvent(event)

    def _on_tick(self, value):
        self._t = float(value)
        self.update()

    def _angle(self) -> float:
        # Ring for the first half of each cycle with a fading swing, then rest.
        if self._t >= 0.5:
            return 0.0
        u = self._t / 0.5
        return 18.0 * math.sin(u * 6 * math.pi) * (1.0 - u)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(self.width() / 100, self.height() / 100)
        p.setPen(Qt.NoPen)

        pulse = 0.5 + 0.5 * math.sin(self._t * 2 * math.pi)
        glow = QRadialGradient(QPointF(50, 50), 48)
        glow_color = QColor(theme.ACCENT_A)
        glow_color.setAlpha(int(40 + 45 * pulse))
        glow.setColorAt(0.0, glow_color)
        glow.setColorAt(1.0, QColor(theme.ACCENT_A.red(), theme.ACCENT_A.green(), theme.ACCENT_A.blue(), 0))
        p.setBrush(glow)
        p.drawEllipse(QPointF(50, 50), 48, 48)

        angle = self._angle()
        if abs(angle) > 1.5:
            wave = QColor(theme.BELL_LIGHT)
            wave.setAlpha(min(230, int(abs(angle) * 14)))
            p.setPen(QPen(wave, 3.2, Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(10, 30, 22, 32), 120 * 16, 120 * 16)
            p.drawArc(QRectF(68, 30, 22, 32), -60 * 16, 120 * 16)
            p.setPen(Qt.NoPen)

        p.translate(_PIVOT)
        p.rotate(angle)
        p.translate(-_PIVOT)

        fill = QLinearGradient(QPointF(30, 14), QPointF(70, 74))
        fill.setColorAt(0.0, theme.BELL_LIGHT)
        fill.setColorAt(1.0, theme.BELL_DARK)
        p.setBrush(fill)
        p.drawPath(self._body)
        p.drawEllipse(QPointF(50, 78), 6, 6)  # clapper
        p.end()
