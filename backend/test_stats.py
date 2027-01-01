"""Small fixtures for repeat entries, missing winners and main-bracket counts."""

import collections
import contextlib
import copy
import importlib.util
import io
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from zoneinfo import ZoneInfo

import clips
import example
import find
import pandas as pd
import preview
import progress
import schedule
import serve
import settings
import startgg
import stats
import tables
import tomllib
import update
from cards import CARDS, PAGE_CARDS
from cards.attendance import attendance, unique_players
from cards.characters import characters, characters_by_year, likely_range
from cards.doubles import doubles, doubles_by_partner
from cards.lists import character_games, event_players, every_event, next_event
from cards.maps import name_areas, usual_venues
from cards.sets import head_to_head_sets, most_head_to_heads, notable_upsets
from cards.visits import (
    events_attended,
    most_events,
    newcomers,
    retention,
    return_visits,
    visits_by_year,
)
from cards.winners import consistency, first_wins
from cards.wrapped import label, wrapped, years_of
from pages import make_pages
from ratings import pregame_chances
from series import number_events, number_in_name
from stats import View, left_out, site_settings
from tables import (
    add_chances,
    doubles_sets,
    doubles_teams,
    read_upcoming,
    real_singles,
    who_came,
)

import output


class AddedSectionsTest(unittest.TestCase):
    def setUp(self):
        self.view = object.__new__(View)
        self.view.t = SimpleNamespace(
            people=pd.DataFrame(
                {
                    "name": ["A", "B"],
                    "link": [
                        "https://www.start.gg/user/a",
                        "https://www.start.gg/user/b",
                    ],
                },
                index=[1, 2],
            )
        )

    def test_newcomers_count_events_not_duplicate_entries(self):
        self.view.events = pd.DataFrame({"date": ["2023-12-01", "2024-01-01"], "series": ["S", "S"]}, index=[10, 11])
        self.view.attendance = pd.DataFrame({"event": [10, 10, 11, 11], "person": [1, 1, 1, 2]})
        result = newcomers(self.view).set_index("Year")
        self.assertEqual(result.loc[2023, "Returned"], 1)
        self.assertEqual(result.loc[2024, "Return %"], 0)
        self.assertEqual(result.Newcomers.sum(), 2)

    def test_first_win_sorts_dates_and_skips_unknown_winner(self):
        self.view.events = pd.DataFrame(
            {
                "date": ["2024-03-01", "2024-01-01", "2023-01-01"],
                "name": ["Later", "First", "Unknown"],
                "link": ["later", "first", "unknown"],
                "winner": [1, 1, None],
            }
        )
        result = first_wins(self.view)
        self.assertEqual(result.Event.tolist(), ["First"])
        self.assertEqual(result.Player.tolist(), ["A"])

    def test_every_event_says_which_brackets_it_had(self):
        self.view.page, self.view.pick = {"kind": "series"}, {"Where": "Offline", "Weeks": "On"}
        self.view.events = pd.DataFrame(
            {
                "date": ["2026-01-02", "2026-01-09"],
                "name": ["One", "Two"],
                "link": ["one", "two"],
                "players": [9, 8],
                "winner": [1, 2],
                "series": "S",
                "game": "Ultimate",
                "online": False,
                "off_week": False,
            },
            index=["e1", "e2"],
        )
        self.view.sets = pd.DataFrame({"bracket": [1]})
        brackets = {"bracket": [1, 2, 3, 4], "event": ["e1", "e1", "e1", "e2"], "singles": [True, False, True, True]}
        self.view.brackets = pd.DataFrame({**brackets, "main": [True, False, False, True]})
        result = every_event(self.view).set_index("Event")
        self.assertEqual(result.Brackets.to_dict(), {"One": "Singles, Side bracket, Doubles", "Two": "Singles"})
        self.assertEqual(result._sets.to_dict(), {"One": 1, "Two": 0})

        self.view.brackets = self.view.brackets[self.view.brackets.main]
        self.assertNotIn("Brackets", every_event(self.view))

    def test_consistency_requires_ten_main_brackets_and_deduplicates(self):
        self.view.main_placings = pd.DataFrame(
            [
                *[{"bracket": n, "person": 1, "place": 8 if n < 8 else 9} for n in range(10)],
                {"bracket": 0, "person": 1, "place": 8},
                *[{"bracket": n, "person": 2, "place": 1} for n in range(9)],
            ]
        )
        result = consistency(self.view)
        self.assertEqual(result.Player.tolist(), ["A"])
        self.assertEqual(result["Top 8 %"].tolist(), [80])
        self.assertEqual(result.Events.tolist(), [10])

    def test_characters_by_year_takes_the_date_from_the_bracket(self):
        self.view.brackets = pd.DataFrame({"bracket": [1, 2], "date": ["2023-05-01", "2024-06-01"]})
        self.view.games = pd.DataFrame(
            {
                "bracket": [1, 1, 2],
                "game": ["1-0", "1-1", "2-0"],
                "person": [1, 2, 1],
                "character": ["Fox", "Fox", "Marth"],
            }
        )
        result = characters_by_year(self.view).set_index(["Year", "Character"])
        self.assertEqual(result.loc[(2023, "Fox"), "Selections"], 2)
        self.assertEqual(result.loc[(2023, "Fox"), "Share %"], 100)
        self.assertEqual(result.loc[(2024, "Marth"), "Share %"], 100)

    def test_attendance_counts_distinct_players_up_to_each_event(self):
        self.view.page = {"kind": "series", "title": "Series"}
        self.view.pick = {"Where": "Offline", "Weeks": "All"}
        self.view.events = pd.DataFrame(
            {
                "date": ["2024-01-01", "2023-12-01", "2024-02-01"],
                "name": ["Second", "First", "Third"],
                "link": ["second", "first", "third"],
                "players": [2, 2, 1],
                "off_week": [False, False, False],
            },
            index=[20, 10, 11],
        )
        self.view.attendance = pd.DataFrame(
            {
                "event": [10, 10, 10, 20, 11, 11],
                "person": [1, 1, 2, 1, 2, 3],
            }
        )
        result = attendance(self.view)
        self.assertEqual(result.Date.tolist(), ["2023-12-01", "2024-01-01", "2024-02-01"])
        self.assertEqual(result._distinct.tolist(), [2, 2, 3])

    def test_characters_reports_both_reported_share_and_all_winrates(self):
        self.view.icon = lambda character: None
        self.view.games = pd.DataFrame(
            {
                "bracket": [1, 1, 1],
                "game": ["1-0", "1-0", "1-1"],
                "person": [1, 2, 1],
                "character": ["Fox", "Marth", "Fox"],
                "set": [1, 1, 2],
                "won": [True, False, False],
            }
        )
        self.view.sets = pd.DataFrame({"set": [1, 2], "winner_score": [2, 1], "loser_score": [1, 0]})
        result = characters(self.view)
        self.assertEqual(
            result.columns.tolist(),
            [
                "Character",
                "Games",
                "Players",
                "Game win %",
                "Low %",
                "High %",
                "Character icon",
                "_both",
                "_games",
                "_both_pct",
                "_full_sets",
                "_sets",
            ],
        )
        self.assertEqual(result.Character.tolist(), ["Fox", "Marth"])
        self.assertEqual(result["Game win %"].tolist(), [50, 0])
        self.assertEqual(result._both_pct.tolist(), [25.0, 25.0])

    def test_unique_players_only_goes_up_by_first_timers(self):
        self.view.page = {"kind": "series", "title": "Series"}
        self.view.pick = {"Where": "Both", "Weeks": "All"}
        self.view.events = pd.DataFrame(
            {
                "date": ["2024-01-01", "2023-12-01"],
                "name": ["Second", "First"],
                "link": ["second", "first"],
                "players": [2, 2],
                "off_week": [False, False],
                "online": [False, False],
            },
            index=[20, 10],
        )
        self.view.attendance = pd.DataFrame({"event": [10, 10, 20, 20], "person": [1, 2, 2, 3]})
        result = unique_players(self.view)
        self.assertEqual(result.Event.tolist(), ["First", "Second"])
        self.assertEqual(result["Players to date"].tolist(), [2, 3])
        self.assertEqual(result["First-timers"].tolist(), [2, 1])

    def test_visits_by_year_numbers_each_players_events_in_date_order(self):
        self.view.events = pd.DataFrame(
            {"date": ["2024-01-01", "2023-01-01", "2023-02-01"], "series": ["S"] * 3}, index=[12, 10, 11]
        )
        self.view.attendance = pd.DataFrame({"event": [12, 12, 10, 10, 11], "person": [1, 2, 1, 1, 1]})
        result = visits_by_year(self.view).set_index("Year")
        self.assertEqual(result.index.tolist(), [2024, 2023])
        # player 1 came twice in 2023, so 2024 is their 3rd. player 2 is new in 2024
        self.assertEqual(result.loc[2023, "1st event"], 1)
        self.assertEqual(result.loc[2023, "2nd event"], 1)
        self.assertEqual(result.loc[2024, "1st event"], 1)
        self.assertEqual(result.loc[2024, "3rd or later"], 1)
        self.assertEqual(result.loc[2024, "3rd or later %"], 50)

    def test_usual_venue_ignores_capitals_and_names_ties(self):
        self.view.events = pd.DataFrame(
            {
                "date": ["2023-01-01", "2023-02-01", "2023-03-01", "2024-01-01", "2024-02-01"],
                "venue": ["The Hall", "the hall ", "Cafe", "Cafe", "The Hall"],
                "online": [False, False, False, False, True],
                "players": [10, 20, 30, 10, 20],
            }
        )
        result = usual_venues(self.view).set_index("Year")
        self.assertEqual(result.loc[2023, "Usual venue"], "The Hall")
        self.assertEqual(result.loc[2023, "Events there"], 2)
        self.assertEqual(result.loc[2024, "Usual venue"], "Cafe / Online")

        # one venue every year isn't worth a table
        self.view.events = self.view.events.iloc[:2]
        self.assertIsNone(usual_venues(self.view))

    def test_likely_range_is_wide_for_few_games_and_narrow_for_many(self):
        low, high = likely_range(pd.Series([1.0, 0.5]), pd.Series([3, 1000]))
        self.assertEqual(low.tolist(), [44, 47])
        self.assertEqual(high.tolist(), [100, 53])

    def test_return_visits_and_events_attended_count_events_per_person(self):
        self.view.events = pd.DataFrame({"date": ["2024-01-01"] * 3, "series": ["S"] * 3}, index=[10, 11, 12])
        self.view.attendance = pd.DataFrame(
            {
                "event": [10, 11, 12, 10, 11, 10, 10],
                "person": [1, 1, 1, 2, 2, 3, 4],
            }
        )
        visits = return_visits(self.view)
        self.assertEqual(
            visits.Reached.tolist(),
            ["1st event", "2nd event", "3rd event", "5th event"],
        )
        self.assertEqual(visits.Players.tolist(), [4, 2, 1, 0])
        self.assertEqual(visits["% of first-timers"].tolist(), [100.0, 50.0, 25.0, 0.0])
        self.assertTrue(pd.isna(visits.Conversion.iloc[0]))
        self.assertEqual(visits.Conversion.tolist()[1:], [50.0, 50.0, 0.0])

        attended = events_attended(self.view)
        self.assertEqual(attended.Events.tolist(), [1, 2, 3])
        self.assertEqual(attended.Players.tolist(), [2, 1, 1])

    def test_retention_counts_kept_new_back_and_lapsed_by_year(self):
        self.view.events = pd.DataFrame(
            {"date": ["2023-01-01", "2023-02-01", "2024-01-01"], "series": ["S"] * 3}, index=[10, 11, 12]
        )
        self.view.attendance = pd.DataFrame(
            {
                "event": [10, 12, 10, 11, 12, 11, 12],
                "person": [1, 1, 2, 2, 2, 3, 4],
            }
        )
        result = retention(self.view)
        self.assertEqual(result.Year.tolist(), [2024, 2023])
        self.assertEqual(result.Active.tolist(), [3, 3])
        self.assertEqual(result.New.tolist(), [1, 3])
        self.assertEqual(result.Kept.tolist(), [2, 0])
        self.assertEqual(result.Back.tolist(), [0, 0])
        self.assertEqual(result.Lapsed.tolist(), [1, 0])
        self.assertEqual(result["Retention %"].iloc[0], 66.7)
        self.assertTrue(pd.isna(result["Retention %"].iloc[1]))

    def test_most_head_to_heads_counts_sets_games_and_last_met(self):
        self.view.t.people = pd.DataFrame({"name": ["A", "B", "C"], "link": ["a", "b", "c"]}, index=[1, 2, 3])
        self.view.brackets = pd.DataFrame(
            {
                "bracket": [100, 101, 102],
                "date": ["2024-01-01", "2024-02-01", "2024-03-01"],
            }
        )
        self.view.sets = pd.DataFrame(
            {
                "bracket": [100, 101, 102, 100],
                "winner_person": [1, 2, 1, 1],
                "loser_person": [2, 1, 2, 3],
                "winner_score": [2, 2, 2, 2],
                "loser_score": [1, 0, 1, 0],
            }
        )
        result = most_head_to_heads(self.view)
        self.assertEqual(result.Player.tolist(), ["A", "A"])
        self.assertEqual(result.Opponent.tolist(), ["B", "C"])
        self.assertEqual(result.Sets.tolist(), [3, 1])
        self.assertEqual(result["Sets won"].tolist(), ["2–1", "1–0"])
        self.assertEqual(result["Games won"].tolist(), ["4–4", "2–0"])
        self.assertEqual(result["Last met"].tolist(), ["2024-03-01", "2024-01-01"])

        self.view.brackets = self.view.brackets.assign(name="Den", link="den")
        sets = head_to_head_sets(self.view)
        self.assertEqual(sets._pair.tolist().count(result._pair[0]), 3)
        self.assertEqual(sets.Date.iloc[0], "2024-03-01")
        self.assertEqual((sets.Winner.iloc[0], sets.Score.iloc[0]), ("A", "2–1"))

    def make_events(self):
        return pd.DataFrame(
            {
                "tournament": [1, 1, 2, 3, 4, 5],
                "series": ["Alpha", "Alpha", "Alpha", "Beta", "Gamma", "Beta"],
                "to_id": [9] * 6,
                "area": ["Buffalo"] * 6,
            },
            index=[10, 11, 12, 13, 14, 15],
        )

    def test_combined_page_all_holds_every_series_page(self):
        with mock.patch.dict(settings.CONFIG, {"pages": {"combined": "all"}}):
            pages = make_pages(self.make_events())
        self.assertEqual([p["kind"] for p in pages], ["series", "series", "compare", "misc"])
        self.assertEqual(pages[0]["events"].index.tolist(), [10, 11, 12])
        self.assertEqual(pages[2]["events"].index.tolist(), [10, 11, 12, 13, 15])
        self.assertEqual(pages[3]["events"].index.tolist(), [14])

    def test_combined_page_can_hold_named_series_only(self):
        with mock.patch.dict(settings.CONFIG, {"pages": {"combined": ["Alpha", "Beta"]}}):
            pages = make_pages(self.make_events())
        self.assertEqual(pages[2]["title"], "Compare series")
        self.assertEqual(pages[2]["events"].index.tolist(), [10, 11, 12, 13, 15])

    def test_combined_page_can_be_turned_off(self):
        with mock.patch.dict(settings.CONFIG, {"pages": {"combined": False}}):
            pages = make_pages(self.make_events())
        self.assertEqual([p["kind"] for p in pages], ["series", "series", "misc"])

    def test_config_can_leave_a_card_out(self):
        with mock.patch.dict(stats.CONFIG, {"cards": {"leave_out": ["Characters"]}}):
            self.assertTrue(left_out("Characters"))
            self.assertFalse(left_out("Numbers"))

    def test_site_settings_reads_matrix_and_compare_choices(self):
        choices = {"cards": {"matrix_characters": 12}, "pages": {"compare_series": False}}
        with mock.patch.dict(stats.CONFIG, choices):
            settings = site_settings().iloc[0]
        self.assertEqual(settings["Matrix characters"], 12)
        self.assertFalse(settings["Compare series"])


