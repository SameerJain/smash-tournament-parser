"""Where players are from, and where events are held."""

from collections import Counter

import pandas as pd

from cards.shared import names_or_count
from places import place_names
from settings import option


def group_by_place(hometowns, fewest):
    """Counts players by place. A hometown is a town, its state and its country, and a player counts at the smallest
    of those with enough players in it. A country counts even with one."""
    level = [0] * len(hometowns)
    for _ in range(2):  # town to state, then state to country
        counts = Counter(names[i] for names, i in zip(hometowns, level))
        for n, names in enumerate(hometowns):
            too_few = counts[names[level[n]]] < fewest
            if too_few and level[n] < len(names) - 1:
                level[n] += 1
    return Counter(names[i] for names, i in zip(hometowns, level))


def people_map(v):
    """How many players are from each place, from their start.gg profiles."""
    accounts = v.t.people.user.reindex(v.attendance.person.unique()).dropna()
    hometowns = [place_names(v.t.locations.get(account) or {}) for account in accounts]
    hometowns = [names for names in hometowns if names]
    counts = group_by_place(hometowns, option("cards", "fewest_on_map", 3))

    # "Buffalo, New York, United States" is a town, and has its state after the first comma
    states_with_a_town = {place.split(", ", 1)[1] for place in counts if place.count(", ") == 2}
    us_states = {names[-2] for names in hometowns if len(names) > 1 and names[-1] == "United States"}
    countries = {names[-1] for names in hometowns}

    rows = []
    for place, players in counts.most_common():
        spot = v.t.places.get(place)
        if not spot:
            continue
        label = place.replace(", United States", "")
        rows.append(
            {
                "Place": f"Rest of {label}" if place in states_with_a_town else label,
                "Players": players,
                "_lat": spot["lat"],
                "_lng": spot["lng"],
                "_town": place.count(", ") == 2,
                "_states": len(us_states),
                "_countries": len(countries),
            }
        )
    return pd.DataFrame(rows)


def venues(v):
    """Every venue, with its events. TOs type the same one in different capitals, so those go together."""
    events = v.events[~v.events.online & v.events.lat.notna() & v.events.venue.notna()]
    table = events.groupby(events.venue.str.strip().str.lower()).agg(
        Venue=("venue", "first"),
        Address=("address", "first"),
        Events=("players", "count"),
        Average=("players", "mean"),
        First=("date", "min"),
        Latest=("date", "max"),
        _lat=("lat", "mean"),
        _lng=("lng", "mean"),
    )
    table["Average"] = table.Average.round(1)
    return table.sort_values("Events", ascending=False)


def usual_venues(v):
    """The venue used most each year. Online events count as one place, called Online."""
    venue = v.events.venue.str.strip().mask(v.events.online, "Online")
    events = v.events.assign(venue=venue).dropna(subset=["venue"])
    events["place"] = events.venue.str.lower()
    name_of = events.groupby("place").venue.first()
    if len(name_of) < 2:
        return None  # one venue every year isn't worth a table

    rows = []
    for year, held in events.groupby(events.date.str[:4]):
        counts = held.place.value_counts()
        most = counts.iloc[0]
        usual = name_of[counts.index[counts == most]]
        rows.append(
            {
                "Year": int(year),
                "Events": len(held),
                "Usual venue": names_or_count(usual, "venues"),
                "Events there": most,
                "Average": round(held.players.mean(), 1),
            }
        )
    return pd.DataFrame(rows[::-1])
