"""The full lists: every event, what's coming up, and the two the site looks things up in as someone clicks around."""

import pandas as pd

from cards.shared import event_columns, series_link

# start.gg's names for picking a random character, which isn't a matchup
NOT_CHARACTERS = ["Random", "Random Character"]


def where_and_when(events):
    """Each event's series, and the picks it belongs to. Where is Offline or Online and Weeks is On or Off here, and
    the site keeps the rows that fit the view it's showing."""
    return pd.DataFrame(
        {
            "Series": events.series,
            "Game": events.game,
            "Where": events.online.map({True: "Online", False: "Offline"}),
            "Weeks": events.off_week.map({True: "Off", False: "On"}),
        }
    )


def every_event(v):
    """Every event, newest first."""
    events = v.events.sort_values("date", ascending=False)
    table = event_columns(events[["date", "name", "link", "players", "winner"]])
    about = where_and_when(events)
    if v.page["kind"] != "series":
        table["Series"] = events.series
        table["Series link"] = [series_link(name, v.t) for name in events.series]
    if v.pick["Where"] == "Both" and v.has_both("online"):
        table["Held"] = about.Where
    if v.page["kind"] == "series" and v.pick["Weeks"] == "All" and v.has_both("off_week"):
        table["Week"] = about.Weeks
    # what else was on that day, for the site's tag menu. a page that only ever has singles doesn't need it
    kinds = v.brackets.singles.map({True: "Side bracket", False: "Doubles"}).mask(v.brackets.main, "Singles")
    if kinds.nunique() > 1:
        table["Brackets"] = kinds.groupby(v.brackets.event).agg(lambda held: ", ".join(sorted(set(held), reverse=True)))
    # how many sets each one had, for the list behind Wrapped's count
    event_of = v.brackets.set_index("bracket").event
    sets = v.sets.bracket.map(event_of).value_counts()
    table["_sets"] = sets.reindex(events.index, fill_value=0)
    # hidden columns the month and weekday cards use to filter this list when a bar is clicked
    dates = pd.to_datetime(events.date)
    table["_month"] = dates.dt.strftime("%b").to_numpy()
    table["_weekday"] = dates.dt.strftime("%a").to_numpy()
    return v.with_names(table, "winner", "Winner")


def next_event(t, events):
    """This page's tournaments still to come, soonest first. The site leaves out the ones that have started since."""
    if t.upcoming.empty:
        return None
    return t.upcoming[t.upcoming._page.isin(events.page)].drop(columns="_page")


def event_players(t, events):
    """Who was at each event, and where they placed if they were in its main bracket."""
    rows = t.attendance[t.attendance.event.isin(events.index)]
    event_of = {bracket: event for event, bracket in events.main.dropna().items()}
    placings = t.placings[t.placings.bracket.isin(event_of)]
    placings = placings.drop_duplicates(["bracket", "person"])
    placings = placings.assign(event=placings.bracket.map(event_of))
    rows = rows.merge(placings[["event", "person", "place"]], on=["event", "person"], how="left")

    table = rows.join(event_columns(events[["name", "link", "date"]]), on="event")
    table = table.join(where_and_when(events), on="event")
    table["Player"] = table.person.map(t.people.name)
    table["Player link"] = table.person.map(t.people.link)
    # two people can share a tag, so the site tells them apart by this
    table = table.rename(columns={"place": "Place", "person": "_person"})
    return table.drop(columns="event")


def character_games(t, events):
    """Every game where both players said who they played."""
    event_of = t.brackets[t.brackets.event.isin(events.index)].set_index("bracket").event
    games = t.games[t.games.bracket.isin(event_of.index) & ~t.games.character.isin(NOT_CHARACTERS)]
    winners = games[games.won].drop_duplicates("game").set_index("game")
    losers = games[~games.won].drop_duplicates("game").set_index("game")
    both = winners[["bracket", "character"]].join(losers.character.rename("lost"), how="inner")

    table = both.assign(event=both.bracket.map(event_of)).join(where_and_when(events), on="event")
    table = table.rename(columns={"character": "Winner character", "lost": "Loser character"})
    return table.drop(columns=["event", "bracket"])
