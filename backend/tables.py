"""Step 2: turns what start.gg sent into tables. Everything on the site is counted from these.

    brackets     every bracket, with its tournament's name, date and venue
    events       one game at one tournament. its main bracket says who won
    attendance   who came to each event, each person once
    placings     where everyone finished in every bracket
    sets         every set in a real singles bracket, and games has the characters in them
    teams        every doubles team, and team_sets has their sets
    people       who's who, after putting accounts together

load() makes them all. To look at them yourself, python backend/workbook.py saves them as one Excel file.
"""

from collections import Counter
from datetime import datetime
from functools import cache
from types import SimpleNamespace
from zoneinfo import ZoneInfo, available_timezones

import pandas as pd

from files import read_json
from pages import MISC, make_pages
from people import find_people
from ratings import pregame_chances
from series import has_words, number_events, series_key, series_name
from settings import DATA, EVENTS, option


# start.gg's names for some games, and what people call them. PM and Project+ are one game here
GAME_NAMES = {
    "Super Smash Bros.": "Smash 64",
    "PM": "P+/PM",
    "Project+": "P+/PM",
}

MAIN_WORDS = has_words(option("brackets", "main", ["singles"]))
SIDE_WORDS = has_words(option("brackets", "side", ["redemption", "amateur", "ladder"]))
ODD_RULES = has_words(option("brackets", "odd_rules", ["squad strike", "random", "magic hat"]))
OFF_WEEK = has_words(option("brackets", "off_week", ["off week"]))


@cache
def time_zone():
    """The time zone of the site's dates: the one in config.toml, or the one most of the tournaments are in."""
    chosen = option("site", "time_zone", "")
    if not chosen:
        zones = Counter(t.get("timezone") for t in read_json(DATA / "tournaments.json", []))
        known = [zone for zone, _ in zones.most_common() if zone in available_timezones()]
        chosen = known[0] if known else "America/New_York"
    return ZoneInfo(chosen)


def game_name(name):
    return GAME_NAMES.get(name, name)


def start_gg(slug):
    return f"https://www.start.gg/{slug}" if slug else None


# ---- flattening what start.gg sent


def venue_of(t):
    """A tournament's venue, or the start of its address when the TO left the name out."""
    return t.get("venueName") or (t.get("venueAddress") or "").split(",")[0] or None


def bracket_row(t, event, saved):
    """One bracket's row, from its tournament, its event on start.gg and its saved results."""
    owner = t["owner"] or {}
    team_size = (event.get("teamRosterSize") or {}).get("maxPlayers") or 1
    one_each = all(len(entrant["players"]) == 1 for entrant in saved["standings"])
    online = t["isOnline"] if event["isOnline"] is None else event["isOnline"]
    return {
        "bracket": event["id"],
        "tournament": t["id"],
        "name": t["name"],
        "link": start_gg(t["slug"]),
        "date": datetime.fromtimestamp(t["startAt"], time_zone()).date().isoformat(),
        "found_by": t["found_by"],
        "area": t.get("area"),
        "game": game_name(event["videogame"]["displayName"]),
        "bracket_name": event["name"],
        "entrants": event["numEntrants"],
        "singles": team_size == 1 and one_each,
        "online": bool(online),
        "off_week": bool(OFF_WEEK.search(t["name"])),
        "venue": venue_of(t),
        "address": t.get("venueAddress"),
        "lat": t.get("lat"),
        "lng": t.get("lng"),
        "to_id": owner.get("id"),
        "to": (owner.get("player") or {}).get("gamerTag") or owner.get("slug"),
        "to_link": start_gg(owner.get("slug")),
    }


