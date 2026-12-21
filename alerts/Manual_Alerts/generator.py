"""A small window for creating custom alerts and scheduling them in Task Scheduler."""

from datetime import datetime, timedelta

from PySide6.QtCore import QDate, QTime, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from ..ui import theme
from . import cleanup, pickers, scheduler, store
from .store import ManualAlert, Schedule

_FIELD = (
    "background: rgba(255, 255, 255, 14); border: 1px solid rgba(255, 255, 255, 30);"
    "border-radius: 9px; padding: 8px 10px; font-size: 14px;"
)
_STYLE = theme.STYLESHEET + f"""
QWidget#generator {{ background: {theme.BG_BOTTOM.name()}; }}
QLabel#heading {{ font-size: 20px; font-weight: 700; }}
QLabel#subheading {{ font-size: 15px; font-weight: 700; }}
QLabel#field {{ color: {theme.TEXT_MUTED}; font-size: 12px; }}
QLabel#status {{ color: {theme.TEXT_MUTED}; font-size: 13px; }}
QLabel#status[error="true"] {{ color: #FF7A7A; }}
QLineEdit, QPlainTextEdit, QComboBox, QDateEdit, QTimeEdit {{
    {_FIELD} color: {theme.TEXT}; selection-background-color: {theme.ACCENT_A.name()};
}}
QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QDateEdit:focus, QTimeEdit:focus {{
    border-color: {theme.ACCENT_A.name()};
}}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox QAbstractItemView, QCalendarWidget QAbstractItemView {{
    background: #1B1F36; color: {theme.TEXT}; border: 1px solid rgba(255, 255, 255, 30);
    selection-background-color: rgba(124, 92, 255, 120); selection-color: white; outline: 0;
    alternate-background-color: #2A2F4F;
}}
QCalendarWidget QWidget#qt_calendar_navigationbar {{ background: #1B1F36; }}
QCalendarWidget QToolButton {{ color: {theme.TEXT}; background: transparent; padding: 4px 8px; }}
QCalendarWidget QMenu {{ background: #1B1F36; }}
QCalendarWidget QSpinBox {{ background: #1B1F36; color: {theme.TEXT}; border: none; }}
QPushButton#day {{ color: {theme.TEXT}; background: rgba(255, 255, 255, 14); padding: 8px 0; }}
QPushButton#day:hover {{ background: rgba(255, 255, 255, 30); }}
QPushButton#day:checked {{ color: white; background: {theme.ACCENT_A.name()}; }}
QListWidget {{
    background: rgba(255, 255, 255, 8); border: 1px solid rgba(255, 255, 255, 22);
    border-radius: 10px; padding: 4px; color: {theme.TEXT}; font-size: 13px; outline: 0;
}}
QListWidget::item {{ padding: 8px; border-radius: 6px; }}
QListWidget::item:selected {{ background: rgba(124, 92, 255, 90); color: white; }}
""" + pickers.STYLE


def _month_day_value(index: int) -> int:
    """The 32 month buttons are days 1-31, then "Last"."""
    return store.LAST_DAY if index == 31 else index + 1


def _field(label: str, widget: QWidget) -> QWidget:
    box = QWidget()
    layout = QVBoxLayout(box)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(4)
    layout.addWidget(QLabel(label, objectName="field"))
    layout.addWidget(widget)
    return box


class ManualAlertWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("generator")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setWindowTitle("Manual alerts")
        self.setStyleSheet(_STYLE)
        self.setFixedWidth(500)
        self._editing: ManualAlert | None = None
        self._build_ui()
        self._reset_form()
        self._refresh_list()

    # ---- UI -----------------------------------------------------------

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(12)
        self._heading = QLabel("New manual alert", objectName="heading")
        root.addWidget(self._heading)

        self._title = QLineEdit(placeholderText="e.g. Submit timesheet")
        root.addWidget(_field("Title", self._title))
        self._message = QPlainTextEdit(placeholderText="What should the popup say?")
        self._message.setFixedHeight(72)
        root.addWidget(_field("Message", self._message))

        self._kind = QComboBox()
        for label, kind in (
            ("Once", "once"),
            ("Every day", "daily"),
            ("Every week", "weekly"),
            ("Every month", "monthly"),
        ):
            self._kind.addItem(label, kind)
        self._kind.currentIndexChanged.connect(self._on_kind_changed)
        self._date = QDateEdit()
        self._date.setDisplayFormat("dd MMM yyyy")
        self._date.setMinimumDate(QDate.currentDate())
        pickers.attach_calendar(self._date)
        self._time = QTimeEdit()
        self._time.setDisplayFormat("HH:mm")
        pickers.attach_clock(self._time)
        self._date_field = _field("Date", self._date)
        when = QHBoxLayout()
        when.setSpacing(10)
        when.addWidget(_field("Repeat", self._kind), 1)
        when.addWidget(self._date_field, 1)
        when.addWidget(_field("Time", self._time), 1)
        root.addLayout(when)

        days_row = QWidget()
        days_layout = QHBoxLayout(days_row)
        days_layout.setContentsMargins(0, 0, 0, 0)
        days_layout.setSpacing(6)
        self._day_buttons = []
        for name in store.DAY_NAMES:
            btn = QPushButton(name, objectName="day", checkable=True)
            btn.setCursor(Qt.PointingHandCursor)
            self._day_buttons.append(btn)
            days_layout.addWidget(btn)
        self._days_field = _field("Days", days_row)
        root.addWidget(self._days_field)

        month_grid = QWidget()
        grid = QGridLayout(month_grid)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(6)
        self._month_day_buttons = []
        for i, label in enumerate([*(str(n) for n in range(1, 32)), "Last"]):
            btn = QPushButton(label, objectName="day", checkable=True)
            btn.setCursor(Qt.PointingHandCursor)
            self._month_day_buttons.append(btn)
            grid.addWidget(btn, i // 7, i % 7)
        self._month_days_field = _field("Days of month", month_grid)
        self._month_days_field.setToolTip(
            "A month without a chosen day skips it. Choose 'Last' to run on the final day of every month."
        )
        root.addWidget(self._month_days_field)

        footer = QHBoxLayout()
        footer.setSpacing(12)
        self._status = QLabel("", objectName="status")
        self._status.setWordWrap(True)
        self._create_btn = QPushButton("Create && schedule", objectName="primary")
        self._create_btn.setCursor(Qt.PointingHandCursor)
        self._create_btn.setDefault(True)
        self._create_btn.clicked.connect(self._submit)
        self._cancel_btn = QPushButton("Cancel", objectName="ghost")
        self._cancel_btn.setCursor(Qt.PointingHandCursor)
        self._cancel_btn.clicked.connect(self._cancel_edit)
        footer.addWidget(self._status, 1)
        footer.addWidget(self._cancel_btn)
        footer.addWidget(self._create_btn)
        root.addLayout(footer)

        root.addSpacing(8)
        root.addWidget(QLabel("Scheduled manual alerts", objectName="subheading"))
        self._list = QListWidget()
        self._list.setMinimumHeight(150)
        self._list.currentItemChanged.connect(self._update_list_buttons)
        self._list.itemDoubleClicked.connect(lambda _item: self._edit())
        root.addWidget(self._list)

        row = QHBoxLayout()
        row.setSpacing(10)
        self._delete_btn = QPushButton("Delete", objectName="ghost")
        self._delete_btn.clicked.connect(self._delete)
        self._edit_btn = QPushButton("Edit", objectName="secondary")
        self._edit_btn.clicked.connect(self._edit)
        self._show_btn = QPushButton("Show now", objectName="secondary")
        self._show_btn.clicked.connect(self._show_now)
        for btn in (self._delete_btn, self._edit_btn, self._show_btn):
            btn.setCursor(Qt.PointingHandCursor)
        row.addWidget(self._delete_btn)
        row.addStretch()
        row.addWidget(self._edit_btn)
        row.addWidget(self._show_btn)
        root.addLayout(row)

    def _apply_mode(self):
        editing = self._editing is not None
        self._heading.setText("Edit manual alert" if editing else "New manual alert")
        self._create_btn.setText("Save changes" if editing else "Create && schedule")
        self._cancel_btn.setVisible(editing)

    def _reset_form(self):
        self._editing = None
        self._apply_mode()
        soon = (datetime.now() + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
        self._title.clear()
        self._message.clear()
        self._kind.setCurrentIndex(0)
        self._date.setDate(QDate(soon.year, soon.month, soon.day))
        self._time.setTime(QTime(soon.hour, 0))
        for btn in (*self._day_buttons, *self._month_day_buttons):
            btn.setChecked(False)
        self._on_kind_changed()

    def _on_kind_changed(self):
        kind = self._kind.currentData()
        self._date_field.setVisible(kind == "once")
        self._month_days_field.setVisible(kind == "monthly")
        self._days_field.setVisible(kind == "weekly")
        self.adjustSize()

    def _set_status(self, text: str, error: bool = False):
        self._status.setText(text)
        self._status.setProperty("error", error)
        self._status.style().unpolish(self._status)
        self._status.style().polish(self._status)

    # ---- creating -----------------------------------------------------

    def _read_schedule(self) -> Schedule:
        kind = self._kind.currentData()
        time_text = self._time.time().toString("HH:mm")
        if kind == "once":
            schedule = Schedule("once", time_text, date=self._date.date().toString("yyyy-MM-dd"))
            if schedule.start() <= datetime.now():
                raise ValueError("Pick a time in the future.")
            return schedule
        if kind == "weekly":
            days = tuple(i for i, btn in enumerate(self._day_buttons) if btn.isChecked())
            if not days:
                raise ValueError("Pick at least one day.")
            return Schedule("weekly", time_text, days=days)
        if kind == "monthly":
            days = tuple(
                _month_day_value(i) for i, btn in enumerate(self._month_day_buttons) if btn.isChecked()
            )
            if not days:
                raise ValueError("Pick at least one day of the month.")
            return Schedule("monthly", time_text, month_days=days)
        return Schedule("daily", time_text)

    def _submit(self):
        title = self._title.text().strip()
        if not title:
            self._set_status("Give the alert a title.", error=True)
            return
        try:
            schedule = self._read_schedule()
        except ValueError as exc:
            self._set_status(str(exc), error=True)
            return

        message = self._message.toPlainText().strip()
        old = self._editing
        alert = (
            ManualAlert.new(title, message, schedule)
            if old is None
            else ManualAlert(old.id, title, message, schedule)
        )
        try:
            store.save(alert)
            scheduler.register(alert)
        except (OSError, scheduler.SchedulerError) as exc:
            if old is None:
                store.delete(alert.id)
            else:
                try:
                    store.save(old)  # put the previous version back
                except OSError:
                    pass
            self._set_status(f"Could not schedule: {exc}", error=True)
            return

        note = ""
        if old is not None and old.task_name != alert.task_name:
            # The task name includes the title, so a rename leaves the old task behind.
            try:
                scheduler.unregister(old)
            except (OSError, scheduler.SchedulerError) as exc:
                note = f" The old task could not be removed: {exc}"

        self._reset_form()
        self._refresh_list()
        verb = "Updated" if old is not None else "Scheduled"
        self._set_status(f"{verb}: {title}, {schedule.describe()}.{note}", error=bool(note))

    def _edit(self):
        alert = self._selected()
        if alert is None:
            return
        self._editing = alert
        self._apply_mode()
        self._title.setText(alert.title)
        self._message.setPlainText(alert.message)
        sched = alert.schedule
        self._kind.setCurrentIndex(self._kind.findData(sched.kind))
        hour, minute = (int(part) for part in sched.time.split(":"))
        self._time.setTime(QTime(hour, minute))
        if sched.date:
            day = QDate.fromString(sched.date, "yyyy-MM-dd")
            # A date that has passed can't be picked again, so fall back to today.
            self._date.setDate(max(day, QDate.currentDate()))
        for i, btn in enumerate(self._month_day_buttons):
            btn.setChecked(_month_day_value(i) in sched.month_days)
        for i, btn in enumerate(self._day_buttons):
            btn.setChecked(i in sched.days)
        self._on_kind_changed()
        self._set_status(f"Editing: {alert.title}")
        self._title.setFocus()

    def _cancel_edit(self):
        self._reset_form()
        self._set_status("")

    # ---- existing alerts ----------------------------------------------

    def _refresh_list(self):
        cleanup.sweep()
        self._list.clear()
        for alert in store.all_alerts():
            done = "  ·  done, removed after midnight" if alert.done_on else ""
            item = QListWidgetItem(f"{alert.title}\n{alert.schedule.describe()}{done}")
            item.setData(Qt.UserRole, alert.id)
            self._list.addItem(item)
        self._update_list_buttons()

    def _selected(self) -> ManualAlert | None:
        item = self._list.currentItem()
        if item is None:
            return None
        try:
            return store.load(item.data(Qt.UserRole))
        except (OSError, ValueError, KeyError, TypeError):
            self._refresh_list()
            return None

    def _update_list_buttons(self, *_):
        has = self._list.currentItem() is not None
        for btn in (self._delete_btn, self._edit_btn, self._show_btn):
            btn.setEnabled(has)

    def _show_now(self):
        alert = self._selected()
        if alert is not None:
            scheduler.show_now(alert)

    def _delete(self):
        alert = self._selected()
        if alert is None:
            return
        # No parent, so the dialog does not inherit this window's dark stylesheet.
        confirm = QMessageBox(
            QMessageBox.Question,
            "Delete alert",
            f"Delete \"{alert.title}\" and its scheduled task?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if confirm.exec() != QMessageBox.Yes:
            return
        try:
            scheduler.unregister(alert)
        except (OSError, scheduler.SchedulerError) as exc:
            self._set_status(f"Could not remove the scheduled task: {exc}", error=True)
            return
        store.delete(alert.id)
        if self._editing is not None and self._editing.id == alert.id:
            self._reset_form()
        self._refresh_list()
        self._set_status(f"Deleted: {alert.title}.")
