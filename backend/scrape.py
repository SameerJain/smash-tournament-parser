"""Step 1: pulls tournaments from start.gg into the data folder. config.toml says which ones.

    python backend/scrape.py                    finds new tournaments and pulls their brackets
    python backend/scrape.py --only "The Den"   pulls the brackets of tournaments with "The Den" in their name again
    python backend/scrape.py --redo             pulls every bracket again
    python backend/scrape.py --fewer            for after you take a series or an area out of config.toml

It can be stopped at any time. The next run carries on from there.
"""

import argparse
import time

import places
import startgg
from files import read_json, write_json
from find import TOURNAMENTS, find_tournaments, find_upcoming
from settings import DATA, EVENTS, option


def needs_pulling(tournament, bracket_id, only=None, redo=False):
    if only:
        return only.lower() in tournament["name"].lower()
    if redo or not (EVENTS / f"{bracket_id}.json").exists():
        return True
    # a TO can still fix a new bracket's results, so those get pulled again
    days_old = (time.time() - tournament["startAt"]) / 86400
    return days_old < option("scraper", "recheck_days", 14)


def save_bracket(bracket_id, bracket):
    """Saves a bracket, unless start.gg sent nothing for one that had results before."""
    file = EVENTS / f"{bracket_id}.json"
    saved = read_json(file, {"standings": [], "sets": []})
    for part in ["standings", "sets"]:
        if saved[part] and not bracket[part]:
            print(f"  start.gg sent no {part}, so the saved ones stay")
            return
    write_json(file, bracket)


def pull_brackets(tournaments, only=None, redo=False):
    to_pull = []
    for t in tournaments:
        for event in t["events"]:
            if needs_pulling(t, event["id"], only, redo):
                to_pull.append((t["name"], event))

    for i, (tournament, event) in enumerate(to_pull, 1):
        print(f"Bracket {i} of {len(to_pull)}: {tournament}, {event['name']}")
        try:
            standings = startgg.standings(event["id"])
            sets = startgg.sets(event["id"])
        except RuntimeError as error:
            print(f"  skipped, and the next update tries it again: {error}")
            continue
        save_bracket(event["id"], {"standings": standings, "sets": sets})


def pull_character_icons():
    icons = {}
    for game_id in startgg.GAMES:
        game, game_icons = startgg.character_icons(game_id)
        icons[game] = game_icons
    write_json(DATA / "characters.json", icons)


def main(args=None):
    parser = argparse.ArgumentParser(description="Pulls tournaments from start.gg.")
    parser.add_argument("--only", metavar="NAME", help="just the tournaments with this in their name, again")
    parser.add_argument("--redo", action="store_true", help="every bracket, again")
    parser.add_argument("--fewer", action="store_true", help="it's fine if there are fewer than last time")
    args = parser.parse_args(args)

    startgg.log_in()
    EVENTS.mkdir(parents=True, exist_ok=True)
    if args.only:
        tournaments = read_json(TOURNAMENTS, [])
    else:
        tournaments = find_tournaments(args.fewer)
        find_upcoming(tournaments)

    pull_brackets(tournaments, args.only, args.redo)
    places.pull_places(places.pull_locations())
    pull_character_icons()
    print("Done")


if __name__ == "__main__":
    main()
