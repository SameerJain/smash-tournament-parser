// Checks on logic.js, the counting the site does in the browser.
// run: node --test site/code/logic.test.mjs

import assert from "node:assert/strict";
import { test } from "node:test";
import {
  charactersIn,
  comparedToLastYear,
  clipOrder,
  clipPlayer,
  detailRowsForView,
  eventIsOver,
  eventsByPerson,
  hasTags,
  inRetentionGroup,
  lastYearBefore,
  matchupRecords,
  opponentsOf,
  playersByEvent,
  seriesLines,
  seriesTotals,
  shadeStrength,
  sharesByYear,
  tagsOf,
  totalsUpTo,
  winnersUpTo,
  wrappedWinners,
  wrappedYear,
  yearsPlayed,
} from "./logic.js";

test("events narrow down by any of the tags picked in a column, and by all the columns", () => {
  const events = [
    { Event: 1, Series: "Smash, Again", Held: "Offline", Brackets: "Singles, Doubles", Week: "On" },
    { Event: 2, Series: "The Den", Held: "Online", Brackets: "Singles", Week: "On" },
    { Event: 3, Series: "The Den", Held: "Offline", Brackets: "Singles", Week: "On" },
  ];
  const tags = tagsOf(events);
  // every event is an on week, so that isn't a choice. a comma in a series' name doesn't split it
  assert.deepEqual(
    tags.map(({ tag, events: count }) => [tag, count]),
    [
      ["Smash, Again", 1],
      ["The Den", 2],
      ["Offline", 2],
      ["Online", 1],
      ["Singles", 3],
      ["Doubles", 1],
    ],
  );
  const found = (...names) => {
    const wanted = tags.filter(({ tag }) => names.includes(tag));
    return events.filter((row) => hasTags(row, wanted)).map((row) => row.Event);
  };
  assert.deepEqual(found(), [1, 2, 3]);
  assert.deepEqual(found("Smash, Again", "The Den"), [1, 2, 3]);
  assert.deepEqual(found("The Den", "Online"), [2]);
  assert.deepEqual(found("Doubles"), [1]);
});

test("detail rows keep only the view showing", () => {
  const rows = [
    { Game: "Ultimate", Where: "Offline", Weeks: "On" },
    { Game: "Ultimate", Where: "Online", Weeks: "On" },
    { Game: "Ultimate", Where: "Offline", Weeks: "Off" },
    { Game: "Melee", Where: "Offline", Weeks: "On" },
  ];
  const both = { Game: "Ultimate", Where: "Both", Weeks: "All" };
  assert.equal(detailRowsForView(rows, both).length, 3);

  const on = { Game: "Ultimate", Where: "Offline", Weeks: "On" };
  const shown = detailRowsForView(rows, on);
  assert.equal(shown.length, 1);
  assert.equal(shown[0].Weeks, "On");
});

test("retention groups follow the backend's meanings", () => {
  const kept = yearsPlayed([{ Date: "2023-05-01" }, { Date: "2024-05-01" }]);
  const back = yearsPlayed([{ Date: "2022-05-01" }, { Date: "2024-05-01" }]);
  const lapsed = yearsPlayed([{ Date: "2023-05-01" }]);
  const newbie = yearsPlayed([{ Date: "2024-05-01" }]);

  const years = [2022, 2023, 2024];
  const lastYear = lastYearBefore(years, 2024);
  assert.equal(lastYear, 2023);
  assert.equal(lastYearBefore(years, 2022), undefined);

  assert.equal(inRetentionGroup(kept, 2024, lastYear, "Kept"), true);
  assert.equal(inRetentionGroup(kept, 2024, lastYear, "New"), false);
  assert.equal(inRetentionGroup(back, 2024, lastYear, "Back"), true);
  assert.equal(inRetentionGroup(lapsed, 2024, lastYear, "Lapsed"), true);
  assert.equal(inRetentionGroup(newbie, 2024, lastYear, "New"), true);
  assert.equal(inRetentionGroup(newbie, 2024, lastYear, "Active"), true);
  assert.equal(inRetentionGroup(lapsed, 2024, lastYear, "Active"), false);
});

