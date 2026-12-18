"""Where everything is, and the two files a person edits: config.toml and people.toml."""

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).parent.parent
DATA = ROOT / "data"  # what start.gg sent
EVENTS = DATA / "events"  # one file for each bracket
SITE = ROOT / "site"
SITE_DATA = SITE / "data"  # the Excel files the site reads

CONFIG = tomllib.loads((ROOT / "config.toml").read_text(encoding="utf-8"))
PEOPLE = tomllib.loads((ROOT / "people.toml").read_text(encoding="utf-8"))


def option(section, name, fallback):
    """One choice from config.toml, or fallback when that line isn't in it."""
    return CONFIG.get(section, {}).get(name, fallback)


def slugify(name):
    """A name as it looks in an address. Let's Smash is lets-smash."""
    name = name.lower().replace("+", " plus").replace("'", "").replace("’", "")
    return re.sub(r"[^a-z0-9]+", "-", name).strip("-") or "series"


SITE_NAME = option("site", "name", "Tournament series")
AREAS = CONFIG.get("areas", [])

# the workbook with every table in it, for looking at in Excel
TABLES_FILE = DATA / f"{slugify(SITE_NAME)}.xlsx"
