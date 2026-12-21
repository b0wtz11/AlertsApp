"""Where the app keeps its data, and the per-alert log of button clicks."""

import csv
import os
import shutil
from datetime import datetime
from pathlib import Path


def _root() -> Path:
    base = os.environ.get("APPDATA")
    return Path(base) if base else Path.home() / ".config"


def data_dir() -> Path:
    return _root() / "Alerts"


def _legacy_log(alert_name: str) -> Path | None:
    """The overtime log used to live outside the per-alert layout."""
    if alert_name != "overtime":
        return None
    return _root() / "OvertimeAlert" / "sent_log.csv"


def log_event(alert_name: str, column: str) -> Path:
    """Append a timestamp to the alert's log.csv and return the file path."""
    folder = data_dir() / alert_name
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "log.csv"

    legacy = _legacy_log(alert_name)
    if legacy is not None and legacy.exists() and not path.exists():
        shutil.copy2(legacy, path)  # keep history; the old file is left untouched

    is_new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if is_new:
            writer.writerow([column])
        writer.writerow([datetime.now().isoformat(timespec="seconds")])
    return path
