"""All known alerts. To add one, create a module for it (see Overtime_Alert/) and list it here."""

from .base import Alert
from .Overtime_Alert import overtime

DEFAULT_ALERT = overtime.ALERT.name

_ALERTS: dict[str, Alert] = {a.name: a for a in (overtime.ALERT,)}


def names() -> list[str]:
    return sorted(_ALERTS)


def get(name: str) -> Alert:
    return _ALERTS[name]