test("together counts each player once however many series they went to", () => {
  // two events, one per series. ana went to both, bob to the first, cid to the second
  const detail = [
    { "Event link": "e1", _person: "ana" },
    { "Event link": "e1", _person: "bob" },
    { "Event link": "e2", _person: "ana" },
    { "Event link": "e2", _person: "cid" },
  ];
  const events = [
    { Series: "A", Players: 2, Date: "2024-02-01", "Event link": "e2" },
    { Series: "B", Players: 2, Date: "2024-01-01", "Event link": "e1" },
  ];
  const players = playersByEvent(detail);
  const totals = seriesTotals(["B", "A"], events, players);
  assert.equal(totals[0].Players, 2);
  assert.equal(totals[1].Players, 2);

  const together = totals[2];
  assert.equal(together.Series, "Together");
  assert.equal(together.Players, 3); // ana, bob and cid, ana counted once
  assert.equal(together.Entrants, 4); // entrants add up, players do not
  assert.equal(together.Events, 2);
  assert.equal(together["Series link"], null);
});

test("people are grouped by id, not tag", () => {
  const rows = [
    { _person: 7, Player: "Same Tag" },
    { _person: 9, Player: "Same Tag" },
    { _person: 7, Player: "Same Tag" },
  ];
  const people = eventsByPerson(rows);
  assert.equal(people.size, 2);
  assert.equal(people.get("7").length, 2);
});

test("matrix records count each game both ways round", () => {
  const games = [
    { Series: "S", "Winner character": "Mario", "Loser character": "Luigi" },
    { Series: "S", "Winner character": "Mario", "Loser character": "Luigi" },
    { Series: "S", "Winner character": "Luigi", "Loser character": "Mario" },
    { Series: "S", "Winner character": "Mario", "Loser character": "Fox" },
    { Series: "T", "Winner character": "Fox", "Loser character": "Mario" },
  ];
  const all = matchupRecords(games, new Set(), 20);
  assert.deepEqual(all.records.get("Mario vs Luigi"), [2, 3]);
  assert.deepEqual(all.records.get("Luigi vs Mario"), [1, 3]);
  assert.equal(all.records.get("Fox vs Fox"), undefined);

  // keeping only series S drops the last game
  const onlyS = matchupRecords(games, new Set(["S"]), 20);
  assert.deepEqual(onlyS.records.get("Mario vs Fox"), [1, 1]);
  assert.deepEqual(onlyS.records.get("Fox vs Mario"), [0, 1]);

  // the cap keeps the most played characters
  const capped = matchupRecords(games, new Set(), 2);
  assert.equal(capped.names.length, 2);
  assert.equal(capped.names.includes("Mario"), true);
});

test("cell colors are faint for few games and stronger away from half", () => {
  assert.equal(shadeStrength(0.9, 2), "6%");
  assert.equal(shadeStrength(0.5, 3), "5%");
  assert.equal(shadeStrength(0.7, 10), "37%");
  assert.equal(shadeStrength(0.1, 10), "45%");
});

test("one character's matchups leave out dittos and count both results", () => {
  const game = (winner, loser) => ({
    "Winner character": winner,
    "Loser character": loser,
  });
  const games = [
    game("Fox", "Marth"),
    game("Marth", "Fox"),
    game("Fox", "Marth"),
    game("Fox", "Fox"),
    game("Peach", "Fox"),
    game("Peach", "Marth"),
  ];
  assert.deepEqual(charactersIn(games), ["Fox", "Marth", "Peach"]);
  assert.deepEqual(opponentsOf(games, "Fox"), [
    { Opponent: "Marth", Games: 3, Won: 2, Lost: 1, "Win %": 67 },
    { Opponent: "Peach", Games: 1, Won: 0, Lost: 1, "Win %": 0 },
  ]);
});

