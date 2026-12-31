"""Every request to start.gg's API.

Needs a start.gg token: STARTGG_TOKEN=... in a .env file in the main folder, or in the environment.
start.gg allows 80 requests a minute, so ask() waits a little between them. To get something new from start.gg, add
a function here that calls ask() with a query. https://developer.start.gg/docs/intro has the fields there are.
"""

import json
import time
from datetime import datetime, timezone

import requests
from settings import ROOT, SITE_NAME, option, secret, slugify

API = "https://api.start.gg/gql/alpha"
GAMES = option("scraper", "games", [1386])
SECONDS_BETWEEN_REQUESTS = option("scraper", "seconds_between_requests", 1.1)

session = requests.Session()
session.headers["User-Agent"] = slugify(SITE_NAME)
last_request = float("-inf")


def log_in():
    token = secret("STARTGG_TOKEN")
    if not token:
        print("No token yet, so nothing was updated. Make a free one at https://start.gg/admin/profile/developer")
        print(f"Then run start.py by hand once in {ROOT} and paste it when it asks,")
        print("or put STARTGG_TOKEN=your token in a file called .env there.")
        # not an error, so Task Scheduler doesn't call it a failed run every morning
        raise SystemExit(0)
    session.headers["Authorization"] = f"Bearer {token}"


def ask(query, variables=None):
    global last_request

    for attempt in range(8):
        # monotonic, since the computer's clock can be set back, and then this would wait for hours
        wait = last_request + SECONDS_BETWEEN_REQUESTS - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        last_request = time.monotonic()

        try:
            response = session.post(API, json={"query": query, "variables": variables or {}}, timeout=30)
        except requests.RequestException:
            response = None

        # rate limited, or start.gg is having a moment. wait longer each time, up to a minute
        if response is None or response.status_code == 429 or response.status_code >= 500:
            time.sleep(min(60, 5 * 2**attempt))
            continue

        if response.status_code in (400, 401) and "authentication token" in response.text:
            raise SystemExit(
                "start.gg didn't take the token in .env. They last a year, so it may be an old one. Delete .env, and "
                "make a new token at https://start.gg/admin/profile/developer"
            )
        response.raise_for_status()
        body = response.json()
        if body.get("errors"):
            raise RuntimeError(body["errors"][0]["message"])
        return body["data"]

    raise RuntimeError("start.gg kept failing")


