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


def follow_one_series(names, near="", radius="25mi"):
    """Follows only this series, in place of the areas and series names in config.toml.

    names is what the series is called, and then any others it has gone by. This has to run before the other files are
    imported, since they copy these as they load. So does use_folder_of.
    """
    global SITE_NAME, AREAS, TABLES_FILE
    title = SITE_NAME = names[0]
    TABLES_FILE = DATA / f"{slugify(title)}.xlsx"
    AREAS = [{"name": title, "center": near.replace(" ", ""), "radius": radius, "series": names}] if near else []
    # the main list of links to add belongs to the areas
    CONFIG.setdefault("scraper", {}).update(series=[] if near else names, add=option("one_series", "add", []))
    CONFIG.setdefault("pages", {}).update(series_min=1, combined=False)
    CONFIG["series_names"] = {name: title for name in names}


def use_folder_of(title):
    """Keeps a series in my-series/, in a folder of its own, away from the main site. follow_one_series comes first."""
    global DATA, EVENTS, SITE, SITE_DATA, TABLES_FILE
    # any alphabet can be in a folder's name, so this keeps the letters slugify drops
    folder = ROOT / "my-series" / (re.sub(r"\W+", "-", title.lower()).strip("-") or "series")
    DATA = folder / "data"
    EVENTS = DATA / "events"
    SITE = folder / "site"
    SITE_DATA = SITE / "data"
    TABLES_FILE = folder / f"{folder.name}.xlsx"
    CONFIG.setdefault("site", {}).update(name=title, description=f"Results, entrants and players from {title}.")


# a folder that is one series' site has its name in config.toml
if option("one_series", "names", []):
    follow_one_series(
        option("one_series", "names", []), option("one_series", "near", ""), option("one_series", "radius", "25mi")
    )
