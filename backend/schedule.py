"""Runs a command every morning at 6: with Task Scheduler on Windows, launchd on a Mac, and cron on Linux."""

import os
import plistlib
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

from settings import SITE

FOLDER = SITE.parent
LOG = FOLDER / "update.log"
NAME = f"start.gg {FOLDER.name}"


def windows_line(command, log):
    """What Task Scheduler gives cmd to run. It isn't in a .cmd file, since cmd can scramble other alphabets in those."""
    words = " ".join('"' + word.replace('"', "") + '"' for word in command)
    return f'/d /s /c "set PYTHONIOENCODING=utf-8&& {words} >> "{log}" 2>&1"'


# without these settings Windows skips a morning when a laptop is on its battery, or was asleep at 6
WINDOWS_TASK = """<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <Triggers>
    <CalendarTrigger>
      <StartBoundary>2026-01-01T06:00:00</StartBoundary>
      <ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay>
    </CalendarTrigger>
  </Triggers>
  <Settings>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable>
  </Settings>
  <Actions>
    <Exec>
      <Command>cmd.exe</Command>
      <Arguments>{line}</Arguments>
    </Exec>
  </Actions>
</Task>
"""


# cron and launchd look for programs in very few places, so both get this terminal's PATH. --deploy needs it to find npx


def crontab_with(text, command, log, path):
    """What's in a crontab, with this command's line added, or put in place of the one it had."""
    mark = f"# {NAME}"
    line = f"PATH={shlex.quote(path)} {shlex.join(command)} >> {shlex.quote(str(log))} 2>&1 {mark}"
    others = [old for old in text.splitlines() if not old.endswith(mark)]
    # cron takes a bare % as a new line
    return "\n".join([*others, "0 6 * * * " + line.replace("%", "\\%")]) + "\n"


def launch_agent(command, log, path):
    """The file launchd reads. A Mac that's asleep at 6 runs it when it wakes up."""
    return plistlib.dumps(
        {
            "Label": NAME,
            "ProgramArguments": command,
            "EnvironmentVariables": {"PATH": path},
            "StartCalendarInterval": {"Hour": 6, "Minute": 0},
            "StandardOutPath": str(log),
            "StandardErrorPath": str(log),
        }
    )


def on_windows(command):
    with tempfile.TemporaryDirectory() as folder:
        task = Path(folder, "task.xml")
        task.write_text(WINDOWS_TASK.format(line=escape(windows_line(command, LOG))), encoding="utf-16")
        subprocess.run(["schtasks", "/Create", "/F", "/TN", NAME, "/XML", str(task)], check=True)
    return f'schtasks /Delete /TN "{NAME}"'


def on_a_mac(command):
    file = Path.home() / "Library" / "LaunchAgents" / f"{NAME}.plist"
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(launch_agent(command, LOG, os.environ["PATH"]))
    user = f"gui/{os.getuid()}"
    # the last one goes first, and there isn't one the first time
    subprocess.run(["launchctl", "bootout", f"{user}/{NAME}"], capture_output=True, check=False)
    subprocess.run(["launchctl", "bootstrap", user, str(file)], check=True)
    if any(
        folder in FOLDER.parents for folder in (Path.home() / name for name in ("Desktop", "Documents", "Downloads"))
    ):
        print("A Mac can keep a scheduled run out of Desktop, Documents and Downloads. If update.log says")
        print("'Operation not permitted', move this project somewhere else in your home folder and run this again.")
    return f'rm "{file}", then log out and back in'


def on_linux(command):
    now = subprocess.run(["crontab", "-l"], capture_output=True, text=True, check=False)
    # an empty one is an error too. any other error stops here, so nobody's own lines get lost
    if now.returncode and "no crontab" not in now.stderr:
        raise SystemExit(f"This couldn't read your crontab: {now.stderr.strip()}")
    text = crontab_with(now.stdout, command, LOG, os.environ["PATH"])
    subprocess.run(["crontab", "-"], input=text, text=True, check=True)
    return f'crontab -e, and delete the line that ends in "# {NAME}"'


def every_morning(command):
    add = {"win32": on_windows, "darwin": on_a_mac}.get(sys.platform, on_linux)
    try:
        how_to_stop = add(command)
    except FileNotFoundError as error:
        raise SystemExit(f"{error.filename} isn't on this computer, and the schedule needs it. On Linux, install cron.")
    except subprocess.CalledProcessError:
        raise SystemExit("The schedule wasn't made. What the computer said is above.")
    print(f"This runs every morning at 6 while the computer is on, and writes what it did in {LOG}")
    print(f"To stop it: {how_to_stop}\n")
