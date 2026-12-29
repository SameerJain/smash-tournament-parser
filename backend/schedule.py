"""Runs a command every morning at 6: with Task Scheduler on Windows, launchd on a Mac, and cron on Linux."""

import os
import plistlib
import shlex
import subprocess
import sys
from pathlib import Path

from settings import SITE

FOLDER = SITE.parent
LOG = FOLDER / "update.log"
NAME = f"start.gg {FOLDER.name}"


def batch_file(command, log):
    """A .cmd that runs command. Every word is quoted, since a name can have an & in it, and % is doubled for cmd."""
    words = " ".join('"' + word.replace('"', "").replace("%", "%%") + '"' for word in command)
    return f'@echo off\nchcp 65001 > nul\n{words} >> "{str(log).replace("%", "%%")}" 2>&1\n'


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
    script = FOLDER / "update.cmd"
    script.write_text(batch_file(command, LOG), encoding="utf-8")
    task = ["schtasks", "/Create", "/F", "/SC", "DAILY", "/ST", "06:00", "/TN", NAME, "/TR", f'"{script}"']
    subprocess.run(task, check=True)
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
