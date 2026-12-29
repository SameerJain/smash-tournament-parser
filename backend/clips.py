"""Finds the clips people made at the events, on the series' own Twitch channels, for the site's Clips button.

config.toml has the channels and games, under [clips]. Twitch wants a free key for this: TWITCH_CLIENT_ID and
TWITCH_CLIENT_SECRET in .env, next to the start.gg token. Without one, or when Twitch is down, the last clips stay.
"""

from datetime import date, datetime, timedelta

import pandas as pd
import requests
from files import read_json, write_json
from settings import DATA, option, secret
from tables import time_zone

CLIPS = DATA / "clips.json"
SAME_MOMENT = 60  # seconds between people clipping the same thing live
PAGES = 10  # of 100, which is as far back as Twitch goes


def from_events(clips, event_days, games):
    """The clips of these games from the day of an event or the day after, most viewed first and each moment once."""
    days = {date.fromisoformat(day) for day in event_days}
    days |= {day + timedelta(days=1) for day in days}
    kept = []
    for clip in sorted(clips, key=lambda clip: -clip["view_count"]):
        made = datetime.fromisoformat(clip["created_at"]).astimezone(time_zone())
        again = any(abs((made - other).total_seconds()) < SAME_MOMENT for other, _ in kept)
        if clip["game_id"] in games and made.date() in days and not again:
            kept.append((made, clip))
    return [{"Title": clip["title"], "Link": clip["link"], "Views": clip["view_count"]} for _, clip in kept]


def ask(address, headers=None, method="GET", **sent):
    response = requests.request(method, address, headers=headers, timeout=30, **sent)
    response.raise_for_status()
    return response.json()


def find(channels, game_names, client_id, client_secret):
    """Every clip on these channels, and Twitch's ids for the games."""
    login = {"client_id": client_id, "client_secret": client_secret, "grant_type": "client_credentials"}
    token = ask("https://id.twitch.tv/oauth2/token", method="POST", data=login)["access_token"]
    headers = {"Authorization": f"Bearer {token}", "Client-Id": client_id}

    def twitch(what, **params):
        return ask(f"https://api.twitch.tv/helix/{what}", headers, params=params)

    games = {game["id"] for game in twitch("games", name=game_names)["data"]}
    clips = []
    for user in twitch("users", login=channels)["data"]:
        after = None
        for _ in range(PAGES):
            page = twitch("clips", broadcaster_id=user["id"], first=100, after=after)
            clips += [
                {**clip, "link": f"https://www.twitch.tv/{user['login']}/clip/{clip['id']}"} for clip in page["data"]
            ]
            after = page.get("pagination", {}).get("cursor")
            if not after:
                break
    return clips, games


def update(event_days):
    channels = [name.rstrip("/").split("/")[-1].lower() for name in option("clips", "twitch", [])]
    if not channels:
        return
    client_id, client_secret = secret("TWITCH_CLIENT_ID"), secret("TWITCH_CLIENT_SECRET")
    if not (client_id and client_secret):
        print("No Twitch key in .env, so there are no new clips. GUIDE.md says how to get one")
        return
    try:
        clips, games = find(channels, option("clips", "games", []), client_id, client_secret)
    except requests.RequestException as error:
        # only what kind of error, so nothing that was sent can end up in a log
        print(f"Twitch didn't answer ({type(error).__name__}), so the last clips stay")
        return
    found = from_events(clips, event_days, games)
    if found:
        write_json(CLIPS, found)
    print(f"{len(found)} clips from the events on Twitch" if found else "No clips from the events on Twitch")


def saved():
    """The clips as a table, or None when there aren't any."""
    return pd.DataFrame(read_json(CLIPS, [])[: option("clips", "most", 32)]) if CLIPS.exists() else None