class OneSeriesTest(unittest.TestCase):
    def follow(self, *args):
        """What the settings are after following one series. They go back to normal after the test."""
        names = ["DATA", "EVENTS", "SITE", "SITE_DATA", "SITE_NAME", "AREAS", "TABLES_FILE"]
        for patch in [
            mock.patch.multiple(settings, **{name: getattr(settings, name) for name in names}),
            mock.patch.object(settings, "CONFIG", copy.deepcopy(settings.CONFIG)),
        ]:
            patch.start()
            self.addCleanup(patch.stop)
        settings.follow(*args)
        settings.use_folder_of(args[0][0])

    def test_everything_goes_in_the_series_own_folder(self):
        self.follow(["Friday Night Smash", "FNS"])
        folder = settings.ROOT / "my-series" / "friday-night-smash"
        for place in [settings.EVENTS, settings.SITE_DATA, settings.TABLES_FILE]:
            self.assertIn(folder, place.parents)
        self.assertEqual(settings.AREAS, [])
        self.assertEqual(settings.option("scraper", "series", []), ["Friday Night Smash", "FNS"])
        self.assertEqual(settings.CONFIG["series_names"]["FNS"], "Friday Night Smash")
        # the main list's extra tournaments belong to other series
        self.assertEqual(settings.option("scraper", "add", None), [])

    def test_a_link_gets_only_that_tournament(self):
        link = "https://start.gg/tournament/the-den-12"
        self.follow(["The Den 12"], "", "25mi", False, [link])
        self.assertEqual(settings.option("scraper", "series", None), [])
        self.assertEqual(settings.option("scraper", "add", None), [link])

    def test_near_searches_the_area_and_not_the_world(self):
        self.follow(["The Den"], "42.8864, -78.8784", "10mi")
        area = {"name": "The Den", "center": "42.8864,-78.8784", "radius": "10mi", "series": ["The Den"]}
        self.assertEqual(settings.AREAS, [area])
        self.assertEqual(settings.option("scraper", "series", None), [])

    def test_a_city_keeps_every_series_around_it(self):
        names = {"FNS": "Friday Night Smash"}
        with mock.patch.object(
            settings,
            "CONFIG",
            {**settings.CONFIG, "series_names": names, "pages": {"combined": "all", "series_min": 2}},
        ):
            self.follow(["Buffalo, NY"], "42.8864,-78.8784", "25mi", True)
            # no series list, so find.py keeps them all, and each gets a page of its own
            area = {"name": "Buffalo, NY", "center": "42.8864,-78.8784", "radius": "25mi"}
            self.assertEqual(settings.AREAS, [area])
            self.assertEqual(settings.CONFIG["series_names"], names)
            self.assertEqual(settings.CONFIG["pages"], {"combined": "all", "series_min": 2})

    def test_names_in_other_alphabets_get_their_own_folders(self):
        self.follow(["スマバ"])
        self.assertEqual(settings.DATA.parent.name, "スマバ")


