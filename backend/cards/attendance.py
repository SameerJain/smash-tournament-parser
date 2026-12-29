"""How many people came, over time."""

import pandas as pd

from cards.shared import event_columns, most_wins
from settings import option

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

REST = "Everything else"


def chart_lines(v):
    """Which line of the entrants chart each bracket is on, and whether that line's dots are joined up."""
    events = v.events
    one_series = v.page["kind"] == "series"

    if v.pick["Where"] == "Both" and v.has_both("online"):
        return events.online.map({True: "Online", False: "Offline"}), one_series
    if one_series and v.pick["Weeks"] == "All" and v.has_both("off_week"):
        return events.off_week.map({True: "Off weeks", False: "On weeks"}), True
    if one_series:
        return v.page["title"], True

    # a page of many series would be too many lines, so it's the biggest few, and dots for the rest
    most = option("pages", "highlight_series", 5) if v.page["kind"] == "compare" else 0
    biggest = events.series.isin(events.series.value_counts().index[:most])
    return events.series.where(biggest, REST), biggest


def attendance(v):
    """Players at each event, for the chart. _distinct is how many different people had come by then, for the tally
    by the play button."""
    line, joined = chart_lines(v)
    chart = v.events.assign(_line=line, _joined=joined).sort_values("date", kind="stable")

    people_at = v.attendance.groupby("event").person.apply(set)
    seen = set()
    distinct = []
    for event in chart.index:
        seen |= people_at.get(event, set())
        distinct.append(len(seen))
    chart["_distinct"] = distinct

    columns = ["date", "name", "link", "players", "_line", "_joined", "_distinct"]
    return event_columns(chart[columns])


def unique_players(v):
    """How many different people had played by each event. It only goes up, by that event's first-timers."""
    table = attendance(v)[["Date", "Event", "Event link", "_distinct"]]
    table = table.rename(columns={"_distinct": "Players to date"})
    before = table["Players to date"].shift(fill_value=0)
    table["First-timers"] = table["Players to date"] - before
    return table


def years(v):
    """Each year's events, crowds and champions."""
    rows = []
    for year, events in v.events.groupby(v.events.date.str[:4]):
        players = v.attendance.person[v.attendance.event.isin(events.index)]
        biggest = events.loc[events.players.idxmax()]
        rows.append(
            {
                "Year": int(year),
                "Events": len(events),
                "Players": players.nunique(),
                "Average": round(events.players.mean(), 1),
                "Distinct champs": events.winner.nunique(),
                "Most wins": most_wins(v.t, events),
                "Biggest": biggest["name"],
                "Biggest link": biggest.link,
                "Biggest players": biggest.players,
            }
        )
    return pd.DataFrame(rows[::-1])


def by_month(v):
    """Every month of the year, with all its years together."""
    month = pd.to_datetime(v.events.date).dt.month
    rows = []
    for number, name in enumerate(MONTHS, 1):
        players = v.events.players[month == number]
        average = round(players.mean(), 1) if len(players) else 0
        rows.append(
            {"Month": name, "Events": len(players), "Average": average, "Total": players.sum()}
        )
    return pd.DataFrame(rows)


def by_weekday(v):
    weekday = pd.to_datetime(v.events.date).dt.dayofweek
    rows = []
    for number, name in enumerate(WEEKDAYS):
        players = v.events.players[weekday == number]
        average = round(players.mean(), 1) if len(players) else 0
        rows.append({"Day": name, "Events": len(players), "Average": average})
    return pd.DataFrame(rows)


def biggest_events(v):
    most = option("cards", "biggest_events", 10)
    biggest = v.events.nlargest(most, "players")
    table = event_columns(biggest[["date", "name", "link", "players", "winner"]])
    return v.with_names(table, "winner", "Winner")
