"""Makes up two years of results, to see the site before there's a start.gg token. start.py --example runs it.

They're saved the way start.gg's answers are, so everything after the pull works on them like on real ones. Every
player, series and result is invented.
"""

import random
import time

from files import write_json
from settings import CONFIG, DATA, EVENTS

ABOUT = "Every player and result here is made up, to show what the site looks like."

DAY = 86400
ICONS = "https://images.start.gg/images/character/"
CHARACTERS = {
    "Ultimate": {
        "Fox": "1286/image-14f14c0145535ab65ae8c2bdd9196b3d.png",
        "Cloud": "1275/image-354129bab0aa613d617cbb3ff095a70a.png",
        "Mario": "1302/image-36bc4aedc5311b7c7923ef148af31e79.png",
        "Kirby": "1295/image-58aeb3c055e3bfa9bdb357e6338c3b3d.png",
        "Pikachu": "1319/image-3cd77b7121324b75767766159c93e7c5.png",
        "Joker": "1453/image-b284052b845b6584f82c5c6d7dd71c55.png",
        "Sonic": "1332/image-320255f78b2f9448b838495068eddc50.png",
        "Ness": "1313/image-3870ed5a1c84b3979055a5c5014eb3cb.png",
        "Yoshi": "1338/image-86e5d2590efcb0d85b3337b456642eaa.png",
        "Roy": "1326/image-48f829e07a9c6b6ab3490116006cf71e.png",
        "Link": "1296/image-6ea5f502c7b6d0dc9483b0bcba895fda.png",
    },
    "Melee": {
        "Fox": "6/image-55b92279973dc72a6e2ae99b2e22a21c.png",
        "Falco": "5/image-325f30eee6631a6989a345e98da764e2.png",
        "Marth": "14/image-8c91c208bb2d4215c1428a7254454cff.png",
        "Sheik": "23/image-696cf22872b76795f6350dcde8494a70.png",
        "Jigglypuff": "9/image-d985265ef0d8fc9d1c8952132dd99a29.png",
        "Captain Falcon": "2/image-b3c33a1a600b53fd7d0750d38f37e665.png",
        "Peach": "18/image-d2f96f79292d23ede1d456607ca33384.png",
    },
}
GAME_IDS = {"Ultimate": 1386, "Melee": 1}

# each series' name, its games, days between them, how many so far, about how many players, and
# how many days before Friday it runs
SERIES = [
    ("Friday Night Smash", ["Ultimate", "Melee"], 7, 104, 24, 0),
    ("The Den", ["Ultimate"], 14, 40, 16, 2),
    ("Lakeside Smash", ["Ultimate", "Melee"], 28, 22, 36, 6),
]
TOWNS = {
    "Springfield": (39.799, -89.644, 26),
    "Decatur": (39.8403, -88.9548, 14),
    "Champaign": (40.1164, -88.2434, 12),
    "Peoria": (40.6936, -89.589, 10),
    "Bloomington": (40.4842, -88.9937, 8),
}
TAGS = """
Mothwing Biscuit Kettle Orbit Tanuki Pepperjack Zigzag Lantern Quill Marble Dizzy Comet Turnip Velcro Static Juniper
Waffle Rook Saffron Pogo Thimble Nimbus Gizmo Clover Radish Echo Bramble Walnut Sprocket Domino Mango Cobalt Fennel
Hopper Jigsaw Pretzel Tundra Vesper Noodle Acorn Basil Cricket Doodle Ember Flint Gumbo Hazel Iris Jasper Kelp Lotus
Maple Nacho Otter Pickle Quartz Raven Sorbet Tofu Umber Violet Wasabi Yonder Zephyr Anvil Bongo Cactus Driftwood Eel
""".split()  # noqa: SIM905


