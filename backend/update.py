"""Pulls anything new from start.gg and rebuilds everything. This is the one to run on a schedule.

python backend/update.py
python backend/update.py --deploy   also runs the [deploy] command in config.toml when the site is ready
python backend/update.py --daily    also runs again every morning at 6 from now on
"""

import subprocess
import sys
from datetime import datetime
from pathlib import Path

import clips
import preview
import schedule
import scrape
import stats
import tables
import workbook
from settings import ROOT, SITE, option


def update(scrape_args):
    # a log file on Windows can't hold every letter in a tournament's name, and a ? there beats stopping
    sys.stdout.reconfigure(errors="replace")
    print(f"Update started {datetime.now(tables.time_zone()):%Y-%m-%d %H:%M}")
    scrape.main(scrape_args)
    data = build()
    print(f"Update finished {datetime.now(tables.time_zone()):%Y-%m-%d %H:%M}")
    return data


def build():
    """Makes the Excel files and the site from what's already in the data folder."""
    data = tables.load()
    workbook.save(data)
    clips.update(set(data.events.date))
    stats.main(data)
    return data


def deploy():
    command = option("deploy", "command", "").replace("{site}", f'"{SITE}"')
    if not command:
        return
    print(f"Deploying: {command}", flush=True)
    if subprocess.run(command, shell=True, cwd=ROOT, check=False).returncode:
        raise SystemExit("The deploy command didn't work. What it said is above.")


if __name__ == "__main__":
    preview.save(update([]))
    flags = ["--deploy"] if "--deploy" in sys.argv else []
    if flags:
        deploy()
    if "--daily" in sys.argv:
        schedule.every_morning([sys.executable, str(Path(__file__).resolve()), *flags])
