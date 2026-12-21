"""The popup card: painting, entrance/exit animation, buttons and snooze timer."""

from datetime import datetime

from PySide6.QtCore import (
    QEasingCurve,
    QParallelAnimationGroup,
    QPoint,
    QPropertyAnimation,
    Qt,
    QRectF,
    QTimer,
)
from PySide6.QtGui import QColor, QGuiApplication, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..base import Alert
from . import theme
from .bell import BellWidget

try:
    import winsound
except ImportError:  # not on Windows
    winsound = None

_ACCENT_STRIP = 5


class PopupCard(QWidget):
    def __init__(self, alert: Alert, sound: bool = True):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self._alert = alert
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setStyleSheet(theme.STYLESHEET)
        self.setFixedWidth(theme.CARD_WIDTH + 2 * theme.SHADOW_MARGIN)

        self._sound = sound
        self._busy = False
        self._anim: QParallelAnimationGroup | None = None
        self._drag_offset: QPoint | None = None
        self._wake_timer = QTimer(self, singleShot=True)
        self._wake_timer.timeout.connect(self._wake)

        self._build_ui(alert.title, alert.message)

    # ---- UI -----------------------------------------------------------

    def _build_ui(self, title: str, message: str):
        m = theme.SHADOW_MARGIN + theme.CARD_PADDING
        root = QVBoxLayout(self)
        root.setContentsMargins(m, m + _ACCENT_STRIP, m, m)
        root.setSpacing(16)

        header = QHBoxLayout()
        header.setSpacing(14)
        header.addWidget(BellWidget(64))
        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        title_label = QLabel(title, objectName="title")
        date_label = QLabel(datetime.now().strftime("%A, %d %B %Y"), objectName="date")
        text_col.addStretch()
        text_col.addWidget(title_label)
        text_col.addWidget(date_label)
        text_col.addStretch()
        header.addLayout(text_col, 1)
        root.addLayout(header)

        body = QLabel(message, objectName="message")
        body.setWordWrap(True)
        root.addWidget(body)

        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        self._dismiss_btn = QPushButton("Dismiss", objectName="ghost")
        self._dismiss_btn.clicked.connect(self.dismiss)
        self._snooze_btn = QPushButton("Snooze  ▾", objectName="secondary")
        self._snooze_btn.setMenu(self._build_snooze_menu())
        self._action_btn = QPushButton(self._alert.action_label, objectName="primary")
        self._action_btn.setDefault(True)
        self._action_btn.clicked.connect(self.run_action)
        for btn in (self._dismiss_btn, self._snooze_btn, self._action_btn):
            btn.setCursor(Qt.PointingHandCursor)
        buttons.addWidget(self._dismiss_btn)
        buttons.addStretch()
        buttons.addWidget(self._snooze_btn)
        buttons.addWidget(self._action_btn)
        root.addLayout(buttons)

    def _build_snooze_menu(self) -> QMenu:
        menu = QMenu(self)
        menu.setAttribute(Qt.WA_TranslucentBackground)
        menu.setWindowFlag(Qt.FramelessWindowHint)
        menu.setWindowFlag(Qt.NoDropShadowWindowHint)
        for label, minutes in self._alert.snooze_choices:
            action = menu.addAction(label)
            action.triggered.connect(lambda _checked=False, mins=minutes: self.snooze(mins))
        return menu

    def _set_buttons_enabled(self, enabled: bool):
        for btn in (self._dismiss_btn, self._snooze_btn, self._action_btn):
            btn.setEnabled(enabled)

    # ---- painting -----------------------------------------------------

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        m = theme.SHADOW_MARGIN
        card = QRectF(m, m, self.width() - 2 * m, self.height() - 2 * m)
        radius = theme.CARD_RADIUS

        # Soft shadow: stacked translucent rounded rects, wider and fainter outward.
        p.setPen(Qt.NoPen)
        for i in range(m - 8, 0, -1):
            p.setBrush(QColor(0, 0, 0, 4))
            p.drawRoundedRect(card.adjusted(-i, -i, i, i).translated(0, 6), radius + i, radius + i)

        path = QPainterPath()
        path.addRoundedRect(card, radius, radius)

        bg = QLinearGradient(card.topLeft(), card.bottomLeft())
        bg.setColorAt(0.0, theme.BG_TOP)
        bg.setColorAt(1.0, theme.BG_BOTTOM)
        p.fillPath(path, bg)

        p.save()
        p.setClipPath(path)
        strip = QLinearGradient(card.topLeft(), card.topRight())
        strip.setColorAt(0.0, theme.ACCENT_A)
        strip.setColorAt(1.0, theme.ACCENT_B)
        p.fillRect(QRectF(card.left(), card.top(), card.width(), _ACCENT_STRIP), strip)
        p.restore()

        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(theme.BORDER, 1))
        p.drawPath(path)
        p.end()

    # ---- showing / hiding ---------------------------------------------

    def _target_pos(self) -> QPoint:
        avail = QGuiApplication.primaryScreen().availableGeometry()
        m = theme.SHADOW_MARGIN - theme.SCREEN_MARGIN
        return QPoint(avail.right() + 1 - self.width() + m, avail.bottom() + 1 - self.height() + m)

    def _animate(self, end: QPoint, opacity_to: float, duration: int, easing, on_done=None):
        group = QParallelAnimationGroup(self)
        slide = QPropertyAnimation(self, b"pos", group)
        slide.setStartValue(self.pos())
        slide.setEndValue(end)
        fade = QPropertyAnimation(self, b"windowOpacity", group)
        fade.setStartValue(self.windowOpacity())
        fade.setEndValue(opacity_to)
        for a in (slide, fade):
            a.setDuration(duration)
            a.setEasingCurve(easing)
        if on_done:
            group.finished.connect(on_done)
        self._anim = group
        group.start()

    def present(self):
        """Slide and fade the card in at the bottom-right of the primary screen."""
        self._busy = False
        self._set_buttons_enabled(True)
        self.adjustSize()
        end = self._target_pos()
        self.setWindowOpacity(0.0)
        self.move(end + QPoint(0, 40))
        self.show()
        self.raise_()
        self.activateWindow()
        self._animate(end, 1.0, 420, QEasingCurve.OutCubic)
        if self._sound and winsound is not None:
            winsound.MessageBeep(winsound.MB_ICONASTERISK)

    def _leave(self, then):
        def finish():
            self.hide()
            then()

        self._animate(self.pos() + QPoint(0, 28), 0.0, 240, QEasingCurve.InCubic, finish)

    # ---- actions ------------------------------------------------------

    def dismiss(self):
        if self._busy:
            return
        self._busy = True
        self._leave(QApplication.quit)

    def snooze(self, minutes: float):
        if self._busy:
            return
        self._busy = True
        self._leave(lambda: self._wake_timer.start(int(minutes * 60_000)))

    def _wake(self):
        self.present()

    def run_action(self):
        if self._busy:
            return
        self._busy = True
        self._set_buttons_enabled(False)
        try:
            if self._alert.on_action:
                self._alert.on_action()
            self._action_btn.setText(self._alert.done_label)
        except OSError:
            self._action_btn.setText(self._alert.failed_label)
        QTimer.singleShot(700, lambda: self._leave(QApplication.quit))

    # ---- events -------------------------------------------------------

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.dismiss()
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event):
        event.accept()
        QApplication.quit()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, event):
        if self._drag_offset is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_offset)

    def mouseReleaseEvent(self, _event):
        self._drag_offset = None