test("characters by year is a row per character with a 0 for a year off", () => {
  const rows = [
    { Year: "2024", Character: "Fox", Selections: 3, "Share %": 100 },
    { Year: "2023", Character: "Fox", Selections: 1, "Share %": 20 },
    { Year: "2023", Character: "Marth", Selections: 4, "Share %": 80 },
    { Year: "2023", Character: "Peach", Selections: 5, "Share %": 0 },
  ];
  assert.deepEqual(sharesByYear(rows), [
    { Character: "Peach", "2023 %": 0, "2024 %": 0 },
    { Character: "Fox", "2023 %": 20, "2024 %": 100 },
    { Character: "Marth", "2023 %": 80, "2024 %": 0 },
  ]);
});

test("totals by a date count a person once across games", () => {
  const event = (link, date, players) => ({ "Event link": link, Date: date, Players: players });
  const events = [
    event("den-1", "2024-01-01", 2), // ultimate
    event("den-1", "2024-01-01", 1), // melee
    event("den-2", "2024-01-08", 4), // start.gg has no player list for this one
    event("den-3", "2024-01-15", 1),
  ];
  const people = [
    { Date: "2024-01-01", _person: 1 },
    { Date: "2024-01-01", _person: 2 },
    { Date: "2024-01-01", _person: 1 },
    { Date: "2024-01-15", _person: 3 },
  ];
  assert.deepEqual(totalsUpTo(events, people, "2024-01-08"), {
    Tournaments: 2,
    Events: 3,
    Entrants: 7,
    "Unique players": 2,
  });
  assert.equal(totalsUpTo(events, people, null)["Unique players"], 3);
  assert.equal("Unique players" in totalsUpTo(events, [], null), false);
});

test("winners by a date are per game, and two people with one tag stay apart", () => {
  const event = (date, game, winner, link) => ({
    Date: date,
    Game: game,
    Winner: winner,
    "Winner link": link,
  });
  const events = [
    event("2024-01-01", "Ultimate", "Ace", "user/1"),
    event("2024-01-08", "Ultimate", "Ace", "user/2"),
    event("2024-01-15", "Ultimate", "Ace", "user/2"),
    event("2024-01-01", "Melee", null, null),
  ];
  const wins = (found) => found.map(({ game, rows }) => [game, rows.map((row) => row.Wins)]);
  assert.deepEqual(wins(winnersUpTo(events, "2024-01-08")), [
    ["Ultimate", [1, 1]],
    ["Melee", []],
  ]);
  assert.deepEqual(wins(winnersUpTo(events, null)), [
    ["Ultimate", [2, 1]],
    ["Melee", []],
  ]);
});

test("wrapped shows from december 16 through january 10, by the site's time zone", () => {
  const at = (time) => wrappedYear(Date.parse(time), "America/New_York");
  assert.equal(at("2026-12-15T23:59:59-05:00"), null);
  assert.equal(at("2026-12-16T00:00:00-05:00"), 2026);
  assert.equal(at("2026-12-31T23:59:59-05:00"), 2026);
  assert.equal(at("2027-01-01T00:00:00-05:00"), 2026);
  assert.equal(at("2027-01-10T23:59:59-05:00"), 2026);
  assert.equal(at("2027-01-11T00:00:00-05:00"), null);
  assert.equal(at("2026-07-04T12:00:00-04:00"), null);
  // it's already the 16th in tokyo
  assert.equal(wrappedYear(Date.parse("2026-12-15T12:00:00-05:00"), "Asia/Tokyo"), 2026);
});

test("a school year's wrapped is about the year that started last august", () => {
  const at = (day, shows = "05-16 to 05-31") => wrappedYear(Date.parse(`${day}T12:00:00Z`), "UTC", shows, "08-01");
  assert.equal(at("2026-05-15"), null);
  assert.equal(at("2026-05-16"), 2025);
  assert.equal(at("2026-05-31"), 2025);
  assert.equal(at("2026-06-01"), null);
  // it can stay up after the next one starts, and over new year
  assert.equal(at("2026-08-10", "07-20 to 08-15"), 2025);
  assert.equal(at("2027-01-03", "12-20 to 01-05"), 2026);
});