class WrappedTest(unittest.TestCase):
    """A made-up series: Ann and Bo play every set, Cy turns up in the last event of each year."""

    def view(self, events_in, sets_each=13, picks_each=26, kind="series"):
        """events_in is how many events each year has, like {"2024": 8}. picks_each is how many characters get
        picked at an event, two to a game."""
        events, placings, sets, games = [], [], [], []
        for year, count in events_in.items():
            for n in range(count):
                name = f"{year}-{n + 1}"
                last = n == count - 1
                events.append((name, f"Den {name}", name, f"{year}-{n + 1:02}-05", 20 + n, "a" if n % 4 else "b"))
                people = ["a", "b", f"new-{year}"] if last else ["a", "b"]
                placings += [(name, person, place) for place, person in enumerate(people, 1)]
                sets += [(name, "a", "b") if n % 2 else (name, "b", "a")] * sets_each
                games += [(name, ["Fox", "Marth"][pick % 2]) for pick in range(picks_each)]
                games += [(name, "Random")] * 50
        events = pd.DataFrame(events, columns=["event", "name", "link", "date", "players", "winner"])
        events = events.assign(main=events.event, series="Den").set_index("event")
        placings = pd.DataFrame(placings, columns=["bracket", "person", "place"])
        names = {"a": "Ann", "b": "Bo", **{f"new-{year}": f"Cy {year}" for year in events_in}}
        t = SimpleNamespace(
            icons={},
            people=pd.DataFrame({"name": names, "link": None}),
            attendance=placings.rename(columns={"bracket": "event"}),
            brackets=pd.DataFrame({"bracket": events.index, "event": events.index}),
            placings=placings,
            sets=pd.DataFrame(sets, columns=["bracket", "winner_person", "loser_person"]).assign(dq=False),
            games=pd.DataFrame(games, columns=["bracket", "character"]),
            teams=pd.DataFrame(columns=["bracket"]),
            team_sets=pd.DataFrame(columns=["bracket"]),
        )
        return View(t, {"kind": kind}, {"Game": "Ultimate"}, events)

    def winners(self, table, award):
        rows = table[table.Award == award]
        return rows[rows.Amount == rows.Amount.max()]

    def test_a_year_needs_8_events_and_100_sets(self):
        self.assertIsNone(wrapped(self.view({"2024": 7}, sets_each=20)))
        self.assertIsNone(wrapped(self.view({"2024": 9}, sets_each=11)))  # 99 sets
        self.assertEqual(wrapped(self.view({"2024": 8})).Sets.iloc[0], 104)
        self.assertEqual(wrapped(self.view({"2024": 10}, sets_each=10)).Sets.iloc[0], 100)
        # a quiet year doesn't take the others with it
        years = wrapped(self.view({"2023": 8, "2024": 3, "2025": 8})).Year
        self.assertEqual(years.unique().tolist(), [2025, 2023])

    def test_disqualifications_are_not_sets(self):
        view = self.view({"2024": 8})
        view.t.sets.loc[:4, "dq"] = True  # 99 left
        self.assertIsNone(wrapped(View(view.t, view.page, view.pick, view.events)))

    def test_the_one_offs_page_has_none(self):
        self.assertIsNone(wrapped(self.view({"2024": 8}, kind="misc")))

    def test_awards_only_count_their_own_year(self):
        table = wrapped(self.view({"2023": 9, "2024": 8}))
        year = table[table.Year == 2024]
        wins = self.winners(year, "Most Wins")
        self.assertEqual((wins.Name.tolist(), wins.Amount.tolist()), (["Ann"], [6]))
        streak = self.winners(year, "Longest win streak")
        # events 2 to 4, and again 6 to 8
        self.assertEqual((streak.Name.tolist(), streak.Amount.tolist()), (["Ann", "Ann"], [3, 3]))
        event = self.winners(year, "Biggest event")
        self.assertEqual((event.Name.tolist(), event.Date.tolist()), (["Den 2024-8"], ["2024-08-05"]))
        self.assertEqual(year.Players.iloc[0], 3)
        self.assertEqual((year.Average.iloc[0], year["Average before"].iloc[0]), (24, 24))

    def test_ties_all_win(self):
        table = wrapped(self.view({"2024": 8}))
        most = self.winners(table, "Most events")
        self.assertEqual(most.Name.tolist(), ["Ann", "Bo"])
        pair = self.winners(table, "Most Played H2H").iloc[0]
        self.assertEqual((pair.Record, pair.Amount), ("52–52", 104))

    def test_a_pair_has_whoever_is_ahead_first(self):
        view = self.view({"2024": 9}, sets_each=12)  # bo wins the 1st, 3rd, 5th, 7th and 9th
        pair = self.winners(wrapped(view), "Most Played H2H").iloc[0]
        self.assertEqual((pair.Name, pair.Record, pair.Opponent), ("Bo", "60–48", "Ann"))

    def test_top_ten_keeps_everyone_level_with_the_last(self):
        view = self.view({"2024": 12}, sets_each=10)
        view.events["players"] = [30] * 9 + [20] * 3
        events = wrapped(view)
        self.assertEqual(len(events[events.Award == "Biggest event"]), 12)

    def test_the_first_year_has_no_newcomers(self):
        table = wrapped(self.view({"2023": 8, "2024": 8}))
        first = table[table.Year == 2023]
        self.assertNotIn("Best newcomer", first.Award.tolist())
        self.assertEqual(first["First-timers"].iloc[0], 0)
        self.assertTrue(pd.isna(first["Average before"].iloc[0]))
        second = table[table.Year == 2024]
        self.assertEqual(self.winners(second, "Best newcomer").Name.tolist(), ["Cy 2024"])
        self.assertEqual(second["First-timers"].iloc[0], 1)

    def test_top_character_needs_100_games_and_leaves_out_random(self):
        table = wrapped(self.view({"2024": 8}, picks_each=24))  # 96 games
        self.assertNotIn("Top character", table.Award.tolist())
        table = wrapped(self.view({"2024": 10}, picks_each=20))  # exactly 100
        self.assertEqual(self.winners(table, "Top character").Name.tolist(), ["Fox", "Marth"])

    def test_a_school_year_goes_over_new_year(self):
        view = self.view({"2024": 12, "2025": 12})
        with mock.patch.dict(settings.CONFIG, {"wrapped": {"years": ["academic", "calendar"]}}):
            table = wrapped(view)
        years = table.drop_duplicates(["Kind", "Year"])
        self.assertEqual(years.Label.tolist(), ["2024–25", "2025", "2024"])  # 7 and 5 events aren't enough on their own
        school = years.iloc[0]
        self.assertEqual((school.Events, school._from, school._until), (12, "2024-08-01", "2025-08-01"))

    def test_the_first_day_of_a_school_year_is_in_it(self):
        dates = pd.Series(["2025-07-31", "2025-08-01", "2026-01-05"])
        self.assertEqual(years_of(dates, "08-01").tolist(), [2024, 2025, 2025])
        self.assertEqual(label(1999, "08-01"), "1999–00")


