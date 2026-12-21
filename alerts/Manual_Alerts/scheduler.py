"""Create and remove the Task Scheduler task that launches a manual alert."""

import getpass
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from .store import CLEANUP_FLAG, LAST_DAY, MANUAL, ManualAlert, Schedule

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_MONTHS = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)
_WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


class SchedulerError(Exception):
    pass


def launch_command(
    alert_id: str, extra: tuple[str, ...] = ()
) -> tuple[str, list[str], str | None]:
    """Program, arguments and working directory that show this alert.

    From the built exe that is the exe itself; from source it is the venv's pythonw + main.py.
    """
    if getattr(sys, "frozen", False):
        return sys.executable, [MANUAL, alert_id, *extra], None
    python = Path(sys.executable)
    pythonw = python.with_name("pythonw.exe")
    program = pythonw if pythonw.exists() else python
    args = [str(_PROJECT_ROOT / "main.py"), MANUAL, alert_id, *extra]
    return str(program), args, str(_PROJECT_ROOT)


def _trigger_xml(schedule: Schedule) -> str:
    start = f"<StartBoundary>{schedule.start().isoformat(timespec='seconds')}</StartBoundary>"
    if schedule.kind == "once":
        return f"<TimeTrigger>{start}<Enabled>true</Enabled></TimeTrigger>"
    if schedule.kind == "daily":
        every = "<ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay>"
    elif schedule.kind == "monthly":
        days = "".join(
            f"<Day>{'Last' if d == LAST_DAY else d}</Day>" for d in schedule.month_days
        )
        months = "".join(f"<{m} />" for m in _MONTHS)
        every = (
            f"<ScheduleByMonth><DaysOfMonth>{days}</DaysOfMonth>"
            f"<Months>{months}</Months></ScheduleByMonth>"
        )
    else:
        days = "".join(f"<{_WEEKDAYS[d]} />" for d in schedule.days)
        every = (
            f"<ScheduleByWeek><DaysOfWeek>{days}</DaysOfWeek>"
            "<WeeksInterval>1</WeeksInterval></ScheduleByWeek>"
        )
    return f"<CalendarTrigger>{start}<Enabled>true</Enabled>{every}</CalendarTrigger>"


def _task_xml(alert: ManualAlert, trigger: str, extra_args: tuple[str, ...] = ()) -> str:
    program, args, workdir = launch_command(alert.id, extra_args)
    user = f"{os.environ.get('USERDOMAIN', '')}\\{os.environ.get('USERNAME', getpass.getuser())}"
    workdir_xml = f"<WorkingDirectory>{escape(workdir)}</WorkingDirectory>" if workdir else ""
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>{escape(f"Manual alert: {alert.title}")}</Description></RegistrationInfo>
  <Triggers>{trigger}</Triggers>
  <Principals>
    <Principal id="Author">
      <UserId>{escape(user)}</UserId>
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable>
    <Enabled>true</Enabled>
    <ExecutionTimeLimit>PT12H</ExecutionTimeLimit>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>{escape(program)}</Command>
      <Arguments>{escape(subprocess.list2cmdline(args))}</Arguments>
      {workdir_xml}
    </Exec>
  </Actions>
</Task>
"""


def _schtasks(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["schtasks", *args],
        capture_output=True,
        text=True,
        encoding="oem",
        errors="replace",
        creationflags=_NO_WINDOW,
    )


def _register(alert: ManualAlert, trigger: str, extra_args: tuple[str, ...] = ()) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        xml_path = Path(tmp) / "task.xml"
        xml_text = _task_xml(alert, trigger, extra_args)
        xml_path.write_text(xml_text, encoding="utf-16")  # schtasks wants UTF-16
        result = _schtasks("/Create", "/TN", alert.task_name, "/XML", str(xml_path), "/F")
    if result.returncode != 0:
        raise SchedulerError((result.stderr or result.stdout).strip() or "schtasks failed")


def register(alert: ManualAlert) -> None:
    """Create (or replace) the task. Raises SchedulerError or OSError on failure."""
    _register(alert, _trigger_xml(alert.schedule))


def register_cleanup(alert: ManualAlert, when: datetime) -> None:
    """Replace the alert's task with one that deletes the alert at `when`."""
    start = f"<StartBoundary>{when.isoformat(timespec='seconds')}</StartBoundary>"
    trigger = f"<TimeTrigger>{start}<Enabled>true</Enabled></TimeTrigger>"
    _register(alert, trigger, (CLEANUP_FLAG,))


def exists(alert: ManualAlert) -> bool:
    return _schtasks("/Query", "/TN", alert.task_name).returncode == 0


def unregister(alert: ManualAlert) -> None:
    """Remove the task. A task that is already gone is not an error."""
    result = _schtasks("/Delete", "/TN", alert.task_name, "/F")
    if result.returncode != 0 and exists(alert):
        raise SchedulerError((result.stderr or result.stdout).strip() or "schtasks failed")


def show_now(alert: ManualAlert) -> None:
    """Launch the alert immediately, the same way Task Scheduler would."""
    program, args, workdir = launch_command(alert.id)
    subprocess.Popen([program, *args], cwd=workdir)
