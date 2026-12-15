"""Small things more than one card needs."""

import pandas as pd

EVENT_NAMES = {"name": "Event", "link": "Event link", "date": "Date", "players": "Players"}


def event_columns(table):
    return table.rename(columns=EVENT_NAMES)


def names_or_count(names, what):
    """Everyone tied for something by name, or just how many once there are too many to read."""
    if len(names) > 3:
        return f"{len(names)} {what} tied"
    return " / ".join(sorted(names, key=str.lower))


def most_wins(t, events):
    """Who won the most of these events, like "Ryobeat (39)", or None when nobody's win is recorded."""
    wins = events.winner.value_counts()
    if wins.empty:
        return None
    best = wins.index[wins == wins.iloc[0]]
    return f"{names_or_count(t.people.name[best], 'players')} ({wins.iloc[0]})"


def games_played(sets):
    """How many games these sets had, from their scores. A set reported without a score adds none."""
    scores = sets[["winner_score", "loser_score"]]
    return int(scores.where(scores >= 0).sum().sum())


def set_scores(sets):
    """Scores like 3–1, or nothing for a set that was reported without one."""
    scores = []
    for won, lost in zip(sets.winner_score, sets.loser_score):
        known = pd.notna(won) and pd.notna(lost)
        scores.append(f"{won:.0f}–{lost:.0f}" if known else None)
    return scores


def mains(v):
    """Each player's most played character, if they've played it at least 3 games."""
    games = v.games.groupby(["person", "character"]).size().reset_index(name="games")
    games = games[games.games >= 3].sort_values("games", ascending=False)
    return games.drop_duplicates("person").set_index("person").character


def visits(v):
    """Every time someone came to an event, with its date. Someone in two brackets there came once."""
    rows = v.attendance[["event", "person"]].drop_duplicates()
    return rows.join(v.events[["date", "series"]], on="event")


def series_link(series, t):
    """The address of a series' page here, or None when it doesn't have one."""
    for page in t.pages:
        if page["title"] == series:
            return f"#/{page['slug']}"
    return None