def placing_rows(row, saved):
    """Everyone's place in one bracket. A player start.gg has no id for is left out."""
    rows = []
    for entrant in saved["standings"]:
        for player in entrant["players"]:
            if not player["id"]:
                continue
            placing = {
                "bracket": row["bracket"],
                "entrant": str(entrant["entrant"]),
                "seed": entrant["seed"],
                "place": entrant["place"],
                "player": str(player["id"]),
                "tag": player["tag"],
                "user": player["user"],
                "date": row["date"],
            }
            rows.append(placing)
    return rows


def set_and_game_rows(bracket, saved):
    """One bracket's sets, and the characters in each of their games."""
    sets = []
    games = []
    for n, played in enumerate(saved["sets"]):
        if len(played["entrants"]) != 2:  # a free-for-all
            continue
        winner, loser = played["entrants"]
        winner_score, loser_score = played["scores"]
        if str(played["winner"]) != str(winner):
            winner, loser = loser, winner
            winner_score, loser_score = loser_score, winner_score

        set_id = f"{bracket}-{n}"
        one_set = {
            "bracket": bracket,
            "set": set_id,
            "winner": str(winner),
            "loser": str(loser),
            "winner_score": winner_score,
            "loser_score": loser_score,
            "dq": -1 in played["scores"],  # start.gg's score for a DQ
        }
        sets.append(one_set)

        for g, game in enumerate(played["games"]):
            for entrant, character in game["chars"].items():
                pick = {
                    "bracket": bracket,
                    "set": set_id,
                    "game": f"{set_id}-{g}",
                    "entrant": str(entrant),
                    "character": character,
                    "won": str(game["winner"]) == str(entrant),
                }
                games.append(pick)
    return sets, games


PLACING_COLUMNS = ["bracket", "entrant", "seed", "place", "player", "tag", "user", "date"]
SET_COLUMNS = ["bracket", "set", "winner", "loser", "winner_score", "loser_score", "dq"]
GAME_COLUMNS = ["bracket", "set", "game", "entrant", "character", "won"]


def read_brackets(tournaments):
    """Every saved bracket, as four tables: brackets, placings, sets and games."""
    brackets = []
    placings = []
    sets = []
    games = []
    for t in tournaments:
        for event in t["events"]:
            saved = read_json(EVENTS / f"{event['id']}.json", {"standings": [], "sets": []})
            row = bracket_row(t, event, saved)
            brackets.append(row)
            placings += placing_rows(row, saved)
            its_sets, its_games = set_and_game_rows(event["id"], saved)
            sets += its_sets
            games += its_games
    return (
        pd.DataFrame(brackets),
        pd.DataFrame(placings, columns=PLACING_COLUMNS),
        pd.DataFrame(sets, columns=SET_COLUMNS),
        pd.DataFrame(games, columns=GAME_COLUMNS),
    )


# ---- singles and doubles


def add_players(table, placings, side, name):
    """Adds who was on one side of a set or a game, as a person and a seed. Only right for singles, where an entrant
    is one person."""
    seats = placings.drop_duplicates(["bracket", "entrant"]).set_index(["bracket", "entrant"])
    seats = seats[["person", "seed"]].rename(columns={"person": f"{name}person", "seed": f"{name}seed"})
    return table.join(seats, on=["bracket", side]).dropna(subset=[f"{name}person"])


def doubles_teams(placings, doubles_brackets):
    """Each doubles entry with its team: its two people's ids, lowest first, so a team is the same one however it
    signed up. An entry with a partner start.gg doesn't know, or with more than two people, is left out."""
    entries = placings[placings.bracket.isin(doubles_brackets)]
    entries = entries.drop_duplicates(["bracket", "entrant", "person"]).sort_values("person")
    teams = entries.groupby(["bracket", "entrant"], as_index=False).agg(
        team=("person", tuple), place=("place", "first"), date=("date", "first")
    )
    return teams[teams.team.map(len) == 2].reset_index(drop=True)


def doubles_sets(sets, teams):
    """The sets between two of those teams, without DQs."""
    team_of = teams.set_index(["bracket", "entrant"]).team
    table = sets[~sets.dq].copy()
    for side in ["winner", "loser"]:
        table = table.join(team_of.rename(f"{side}_team"), on=["bracket", side])
    return table.dropna(subset=["winner_team", "loser_team"])


