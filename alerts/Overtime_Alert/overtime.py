"""Reminder to prepare and send overtime work."""

from ..base import Alert
from ..state import log_event

NAME = "overtime"

ALERT = Alert(
    name=NAME,
    title="Overtime reminder",
    message=(
        "Time to prepare and send your overtime work. "
        "Double-check your hours, then send them off."
    ),
    action_label="Mark as sent",
    done_label="Done  ✓",
    failed_label="Sent (not logged)",
    on_action=lambda: log_event(NAME, "sent_at"),
)
