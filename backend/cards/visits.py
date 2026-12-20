"""Who's new, who comes back and who stays."""

import pandas as pd

from cards.shared import mains, visits


def percent(part, whole):
    return round(100 * part / whole, 1) if whole else None


def newcomers(v):
    """Each year's first-timers, and how many of them ever came to another event."""
    people = visits(v).groupby("person").date.agg(["min", "size"])
    first_year = people["min"].str[:4]
    rows = []
    to_date = 0
    for year, new in people.groupby(first_year):
        returned = int((new["size"] > 1).sum())
        to_date += len(new)
        rows.append(
            {
                "Year": int(year),
                "Newcomers": len(new),
                "Returned": returned,
                "Return %": percent(returned, len(new)),
                "Players to date": to_date,
            }
        )
    return pd.DataFrame(rows)


def events_attended(v):
    """How many players came to each number of events."""
    counts = visits(v).person.value_counts()
    table = counts.value_counts().sort_index()
    return table.rename_axis("Events").reset_index(name="Players")


def return_visits(v):
    """How many players got to a 2nd, 3rd, 5th event and so on. Conversion is the share of the row above who did."""
    counts = visits(v).person.value_counts()
    if counts.empty:
        return None

    names = {1: "1st", 2: "2nd", 3: "3rd"}
    stages = [1, 2, 3, 5, *range(10, counts.max() + 1, 10)]
    rows = []
    row_above = None
    for stage in stages:
        reached = int((counts >= stage).sum())
        rows.append(
            {
                "Reached": f"{names.get(stage, f'{stage}th')} event",
                "Players": reached,
                "% of first-timers": percent(reached, len(counts)),
                "Conversion": percent(reached, row_above),
            }
        )
        row_above = reached
    return pd.DataFrame(rows)


def visits_by_year(v):
    """Each year's entrants, split by whether it was that player's 1st bracket, their 2nd or a later one."""
    entries = visits(v).sort_values("date", kind="stable")
    entries["visit"] = entries.groupby("person").cumcount() + 1
    rows = []
    for year, its in entries.groupby(entries.date.str[:4]):
        first = int((its.visit == 1).sum())
        second = int((its.visit == 2).sum())
        later = len(its) - first - second
        rows.append(
            {
                "Year": int(year),
                "Entries": len(its),
                "1st event": first,
                "1st event %": percent(first, len(its)),
                "2nd event": second,
                "2nd event %": percent(second, len(its)),
                "3rd or later": later,
                "3rd or later %": percent(later, len(its)),
            }
        )
    return pd.DataFrame(rows[::-1])


def retention(v):
    """Who stayed from one year to the next. Kept played last year too, back played before but skipped last year, and
    lapsed played last year but not this one. Last year is the last one with events in it."""
    entries = visits(v)
    players_in = entries.groupby(entries.date.str[:4]).person.apply(set)
    rows = []
    seen = set()
    last_year = set()
    for year in sorted(v.events.date.str[:4].unique()):
        active = players_in.get(year, set())
        kept = active & last_year
        rows.append(
            {
                "Year": int(year),
                "Active": len(active),
                "New": len(active - seen),
                "Kept": len(kept),
                "Back": len((active & seen) - last_year),
                "Lapsed": len(last_year - active),
                "Retention %": percent(len(kept), len(last_year)),
            }
        )
        seen |= active
        last_year = active
    return pd.DataFrame(rows[::-1])


def most_events(v):
    table = visits(v).groupby("person").date.agg(Events="size", First="min", Latest="max")
    table = table.sort_values("Events", ascending=False, kind="stable")
    table["Main"] = mains(v)
    table["Main icon"] = table.Main.map(v.icon)
    table["Other tags"] = v.t.people.aliases.reindex(table.index)

    table = table.reset_index()
    table["_person"] = table.person  # two people can share a tag, so the site looks them up by this
    return v.with_names(table, "person", "Player")