def add_chances(sets, brackets):
    """Adds each winner's chance beforehand."""
    rated = sets[~sets.dq].merge(brackets[["bracket", "game", "date"]], on="bracket")
    return sets.join(pregame_chances(rated.set_index("set")), on="set")


# ---- events


def called_singles(bracket_name):
    return bool(MAIN_WORDS.search(bracket_name)) and not SIDE_WORDS.search(bracket_name)


def mark_main_brackets(brackets):
    """Picks each event's main bracket: the biggest one called singles. Side events like squad strike are one player
    each too, but never called that. An event without one uses its biggest singles bracket."""
    brackets["event"] = brackets.tournament.astype(str) + "-" + brackets.game
    brackets["called_singles"] = brackets.bracket_name.map(called_singles)
    best_first = brackets[brackets.singles].sort_values(["called_singles", "entrants"], ascending=False, kind="stable")
    main = best_first.drop_duplicates("event")
    brackets["main"] = brackets.bracket.isin(main.bracket)


def real_singles(brackets):
    """The brackets whose sets and characters count: each main one, and any other called singles. A side bracket, or
    one with odd rules, only counts toward who came."""
    odd = brackets.bracket_name.map(lambda name: bool(ODD_RULES.search(name)))
    return brackets.bracket[(brackets.main | brackets.called_singles) & ~odd]


def who_came(signed_up, sets, team_sets, placings, brackets):
    """signed_up without the no-shows, who have nothing but DQs that day. Someone with no sets saved at all stays, and
    so does anyone in a top 8."""
    singles = [sets[["bracket", f"{side}_person", "dq"]] for side in ["winner", "loser"]]
    doubles = [team_sets[["bracket", f"{side}_team", "dq"]].explode(f"{side}_team") for side in ["winner", "loser"]]
    top_8 = placings.loc[placings.place <= 8, ["bracket", "person"]].assign(dq=False)
    played = pd.concat([part.set_axis(["bracket", "person", "dq"], axis=1) for part in [*singles, *doubles, top_8]])

    date_of = brackets.set_index("bracket").date
    only_dqs = played.groupby(["person", played.bracket.map(date_of)]).dq.all()
    day_of = brackets.drop_duplicates("event").set_index("event").date
    days = pd.MultiIndex.from_arrays([signed_up.person, signed_up.event.map(day_of)])
    return signed_up[~days.isin(only_dqs.index[only_dqs])]


EVENT_COLUMNS = ["tournament", "name", "link", "date", "found_by", "area", "game", "off_week"]
EVENT_COLUMNS += ["series", "venue", "address", "lat", "lng", "to_id", "to", "to_link", "online"]


def make_events(brackets, signed_up, winners):
    """One row for each game at each tournament."""
    events = brackets.drop_duplicates("event").set_index("event")[EVENT_COLUMNS].copy()
    main = brackets[brackets.main].set_index("event")
    events["main"] = main.bracket
    events["winner"] = events.main.map(winners)
    # a tournament can be in person with one online bracket, so an event goes by its main bracket
    online = main.online.reindex(events.index)
    events["online"] = online.where(online.notna(), events.online).astype(bool)

    # a bracket that hasn't been pulled yet has no players to count, so its number of entrants stands in
    players = signed_up.groupby("event").size().reindex(events.index)
    entrants = brackets.groupby("event").entrants.max()
    events["players"] = players.fillna(entrants).astype(int)
    return events


