"""Wrapped: a small recap of each calendar year. The site picks when to show it, since a page can be days old."""

import numpy as np
import pandas as pd

from cards.lists import NOT_CHARACTERS
from cards.shared import visits
from cards.winners import win_streaks

# a year with less than this gets no recap, since a couple of events would decide all of it
FEWEST_EVENTS = 8
FEWEST_SETS = 100
# hardly anyone picks a character for some games, and a handful of games can't speak for a whole year
FEWEST_CHARACTER_GAMES = 100

COLUMNS = ["Year", "Award", "Name", "Name link", "Name icon", "Record", "Opponent", "Opponent link"]
COLUMNS += ["Date", "Amount", "Events", "Players", "First-timers", "Sets", "Average", "Average before"]


def people(v, counts):
    table = counts.rename_axis("person").reset_index(name="Amount")
    return v.with_names(table, "person", "Name")


def rivalries(v):
    """How many sets each pair played, with whoever's ahead first."""
    won, lost = v.sets.winner_person, v.sets.loser_person
    # a pair is the same one whoever won, so it's always lowest id first until it's counted
    low_won = won < lost
    pairs = pd.DataFrame({"a": np.where(low_won, won, lost), "b": np.where(low_won, lost, won)})
    table = low_won.groupby([pairs.a.to_numpy(), pairs.b.to_numpy()]).agg(["sum", "size"])
    table = table.rename_axis(["a", "b"]).reset_index()

    behind = 2 * table["sum"] < table["size"]
    table.loc[behind, ["a", "b"]] = table.loc[behind, ["b", "a"]].to_numpy()
    ahead = table["sum"].where(~behind, table["size"] - table["sum"])
    table["Record"] = ahead.astype(str) + "–" + (table["size"] - ahead).astype(str)
    table = table.drop(columns="sum").rename(columns={"size": "Amount"})
    return v.with_names(v.with_names(table, "a", "Name"), "b", "Opponent")


def characters(v):
    picks = v.games.character[~v.games.character.isin(NOT_CHARACTERS)]
    if len(picks) / 2 < FEWEST_CHARACTER_GAMES:
        return None
    table = picks.value_counts().rename_axis("Name").reset_index(name="Amount")
    return table.assign(**{"Name icon": table.Name.map(v.icon)})


def streaks(v):
    table = win_streaks(v)
    if table is None:
        return None
    return table.rename(columns={"Player": "Name", "Player link": "Name link", "Wins": "Amount"})


def biggest(v):
    names = {"name": "Name", "link": "Name link", "date": "Date", "players": "Amount"}
    return v.events.rename(columns=names)


def awards(v, newcomers):
    """Everyone who counts toward each award in one year's view."""
    placings = v.main_placings.drop_duplicates(["bracket", "person"])
    placings = placings[placings.place <= 8]
    return {
        "Most Wins": people(v, v.events.winner.value_counts()),
        "Most events": people(v, visits(v).person.value_counts()),
        "Best newcomer": people(v, placings.person[placings.person.isin(newcomers)].value_counts()),
        "Most Played H2H": rivalries(v),
        "Top character": characters(v),
        "Most sets played": people(v, pd.concat([v.sets.winner_person, v.sets.loser_person]).value_counts()),
        "Longest win streak": streaks(v),
        "Biggest event": biggest(v),
    }


def top_ten(table):
    """The ten that came closest, and anyone level with the last of them."""
    by_name = table.sort_values("Name", key=lambda names: names.str.lower(), kind="stable")
    return by_name.nlargest(10, "Amount", keep="all")


def wrapped(v):
    """Each year's awards, with the ten that came closest. The year's own numbers go along on every row."""
    if v.page["kind"] == "misc":
        return None
    first_year = visits(v).groupby("person").date.min().str[:4]
    players_in = {year: events.players for year, events in v.events.groupby(v.events.date.str[:4])}
    years = []
    for year, players in players_in.items():
        if len(players) < FEWEST_EVENTS:
            continue
        that_year = v.during(year)
        if len(that_year.sets) < FEWEST_SETS:
            continue
        # everyone was new the first year
        new = [] if year == first_year.min() else first_year.index[first_year == year]
        found = awards(that_year, new).items()
        tables = {award: top_ten(table) for award, table in found if table is not None and len(table)}
        before = players_in.get(str(int(year) - 1))
        table = pd.concat(tables, names=["Award", None]).reset_index(level="Award")
        numbers = {
            "Year": int(year),
            "Events": len(players),
            "Players": that_year.attendance.person.nunique(),
            "First-timers": len(new),
            "Sets": len(that_year.sets),
            "Average": round(players.mean()),
            "Average before": None if before is None else round(before.mean()),
        }
        years.append(table.assign(**numbers).reindex(columns=COLUMNS))
    return pd.concat(years[::-1]) if years else None
