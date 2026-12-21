"""Date and time fields with a calendar button and a clock-dial button."""

import math
from collections.abc import Callable

from PySide6.QtCore import QDate, QPoint, QPointF, QRectF, Qt, QTime, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QCalendarWidget,
    QDateEdit,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from ..ui import theme

STYLE = f"""
QFrame#popupCard {{
    background: #1B1F36; border: 1px solid rgba(255, 255, 255, 30); border-radius: 14px;
}}
QPushButton#seg {{
    color: {theme.TEXT}; background: rgba(255, 255, 255, 14);
    font-size: 32px; font-weight: 700; padding: 4px 14px; border-radius: 10px;
}}
QPushButton#seg:checked {{ color: white; background: {theme.ACCENT_A.name()}; }}
QLabel#colon {{ font-size: 32px; font-weight: 700; }}
"""

_DIAL = 240  # dial size in pixels
_R_OUT = 90  # radius of the outer number ring (and of the minute ring)
_R_IN = 58  # radius of the inner ring, hours 13-23 and 00


# ---- icons ------------------------------------------------------------


def _icon(draw: Callable[[QPainter], None]) -> QIcon:
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor(theme.TEXT_MUTED), 5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    draw(p)
    p.end()
    return QIcon(pixmap)


def _draw_calendar(p: QPainter):
    p.drawRoundedRect(QRectF(8, 14, 48, 42), 8, 8)
    p.drawLine(8, 27, 56, 27)
    p.drawLine(20, 6, 20, 18)
    p.drawLine(44, 6, 44, 18)
    for x, y in ((20, 38), (32, 38), (44, 38), (20, 48), (32, 48)):
        p.drawPoint(x, y)


def _draw_clock(p: QPainter):
    p.drawEllipse(QRectF(8, 8, 48, 48))
    p.drawLine(32, 32, 32, 19)
    p.drawLine(32, 32, 42, 38)


# ---- popup shell ------------------------------------------------------


