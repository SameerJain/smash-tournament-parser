"""Works out a tournament's series and number from its name.

    "Friday Night Smash #142"   is number 142 of Friday Night Smash
    "TPG Off-Week 3 (Online)"   is in TPG
    "The Hive XXIII"            is number 23 of The Hive

When a name comes out wrong, [series_names] in config.toml fixes it.
"""

import re

import pandas as pd

from settings import CONFIG


def has_words(words):
    """A pattern that finds any of these words in a name, as one or many. A space in them can also be a dash or
    nothing, so "off week" finds Off-Week 3 and Offweeks."""
    if not words:
        return re.compile(r"(?!)")  # matches nothing
    either = "|".join(re.escape(word).replace(r"\ ", r"[\s-]?") for word in words)
    return re.compile(rf"\b(?:{either})s?\b", re.IGNORECASE)


# ---- names


def series_name(tournament_name):
    for words, series in CONFIG.get("series_names", {}).items():
        if words.lower() in tournament_name.lower():
            return series
    return plain_name(tournament_name)


def plain_name(tournament_name):
    """A tournament's name without its number, week, subtitle and so on."""
    name = re.sub(r"\(.*?\)|\[.*?\]", " ", tournament_name)  # (Online), [Ultimate]
    name = re.split(r"\s[-|–—]\s|:\s", name)[0]  # subtitles, after " - ", " | " or ": "
    name = re.sub(r"\b(off[\s-]?weeks?|online|weekly|monthly)\b", " ", name, flags=re.IGNORECASE)
    name = re.sub(r"#\s*\d+|\b\d+(st|nd|rd|th)?\b", " ", name, flags=re.IGNORECASE)  # #12, 12, 12th
    name = re.sub(r"\s+[IVXLC]+(\.[IVXLC]+)*\s*$", " ", name)  # XXVIII or IV.V at the end
    name = re.sub(r"[\s.,#!-]+$", "", name)
    name = re.sub(r"\s+", " ", name).strip()
    return name or tournament_name


def series_key(name):
    """ "The Den" and "den" are the same series."""
    name = re.sub(r"^the\s", "", name.lower())
    return re.sub(r"[\W_]+", "", name)


# ---- numbers

ROMAN_NUMERAL = re.compile(r"\b(?=[CLXVI]+\b)C{0,3}(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})\b")
ROMAN_VALUES = {"C": 100, "L": 50, "X": 10, "V": 5, "I": 1}


def roman_number(numeral):
    total = 0
    biggest = 0
    # going right to left, a letter smaller than one after it is taken away, like the I in IV
    for letter in reversed(numeral):
        value = ROMAN_VALUES[letter]
        total += value if value >= biggest else -value
        biggest = max(biggest, value)
    return total


def number_in_name(tournament_name):
    """The number a TO gave a tournament, or None when its name doesn't have one."""
    hashed = re.search(r"#\s*(\d+)", tournament_name)
    if hashed:
        return int(hashed[1])

    # a plain number only counts before the subtitle, so "Frame One: a Melee, PM, and 64 tournament" isn't 64.
    # longer ones are years, and one after a $ is the prize
    title = re.split(r"\s[-|–—]\s|:\s", tournament_name)[0]
    plain = re.search(r"(?<![$\d.])\b(\d{1,3})\b(?!\.\d)", title)
    if plain:
        return int(plain[1])

    roman = ROMAN_NUMERAL.search(tournament_name)
    return roman_number(roman[0]) if roman else None


# ---- runs of numbers

SEASON = re.compile(r"\b(spring|summer|fall|winter)\b", re.IGNORECASE)


def season_of(date):
    """The season a date like 2024-09-06 is in, the way a school year goes."""
    year, month = date[:4], int(date[5:7])
    if month <= 5:
        return f"spring {year}"
    return f"summer {year}" if month <= 7 else f"fall {year}"


def count_runs(names):
    """Each tournament's number and which run it's in, from a series' names in date order.

    A name without a number, like a finale, is one past the one before it. A number back at 1, 2 or 3 starts a new run.
    """
    numbers = []
    runs = []
    last = 0
    run = 0
    for name in names:
        number = number_in_name(name)
        if number is None:
            number = last + 1
        elif number <= 3 and number < last - 1:
            run += 1
        numbers.append(number)
        runs.append(run)
        last = number
    return numbers, runs


def number_events(events):
    """Every event's number in its series, and the run of numbers it's in, for series that number theirs.

    A run is one count up from #1 under one name. A club that starts over every semester has a run for each, and so
    does one that changed its name. The numbers are what TOs typed, so two called #3 both stay #3. Off weeks are left
    out, since many have a count of their own.
    """
    numbers = pd.Series(pd.NA, index=events.index, dtype="Int64")
    runs = pd.Series(None, index=events.index, dtype=object)

    weekly = events[~events.off_week]
    own_names = weekly.name.map(lambda name: " ".join(SEASON.sub(" ", plain_name(name)).split()))
    for _, group in weekly.groupby([weekly.series, own_names.map(series_key)]):
        # a tournament has an event for each game, and one number
        tournaments = group.drop_duplicates("tournament").sort_values("date", kind="stable")
        numbered = sum(number_in_name(name) is not None for name in tournaments.name)
        if numbered < 2 or numbered < len(tournaments) / 2:
            continue

        number_list, run_list = count_runs(tournaments.name)
        number_of = dict(zip(tournaments.tournament, number_list))
        run_of = dict(zip(tournaments.tournament, run_list))

        # with one run it goes by the series' name, and with more each one says when it started
        name = own_names[group.index].value_counts().index[0]
        started_over = run_list[-1] > 0
        run_names = {}
        for run, date in zip(run_list, tournaments.date):
            run_names.setdefault(run, f"{name}, {season_of(date)}" if started_over else name)

        numbers[group.index] = [number_of[t] for t in group.tournament]
        runs[group.index] = [run_names[run_of[t]] for t in group.tournament]
    return numbers, runs
