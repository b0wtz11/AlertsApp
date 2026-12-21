"""Manual alerts: what they say, when they fire, and where they are saved."""

import json
import re
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from ..base import Alert
from ..state import data_dir

MANUAL = "manual"  # the CLI key: `main.py manual <id>`
CLEANUP_FLAG = "--cleanup"  # `main.py manual <id> --cleanup` deletes a done one-off alert

DAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
LAST_DAY = -1  # a Schedule.month_days entry meaning "the last day of the month"
_ID_RE = re.compile(r"[0-9a-f]{8}")


@dataclass(frozen=True)
class Schedule:
    kind: str  # "once" | "daily" | "weekly" | "monthly"
    time: str  # "HH:MM"
    date: str | None = None  # "YYYY-MM-DD", only for "once"
    days: tuple[int, ...] = ()  # 0=Mon .. 6=Sun, only for "weekly"
    month_days: tuple[int, ...] = ()  # 1-31 and/or LAST_DAY, only for "monthly"

    def start(self) -> datetime:
        """The first moment the task may fire."""
        hour, minute = (int(part) for part in self.time.split(":"))
        day = datetime.fromisoformat(self.date) if self.date else datetime.now()
        return day.replace(hour=hour, minute=minute, second=0, microsecond=0)

    def describe(self) -> str:
        if self.kind == "once":
            return f"Once, {self.date} {self.time}"
        if self.kind == "daily":
            return f"Daily at {self.time}"
        if self.kind == "monthly":
            parts = ["last day" if d == LAST_DAY else str(d) for d in self.month_days]
            if parts == ["last day"]:
                when = "the last day"
            elif len(parts) == 1:
                when = f"day {parts[0]}"
            else:
                when = f"days {', '.join(parts)}"
            return f"Monthly on {when} at {self.time}"
        days = ", ".join(DAY_NAMES[d] for d in self.days)
        return f"Weekly {days} at {self.time}"


@dataclass(frozen=True)
class ManualAlert:
    id: str
    title: str
    message: str
    schedule: Schedule
    done_on: str | None = None  # "YYYY-MM-DD" when a one-off alert was marked Done

    @classmethod
    def new(cls, title: str, message: str, schedule: Schedule) -> "ManualAlert":
        return cls(uuid.uuid4().hex[:8], title, message, schedule)

    @property
    def task_name(self) -> str:
        safe = re.sub(r'[\\/:*?"<>|]', "", self.title).strip()[:40] or "Manual alert"
        return f"\\Alerts\\{safe} ({self.id})"

    def to_alert(self, on_action=None) -> Alert:
        return Alert(
            name=f"{MANUAL}-{self.id}",
            title=self.title,
            message=self.message,
            action_label="Done",
            failed_label="Done (cleanup not set)",
            on_action=on_action,
        )


def _folder() -> Path:
    return data_dir() / MANUAL


def _path(alert_id: str) -> Path:
    if not _ID_RE.fullmatch(alert_id):
        raise FileNotFoundError(alert_id)
    return _folder() / f"{alert_id}.json"


def save(alert: ManualAlert) -> None:
    _folder().mkdir(parents=True, exist_ok=True)
    _path(alert.id).write_text(json.dumps(asdict(alert), indent=2), encoding="utf-8")


def load(alert_id: str) -> ManualAlert:
    """Raises FileNotFoundError if there is no such alert."""
    raw = json.loads(_path(alert_id).read_text(encoding="utf-8"))
    sched = raw["schedule"]
    sched["days"] = tuple(sched.get("days", ()))
    sched["month_days"] = tuple(sched.get("month_days", ()))
    single = sched.pop("month_day", None)  # monthly alerts saved before several days were allowed
    if single is not None and not sched["month_days"]:
        sched["month_days"] = (single,)
    return ManualAlert(
        raw["id"], raw["title"], raw["message"], Schedule(**sched), raw.get("done_on")
    )


def delete(alert_id: str) -> None:
    _path(alert_id).unlink(missing_ok=True)


def all_alerts() -> list[ManualAlert]:
    found = []
    for path in _folder().glob("*.json"):
        try:
            found.append(load(path.stem))
        except (OSError, ValueError, KeyError, TypeError):
            continue  # skip unreadable files rather than break the list
    return sorted(found, key=lambda a: a.title.lower())