def ask_all_pages(query, variables, path, per_page):
    """Every item of a paged query. path is where the page is in the answer, like ['event', 'sets']."""
    items = []
    page = 1
    while True:
        try:
            data = ask(query, {**variables, "page": page, "perPage": per_page})
        except RuntimeError as error:
            # start.gg turns down a page with too much in it. start over with smaller pages
            if "complex" in str(error).lower() and per_page > 3:
                return ask_all_pages(query, variables, path, per_page // 2)
            raise

        for key in path:
            data = data.get(key) or {}
        items += data.get("nodes") or []

        total_pages = (data.get("pageInfo") or {}).get("totalPages") or 0
        if page >= total_pages:
            return items
        page += 1


# what gets saved about each tournament and its brackets (start.gg calls a bracket an event)
TOURNAMENT_FIELDS = f"""
    id name slug startAt timezone city addrState venueName venueAddress lat lng isOnline
    owner {{ id slug player {{ gamerTag }} }}
    events(filter: {{ videogameId: {GAMES} }}) {{
        id name slug numEntrants isOnline
        videogame {{ id displayName }}
        teamRosterSize {{ maxPlayers }}
    }}
"""


def _window_search(query, search, after, before):
    """One date window of a tournament search. A window start.gg still turns down for passing its 10,000-entry
    limit is searched as two halves instead."""
    try:
        return ask_all_pages(
            query, {"filter": {**search, "afterDate": after, "beforeDate": before}}, ["tournaments"], per_page=100
        )
    except RuntimeError as error:
        if "10,000th" in str(error) and before - after > 86400:
            middle = (after + before) // 2
            return _window_search(query, search, after, middle) + _window_search(query, search, middle, before)
        raise


def search_tournaments(search, when="past"):
    """Tournaments with one of our games. search is start.gg's filter, like a place or a name, and when is past or
    upcoming."""
    query = f"""
        query ($page: Int!, $perPage: Int!, $filter: TournamentPageFilter!) {{
            tournaments(query: {{ page: $page, perPage: $perPage, sortBy: "startAt asc", filter: $filter }}) {{
                pageInfo {{ totalPages }}
                nodes {{ {TOURNAMENT_FIELDS} }}
            }}
        }}"""
    search = {when: True, "videogameIds": GAMES, **search}
    if "afterDate" in search or "beforeDate" in search:
        return ask_all_pages(query, {"filter": search}, ["tournaments"], per_page=100)

    # start.gg turns down any page past its 10,000th entry, so the search runs a year at a time
    now = int(time.time())
    if when == "upcoming":
        spans = [(now - 86400, now + 2 * 365 * 86400)]
    else:
        spans = []
        year = 2010
        while True:
            start = int(datetime(year, 1, 1, tzinfo=timezone.utc).timestamp())
            end = int(datetime(year + 1, 1, 1, tzinfo=timezone.utc).timestamp())
            spans.append((start, end))
            if start > now:
                break
            year += 1

    found, seen = [], set()
    for after, before in spans:
        for tournament in _window_search(query, search, after, before):
            if tournament["id"] not in seen:
                seen.add(tournament["id"])
                found.append(tournament)
    return found


def rarest_word(name):
    """The word of a name that the fewest tournaments have. start.gg's name search takes any one word, so all of Monday
    Night SmashBall goes through 15,000 tournaments, and just SmashBall finds the same ones in 200."""
    query = """
        query ($filter: TournamentPageFilter!) {
            tournaments(query: { perPage: 1, filter: $filter }) { pageInfo { total } }
        }"""
    totals = {}
    for word in dict.fromkeys(name.split()):
        filters = {"past": True, "videogameIds": GAMES, "name": word}
        totals[word] = ask(query, {"filter": filters})["tournaments"]["pageInfo"]["total"]
    # none at all means start.gg can't search for it, like a lone # or a word in Japanese
    return min((word for word in totals if totals[word]), key=totals.get, default=name)


def tournaments_run_by(user_id, when="past"):
    """Every tournament a start.gg user is an admin of. when is past or upcoming."""
    query = f"""
        query ($id: ID!, $page: Int!, $perPage: Int!) {{
            user(id: $id) {{
                tournaments(query: {{
                    page: $page, perPage: $perPage,
                    filter: {{ {when}: true, tournamentView: "admin", videogameId: {GAMES} }}
                }}) {{
                    pageInfo {{ totalPages }}
                    nodes {{ {TOURNAMENT_FIELDS} }}
                }}
            }}
        }}"""
    return ask_all_pages(query, {"id": user_id}, ["user", "tournaments"], per_page=40)


def tournament(slug):
    query = f"query ($slug: String!) {{ tournament(slug: $slug) {{ {TOURNAMENT_FIELDS} }} }}"
    return ask(query, {"slug": slug})["tournament"]


def standings(event_id):
    """Where everyone in a bracket finished, with their seed."""
    query = """
        query ($id: ID!, $page: Int!, $perPage: Int!) {
            event(id: $id) {
                standings(query: { page: $page, perPage: $perPage }) {
                    pageInfo { totalPages }
                    nodes {
                        placement
                        entrant {
                            id initialSeedNum
                            participants { player { id gamerTag } user { slug } }
                        }
                    }
                }
            }
        }"""
    rows = ask_all_pages(query, {"id": event_id}, ["event", "standings"], per_page=64)

    result = []
    for row in rows:
        entrant = row["entrant"]
        players = []
        for person in entrant["participants"]:
            player = person["player"] or {}
            user = person["user"] or {}
            players.append(
                {
                    "id": player.get("id"),
                    "tag": player.get("gamerTag"),
                    "user": user.get("slug"),
                }
            )

        result.append(
            {
                "entrant": entrant["id"],
                "seed": entrant["initialSeedNum"],
                "place": row["placement"],
                "players": players,
            }
        )
    return result


def sets(event_id):
    """Every set played in a bracket, with the score and the characters in each game."""
    query = """
        query ($id: ID!, $page: Int!, $perPage: Int!) {
            event(id: $id) {
                sets(page: $page, perPage: $perPage, sortType: STANDARD) {
                    pageInfo { totalPages }
                    nodes {
                        winnerId round
                        slots { entrant { id } standing { stats { score { value } } } }
                        games { winnerId selections { entrant { id } character { name } } }
                    }
                }
            }
        }"""
    rows = ask_all_pages(query, {"id": event_id}, ["event", "sets"], per_page=24)

    result = []
    for row in rows:
        # byes and sets nobody played have no winner or an empty slot
        if not row["winnerId"] or not all(slot["entrant"] for slot in row["slots"]):
            continue

        scores = []
        for slot in row["slots"]:
            stats = (slot["standing"] or {}).get("stats") or {}
            scores.append((stats.get("score") or {}).get("value"))

        games = []
        for game in row["games"] or []:
            characters = {}
            for pick in game["selections"] or []:
                if pick["character"]:
                    characters[pick["entrant"]["id"]] = pick["character"]["name"]
            games.append({"winner": game["winnerId"], "chars": characters})

        result.append(
            {
                "winner": row["winnerId"],
                "round": row["round"],
                "entrants": [slot["entrant"]["id"] for slot in row["slots"]],
                "scores": scores,
                "games": games,
            }
        )
    return result


def locations(user_slugs):
    """The city, state and country on each of these start.gg profiles, in one request."""
    parts = []
    for i, slug in enumerate(user_slugs):
        parts.append(f"u{i}: user(slug: {json.dumps(slug)}) {{ location {{ city state country }} }}")
    data = ask("query { " + " ".join(parts) + " }")

    result = {}
    for i, slug in enumerate(user_slugs):
        user = data.get(f"u{i}") or {}
        result[slug] = user.get("location") or {}
    return result


def character_icons(game_id):
    """A game's name, and the link to each of its characters' icons."""
    query = """
        query ($id: ID!) {
            videogame(id: $id) { displayName characters { name images { url type } } }
        }"""
    game = ask(query, {"id": game_id})["videogame"] or {}

    icons = {}
    for character in game.get("characters") or []:
        images = character["images"] or []
        icon = next((image["url"] for image in images if image["type"] == "stockIcon"), None)
        icons[character["name"]] = icon or (images[0]["url"] if images else None)
    return game.get("displayName"), icons
