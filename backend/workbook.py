"""Saves every table in one Excel workbook in data/, for looking things up and for finding the player ids that
people.toml asks for.

python backend/workbook.py
"""

import tables
from files import write_workbook
from settings import TABLES_FILE


def tournaments_sheet(t):
    sheet = t.events.groupby("tournament").agg(
        Tournament=("name", "first"),
        Link=("link", "first"),
        Date=("date", "first"),
        Area=("area", "first"),
        found_by=("found_by", "first"),
        Series=("series", "first"),
        Page=("page", "first"),
        Games=("game", ", ".join),
        Online=("online", "any"),
        Venue=("venue", "first"),
        TO=("to", "first"),
    )
    sheet = sheet.sort_values("Date", ascending=False).reset_index()
    return sheet.rename(columns={"found_by": "Found by", "tournament": "Tournament ID"})


# each sheet's columns: what they're called in the code, and in the workbook
BRACKETS = {
    "bracket": "Bracket ID",
    "name": "Tournament",
    "date": "Date",
    "game": "Game",
    "bracket_name": "Bracket",
    "entrants": "Entrants",
    "singles": "Singles",
    "main": "Main bracket",
    "online": "Online",
    "off_week": "Off week",
}
PLACINGS = {
    "bracket": "Bracket ID",
    "place": "Place",
    "seed": "Seed",
    "tag": "Tag",
    "player": "Player ID",
    "person_name": "Person",
}
SETS = {
    "bracket": "Bracket ID",
    "winner_name": "Winner",
    "winner_score": "Winner score",
    "loser_name": "Loser",
    "loser_score": "Loser score",
    "dq": "DQ",
}
GAMES = {
    "bracket": "Bracket ID",
    "set": "Set",
    "person_name": "Player",
    "character": "Character",
    "won": "Won",
}
PEOPLE = {
    "name": "Name",
    "link": "start.gg",
    "player_ids": "Player IDs",
    "aliases": "Other tags",
}


def sheet_of(table, columns):
    return table[list(columns)].rename(columns=columns)


def save(t):
    name_of = t.people.name
    placings = t.placings.assign(person_name=t.placings.person.map(name_of))
    games = t.games.assign(person_name=t.games.person.map(name_of))
    sets = t.sets.assign(
        winner_name=t.sets.winner_person.map(name_of),
        loser_name=t.sets.loser_person.map(name_of),
    )
    sheets = {
        "Tournaments": tournaments_sheet(t),
        "Brackets": sheet_of(t.brackets, BRACKETS),
        "Placings": sheet_of(placings, PLACINGS),
        "Singles sets": sheet_of(sets, SETS),
        "Games": sheet_of(games, GAMES),
        "People": sheet_of(t.people, PEOPLE),
        "Merged accounts": t.merges,
    }
    write_workbook(TABLES_FILE, sheets)
    print(f"Saved data/{TABLES_FILE.name}")


if __name__ == "__main__":
    save(tables.load())
