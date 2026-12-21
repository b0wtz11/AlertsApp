"""What an alert is: the text it shows and what its main button does."""

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Alert:
    name: str  # CLI key, also used for the lock file and data folder
    title: str
    message: str
    action_label: str = "Done"
    done_label: str = "Done  ✓"
    failed_label: str = "Done (not logged)"
    snooze_choices: tuple[tuple[str, int], ...] = (
        ("10 minutes", 10),
        ("30 minutes", 30),
        ("1 hour", 60),
    )
    # Runs when the main button is clicked. Raise OSError to show `failed_label`.
    on_action: Callable[[], object] | None = None
