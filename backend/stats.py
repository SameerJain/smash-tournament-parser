"""Step 3: works out every page's numbers and saves them as Excel files in site/data/, which the site reads.

    python backend/stats.py

A page has a view for each game, then for offline, online or both, then for on weeks, off weeks or all. Each card is
worked out for every view, and its sheet holds them all, told apart by its Game, Where and Weeks columns. The cards
themselves are in backend/cards/.

_pages.xlsx is the file the site reads first. It has the list of pages, and the choices from config.toml the site needs.
"""

from datetime import datetime

import clips
import pandas as pd
import tables
from cards import CARDS, PAGE_CARDS
from files import write_workbook
from settings import CONFIG, SITE_DATA, SITE_NAME, option


class View:
    """One page's tables for one pick of game, where and weeks. Every card gets one of these.

    t has every table in full, for the few cards that look past this page.
    """

    def __init__(self, t, page, pick, events):
        self.t = t
        self.page = page
        self.pick = pick
        self.events = events
        self.attendance = t.attendance[t.attendance.event.isin(events.index)]
        self.brackets = t.brackets[t.brackets.event.isin(events.index)]
        self.main_placings = t.placings[t.placings.bracket.isin(events.main.dropna())]
        self.sets = self.at_these(t.sets[~t.sets.dq])
        self.games = self.at_these(t.games)
        self.teams = self.at_these(t.teams)
        self.team_sets = self.at_these(t.team_sets)

    def at_these(self, table):
        """The rows of a table that are from this view's brackets."""
        return table[table.bracket.isin(self.brackets.bracket)]

    def only(self, events):
        """The same picks, with only these of their events."""
        return View(self.t, self.page, self.pick, events)

    def has_both(self, column):
        """Whether this view has both kinds, like has_both("online") for online and offline events."""
        return self.events[column].nunique() > 1

    def with_names(self, table, column, label):
        """Swaps a column of people's ids for their names, with links to their start.gg."""
        people = self.t.people.reindex(table[column])
        at = 0 if column == "person" else table.columns.get_loc(column)
        table = table.drop(columns=column)
        table.insert(at, label, people.name.to_numpy())
        table.insert(at + 1, f"{label} link", people.link.to_numpy())
        return table

    def icon(self, character):
        return self.t.icons.get(self.pick["Game"], {}).get(character)


def split_by_place(events):
    """Both, offline and online. Events that were all one kind are only Both."""
    if events.online.nunique() < 2:
        return {"Both": events}
    return {
        "Both": events,
        "Offline": events[~events.online],
        "Online": events[events.online],
    }


def split_by_week(events, page):
    """All weeks, on weeks and off weeks. On and off only mean something for one series."""
    weeks = {"All": events}
    if page["kind"] == "series" and events.off_week.nunique() > 1:
        weeks["On"] = events[~events.off_week]
        weeks["Off"] = events[events.off_week]
    return weeks


def views(page):
    """Every pick a page has, with the events in it. The game with the most events is first."""
    for game in page["events"].game.value_counts().index:
        of_game = page["events"][page["events"].game == game]
        for where, held_there in split_by_place(of_game).items():
            for weeks, events in split_by_week(held_there, page).items():
                yield {"Game": game, "Where": where, "Weeks": weeks}, events


def left_out(card):
    return card in option("cards", "leave_out", [])


def page_sheets(t, page):
    """Every sheet in a page's file. A card with nothing to show has no sheet, and the site leaves it out."""
    view_list = []
    card_tables = {}
    for pick, events in views(page):
        view_list.append({**pick, "Events": len(events)})
        view = View(t, page, pick, events)
        for name, card in CARDS.items():
            table = None if left_out(name) else card(view)
            if table is not None and len(table):
                card_tables.setdefault(name, []).append(table.assign(**pick))

    sheets = {"Views": pd.DataFrame(view_list)}
    for name, its_views in card_tables.items():
        sheets[name] = pd.concat(its_views)
    for name, card in PAGE_CARDS.items():
        table = None if left_out(name) else card(t, page["events"])
        if table is not None and len(table):
            sheets[name] = table
    return sheets


def page_list(pages):
    about = CONFIG.get("about", {})
    rows = []
    for page in pages:
        events = page["events"]
        row = {
            "Page": page["title"],
            "Slug": page["slug"],
            "Kind": page["kind"],
            "Area": page["area"],
            "Tournaments": events.tournament.nunique(),
            "Events": len(events),
            "Since": events.date.min()[:4],
            "About": about.get(page["title"]),
        }
        rows.append(row)
    return pd.DataFrame(rows)


def site_settings():
    """The choices from config.toml that the site needs itself, as one row."""
    settings = {
        "Name": SITE_NAME,
        "Description": option("site", "description", ""),
        "Updated": datetime.now(tables.time_zone()).date().isoformat(),
        "Rows": option("cards", "rows", 15),
        "Matrix characters": option("cards", "matrix_characters", 20),
        "Win rate games": option("cards", "win_rate_games", 20),
        "Time zone": str(tables.time_zone()),
        # as text, like 12-16 to 01-10
        "Calendar Wrapped shows": " to ".join(option("wrapped", "calendar_shows", ["12-16", "01-10"])),
        "Academic Wrapped shows": " to ".join(option("wrapped", "academic_shows", ["05-16", "05-31"])),
        "Academic year starts": option("wrapped", "academic_year_starts", "08-01"),
        "Compare series": option("pages", "compare_series", True),
    }
    return pd.DataFrame([settings])


def main(t=None):
    t = t or tables.load()
    SITE_DATA.mkdir(parents=True, exist_ok=True)
    for page in t.pages:
        write_workbook(SITE_DATA / f"{page['slug']}.xlsx", page_sheets(t, page))
        print(f"site/data/{page['slug']}.xlsx")
    sheets = {"Pages": page_list(t.pages), "Site settings": site_settings()}
    found_clips = clips.saved()
    if found_clips is not None:
        sheets["Clips"] = found_clips
    write_workbook(SITE_DATA / "_pages.xlsx", sheets)

    # a series that got renamed leaves its old file behind. it goes last, so an update that gets stopped halfway still
    # leaves a whole site
    current = {"_pages", *(page["slug"] for page in t.pages)}
    for file in SITE_DATA.glob("*.xlsx"):
        if file.stem not in current:
            file.unlink()
    print(f"{len(t.pages)} pages")


if __name__ == "__main__":
    main()
