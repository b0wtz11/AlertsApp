import argparse
import sys
from dataclasses import replace

from PySide6.QtWidgets import QApplication

from alerts import registry
from alerts.Manual_Alerts import cleanup, store
from alerts.Manual_Alerts.generator import ManualAlertWindow
from alerts.single_instance import SingleInstance
from alerts.ui import icon
from alerts.ui.popup import PopupCard


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Alert popups")
    parser.add_argument(
        "alert",
        nargs="?",
        default=registry.DEFAULT_ALERT,
        choices=[*registry.names(), store.MANUAL],
        help=f"which alert to show (default: {registry.DEFAULT_ALERT})",
    )
    parser.add_argument(
        "alert_id",
        nargs="?",
        help=f"with '{store.MANUAL}': the id of a saved manual alert; omit it to open the creator",
    )
    parser.add_argument("--title", help="override the alert's title")
    parser.add_argument("--message", help="override the alert's message")
    parser.add_argument("--no-sound", action="store_true", help="skip the chime")
    parser.add_argument(
        store.CLEANUP_FLAG,
        action="store_true",
        help=f"with '{store.MANUAL} <id>': delete that alert if it was marked Done (Task Scheduler)",
    )
    return parser.parse_args(argv)


def run_creator() -> int:
    guard = SingleInstance("manual-creator")
    if not guard.acquire():
        return 0  # the creator is already open

    app = QApplication(sys.argv[:1])
    app.setApplicationName("Alerts")
    icon.apply(app)
    window = ManualAlertWindow()
    window.show()
    return app.exec()


def run_popup(args: argparse.Namespace) -> int:
    if args.alert == store.MANUAL:
        try:
            manual = store.load(args.alert_id)
            alert = manual.to_alert(on_action=lambda: cleanup.on_done(manual))
        except (OSError, ValueError, KeyError, TypeError):
            return 1  # deleted or unreadable; nothing sensible to show
    else:
        alert = registry.get(args.alert)

    if args.title or args.message:
        alert = replace(
            alert, title=args.title or alert.title, message=args.message or alert.message
        )

    guard = SingleInstance(alert.name)
    if not guard.acquire():
        return 0  # this alert is already open or snoozed

    app = QApplication(sys.argv[:1])
    app.setApplicationName("Alerts")
    icon.apply(app)
    app.setQuitOnLastWindowClosed(False)  # the popup hides while snoozed

    card = PopupCard(alert, sound=not args.no_sound)
    card.present()
    return app.exec()


def main() -> int:
    args = parse_args(sys.argv[1:])
    if args.alert == store.MANUAL and args.alert_id is not None and args.cleanup:
        cleanup.run_cleanup(args.alert_id)  # no window: this is the midnight task
        return 0
    if args.alert == store.MANUAL and args.alert_id is None:
        return run_creator()
    return run_popup(args)


if __name__ == "__main__":
    sys.exit(main())
