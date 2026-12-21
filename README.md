# Alerts

Small, animated popup alerts. Windows Task Scheduler decides *when*; this app only shows the chosen alert when it is launched.

```powershell
.\.venv\Scripts\python.exe main.py overtime   # or just main.py: overtime is the default
```

Every alert popup has:

- a main action button (its label and behaviour are defined per alert),
- **Snooze** (10 min / 30 min / 1 hour): hides the popup and brings it back later,
- **Dismiss** (or `Esc`): closes without running the action.

Only one popup per alert runs at a time. If Task Scheduler fires the same alert again while it is open or snoozed, the extra launch exits silently. Different alerts can be open together.

## Available alerts

| Name | What it does |
|------|--------------|
| `overtime` | Reminds you to send your overtime. **Mark as sent** appends a timestamp to `%APPDATA%\Alerts\overtime\log.csv`. |

Options: `--title "..."`, `--message "..."`, `--no-sound`.

## Manual alerts (create custom alerts from a UI)

```powershell
.\.venv\Scripts\python.exe main.py manual     # or: Alerts.exe manual
```

This opens a small window where you enter a title, a message and a schedule (once, every day, chosen weekdays, or a day of the month). **Create & schedule** saves the alert and registers a Task Scheduler task for it under `\Alerts\` in one step. The same window lists your manual alerts, with **Show now** (test one), **Edit** (or double-click a row; **Save changes** updates the task too) and **Delete** (removes the alert and its task).

- Code lives in `alerts/Manual_Alerts/` (`generator.py` UI, `scheduler.py` Task Scheduler, `store.py` saved alerts).
- Alerts are saved as JSON in `%APPDATA%\Alerts\manual\`. A task runs `main.py manual <id>` (or `Alerts.exe manual <id>`).
- A task points at whichever program created it. Tasks made from source point at the venv's `pythonw.exe` and `main.py`; tasks made from `Alerts.exe` point at that exe. If you switch between the two, delete and recreate the alert.
- Manual alerts have no action log; the main button just closes the popup.
- **Done on a "once" alert cleans it up.** The alert is marked done, its task is swapped for one that runs `main.py manual <id> --cleanup` at the next 00:00, and that deletes the alert and its task. If the PC was off at midnight, the next time the creator opens it removes done alerts from earlier days. Daily, weekly and monthly alerts are never removed this way, and neither are alerts you only snooze or dismiss. Editing a done alert makes it active again.

## Add a new built-in alert

1. Create a folder such as `alerts/<Name>_Alert/` with an `__init__.py` and a `<name>.py` holding `ALERT = Alert(...)` (copy `Overtime_Alert/overtime.py`). Set `on_action` to whatever the main button should do, or leave it out for a plain acknowledge.
2. Add it to the tuple in `alerts/registry.py`.
3. Run it with `main.py <name>`.

## Setup

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Build the .exe

```powershell
.\build_exe.ps1                               # -> dist\Alerts.exe
```

The project lives in OneDrive, so `build\` and `dist\` will sync. You can exclude them from OneDrive if you prefer.

## Connect it to Task Scheduler

Either run `register_task.ps1` (a weekly example you can edit, one task per alert, filed under the `Alerts` folder like the manual alerts) or create the task by hand:

1. Task Scheduler → Create Task. Add the trigger you want (weekly, monthly, on a date, and so on).
2. **Action**: Start a program → `...\dist\Alerts.exe`, with the alert name as the argument (for example `overtime`). During development you can use `...\.venv\Scripts\pythonw.exe` with the arguments `main.py overtime` and "Start in" set to the project folder.
3. **General**: choose **Run only when user is logged on**. A popup cannot appear from a "run whether user is logged on or not" task.
4. **Settings**: tick *Run task as soon as possible after a scheduled start is missed*, and set "If the task is already running" to *Do not start a new instance*.

## Notes

- Snooze runs inside the app, so it is lost if you log off or reboot. The next Task Scheduler trigger shows the popup again.
- Look and feel (colours, sizes, fonts) is in `alerts/ui/theme.py`.
- The old `%APPDATA%\OvertimeAlert\sent_log.csv` is copied into the new location the first time you mark the overtime alert as sent; the old file is left in place.
