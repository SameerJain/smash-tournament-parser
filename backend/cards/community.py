"""The series next to each other, who goes to more than one, and who runs them."""

from collections import Counter

import pandas as pd

from cards.shared import series_link


def series(v):
    """Every series on a page that has more than one."""
    if v.page["kind"] == "series":
        return None
    table = v.events.groupby("series").agg(
        Events=("players", "count"),
        Average=("players", "mean"),
        Biggest=("players", "max"),
        First=("date", "min"),
        Latest=("date", "max"),
    )
    people = v.attendance.join(v.events.series, on="event")
    table.insert(1, "Players", people.groupby("series").person.nunique())
    table["Average"] = table.Average.round(1)
    table = table.sort_values("Events", ascending=False).rename_axis("Series").reset_index()
    table["Series link"] = [series_link(name, v.t) for name in table.Series]
    return table


def events_elsewhere(v):
    """This series' players at every other series' events, in the same game."""
    events = v.t.events
    elsewhere = events[(events.game == v.pick["Game"]) & (events.series != v.page["title"])]
    went = v.t.attendance[v.t.attendance.person.isin(v.attendance.person)]
    return went.join(elsewhere[["series", "main", "winner"]], on="event", how="inner")


def also_plays_at(v):
    """Where else this series' players go."""
    if v.page["kind"] != "series":
        return None
    shared = events_elsewhere(v).groupby("series").person.nunique()
    table = shared.sort_values(ascending=False).rename_axis("Series").reset_index(name="Shared players")
    table["Series link"] = [series_link(name, v.t) for name in table.Series]
    players = v.attendance.person.nunique()
    table["Of this series %"] = (100 * table["Shared players"] / max(players, 1)).round()
    return table


def plays_elsewhere(v):
    """The players here who also go to other series, with their events, wins and top 8s at all of them together."""
    if v.page["kind"] != "series":
        return None
    here = v.attendance.person.value_counts()
    elsewhere = events_elsewhere(v)

    # everything below counts both, this series in the view that's picked and the others
    main_brackets = pd.concat([v.events.main, elsewhere.main]).dropna().unique()
    placings = v.t.placings[v.t.placings.bracket.isin(main_brackets)]
    placings = placings.drop_duplicates(["bracket", "person"])
    wins = placings.person[placings.place == 1].value_counts()
    top_8s = placings.person[placings.place <= 8].value_counts()

    rows = []
    for person, went in elsewhere.groupby("person"):
        places = Counter(went.series).most_common()
        named = ", ".join(f"{name} ({n})" for name, n in places[:3])
        more = f" and {len(places) - 3} more" if len(places) > 3 else ""
        rows.append(
            {
                "person": person,
                "All events": int(here[person]) + len(went),
                "Events here": int(here[person]),
                "Also goes to": named + more,
                "Wins": int(wins.get(person, 0)),
                "Top 8s": int(top_8s.get(person, 0)),
            }
        )
    if not rows:
        return None
    table = pd.DataFrame(rows).sort_values("All events", ascending=False, kind="stable")
    return v.with_names(table, "person", "Player")


def tos(v):
    table = (
        v.events.dropna(subset=["to_id"])
        .groupby("to_id")
        .agg(
            TO=("to", "first"),
            to_link=("to_link", "first"),
            Events=("players", "count"),
            First=("date", "min"),
            Latest=("date", "max"),
        )
    )
    table = table.rename(columns={"to_link": "TO link"})
    return table.sort_values("Events", ascending=False)
