"""Where players are from, for the map. Their city, state and country come from their start.gg profiles, and where
those are on a map comes from OpenStreetMap.

data/locations.json ties accounts to where people live, so it never leaves the computer that ran the update. The site
only ever gets a place and how many players are from it.
"""

import time

import requests

import startgg
from files import read_json, write_json
from settings import DATA, EVENTS, SITE_NAME, slugify

LOCATIONS = DATA / "locations.json"
PLACES = DATA / "places.json"


def place_names(location):
    """A hometown, then its state, then its country, as names a map can look up."""
    city = location.get("city")
    state = location.get("state")
    country = location.get("country")
    if not country:
        return []

    names = []
    if city:
        names.append(", ".join(part for part in (city, state, country) if part))
    if state:
        names.append(f"{state}, {country}")
    names.append(country)
    return names


def everyone_with_an_account():
    users = set()
    for file in EVENTS.glob("*.json"):
        for entrant in read_json(file, {})["standings"]:
            users.update(player["user"] for player in entrant["players"] if player["user"])
    return users


def pull_locations():
    """Asks about the players it hasn't asked about before, 50 at a time."""
    locations = read_json(LOCATIONS, {})
    new_players = sorted(everyone_with_an_account() - locations.keys())
    for start in range(0, len(new_players), 50):
        print(f"Locations {start + 1} of {len(new_players)}")
        locations.update(startgg.locations(new_players[start : start + 50]))
        write_json(LOCATIONS, locations)
    return locations


def look_up(place):
    """A place's latitude and longitude, or None when OpenStreetMap has never heard of it."""
    response = requests.get(
        "https://nominatim.openstreetmap.org/search",
        params={"q": place, "format": "json", "limit": 1},
        headers={"User-Agent": slugify(SITE_NAME)},
        timeout=30,
    )
    response.raise_for_status()
    found = response.json()
    if not found:
        return None
    return {"lat": float(found[0]["lat"]), "lng": float(found[0]["lon"])}


def pull_places(locations):
    """Finds each new place on the map."""
    places = read_json(PLACES, {})
    names = set()
    for location in locations.values():
        names.update(place_names(location))

    missing = sorted(names - places.keys())
    for i, name in enumerate(missing):
        if i % 50 == 0:
            print(f"Places {i + 1} of {len(missing)}")
        time.sleep(1)  # OpenStreetMap allows one request a second
        try:
            places[name] = look_up(name)
        except (requests.RequestException, ValueError):
            # usually it's asking us to slow down, so the next update looks up the rest
            print(f"  OpenStreetMap stopped answering with {len(missing) - i} places left")
            return
        write_json(PLACES, places)
