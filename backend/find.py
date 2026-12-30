"""Finds the tournaments config.toml asks for, past and upcoming.

Each one is saved with how it was found ("found_by"):
    area     it's in one of the areas
    TO       it's online, and run by a TO who runs tournaments in one of the areas
    series   its name has one of the names under [scraper] in it
    added    its link is under [scraper]
"""

import re
import time
from collections import Counter
from datetime import datetime, timezone

import startgg
from files import read_json, write_json
from progress import track
from settings import AREAS, DATA, option

TOURNAMENTS = DATA / "tournaments.json"
UPCOMING = DATA / "upcoming.json"


def only_its_series(area, tournaments):
    """An area with a list of series keeps just those. One without keeps everything."""
    names = [name.lower() for name in area.get("series", [])]
    if not names:
        return tournaments
    return [t for t in tournaments if any(name in t["name"].lower() for name in names)]


def in_area(area, when="past"):
    print(f"Searching {area['radius']} around {area['name']}")
    circle = {"distanceFrom": area["center"], "distance": area["radius"]}
    return only_its_series(area, startgg.search_tournaments({"location": circle}, when))


def online_from_local_tos(tournaments, when="past"):
    """The online tournaments of everyone who ran enough of these ones."""
    online = []
    ran = Counter(str(t["owner"]["id"]) for t in tournaments if t["owner"])
    tags = {str(t["owner"]["id"]): (t["owner"].get("player") or {}).get("gamerTag") for t in tournaments if t["owner"]}
    tos = [to for to, count in ran.items() if count >= option("scraper", "local_to", 3)]
    for to in track(tos, "Online tournaments by local TOs", lambda to: tags[to] or to):
        for t in startgg.tournaments_run_by(to, when):
            # this search also has tournaments they only helped with
            their_own = str((t["owner"] or {}).get("id")) == to
            if their_own and (t["isOnline"] or not t["city"]):
                online.append(t)
    return online


def with_name(name, when="past"):
    print(f"Searching for {name}, which takes a minute")
    # one word finds more than this name, so this keeps only real matches
    found = startgg.search_tournaments({"name": startgg.rarest_word(name)}, when)
    return [t for t in found if name.lower() in t["name"].lower()]


def slug_in(link):
    """The tournament/the-den-12 part of any start.gg link to a tournament."""
    found = re.search(r"tournament/([^/?#]+)", link)
    return f"tournament/{found[1] if found else link}"


def skipped(tournament):
    return tournament["slug"] in [slug_in(link) for link in option("scraper", "skip", [])]


def has_real_date(tournament):
    # start.gg is newer than 2010, but a few tournaments are dated 1970 or the year 0
    return (tournament["startAt"] or 0) > datetime(2010, 1, 1, tzinfo=timezone.utc).timestamp()


def search():
    """Every tournament config.toml asks for, by its id."""
    found = {}

    def add(tournaments, found_by, area=None):
        for t in tournaments:
            # where two areas overlap, the first one in config.toml gets it
            if t["id"] not in found and has_real_date(t) and not skipped(t):
                found[t["id"]] = {**t, "found_by": found_by, "area": area}

    for area in AREAS:
        nearby = in_area(area)
        online = only_its_series(area, online_from_local_tos(nearby))
        add(nearby, "area", area["name"])
        add(online, "TO", area["name"])

    for name in option("scraper", "series", []):
        add(with_name(name), "series")

    for link in option("scraper", "add", []):
        tournament = startgg.tournament(slug_in(link))
        if tournament:
            add([tournament], "added")
        else:
            print(f"start.gg has no tournament at {link}")
    return found


def find_tournaments(allow_fewer=False):
    """Looks everything up again, saves the list and returns it.

    On a bad day start.gg can answer with half of what it has. A list that shrank a lot is taken for one of those, and
    the last one is kept, unless allow_fewer says it's on purpose.
    """
    fewest = option("scraper", "fewest_entrants", 2)
    tournaments = []
    for t in sorted(search().values(), key=lambda t: t["startAt"]):
        t["events"] = [e for e in t["events"] if (e["numEntrants"] or 0) >= fewest]
        if t["events"]:
            tournaments.append(t)

    last_time = read_json(TOURNAMENTS, [])
    if len(tournaments) < 0.9 * len(last_time) and not allow_fewer:
        print(
            f"Only found {len(tournaments)} tournaments, and last time it was {len(last_time)}, so last time's list "
            "stays. If you asked for fewer on purpose, run this again with --fewer"
        )
        return last_time

    write_json(TOURNAMENTS, tournaments)
    new = len({t["id"] for t in tournaments} - {t["id"] for t in last_time})
    print(f"{len(tournaments)} tournaments, {new} of them new")
    return tournaments


def find_upcoming(past):
    """Saves the tournaments still to come, for the Next event card. past is every tournament found so far.

    Anyone can make a tournament with any name at any venue, and this card is at the top of the page. So only a TO who
    has run something here before counts, and a new TO's first event gets no card.
    """
    print("Looking for upcoming tournaments")
    coming = []
    for area in AREAS:
        ran_here = [t for t in past if t["area"] == area["name"]]
        coming += in_area(area, "upcoming")
        coming += only_its_series(area, online_from_local_tos(ran_here, "upcoming"))
    for name in option("scraper", "series", []):
        coming += with_name(name, "upcoming")

    known_tos = {t["owner"]["id"] for t in past if t["owner"]}
    last_day = time.time() + option("cards", "next_event_days", 180) * 86400
    upcoming = {}
    for t in coming:
        known = t["owner"] and t["owner"]["id"] in known_tos
        # one with none of our games up yet waits for the next update
        if known and t["events"] and t["startAt"] < last_day and not skipped(t):
            upcoming[t["id"]] = t

    soonest_first = sorted(upcoming.values(), key=lambda t: t["startAt"])
    write_json(UPCOMING, soonest_first)
    print(f"{len(soonest_first)} coming up")