class DetailSheetsTest(unittest.TestCase):
    def setUp(self):
        events = pd.DataFrame(
            {
                "name": ["Den 1", "Den 2"],
                "link": ["https://www.start.gg/den-1", "https://www.start.gg/den-2"],
                "date": ["2024-01-01", "2024-01-08"],
                "series": ["The Den", "The Den"],
                "game": ["Ultimate", "Ultimate"],
                "online": [False, True],
                "off_week": [False, True],
                "main": [100, 200],
            },
            index=["1-Ultimate", "2-Ultimate"],
        )
        self.events = events
        self.t = SimpleNamespace(
            icons={},
            people=pd.DataFrame(
                {
                    "name": ["A", "A", "B"],
                    "link": ["https://www.start.gg/a", None, None],
                    "aliases": [None, None, None],
                },
                index=["1", "2", "3"],
            ),
            attendance=pd.DataFrame(
                {
                    "event": ["1-Ultimate", "1-Ultimate", "2-Ultimate", "9-Melee"],
                    "person": ["1", "2", "1", "3"],
                }
            ),
            placings=pd.DataFrame(columns=["bracket", "person", "place"]),
            brackets=pd.DataFrame({"bracket": [100, 200, 900], "event": ["1-Ultimate", "2-Ultimate", "9-Melee"]}),
            games=pd.DataFrame(
                {
                    "bracket": [100, 100, 100, 100, 100, 200, 200, 900, 900],
                    "game": ["g1", "g1", "g2", "g2", "g3", "g4", "g4", "g9", "g9"],
                    "character": [
                        "Fox",
                        "Marth",
                        "Fox",
                        "Random",
                        "Fox",
                        "Fox",
                        "Fox",
                        "Sheik",
                        "Peach",
                    ],
                    "won": [True, False, True, False, True, False, True, True, False],
                }
            ),
        )

    def test_event_players_has_a_row_per_player_per_event(self):
        result = event_players(self.t, self.events)
        self.assertEqual(result.Event.tolist(), ["Den 1", "Den 1", "Den 2"])
        self.assertEqual(result.Where.tolist(), ["Offline", "Offline", "Online"])
        self.assertEqual(result.Weeks.tolist(), ["On", "On", "Off"])
        # two people named A stay two people
        self.assertEqual(result.Player.tolist(), ["A", "A", "A"])
        self.assertEqual(result._person.tolist(), ["1", "2", "1"])

    def test_character_games_pairs_winner_and_loser_and_drops_the_rest(self):
        result = character_games(self.t, self.events)
        # g2 had a random pick and g3 only one report, so they drop. g4 is a ditto and stays
        self.assertEqual(result["Winner character"].tolist(), ["Fox", "Fox"])
        self.assertEqual(result["Loser character"].tolist(), ["Marth", "Fox"])
        self.assertEqual(result.Where.tolist(), ["Offline", "Online"])
        self.assertEqual(result.Series.tolist(), ["The Den", "The Den"])

    def test_most_events_keeps_the_person_id(self):
        view = object.__new__(View)
        view.t = self.t
        view.pick = {"Game": "Ultimate"}
        view.events = self.events
        view.attendance = self.t.attendance[self.t.attendance.event != "9-Melee"]
        view.games = self.t.games.assign(person="1").iloc[:0]
        result = most_events(view)
        self.assertEqual(result._person.tolist(), ["1", "2"])
        self.assertEqual(result.Events.tolist(), [2, 1])


class DoublesTest(unittest.TestCase):
    def setUp(self):
        # bracket 1: A and B beat C and D. bracket 2: B and A win, signed up the other way round, over
        # A's old partner C, who has nobody listed with them
        placings = pd.DataFrame(
            [
                (1, "e1", "a", 1),
                (1, "e1", "b", 1),
                (1, "e2", "c", 2),
                (1, "e2", "d", 2),
                (2, "e3", "b", 1),
                (2, "e3", "a", 1),
                (2, "e4", "c", 2),
                (3, "e5", "a", 1),
            ],
            columns=["bracket", "entrant", "person", "place"],
        ).assign(date="2024-01-01")
        sets = pd.DataFrame(
            [
                (1, "e1", "e2", False),
                (1, "e2", "e1", True),
                (1, "e2", "e1", False),
                (2, "e3", "e4", False),
            ],
            columns=["bracket", "winner", "loser", "dq"],
        )
        self.view = object.__new__(View)
        self.view.teams = doubles_teams(placings, [1, 2])
        self.view.team_sets = doubles_sets(sets, self.view.teams)
        people = pd.DataFrame({"name": ["Ann", "Bo", "Cy", "Di"]}, index=list("abcd"))
        self.view.t = SimpleNamespace(people=people.assign(link=None))

    def test_a_team_is_the_same_two_people_in_any_order(self):
        result = doubles(self.view).set_index("Team")
        self.assertEqual(result.index.tolist(), ["Ann & Bo", "Cy & Di"])
        self.assertEqual(result.Wins.tolist(), [2, 0])
        self.assertEqual(result.Events.tolist(), [2, 1])
        # the disqualification and the set against a half-known team don't count
        self.assertEqual(result["Sets won"].tolist(), [1, 1])
        self.assertEqual(result["Sets lost"].tolist(), [1, 1])
        self.assertEqual(result["Set win %"].tolist(), [50, 50])

    def test_both_partners_get_the_win(self):
        result = doubles_by_partner(self.view).set_index("Player")
        self.assertEqual(result.Wins.to_dict(), {"Ann": 2, "Bo": 2})
        self.assertEqual(result.loc["Ann", "Won with"], "Bo (2)")


