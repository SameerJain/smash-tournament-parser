"""Decides which pages the site has: one for each series, the Compare series page, and one for the one-offs.

A page is a dict with its title, its slug (its name in addresses), its kind (series, compare or misc), its area from
config.toml, and its events.
"""

from series import series_key
from settings import AREAS, option, slugify

MISC = "Misc. events"


def group_series(events):
    """Which events go together, as a list for each series.

    Two series are one when one's name is inside the other's and the same TO ran both, like "GG Friday Night Smash"
    and "Friday Night Smash".
    """
    groups = {}
    for event, name in events.series.items():
        groups.setdefault(series_key(name), []).append(event)

    def share_a_to(one, other):
        tos_of_one = set(events.loc[groups[one], "to_id"].dropna())
        tos_of_other = set(events.loc[groups[other], "to_id"].dropna())
        return bool(tos_of_one & tos_of_other)

    # longest names first, so ggfridaynightsmash joins fridaynightsmash before that one is looked at
    for key in sorted(groups, key=len, reverse=True):
        inside = [k for k in groups if k != key and len(k) >= 3 and k in key and share_a_to(k, key)]
        if inside:
            groups[min(inside, key=len)] += groups.pop(key)
    return list(groups.values())


def in_area_order(page):
    """Sorts pages by their area's place in config.toml, and then by the most tournaments."""
    areas = [area["name"] for area in AREAS]
    place = areas.index(page["area"]) if page["area"] in areas else len(areas)
    return place, -page["events"].tournament.nunique()


def compare_page(events, series_pages):
    """The Compare series page, or None when config.toml turned it off or there's nothing to compare."""
    wanted = option("pages", "combined", "all")
    if not wanted:
        return None
    if wanted == "all":
        wanted = [page["title"] for page in series_pages]

    chosen = events[events.series.isin(wanted)]
    if chosen.series.nunique() < 2:
        return None
    return {
        "title": "Compare series",
        "slug": "compare",
        "kind": "compare",
        "area": None,
        "events": chosen,
    }


def make_pages(events):
    """Every page, in the order the site lists them. This also settles what each series is called, in events."""
    series_pages = []
    one_offs = []
    for members in group_series(events):
        group = events.loc[members]
        if group.tournament.nunique() < option("pages", "series_min", 2):
            one_offs += members
            continue

        name = group.series.value_counts().index[0]
        events.loc[members, "series"] = name
        areas = group.area.value_counts()
        page = {
            "title": name,
            "slug": slugify(name),
            "kind": "series",
            "area": areas.index[0] if len(areas) else None,
            "events": events.loc[members],
        }
        series_pages.append(page)
    series_pages.sort(key=in_area_order)

    pages = [*series_pages]
    compare = compare_page(events, series_pages)
    if compare:
        pages.append(compare)
    if one_offs:
        page = {
            "title": MISC,
            "slug": "misc",
            "kind": "misc",
            "area": None,
            "events": events.loc[one_offs],
        }
        pages.append(page)
    return pages
