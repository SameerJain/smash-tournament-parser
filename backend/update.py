"""Pulls anything new from start.gg and rebuilds everything. This is the one to run on a schedule.

python backend/update.py
python backend/update.py --deploy   also runs the [deploy] command in config.toml when the site is ready
"""

import subprocess
import sys
from datetime import datetime

import scrape
import stats
import tables
import workbook
from settings import ROOT, option

print(f"Update started {datetime.now():%Y-%m-%d %H:%M}")
scrape.main([])
data = tables.load()
workbook.save(data)
stats.main(data)
if "--deploy" in sys.argv:
    command = option("deploy", "command", "")
    if command:
        print(f"Deploying: {command}")
        subprocess.run(command, shell=True, cwd=ROOT, check=True)
print(f"Update finished {datetime.now():%Y-%m-%d %H:%M}")