class _Popup(QWidget):
    """A rounded dark card that closes when you click anywhere outside it."""

    def __init__(self, parent: QWidget, content: QWidget):
        super().__init__(parent, Qt.Popup | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        card = QFrame(objectName="popupCard")
        inner = QVBoxLayout(card)
        inner.setContentsMargins(12, 12, 12, 12)
        inner.addWidget(content)
        outer.addWidget(card)

    def open_below(self, anchor: QWidget):
        self.adjustSize()
        screen = anchor.screen().availableGeometry()
        pos = anchor.mapToGlobal(QPoint(0, anchor.height() + 4))
        if pos.x() + self.width() > screen.right():
            pos.setX(screen.right() - self.width())
        if pos.y() + self.height() > screen.bottom():
            pos.setY(anchor.mapToGlobal(QPoint(0, 0)).y() - self.height() - 4)
        self.move(pos)
        self.show()


# ---- calendar ---------------------------------------------------------


class CalendarPopup(_Popup):
    def __init__(self, parent: QWidget, current: QDate, minimum: QDate, on_pick):
        calendar = QCalendarWidget()
        calendar.setVerticalHeaderFormat(QCalendarWidget.NoVerticalHeader)
        calendar.setMinimumSize(310, 240)  # the styled day names do not fit the default size
        calendar.setMinimumDate(minimum)
        calendar.setSelectedDate(max(current, minimum))
        calendar.clicked.connect(lambda day: (on_pick(day), self.close()))
        super().__init__(parent, calendar)


def attach_calendar(edit: QDateEdit) -> None:
    """Hide the spin arrows and add a calendar button inside the field."""
    edit.setButtonSymbols(QDateEdit.NoButtons)
    action = edit.lineEdit().addAction(_icon(_draw_calendar), QLineEdit.TrailingPosition)
    action.setToolTip("Pick a date")

    def open_calendar():
        popup = CalendarPopup(edit.window(), edit.date(), edit.minimumDate(), edit.setDate)
        popup.open_below(edit)

    action.triggered.connect(open_calendar)


# ---- clock ------------------------------------------------------------


class ClockDial(QWidget):
    """A 24-hour clock face: pick the hour, then the minute, by clicking or dragging."""

    changed = Signal(int, int)  # hour, minute
    modeChanged = Signal(str)  # "hour" | "minute"
    finished = Signal()  # the minute was chosen

    def __init__(self, time: QTime):
        super().__init__()
        self.hour = time.hour()
        self.minute = time.minute()
        self.mode = "hour"
        self.setFixedSize(_DIAL, _DIAL)

    def set_mode(self, mode: str):
        self.mode = mode
        self.update()
        self.modeChanged.emit(mode)

    # -- geometry --

    @staticmethod
    def _point(angle_deg: float, radius: float) -> QPointF:
        rad = math.radians(angle_deg)
        return QPointF(_DIAL / 2 + radius * math.sin(rad), _DIAL / 2 - radius * math.cos(rad))

    @staticmethod
    def _hour_ring(hour: int) -> float:
        return _R_IN if hour == 0 or hour > 12 else _R_OUT

    def _pick(self, pos: QPointF):
        dx, dy = pos.x() - _DIAL / 2, pos.y() - _DIAL / 2
        angle = math.degrees(math.atan2(dx, -dy)) % 360
        if self.mode == "hour":
            slot = round(angle / 30) % 12
            if math.hypot(dx, dy) < (_R_IN + _R_OUT) / 2:
                self.hour = 0 if slot == 0 else 12 + slot
            else:
                self.hour = 12 if slot == 0 else slot
        else:
            self.minute = round(angle / 6) % 60
        self.update()
        self.changed.emit(self.hour, self.minute)

    # -- input --

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._pick(event.position())

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton:
            self._pick(event.position())

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.LeftButton:
            return
        if self.mode == "hour":
            self.set_mode("minute")
        else:
            self.finished.emit()

    # -- painting --

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        center = QPointF(_DIAL / 2, _DIAL / 2)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 14))
        p.drawEllipse(center, _DIAL / 2 - 4, _DIAL / 2 - 4)

        if self.mode == "hour":
            ring = self._hour_ring(self.hour)
            marker = self._point((self.hour % 12) * 30, ring)
            marker_r = 17 if ring == _R_OUT else 14
            selected_text = f"{self.hour:02d}"
            labels = [(str(n), (n % 12) * 30, _R_OUT, n) for n in range(1, 13)]
            labels += [(f"{n:02d}", (n % 12) * 30, _R_IN, n) for n in (*range(13, 24), 0)]
            selected = self.hour
        else:
            marker = self._point(self.minute * 6, _R_OUT)
            marker_r = 17
            selected_text = f"{self.minute:02d}"
            labels = [(f"{m:02d}", m * 6, _R_OUT, m) for m in range(0, 60, 5)]
            selected = self.minute

        p.setPen(QPen(theme.ACCENT_A, 2))
        p.drawLine(center, marker)
        p.setPen(Qt.NoPen)
        p.setBrush(theme.ACCENT_A)
        p.drawEllipse(center, 4, 4)
        p.drawEllipse(marker, marker_r, marker_r)

        font = QFont("Segoe UI")
        for text, angle, radius, value in labels:
            if value == selected:
                continue  # drawn on the marker below
            font.setPixelSize(14 if radius == _R_OUT else 12)
            p.setFont(font)
            p.setPen(QColor(theme.TEXT if radius == _R_OUT else theme.TEXT_MUTED))
            at = self._point(angle, radius)
            p.drawText(QRectF(at.x() - 16, at.y() - 16, 32, 32), Qt.AlignCenter, text)

        font.setPixelSize(15)
        font.setBold(True)
        p.setFont(font)
        p.setPen(QColor("white"))
        p.drawText(
            QRectF(marker.x() - 16, marker.y() - 16, 32, 32), Qt.AlignCenter, selected_text
        )
        p.end()


class ClockPopup(_Popup):
    def __init__(self, parent: QWidget, current: QTime, on_change):
        dial = ClockDial(current)
        self._hour_btn = QPushButton(objectName="seg", checkable=True, checked=True)
        self._minute_btn = QPushButton(objectName="seg", checkable=True)
        self._hour_btn.clicked.connect(lambda: dial.set_mode("hour"))
        self._minute_btn.clicked.connect(lambda: dial.set_mode("minute"))

        def show_time(hour: int, minute: int):
            self._hour_btn.setText(f"{hour:02d}")
            self._minute_btn.setText(f"{minute:02d}")

        def sync_mode(mode: str):
            self._hour_btn.setChecked(mode == "hour")
            self._minute_btn.setChecked(mode == "minute")

        dial.changed.connect(show_time)
        dial.changed.connect(lambda h, m: on_change(QTime(h, m)))
        dial.modeChanged.connect(sync_mode)
        dial.finished.connect(self.close)
        show_time(dial.hour, dial.minute)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        header = QHBoxLayout()
        header.setSpacing(6)
        header.addStretch()
        header.addWidget(self._hour_btn)
        header.addWidget(QLabel(":", objectName="colon"))
        header.addWidget(self._minute_btn)
        header.addStretch()
        layout.addLayout(header)
        layout.addWidget(dial, alignment=Qt.AlignHCenter)
        super().__init__(parent, content)


def attach_clock(edit: QTimeEdit) -> None:
    """Hide the spin arrows and add a clock button inside the field."""
    edit.setButtonSymbols(QTimeEdit.NoButtons)
    action = edit.lineEdit().addAction(_icon(_draw_clock), QLineEdit.TrailingPosition)
    action.setToolTip("Pick a time")

    def open_clock():
        popup = ClockPopup(edit.window(), edit.time(), edit.setTime)
        popup.open_below(edit)

    action.triggered.connect(open_clock)
