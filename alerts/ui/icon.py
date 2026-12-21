"""The app icon, and the Windows identity that lets the taskbar show it."""

import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

APP_ID = "Alerts.App"


def icon_path() -> Path:
    # In the built exe, bundled data is unpacked under sys._MEIPASS.
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
    return base / "alerts" / "ui" / "assets" / "alarm.ico"


def apply(app: QApplication) -> None:
    """Set the window icon and give the process its own taskbar identity.

    Without its own AppUserModelID, Windows groups pythonw.exe windows under Python's
    icon in the taskbar instead of using the window icon.
    """
    app.setWindowIcon(QIcon(str(icon_path())))
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except (AttributeError, OSError):  # not on Windows
        pass
