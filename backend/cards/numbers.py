"""The numbers at the top of a page, and the History section."""

import pandas as pd

from cards.shared import event_columns, games_played, most_wins
from settings import option


def page_numbers(t, events):
    """The totals at the very top: every game the page has, whichever view is picked under them."""
    brackets = t.brackets[t.brackets.event.isin(events.index)]
    sets = t.sets[t.sets.bracket.isin(brackets.bracket) & ~t.sets.dq]
    team_sets = t.team_sets[t.team_sets.bracket.isin(brackets.bracket)]
    players = t.attendance.person[t.attendance.event.isin(events.index)]
    rows = [
        ["Tournaments", events.tournament.nunique()],
        ["Brackets run", len(brackets)],
        ["Sets played", len(sets) + len(team_sets)],
        ["Games played", games_played(sets) + games_played(team_sets)],
        ["Unique players", players.nunique()],
        ["Years", events.date.str[:4].nunique()],
        ["Running since", events.date.min()[:4]],
    ]
    if events.series.nunique() > 1:
        rows.insert(0, ["Series", events.series.nunique()])
    return pd.DataFrame(rows, columns=["Stat", "Value"])


def numbers(v):
    """The numbers for the view that's picked. A record also has the event it's from."""

    def biggest(stat, events):
        event = events.loc[events.players.idxmax()]
        return [stat, event.players, event["name"], event.link]

    rows = [
        ["Events", len(v.events)],
        ["Players", v.attendance.person.nunique()],
        ["Sets", len(v.sets)],
        ["Average entrants", round(v.events.players.mean(), 1)],
    ]
    winner = most_wins(v.t, v.events)
    if winner:
        rows.append(["Most wins", winner])
    rows.append(biggest("Largest bracket", v.events))
    if v.has_both("online"):
        rows.append(biggest("Largest in-person bracket", v.events[~v.events.online]))

    first = v.events.date.min()[:7]
    latest = v.events.date.max()[:7]
    rows.append(["Dates", first if first == latest else f"{first} to {latest}"])
    return pd.DataFrame(rows, columns=["Stat", "Value", "Event", "Event link"])


def event_numbers(v):
    """The number in each event's name, like the 142 in Friday Night Smash #142, for series that number theirs.

    _line is the run of numbers it's in. A page of many series would be too many lines, so _main has the few to start
    with.
    """
    table = v.events.dropna(subset=["number"]).sort_values("date", kind="stable")
    most = option("pages", "highlight_series", 5)
    biggest = table.series.value_counts().index[:most]
    table = table.assign(
        Number=table.number,
        _line=table.run,
        _series=table.series,
        _main=table.series.isin(biggest),
    )
    return event_columns(table[["date", "name", "link", "Number", "_line", "_series", "_main"]])


def numbered_runs(v):
    """Each run of numbers as a row: how far it got, how big it was, and who ran it."""
    rows = []
    for run, events in v.events.dropna(subset=["number"]).groupby("run"):
        first = events.number.min()
        last = events.number.max()
        tos = events.to.value_counts().index[:3]
        rows.append(
            {
                "Series": run,
                "Events": len(events),
                "Numbers": f"#{first}" if first == last else f"#{first} to #{last}",
                "Average": round(events.players.mean(), 1),
                "Peak": events.players.max(),
                "First": events.date.min(),
                "Latest": events.date.max(),
                "Run on start.gg by": ", ".join(tos),
            }
        )
    return pd.DataFrame(rows).sort_values("First") if rows else None