def make():
    CONFIG["site"]["description"] = ABOUT
    # the same results every time
    pick = random.Random(7)
    towns = [town for town, (_, _, people) in TOWNS.items() for _ in range(people)]
    players = []
    for number, tag in enumerate(TAGS, 1):
        player = {"id": number, "tag": tag, "user": f"user/example-{number}", "skill": pick.gauss(0, 1)}
        player["mains"] = {game: pick.sample(list(icons), 2) for game, icons in CHARACTERS.items()}
        # most have been there from the start, and the rest turn up over the two years
        player["first"] = max(0, pick.uniform(-1.2, 0.95))
        players.append(player)

    tournaments = []
    EVENTS.mkdir(parents=True, exist_ok=True)
    days = int(time.time() // DAY)
    friday = (days - (days - 1) % 7) * DAY  # the last one. day 1 of 1970 was a Friday
    for name, games, gap, count, crowd, before in SERIES:
        for number in range(1, count + 1):
            tournament = new_tournament(name, number, friday - ((count - number) * gap + before) * DAY)
            for game in games:
                here = [p for p in players if p["first"] <= number / count]
                size = crowd * pick.uniform(0.6, 1.2) * (0.7 + 0.4 * number / count) / (1 if game == "Ultimate" else 2)
                here = pick.sample(here, min(len(here), max(6, round(size))))
                bracket = play(pick, here, game)
                tournament["events"].append(new_event(tournament, game, len(here)))
                write_json(EVENTS / f"{tournament['events'][-1]['id']}.json", bracket)
            tournaments.append(tournament)

    soon = new_tournament("Friday Night Smash", 105, friday + 7 * DAY)
    soon["events"] = [new_event(soon, game, 12) for game in GAME_IDS]
    write_json(DATA / "tournaments.json", sorted(tournaments, key=lambda t: t["startAt"]))
    write_json(DATA / "upcoming.json", [soon])
    homes = {p["user"]: {"city": town, "state": "IL", "country": "United States"} for p, town in zip(players, towns)}
    write_json(DATA / "locations.json", homes)
    write_json(
        DATA / "places.json",
        {f"{town}, IL, United States": {"lat": lat, "lng": lng} for town, (lat, lng, _) in TOWNS.items()},
    )
    links = {game: {name: ICONS + file for name, file in icons.items()} for game, icons in CHARACTERS.items()}
    write_json(DATA / "characters.json", links)


def new_tournament(series, number, day):
    return {
        "id": 1000 * (1 + [name for name, *_ in SERIES].index(series)) + number,
        "name": f"{series} #{number}",
        "slug": f"tournament/example-{series.lower().replace(' ', '-')}-{number}",
        "startAt": int(day + 23 * 3600),
        "timezone": "America/Chicago",
        "city": "Springfield",
        "addrState": "IL",
        "venueName": "Example Hall",
        "venueAddress": "1 Example St, Springfield, IL",
        "lat": 39.799,
        "lng": -89.644,
        "isOnline": False,
        "owner": {"id": 1, "slug": "user/example-1", "player": {"gamerTag": TAGS[0]}},
        "events": [],
        "found_by": "series",
        "area": None,
    }


def new_event(tournament, game, entrants):
    return {
        "id": tournament["id"] * 10 + list(GAME_IDS).index(game),
        "name": f"{game} Singles",
        "slug": f"{tournament['slug']}/event/{game.lower()}-singles",
        "numEntrants": entrants,
        "isOnline": False,
        "videogame": {"id": GAME_IDS[game], "displayName": game},
        "teamRosterSize": None,
    }


def play(pick, players, game):
    """A double elimination bracket's standings and sets."""
    seeds = sorted(players, key=lambda p: p["skill"], reverse=True)
    sets, places = [], {}
    winners, losers = seeds, []
    number = 0
    while len(winners) + len(losers) > 1:
        number += 1
        if len(winners) == len(losers) == 1:
            champion, second = play_set(pick, winners[0], losers[0], game, number, sets)
            places[second["id"]] = 2
            winners, losers = [champion], []
            break
        winners, dropped = play_round(pick, winners, game, number, sets)
        losers, out = play_round(pick, losers + dropped, game, -number, sets)
        for player in out:
            places[player["id"]] = len(winners) + len(losers) + 1
    places[winners[0]["id"]] = 1

    standings = [
        {
            "entrant": p["id"],
            "seed": seed,
            "place": places[p["id"]],
            "players": [{key: p[key] for key in ("id", "tag", "user")}],
        }
        for seed, p in enumerate(seeds, 1)
    ]
    return {"standings": sorted(standings, key=lambda s: s["place"]), "sets": sets}


def play_round(pick, players, game, number, sets):
    """Best against worst, and with an odd number of them the best one sits out. Returns who won and who lost."""
    players = sorted(players, key=lambda p: p["skill"], reverse=True)
    won, lost = players[: len(players) % 2], []
    players = players[len(players) % 2 :]
    for a, b in zip(players[: len(players) // 2], reversed(players)):
        winner, loser = play_set(pick, a, b, game, number, sets)
        won.append(winner)
        lost.append(loser)
    return won, lost


def play_set(pick, a, b, game, number, sets):
    # someone a whole step better takes about two games in three
    chance = 1 / (1 + 2 ** (b["skill"] - a["skill"]))
    chars = {str(p["id"]): p["mains"][game][pick.random() < 0.2] for p in (a, b)}
    score = {a["id"]: 0, b["id"]: 0}
    games = []
    while max(score.values()) < 3:
        winner = a if pick.random() < chance else b
        score[winner["id"]] += 1
        games.append({"winner": winner["id"], "chars": chars})
    sets.append(
        {
            "winner": winner["id"],
            "round": number,
            "entrants": [a["id"], b["id"]],
            "scores": list(score.values()),
            "games": games,
        }
    )
    return winner, b if winner is a else a
