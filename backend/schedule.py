"""Runs a command every morning at 6: a Windows task, or the line to add to a crontab anywhere else."""

import os
import shlex
import subprocess

from settings import SITE

FOLDER = SITE.parent
LOG = FOLDER / "update.log"


def batch_file(command, log):
    """A .cmd that runs command. Every word is quoted, since a name can have an & in it, and % is doubled for cmd."""
    words = " ".join('"' + word.replace('"', "").replace("%", "%%") + '"' for word in command)
    return f'@echo off\nchcp 65001 > nul\n{words} >> "{str(log).replace("%", "%%")}" 2>&1\n'


def crontab_line(command, log):
    # cron takes a bare % as a new line
    return f"0 6 * * * {shlex.join(command)} >> {shlex.quote(str(log))} 2>&1".replace("%", "\\%")


def every_morning(command):
    if os.name != "nt":
        print(f"To run this every morning at 6, run crontab -e and add this line:\n{crontab_line(command, LOG)}\n")
        return
    script = FOLDER / "update.cmd"
    script.write_text(batch_file(command, LOG), encoding="utf-8")
    name = f"start.gg {FOLDER.name}"
    task = ["schtasks", "/Create", "/F", "/SC", "DAILY", "/ST", "06:00", "/TN", name, "/TR", f'"{script}"']
    if subprocess.run(task, check=False).returncode:
        raise SystemExit("Windows didn't take the schedule. What it said is above.")
    print(f"This runs every morning at 6 while the computer is on, and writes what it did in {LOG}")
    print(f'To stop it: schtasks /Delete /TN "{name}"\n')