def read_upcoming(tournaments, page_of):
    """The tournaments still to come, with the page each one goes on. page_of has the page for each series_key."""
    rows = []
    for t in tournaments:
        starts = datetime.fromtimestamp(t["startAt"], time_zone())
        # midnight is what start.gg saves when a TO hasn't picked a time yet
        has_time = (starts.hour, starts.minute) != (0, 0)
        games = {game_name(event["videogame"]["displayName"]) for event in t["events"]}
        row = {
            "Event": t["name"],
            "Event link": start_gg(t["slug"]),
            "Date": f"{starts:%A, %B} {starts.day}, {starts.year}",
            "Time": f"{starts:%I:%M %p %Z}".lstrip("0") if has_time else None,
            "Games": ", ".join(sorted(games)),
            "Venue": "Online" if t["isOnline"] else venue_of(t),
            "Address": None if t["isOnline"] else t.get("venueAddress"),
            "_starts": t["startAt"],
            "_page": page_of.get(series_key(series_name(t["name"])), MISC),
        }
        rows.append(row)
    return pd.DataFrame(rows)


def read_icons():
    """Each game's character icons. PM and Project+ are one game here, so theirs go together."""
    icons = {}
    for name, characters in read_json(DATA / "characters.json", {}).items():
        icons.setdefault(game_name(name), {}).update(characters)
    return icons


def load():
    tournaments = read_json(DATA / "tournaments.json", [])
    if not tournaments:
        raise SystemExit(
            "No tournaments. Check the name is spelled the way it is on start.gg, and that its game is in config.toml's "
            "games. If you haven't pulled any yet, run python backend/update.py first."
        )
    brackets, placings, sets, games = read_brackets(tournaments)

    # who's who
    person_of, people, merges = find_people(placings.to_dict("records"))
    placings["person"] = placings.player.map(person_of)

    # what was played. in doubles an entrant is two people, so doubles goes by team instead
    singles = brackets.bracket[brackets.singles]
    doubles = brackets.bracket[~brackets.singles]
    teams = doubles_teams(placings, doubles)
    team_sets = doubles_sets(sets, teams)
    sets = sets[sets.bracket.isin(singles)]
    sets = add_players(sets, placings, "winner", "winner_")
    sets = add_players(sets, placings, "loser", "loser_")
    games = add_players(games[games.bracket.isin(singles)], placings, "entrant", "")

    # who was there, and who won
    mark_main_brackets(brackets)
    brackets["series"] = brackets.name.map(series_name)
    event_of = brackets.set_index("bracket").event
    signed_up = placings.assign(event=placings.bracket.map(event_of))
    signed_up = signed_up[["event", "person"]].drop_duplicates()
    attendance = who_came(signed_up, sets, team_sets, placings, brackets)
    first_places = placings[placings.place == 1].drop_duplicates("bracket")
    winners = first_places.set_index("bracket").person
    events = make_events(brackets, signed_up, winners)

    # from here on, a side bracket's sets don't count
    counted = real_singles(brackets)
    sets = add_chances(sets[sets.bracket.isin(counted)], brackets)
    games = games[games.bracket.isin(counted)]

    # which page each event goes on. make_pages settles what each series is called, so the numbers wait for it
    pages = make_pages(events)
    events["number"], events["run"] = number_events(events)
    events["page"] = MISC
    for page in pages:
        if page["kind"] == "series":
            events.loc[page["events"].index, "page"] = page["title"]
    for page in pages:
        page["events"] = events.loc[page["events"].index]

    page_of = dict(zip(events.series.map(series_key), events.page))
    upcoming = read_upcoming(read_json(DATA / "upcoming.json", []), page_of)

    return SimpleNamespace(
        brackets=brackets,
        placings=placings,
        sets=sets,
        teams=teams,
        team_sets=team_sets,
        games=games,
        events=events,
        attendance=attendance,
        winners=winners,
        people=pd.DataFrame(people).set_index("person"),
        merges=pd.DataFrame(merges),
        pages=pages,
        upcoming=upcoming,
        locations=read_json(DATA / "locations.json", {}),
        places=read_json(DATA / "places.json", {}),
        icons=read_icons(),
    )