test("wrapped names everyone tied, or says how many once there are too many", () => {
  const row = (name, amount, more) => ({ Name: name, "Name link": `user/${name}`, Amount: amount, ...more });
  assert.equal(wrappedWinners([row("Ann", 5), row("Bo", 5), row("Cy", 4)]), "Ann, Bo");
  assert.equal(wrappedWinners(["Ann", "Bo", "Cy", "Di"].map((name) => row(name, 3))), "4 tied");
  // the same person twice is one name, and two people with one tag are two
  assert.equal(wrappedWinners([row("Ann", 3), row("Ann", 3)]), "Ann");
  assert.equal(wrappedWinners([row("Ace", 3), { ...row("Ace", 3), "Name link": "user/2" }]), "Ace, Ace");
  assert.equal(
    wrappedWinners([row("Ann", 9, { Opponent: "Bo" }), row("Ann", 9, { Opponent: "Cy" })]),
    "Ann vs. Bo, Ann vs. Cy",
  );
  assert.equal(wrappedWinners([row("Den 9", 47, { Date: "2026-08-10" })]), "Aug 10");
});

test("a year's average is compared with the year before's", () => {
  const year = (average, before) =>
    comparedToLastYear({ "Label before": "2024", Average: average, "Average before": before });
  assert.equal(year(24, 23), ", 1 more than 2024");
  assert.equal(year(20, 23), ", 3 fewer than 2024");
  assert.equal(year(23, 23), ", the same as 2024");
  assert.equal(year(23, null), "");
});

test("an event stays up as the current one for 6 hours after it starts", () => {
  const starts = Date.UTC(2026, 0, 5, 19) / 1000;
  assert.equal(eventIsOver(starts, Date.UTC(2026, 0, 5, 18)), false);
  assert.equal(eventIsOver(starts, Date.UTC(2026, 0, 6, 0, 59)), false);
  assert.equal(eventIsOver(starts, Date.UTC(2026, 0, 6, 1)), true);
});

test("a clip plays from Twitch, YouTube or X, and nowhere else", () => {
  const src = (url) => clipPlayer(url, "example.com")?.src;
  const twitch = "https://clips.twitch.tv/embed?clip=Some-Clip_1&parent=example.com&autoplay=true";
  assert.equal(src("https://www.twitch.tv/channel/clip/Some-Clip_1?filter=clips"), twitch);
  assert.equal(src("https://clips.twitch.tv/Some-Clip_1"), twitch);
  const youtube = "https://www.youtube-nocookie.com/embed/abc-123_x?autoplay=1";
  assert.equal(src("https://www.youtube.com/watch?t=5&v=abc-123_x"), youtube);
  assert.equal(src("https://youtu.be/abc-123_x?si=1"), youtube);
  assert.equal(src("https://www.youtube.com/shorts/abc-123_x"), youtube);
  assert.equal(src("https://x.com/someone/status/12345"), "https://twitter.com/i/videos/tweet/12345");
  assert.equal(clipPlayer("https://example.com/watch?v=abc", "example.com"), null);
  assert.equal(clipPlayer("javascript:alert(1)", "example.com"), null);
});

test("picked clips marked first open the list, and hidden or repeated ones stay out", () => {
  const picked = [{ url: "x" }, { url: "a", title: "Mine", first: true }];
  const found = ["a", "bad", "b"].map((url) => ({ Title: url, Link: url, Views: 1 }));
  assert.deepEqual(
    clipOrder(picked, found, ["bad"]).map(({ url }) => url),
    ["a", "b", "x"],
  );
});

test("comparing series counts everyone once across all of them", () => {
  const events = [
    { Series: "B", Date: "2026-02-01", "Event link": "b1" },
    { Series: "A", Date: "2026-01-01", "Event link": "a1" },
    { Series: "A", Date: "2026-03-01", "Event link": "a2" },
  ];
  const players = playersByEvent([
    { "Event link": "a1", _person: 1 },
    { "Event link": "a1", _person: 2 },
    { "Event link": "b1", _person: 2 },
    { "Event link": "b1", _person: 3 },
    { "Event link": "a2", _person: 1 },
  ]);
  const lines = seriesLines(events, players);
  assert.deepEqual(
    lines.map((row) => [row._line, row._distinct]),
    [
      ["A", 2],
      ["B", 3],
      ["A", 3],
    ],
  );
});
