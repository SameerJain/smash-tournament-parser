"""Characters. All of it comes from games where somebody reported one, and most games on start.gg don't have any."""

import numpy as np

from cards.shared import games_played


def likely_range(share, games):
    """The 95% range around a win rate (a Wilson interval), as percents. It's wide for a few games and narrow for
    many, so 3 wins in 3 games reads as the guess it is."""
    z = 1.96
    middle = share + z**2 / (2 * games)
    margin = z * np.sqrt(share * (1 - share) / games + z**2 / (4 * games**2))
    scale = 1 + z**2 / games
    low = 100 * (middle - margin) / scale
    high = 100 * (middle + margin) / scale
    return low.round(), high.round()


def sets_with_every_character(v, full_games):
    """How many sets have both characters in every game. full_games has the games that have both."""
    set_of = v.games.drop_duplicates("game").set_index("game").set
    reported = set_of[full_games].value_counts()
    played = v.sets.set_index("set")[["winner_score", "loser_score"]].sum(axis=1)
    return int((reported == played.reindex(reported.index)).sum())


def characters(v):
    """Every character's games and win rate. How many games have characters at all goes along on every row, for the
    line over the table."""
    table = v.games.groupby("character").agg(
        Games=("game", "count"),
        Players=("person", "nunique"),
        won=("won", "mean"),
    )
    table = table.sort_values("Games", ascending=False)
    won = table.pop("won")
    table["Game win %"] = (100 * won).round()
    table["Low %"], table["High %"] = likely_range(won, table.Games)
    table["Character icon"] = table.index.map(v.icon)

    reports = v.games.groupby("game").size()
    full_games = reports.index[reports == 2]
    played = games_played(v.sets)
    table["_both"] = len(full_games)
    table["_games"] = played
    table["_both_pct"] = round(100 * len(full_games) / played, 1) if played else 0
    table["_full_sets"] = sets_with_every_character(v, full_games)
    table["_sets"] = len(v.sets)
    return table.rename_axis("Character").reset_index()


def characters_by_year(v):
    """Each character's share of a year's picks."""
    date_of = v.brackets.set_index("bracket").date
    games = v.games.assign(Year=v.games.bracket.map(date_of).str[:4].astype(int))
    table = games.groupby(["Year", "character"]).agg(
        Selections=("game", "size"), Players=("person", "nunique")
    )
    table = table.rename_axis(["Year", "Character"]).reset_index()
    that_year = table.groupby("Year").Selections.transform("sum")
    table["Share %"] = (100 * table.Selections / that_year).round(1)
    return table.sort_values(["Year", "Selections"], ascending=False)
