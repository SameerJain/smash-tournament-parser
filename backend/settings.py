"""Where everything is, and the two files a person edits: config.toml and people.toml."""

import os
import re
from pathlib import Path

import tomllib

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


def secret(name):
    """A token or key from the environment or the .env file, or None. Those never go in config.toml, which is public."""
    env_file = ROOT / ".env"
    lines = env_file.read_text(encoding="utf-8").splitlines() if env_file.exists() else []
    saved = dict(line.split("=", 1) for line in lines if "=" in line)
    return os.environ.get(name) or saved.get(name, "").strip().strip('"') or None


def slugify(name):
    """A name as it looks in an address. Let's Smash is lets-smash."""
    name = name.lower().replace("+", " plus").replace("'", "").replace("’", "")
    return re.sub(r"[^a-z0-9]+", "-", name).strip("-") or "series"


SITE_NAME = option("site", "name", "Tournament series")
AREAS = CONFIG.get("areas", [])

# the workbook with every table in it, for looking at in Excel
TABLES_FILE = DATA / f"{slugify(SITE_NAME)}.xlsx"


def follow(names, near="", radius="25mi", city=False, links=()):
    """Follows only this series, or everything around this city, in place of what config.toml's areas say.

    names is what the series is called, and then any others it has gone by. For a city it's only the city. links are the start.gg
    links of single tournaments, to have only those. This has to run before the other files are imported, since they copy these as they load. So does use_folder_of.
    """
    global SITE_NAME, AREAS, TABLES_FILE
    title = SITE_NAME = names[0]
    TABLES_FILE = DATA / f"{slugify(title)}.xlsx"
    area = {"name": title, "center": near.replace(" ", ""), "radius": radius}
    AREAS = [area if city else {**area, "series": names}] if near else []
    # the main list of links to add belongs to the areas
    CONFIG.setdefault("scraper", {}).update(
        series=[] if near or links else names, add=list(links) or option("follow", "add", [])
    )
    # a city has many series, so the names to fix still count there
    if not city:
        CONFIG["series_names"] = {name: title for name in names}
        CONFIG.setdefault("pages", {}).update(series_min=1, combined=False)


def describe(title, city=False):
    return f"Results, entrants and players from {'tournaments around ' if city else ''}{title}."


def use_folder_of(title, city=False):
    """Keeps a series or city in my-series/, in a folder of its own, away from the main site. follow comes first."""
    global DATA, EVENTS, SITE, SITE_DATA, TABLES_FILE
    # any alphabet can be in a folder's name, so this keeps the letters slugify drops
    folder = ROOT / "my-series" / (re.sub(r"\W+", "-", title.lower()).strip("-") or "series")
    DATA = folder / "data"
    EVENTS = DATA / "events"
    SITE = folder / "site"
    SITE_DATA = SITE / "data"
    TABLES_FILE = folder / f"{folder.name}.xlsx"
    CONFIG.setdefault("site", {}).update(name=title, description=describe(title, city))


# a folder that is one series' or one city's site has its name in config.toml
if option("follow", "names", []):
    follow(
        option("follow", "names", []),
        option("follow", "near", ""),
        option("follow", "radius", "25mi"),
        option("follow", "city", False),
    )
