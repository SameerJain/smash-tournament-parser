"""Finds a place on the map by its name, with OpenStreetMap. It allows one request a second."""

import requests
import settings


def look_up(place):
    """A place's latitude and longitude, or None when OpenStreetMap has never heard of it."""
    response = requests.get(
        "https://nominatim.openstreetmap.org/search",
        params={"q": place, "format": "json", "limit": 1},
        headers={"User-Agent": settings.slugify(settings.SITE_NAME)},
        timeout=30,
    )
    response.raise_for_status()
    found = response.json()
    if not found:
        return None
    return {"lat": float(found[0]["lat"]), "lng": float(found[0]["lon"])}