class MapAreasTest(unittest.TestCase):
    def test_places_are_colored_going_out_from_the_biggest_town(self):
        spots = {
            "Buffalo, NY, United States": {"lat": 42.89, "lng": -78.88},
            "Amherst, NY, United States": {"lat": 42.98, "lng": -78.8},
            "Rochester, NY, United States": {"lat": 43.16, "lng": -77.61},
        }
        states = {"NY, United States": 5, "OH, United States": 4, "Canada": 3, "Ontario, Canada": 3, "Japan": 4}
        counts = collections.Counter({**dict.fromkeys(spots, 6), "Buffalo, NY, United States": 9, **states})
        areas = name_areas(counts, spots)
        self.assertEqual(areas["Buffalo, NY, United States"], (1, "Buffalo area"))
        self.assertEqual(areas["Amherst, NY, United States"], (1, "Buffalo area"))
        self.assertEqual(areas["Rochester, NY, United States"], (2, "Rest of NY"))
        self.assertEqual(areas["NY, United States"], (2, "Rest of NY"))
        self.assertEqual(areas["OH, United States"], (3, "Other US states"))
        self.assertEqual(areas["Ontario, Canada"], (4, "Canada"))
        self.assertEqual(areas["Japan"], (5, "Other countries"))

    def test_a_map_with_no_towns_has_no_areas(self):
        self.assertEqual(name_areas(collections.Counter({"NY, United States": 5}), {}), {})


class EventNumbersTest(unittest.TestCase):
    def test_numbers_are_read_however_the_to_typed_them(self):
        for name, number in {
            "Friday Night Smash #142": 142,
            "The Den 3": 3,
            "The Hive XXIII": 23,
            "MCC - The Ultimate Colosseum XIV (Canned Food Drive)": 14,
            "Crouching Tigers 36: We Forgot to Title The Last Two": 36,
            "Friday Night Smash ($100 POT BONUS)": None,
            "Frame One: a Melee, PM, and 64 tournament": None,
            "Super Smash Con 2024": None,
        }.items():
            self.assertEqual(number_in_name(name), number, name)

    def test_a_name_without_a_number_is_one_past_the_one_before(self):
        events = pd.DataFrame(
            [
                (1, "Den", "Den", "2024-01-01", False),
                (2, "Den #2", "Den", "2024-01-08", False),
                (2, "Den #2", "Den", "2024-01-08", False),
                (3, "Den Off-Week 9", "Den", "2024-01-10", True),
                (4, "Den #3", "Den", "2024-01-15", False),
                (5, "Den Finale", "Den", "2024-01-22", False),
                (6, "Cup", "Cup", "2024-02-01", False),
                (7, "Cup", "Cup", "2024-02-02", False),
            ],
            columns=["tournament", "name", "series", "date", "off_week"],
        )
        numbers = number_events(events)[0].tolist()
        self.assertEqual(numbers[:3], [1, 2, 2])
        self.assertTrue(pd.isna(numbers[3]))
        self.assertEqual(numbers[4], 3)
        # "Den Finale" is its own plain name with no number in it, so it gets none
        self.assertTrue(pd.isna(numbers[5]))
        # a series that doesn't number its events gets none
        self.assertTrue(pd.isna(numbers[6]) and pd.isna(numbers[7]))


class RatingsTest(unittest.TestCase):
    def sets(self, rows):
        columns = ["game", "date", "winner_person", "loser_person"]
        return pd.DataFrame(rows, columns=columns)

    def test_chances_only_use_earlier_days_and_the_same_game(self):
        sets = self.sets(
            [
                ("Ultimate", "2024-01-02", "b", "a"),
                ("Ultimate", "2024-01-01", "a", "b"),
                ("Ultimate", "2024-01-01", "a", "b"),
                ("Melee", "2024-01-03", "a", "b"),
            ]
        )
        result = pregame_chances(sets).sort_index()
        # everyone starts even, and the second set that day doesn't know about the first
        self.assertEqual(result.chance[1], 0.5)
        self.assertEqual(result.chance[2], 0.5)
        # the next day a has two wins, so b beating them was less likely
        self.assertLess(result.chance[0], 0.5)
        self.assertEqual(result.winner_before[0], 2)
        # melee is its own rating
        self.assertEqual(result.chance[3], 0.5)
        self.assertEqual(result.winner_before[3], 0)

    def test_side_brackets_and_odd_rules_do_not_count(self):
        brackets = pd.DataFrame(
            [
                (1, "Ultimate Singles", True, True),
                (2, "Squad Strike", True, False),
                (3, "Redemption", False, False),
                (4, "Melee", True, False),
            ],
            columns=["bracket", "bracket_name", "main", "called_singles"],
        )
        self.assertEqual(real_singles(brackets).tolist(), [1, 4])

    def test_someone_who_was_only_dqed_did_not_come(self):
        # 1 and 2 are one evening. a got DQed in singles but played in doubles, b only got DQed, c got DQed into a top
        # 8, and d has no sets saved
        brackets = pd.DataFrame({"bracket": [1, 2], "event": ["x", "y"], "date": "2024-01-01"})
        signed_up = pd.DataFrame({"event": ["x", "x", "x", "x", "y"], "person": list("abcda")})
        dqed = pd.DataFrame({"bracket": 1, "winner_person": list("eee"), "loser_person": list("abc"), "dq": True})
        doubles = pd.DataFrame({"bracket": [2], "winner_team": [("a", "e")], "loser_team": [("f", "g")], "dq": False})
        placings = pd.DataFrame({"bracket": 1, "person": list("abcd"), "place": [9, 9, 7, 9]})
        came = who_came(signed_up, dqed, doubles, placings, brackets)
        self.assertEqual(came.person.tolist(), ["a", "c", "d", "a"])

    def test_a_dq_has_no_chance(self):
        brackets = pd.DataFrame({"bracket": [1], "game": "Ultimate", "date": "2024-01-01"})
        sets = pd.DataFrame(
            {
                "bracket": 1,
                "set": [10, 11],
                "winner_person": "a",
                "loser_person": "b",
                "dq": [False, True],
            }
        )
        rated = add_chances(sets, brackets).chance.notna()
        self.assertEqual(rated.tolist(), [True, False])

    def test_notable_upsets_need_history_and_a_long_shot(self):
        view = object.__new__(View)
        view.sets = pd.DataFrame(
            {
                "bracket": 1,
                "winner_person": "a",
                "loser_person": "b",
                "winner_score": [3.0, 3.0, None, 3.0],
                "loser_score": [2.0, 1.0, None, 0.0],
                "chance": [0.2, 0.05, 0.1, 0.4],
                "winner_before": [30, 3, 30, 30],
                "loser_before": 30,
            }
        )
        view.brackets = pd.DataFrame({"bracket": [1], "name": ["Den"], "link": ["den"], "date": ["2024-01-01"]})
        people = pd.DataFrame({"name": ["Ann", "Bo"], "link": None}, index=["a", "b"])
        view.t = SimpleNamespace(people=people)
        result = notable_upsets(view)
        self.assertEqual(result["Winner's chance %"].tolist(), [10, 20])
        self.assertTrue(pd.isna(result.Score[0]))  # that one was reported without a score
        self.assertEqual(result.Score[1], "3–2")


