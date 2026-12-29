#!/bin/sh
# Makes a site for a series or a city. Double-click it on a Mac, or run: sh run-series.command
cd "$(dirname "$0")" || exit 1
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
  echo "This needs Python 3.11 or newer. Get it at https://www.python.org/downloads/"
  exit 1
fi
# a Mac or Linux can refuse to install packages for the whole computer, so they go in a folder here
if ! .venv/bin/python -m pip --version >/dev/null 2>&1; then
  python3 -m venv --clear .venv || exit 1
fi
.venv/bin/python -m pip install -q -r requirements.txt && .venv/bin/python start.py
