"""One-off manual alerts that were marked Done are removed after midnight."""

from dataclasses import replace
from datetime import date, datetime, timedelta

from . import scheduler, store
from .store import ManualAlert


def _next_midnight() -> datetime:
    return (datetime.now() + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)


def on_done(alert: ManualAlert) -> None:
    """The Done button of a manual alert. Only one-off alerts are affected.

    Raises OSError if the cleanup could not be set up, so the popup can say so.
    """
    if alert.schedule.kind != "once":
        return
    done = replace(alert, done_on=date.today().isoformat())
    try:
        store.save(done)
        # Same task, new trigger: the original time no longer matters, and the task now
        # runs the cleanup at the next 00:00.
        scheduler.register_cleanup(done, _next_midnight())
    except scheduler.SchedulerError as exc:
        raise OSError(str(exc)) from exc


def run_cleanup(alert_id: str) -> None:
    """What the midnight task runs: delete the alert and its task."""
    try:
        alert = store.load(alert_id)
    except (OSError, ValueError, KeyError, TypeError):
        return
    if alert.done_on is None:
        return  # it was edited since, so it is active again
    store.delete(alert.id)
    try:
        scheduler.unregister(alert)
    except (OSError, scheduler.SchedulerError):
        pass  # an expired one-off task left behind does nothing


def sweep() -> None:
    """Remove done alerts from earlier days, e.g. when the PC was off at midnight."""
    today = date.today().isoformat()
    for alert in store.all_alerts():
        if alert.done_on and alert.done_on < today:
            try:
                scheduler.unregister(alert)
            except (OSError, scheduler.SchedulerError):
                continue  # keep the alert so the next sweep tries again
            store.delete(alert.id)