class NextEventTest(unittest.TestCase):
    def tournament(self, n, owner=1, days=7, events=("Melee",), **more):
        return {
            "id": n,
            "name": f"The Den {n}",
            "slug": f"tournament/den-{n}",
            "startAt": time.time() + days * 86400,
            "owner": {"id": owner},
            "city": "Buffalo",
            "isOnline": False,
            "events": [{"videogame": {"displayName": game}} for game in events],
            **more,
        }

    def test_only_soon_tournaments_from_known_tos_count(self):
        found = [
            self.tournament(3, days=20),
            self.tournament(2),
            self.tournament(4, owner=99),  # nobody has heard of this TO
            self.tournament(5, days=4000),
            self.tournament(6, events=()),
        ]
        online = self.tournament(7, isOnline=True, city=None, days=1)
        past = [dict(self.tournament(1), area="Buffalo") for _ in range(3)]
        saved = []
        area = {"name": "Buffalo", "center": "42.9,-78.9", "radius": "30mi"}
        with (
            mock.patch.object(find, "AREAS", [area]),
            mock.patch.dict(
                settings.CONFIG,
                {
                    "scraper": {"local_to": 3, "series": [], "skip": []},
                    "cards": {"next_event_days": 180},
                },
            ),
            mock.patch.object(find.startgg, "search_tournaments", return_value=found),
            mock.patch.object(find.startgg, "tournaments_run_by", return_value=[online]),
            mock.patch.object(find, "write_json", lambda file, rows: saved.extend(rows)),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            find.find_upcoming(past)
        self.assertEqual([t["id"] for t in saved], [7, 2, 3])

    def test_each_one_goes_on_its_series_page(self):
        seven_pm = datetime(2027, 1, 5, 19, 0, tzinfo=ZoneInfo("America/New_York"))
        midnight = datetime(2027, 1, 6, 0, 0, tzinfo=ZoneInfo("America/New_York"))
        den = self.tournament(8, venueAddress="1 Main St")
        den["startAt"] = int(seven_pm.timestamp())
        cup = self.tournament(9, name="Brand New Cup", isOnline=True)
        cup["startAt"] = int(midnight.timestamp())

        upcoming = read_upcoming([den, cup], {"den": "The Den"})
        self.assertEqual(upcoming.Date[0], "Tuesday, January 5, 2027")
        self.assertEqual(upcoming.Time[0], "7:00 PM EST")
        self.assertTrue(pd.isna(upcoming.Time[1]))  # no time picked yet
        self.assertEqual(upcoming.Venue.tolist(), ["1 Main St", "Online"])

        t = SimpleNamespace(upcoming=upcoming)

        def on_page(page):
            return next_event(t, pd.DataFrame({"page": [page]})).Event.tolist()

        self.assertEqual(on_page("The Den"), ["The Den 8"])
        self.assertEqual(on_page("Misc. events"), ["Brand New Cup"])
        self.assertEqual(on_page("The Hive"), [])

    def test_summer_events_are_labeled_daylight_time(self):
        # July in America/New_York is EDT, not EST: the label has to follow the date.
        seven_pm = datetime(2027, 7, 6, 19, 0, tzinfo=ZoneInfo("America/New_York"))
        den = self.tournament(8, venueAddress="1 Main St")
        den["startAt"] = int(seven_pm.timestamp())
        upcoming = read_upcoming([den], {"den": "The Den"})
        self.assertEqual(upcoming.Date[0], "Tuesday, July 6, 2027")
        self.assertEqual(upcoming.Time[0], "7:00 PM EDT")


class TimeZoneTest(unittest.TestCase):
    def zone(self, chosen, *tournaments):
        tables.time_zone.cache_clear()
        self.addCleanup(tables.time_zone.cache_clear)
        with (
            mock.patch.dict(settings.CONFIG, {"site": {"time_zone": chosen}}),
            mock.patch.object(tables, "read_json", return_value=[{"timezone": zone} for zone in tournaments]),
        ):
            return str(tables.time_zone())

    def test_it_is_the_one_most_tournaments_are_in_unless_config_has_one(self):
        self.assertEqual(self.zone("", "Asia/Tokyo", "America/Chicago", "America/Chicago"), "America/Chicago")
        self.assertEqual(self.zone("Europe/Paris", "America/Chicago"), "Europe/Paris")
        # start.gg leaves it out sometimes, and a name nobody knows can't be used
        self.assertEqual(self.zone("", None, None, "../../etc", "Asia/Tokyo"), "Asia/Tokyo")
        self.assertEqual(self.zone(""), "America/New_York")


class SheetNamesTest(unittest.TestCase):
    """The site asks for sheets and settings by name. a name spelled differently on either
    side would quietly turn a feature off, so these check the two sides agree."""

    def setUp(self):
        site = Path(__file__).parent.parent / "site"
        self.layout = (site / "layout.js").read_text(encoding="utf-8")
        self.code = "\n".join(file.read_text(encoding="utf-8") for file in (site / "code").rglob("*.js"))
        self.sheets = set(CARDS) | set(PAGE_CARDS)

    def asked_for(self, function):
        """The names the site gives one of its functions, like "Every event" in rowsOf("Every event")."""
        names = set(re.findall(rf'\b{function}\("([^"]+)"', self.code))
        self.assertTrue(names)
        return names

    def test_the_site_only_asks_for_sheets_that_are_made(self):
        names = self.asked_for("rowsOf") | self.asked_for("detailRows") | self.asked_for("wholeSheet")
        self.assertLessEqual(names, self.sheets | {"Views"})

    def test_every_sheet_has_a_place_on_the_site(self):
        sections = self.layout.split("export const CARD_TITLES")[0]
        lines = [line.split("//")[0] for line in sections.splitlines()]
        names = re.findall(r'"([^"]+)"(:?)', "\n".join(lines))
        cards = {name for name, is_section in names if not is_section}
        # the ones that are cut from another card's sheet
        special = self.code.split("SPECIAL_ROWS = {")[1].split("\n};")[0]
        made_there = set(re.findall(r'^  "?([^":]+)"?: \(\) =>', special, re.MULTILINE))
        self.assertLessEqual(cards, self.sheets | made_there)
        behind_clicks = {"Event players", "Character games", "Head-to-head sets"}
        under_the_view_buttons = {"Numbers"}
        self.assertEqual(self.sheets - cards, behind_clicks | under_the_view_buttons)

    def test_settings_the_site_asks_for_are_made(self):
        self.assertLessEqual(self.asked_for("setting"), set(site_settings().columns))


class SearchWindowsTest(unittest.TestCase):
    def test_search_runs_a_year_at_a_time_and_splits_a_window_past_the_limit(self):
        calls = []

        def fake(query, variables, path, per_page):
            past_filter = variables["filter"]
            calls.append((past_filter["afterDate"], past_filter["beforeDate"]))
            if past_filter["beforeDate"] - past_filter["afterDate"] > 300 * 86400:
                raise RuntimeError("Cannot query more than the 10,000th entry")
            return [{"id": past_filter["afterDate"]}]

        with mock.patch.object(find.startgg, "ask_all_pages", fake):
            found = find.startgg.search_tournaments({"name": "Monday Night SmashBall"})
        self.assertTrue(found)
        self.assertEqual(len({t["id"] for t in found}), len(found))  # no window counted twice
        widest = max(before - after for after, before in calls)
        self.assertLessEqual(widest, 366 * 86400)

    def test_a_name_is_searched_by_its_rarest_word(self):
        totals = {"Monday": 4102, "SmashBall": 217, "#": 0}

        def fake(query, variables):
            return {"tournaments": {"pageInfo": {"total": totals.get(variables["filter"]["name"], 0)}}}

        with mock.patch.object(find.startgg, "ask", fake):
            self.assertEqual(find.startgg.rarest_word("Monday SmashBall #"), "SmashBall")
            self.assertEqual(find.startgg.rarest_word("大会"), "大会")

    def test_upcoming_search_is_one_window(self):
        calls = []

        def fake(query, variables, path, per_page):
            calls.append(variables["filter"])
            return []

        with mock.patch.object(find.startgg, "ask_all_pages", fake):
            find.startgg.search_tournaments({"name": "The Den"}, "upcoming")
        self.assertEqual(len(calls), 1)
        self.assertTrue(calls[0]["upcoming"])


class LinkPreviewTest(unittest.TestCase):
    def save(self, address, picture=None):
        """The start of index.html after two updates in a row."""
        with tempfile.TemporaryDirectory() as folder:
            site = Path(folder)
            index = site / "index.html"
            index.write_text("<!-- link preview, old -->\n<title>Old</title>\n<!-- /link preview -->\n<body>", "utf-8")
            if picture:
                (site / "preview.png").write_bytes(picture)
            rows = [["Tournaments", 1903], ["Unique players", 4000], ["Sets played", 98765], ["Running since", "2017"]]
            totals = pd.DataFrame(rows)
            with (
                mock.patch.multiple(preview, SITE=site, SITE_NAME='Tom & "Jo"', BROWSERS=[]),
                mock.patch.object(preview, "page_numbers", return_value=totals),
                mock.patch.dict(settings.CONFIG, {"site": {"address": address, "description": "Results."}}),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                preview.save(SimpleNamespace(events=None))
                preview.save(SimpleNamespace(events=None))
            return index.read_text("utf-8")

    def test_without_an_address_there_are_words_and_no_picture(self):
        html = self.save("", b"png")
        self.assertIn('content="Results. 1,903 tournaments, 4,000 players and 98,765 sets since 2017."', html)
        self.assertEqual(html.count("<title>Tom &amp; &quot;Jo&quot;</title>"), 1)
        self.assertNotIn("Old", html)
        self.assertNotIn("og:image", html)
        self.assertTrue(html.endswith("<body>"))

    def test_the_picture_has_a_full_address_that_changes_with_it(self):
        one = self.save("https://my-series.test/", b"one")
        two = self.save("https://my-series.test/", b"two")
        self.assertIn('"og:image" content="https://my-series.test/preview.png?v=', one)
        self.assertNotEqual(one, two)

    def test_view_keeps_the_tags_when_it_copies_a_new_page_in(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(preview, "SITE", Path(folder)):
            index = Path(folder, "index.html")
            self.assertIsNone(preview.saved_tags())
            index.write_text(
                "<!-- link preview, a -->\n    <title>Mine</title>\n    <!-- /link preview -->\n<old>", "utf-8"
            )
            tags = preview.saved_tags()
            index.write_text("<!-- link preview, b -->\n<title>Theirs</title>\n<!-- /link preview -->\n<new>", "utf-8")
            preview.put_tags(tags)
            html = index.read_text("utf-8")
        self.assertIn("<title>Mine</title>", html)
        self.assertNotIn("Theirs", html)
        self.assertTrue(html.endswith("<new>"))

    def test_no_browser_and_no_picture_leaves_the_picture_out(self):
        self.assertNotIn("og:image", self.save("https://my-series.test"))


def load_start_script():
    spec = importlib.util.spec_from_file_location("start_script", Path(__file__).parent.parent / "start.py")
    start_script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(start_script)
    return start_script


class SecurityRulesTest(unittest.TestCase):
    def test_the_page_and_the_local_server_have_the_same_rules(self):
        page = (settings.ROOT / "site" / "index.html").read_text("utf-8")
        in_page = re.search(r'http-equiv="Content-Security-Policy"\s+content="([^"]*)"', page)[1]
        rules = {rule.strip() for rule in in_page.split(";") if rule.strip()}
        # a page can't set this one, so hosts get it from vercel.json and _headers
        rules.add("frame-ancestors 'none'")
        self.assertEqual(rules, set(serve.HEADERS["Content-Security-Policy"].split("; ")))
        for name in ["vercel.json", "_headers"]:
            self.assertIn("frame-ancestors 'none'", (settings.ROOT / "site" / name).read_text("utf-8"))


class ProgressTest(unittest.TestCase):
    def test_a_log_gets_lines_and_a_terminal_gets_a_bar(self):
        with contextlib.redirect_stdout(io.StringIO()) as log:
            self.assertEqual(list(progress.track(["a", "b"], "Brackets")), ["a", "b"])
        self.assertEqual(log.getvalue(), "Brackets 1 of 2: a\nBrackets 2 of 2: b\n")
        with contextlib.redirect_stdout(io.StringIO()) as terminal:
            terminal.isatty = lambda: True
            list(progress.track(["a", "大会" * 99], "Brackets"))
        columns = shutil.get_terminal_size().columns
        self.assertTrue(all(len(line) <= columns for line in re.split(r"[\r\n]", terminal.getvalue())))
        self.assertEqual(
            progress.bar("Brackets", 6, 24, 60), f"Brackets [{'#' * 6}{'-' * 18}] 25%  6 of 24, 3 min left"
        )

    def test_every_theme_design_js_offers_is_in_theme_css(self):
        site = Path(settings.ROOT, "site")
        design = (site / "design.js").read_text("utf-8").split("// one set of colors")[1].split("export")[0]
        themes = set(re.findall(r'"(\w+)"', design))
        styles = (site / "theme.css").read_text("utf-8")
        self.assertEqual(themes, set(re.findall(r'^:root\[data-colors="(\w+)"\] \{', styles, re.MULTILINE)))


class ExampleTest(unittest.TestCase):
    def test_a_bracket_adds_up(self):
        players = [
            {"id": i, "tag": str(i), "user": "", "skill": -i, "mains": {"Melee": ["Fox", "Peach"]}} for i in range(9)
        ]
        bracket = example.play(random.Random(1), players, "Melee")
        self.assertEqual([s["place"] for s in bracket["standings"]][:4], [1, 2, 3, 4])
        lost = collections.Counter(id for s in bracket["sets"] for id in s["entrants"] if id != s["winner"])
        # everyone but the winner of it loses twice, except when the grand final is the other finalist's first loss
        self.assertEqual({lost[s["entrant"]] for s in bracket["standings"][2:]}, {2})


class ScheduleTest(unittest.TestCase):
    def arguments(self, *words, command=""):
        with (
            mock.patch.object(sys, "argv", ["start.py", *words]),
            mock.patch.dict(settings.CONFIG, {"deploy": {"command": command}}),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            return load_start_script().read_arguments()

    def test_the_schedule_runs_the_same_thing_again(self):
        args = self.arguments("The Den", "Den & Co", "--near=1,-2", "--daily", "--deploy", command="host {site}")
        command = load_start_script().daily_command(args)[2:]
        self.assertEqual(command, ["The Den", "Den & Co", "--no-view", "--near=1,-2", "--radius=25mi", "--deploy"])

    def test_deploying_one_series_needs_its_own_folder_in_the_command(self):
        for command in ("", "npx vercel deploy site --prod"):
            with self.assertRaises(SystemExit):
                self.arguments("The Den", "--deploy", command=command)

    @unittest.skipUnless(os.name == "nt", "only Windows has Task Scheduler")
    def test_windows_runs_odd_names_whole_in_any_code_page(self):
        names = ["Den & Co", "100% Smash", "Ñoño 大会", "plain"]
        show = "import sys; print(sys.argv[1:])"
        for page in ("437", "65001"):
            with tempfile.TemporaryDirectory() as folder, self.subTest(page):
                log = Path(folder, "大会 log.txt")
                line = schedule.windows_line([sys.executable, "-c", show, *names], log)
                subprocess.run("cmd.exe " + line.replace("set ", f"chcp {page} >nul&& set ", 1), check=True)
                self.assertEqual(log.read_text("utf-8").strip(), str(names))

    def test_a_radius_can_leave_out_miles_and_has_to_be_a_distance(self):
        self.assertEqual(self.arguments("Buffalo, NY", "--city", "--radius=60").radius, "60mi")
        self.assertEqual(self.arguments("Buffalo, NY", "--city", "--radius=60 KM").radius, "60km")
        for wrong in (["--radius=far"], ["--radius=0"], ["https://start.gg/tournament/x"]):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                self.arguments("The Den", *wrong)

    def test_the_crontab_keeps_other_lines_and_has_this_one_once(self):
        mine = "5 4 * * * backup  # start.gg somewhere else\n"
        with mock.patch.object(schedule, "NAME", "start.gg the-den"):
            once = schedule.crontab_with(mine, ["python", "Den & Co", "100%"], Path("a log"), "/bin:/my bin")
            again = schedule.crontab_with(once, ["python"], Path("log"), "/bin")
        line = "0 6 * * * PATH='/bin:/my bin' python 'Den & Co' 100\\% >> 'a log' 2>&1 # start.gg the-den\n"
        self.assertEqual(once, mine + line)
        self.assertEqual(again, mine + "0 6 * * * PATH=/bin python >> log 2>&1 # start.gg the-den\n")

    @unittest.skipIf(os.name == "nt", "a crontab isn't on Windows")
    def test_a_crontab_that_cannot_be_read_is_left_alone(self):
        answer = SimpleNamespace(returncode=1, stdout="", stderr="permission denied")
        with mock.patch.object(schedule.subprocess, "run", return_value=answer) as run, self.assertRaises(SystemExit):
            schedule.on_linux(["python"])
        self.assertEqual(run.call_count, 1)

    def test_deploy_fills_in_the_folder_and_says_when_it_fails(self):
        with (
            mock.patch.dict(settings.CONFIG, {"deploy": {"command": "host {site} --prod"}}),
            mock.patch.object(update, "SITE", Path("a b")),
            mock.patch.object(update.subprocess, "run", return_value=SimpleNamespace(returncode=1)) as run,
            contextlib.redirect_stdout(io.StringIO()),
            self.assertRaises(SystemExit),
        ):
            update.deploy()
        self.assertEqual(run.call_args.args[0], 'host "a b" --prod')


class ClipsTest(unittest.TestCase):
    def clip(self, name, views, at, game="1"):
        return {"title": name, "link": name, "view_count": views, "created_at": at, "game_id": game}

    def test_only_the_events_own_clips_most_viewed_first_and_each_moment_once(self):
        # the event is the evening of November 3 in New York
        made = [
            self.clip("late", 5, "2026-11-04T04:30:00Z"),
            self.clip("same moment, fewer views", 4, "2026-11-04T04:30:20Z"),
            self.clip("next day", 8, "2026-11-04T18:00:00Z"),
            self.clip("another game", 90, "2026-11-04T01:00:00Z", game="2"),
            self.clip("day before", 60, "2026-11-03T02:00:00Z"),
            self.clip("days later", 70, "2026-11-06T18:00:00Z"),
        ]
        kept = clips.from_events(made, {"2026-11-03"}, {"1"})
        self.assertEqual([clip["Title"] for clip in kept], ["next day", "late"])

    def run_update(self, answer, key="hush"):
        """What update() prints and leaves saved, with answer in place of Twitch."""
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder, "clips.json")
            file.write_text("[1]", encoding="utf-8")
            said = io.StringIO()
            with (
                mock.patch.object(clips, "CLIPS", file),
                mock.patch.object(clips, "secret", return_value=key),
                mock.patch.object(clips, "ask", side_effect=answer),
                mock.patch.dict(
                    settings.CONFIG, {"clips": {"twitch": ["https://www.twitch.tv/Den"], "games": ["Melee"]}}
                ),
                contextlib.redirect_stdout(said),
            ):
                clips.update({"2026-11-03"})
            return said.getvalue(), file.read_text("utf-8")

    def test_every_page_of_every_channel_gets_read(self):
        def twitch(address, headers=None, method="GET", params=None, data=None):
            what = address.rsplit("/", 1)[1]
            if what == "token":
                return {"access_token": "t"}
            if what == "games":
                return {"data": [{"id": "1"}]}
            if what == "users":
                self.assertEqual(params["login"], ["den"])
                return {"data": [{"id": "7", "login": "den"}]}
            name, more = ("b", {}) if params["after"] else ("a", {"cursor": "2"})
            minute = "10" if params["after"] else "20"
            made = {**self.clip(name, 1, f"2026-11-04T01:{minute}:00Z"), "id": name}
            return {"data": [made], "pagination": more}

        _, saved = self.run_update(twitch)
        self.assertIn("https://www.twitch.tv/den/clip/a", saved)
        self.assertIn("https://www.twitch.tv/den/clip/b", saved)

    def test_no_key_or_an_error_keeps_the_last_clips_and_never_says_the_key(self):
        said, saved = self.run_update(AssertionError("it asked"), key=None)
        self.assertEqual(saved, "[1]")
        said, saved = self.run_update(clips.requests.ConnectionError("hush"))
        self.assertEqual(saved, "[1]")
        self.assertNotIn("hush", said)


class OutputTest(unittest.TestCase):
    def test_the_settings_follow_only_that_series_and_keep_their_notes(self):
        text = (settings.ROOT / "config.toml").read_text(encoding="utf-8")
        names = ['The "Den" \\1', "Ñoño 大会"]
        made = output.settings_for_one(text, names, "42.8864,-78.8784", "10mi")
        config = tomllib.loads(made)
        self.assertEqual(
            config["follow"], {"names": names, "city": False, "near": "42.8864,-78.8784", "radius": "10mi", "add": []}
        )
        self.assertEqual(config["site"]["name"], names[0])
        self.assertNotIn("areas", config)
        self.assertEqual([config["series_names"], config["about"], config["scraper"]["add"]], [{}, {}, []])
        # everything else is as it was
        for section in ["brackets", "pages", "cards", "deploy"]:
            self.assertEqual(config[section], tomllib.loads(text)[section])
        self.assertIn("# rows a table shows before its Show all button", made)

    def test_deleted_lines_and_lists_over_many_lines(self):
        made = output.settings_for_one('[site]\n\n[follow]\nnames = [\n  "Old",\n]\n', ["The Den"], "", "25mi")
        config = tomllib.loads(made)
        self.assertEqual(config["site"]["name"], "The Den")
        self.assertEqual(config["follow"], {"names": ["The Den"], "city": False, "near": "", "radius": "25mi"})

    def test_the_folder_works_alone_and_has_nothing_private(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp, "main")
            site = root / "my-series" / "the-den" / "site"
            keep_out = shutil.ignore_patterns("data", ".env*", ".git", "my-series", "output", "screenshots")
            shutil.copytree(settings.ROOT, root, ignore=keep_out)
            shutil.copytree(root / "site", site)
            (site / "data").mkdir()
            (site / "data" / "_pages.xlsx").touch()
            for private in [root / ".env", root / "data" / "locations.json", site.parent / "data" / "locations.json"]:
                private.parent.mkdir(exist_ok=True)
                private.write_text("secret", encoding="utf-8")
            made = root / "output" / "the-den"
            with (
                mock.patch.multiple(output, ROOT=root, SITE=site, SITE_NAME="The Den", FOLDER=made),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                output.check()
                output.write(["The Den"], "", "25mi")
                self.assertRaises(SystemExit, output.check)
            alone = made.rename(Path(temp, "alone"))
            files = [path for path in alone.rglob("*") if path.is_file()]
            self.assertNotIn("secret", [path.read_text("utf-8", errors="replace") for path in files])
            self.assertTrue(
                all((alone / f"{name}{end}").exists() for name in output.SCRIPTS for end in (".bat", ".command"))
            )
            shutil.rmtree(root)
            ran = subprocess.run(
                [sys.executable, "start.py", "--view", "--no-view"],
                cwd=alone,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(ran.returncode, 0, ran.stderr)
            self.assertIn(str(Path("alone", "site")), ran.stdout)
            self.assertTrue(list((alone / "site" / "data").glob("*.xlsx")))
            self.assertTrue((alone / ".claude" / "skills" / "make-my-site" / "SKILL.md").exists())


class TokenPromptTest(unittest.TestCase):
    def test_a_scheduled_run_without_a_token_says_what_to_do_and_stops(self):
        start_script = load_start_script()
        env = {k: v for k, v in os.environ.items() if k != "STARTGG_TOKEN"}
        with (
            tempfile.TemporaryDirectory() as folder,
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch.object(settings, "ROOT", Path(folder)),
            mock.patch.object(start_script.getpass, "getpass", side_effect=AssertionError("it asked")),
        ):
            # with only one of them a terminal, it would wait forever for an answer nobody can type
            for typed_in, seen in [(False, True), (True, False)]:
                with (
                    mock.patch.object(sys, "stdin", SimpleNamespace(isatty=mock.Mock(return_value=typed_in))),
                    mock.patch.object(sys, "stdout", SimpleNamespace(isatty=mock.Mock(return_value=seen))),
                ):
                    start_script.ask_for_token()
            log = io.StringIO()
            with contextlib.redirect_stdout(log), self.assertRaises(SystemExit) as stopped:
                startgg.log_in()
        # 0, or Task Scheduler calls it a failed run
        self.assertEqual(stopped.exception.code, 0)
        self.assertIn("No token yet", log.getvalue())
        self.assertIn("https://start.gg/admin/profile/developer", log.getvalue())


if __name__ == "__main__":
    unittest.main()
