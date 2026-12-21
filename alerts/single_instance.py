"""Make sure only one popup per alert runs at a time, even if Task Scheduler fires again."""

import tempfile
from pathlib import Path

from PySide6.QtCore import QLockFile


class SingleInstance:
    def __init__(self, alert_name: str):
        self._lock = QLockFile(str(Path(tempfile.gettempdir()) / f"Alerts-{alert_name}.lock"))
        # Only treat a lock as stale when its owning process is gone, not by age,
        # because a snoozed popup can legitimately run for hours.
        self._lock.setStaleLockTime(0)

    def acquire(self) -> bool:
        return self._lock.tryLock(0)
