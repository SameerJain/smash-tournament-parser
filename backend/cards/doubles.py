"""Doubles. A team is its two people, so the same two are one team and a new partner makes a new one."""

from collections import Counter

import pandas as pd

from cards.shared import event_columns


def team_name(v, people):
    return " & ".join(sorted(v.t.people.name[list(people)], key=str.lower))


def doubles(v):
    """Every team's wins and set record."""
    if v.teams.empty:
        return None
    table = v.teams.groupby("team").agg(
        Wins=("place", lambda places: (places == 1).sum()),
        Events=("bracket", "nunique"),
        Latest=("date", "max"),
    )
    table["Sets won"] = v.team_sets.winner_team.value_counts()
    table["Sets lost"] = v.team_sets.loser_team.value_counts()
    table = table.fillna({"Sets won": 0, "Sets lost": 0})
    table = table.astype({"Sets won": int, "Sets lost": int})

    played = table["Sets won"] + table["Sets lost"]
    table["Set win %"] = (100 * table["Sets won"] / played.where(played > 0)).round()
    table["Team"] = [team_name(v, team) for team in table.index]
    table = table.sort_values(["Wins", "Sets won", "Events"], ascending=False)
    return table[["Team", "Wins", "Events", "Sets won", "Sets lost", "Set win %", "Latest"]]


def doubles_by_partner(v):
    """Each player's doubles wins, and who they won them with."""
    partners = {}
    for one, other in v.teams.team[v.teams.place == 1]:
        partners.setdefault(one, Counter())[other] += 1
        partners.setdefault(other, Counter())[one] += 1

    rows = []
    for person, wins in partners.items():
        won_with = [f"{v.t.people.name[partner]} ({n})" for partner, n in wins.most_common()]
        rows.append(
            {
                "person": person,
                "Wins": wins.total(),
                "Partners": len(wins),
                "Won with": ", ".join(won_with),
            }
        )
    if not rows:
        return None
    table = pd.DataFrame(rows).sort_values("Wins", ascending=False, kind="stable")
    return v.with_names(table, "person", "Player")


def doubles_results(v):
    """Every doubles bracket and who won it. Triples are here too, and winners whose partner isn't on start.gg."""
    brackets = v.brackets[~v.brackets.singles].sort_values("date", ascending=False)
    first = v.t.placings[(v.t.placings.place == 1) & v.t.placings.bracket.isin(brackets.bracket)]
    first = first.drop_duplicates(["bracket", "person"])
    winners = {bracket: team_name(v, won.person) for bracket, won in first.groupby("bracket")}

    table = brackets[["date", "name", "link", "bracket_name", "entrants"]]
    table = table.rename(columns={"bracket_name": "Bracket", "entrants": "Teams"})
    table["Winners"] = brackets.bracket.map(winners)
    return event_columns(table)
