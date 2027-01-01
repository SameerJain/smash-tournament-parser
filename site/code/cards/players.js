// The cards about who comes and how often, and the lists of players that open from them.

import { barList } from "../charts/bars.js";
import { dateChart } from "../charts/lines.js";
import { compare, countOf, datesOf, eventsByPerson, inRetentionGroup, lastYearBefore, yearsPlayed } from "../logic.js";
import { canSayWho, detailRows, setting } from "../page.js";
import { el, link, note, showSome, together } from "../parts.js";
import { openPopup } from "../popup.js";
import { table } from "../table.js";

export function uniquePlayersCard(rows) {
  return dateChart(rows, {
    value: "Players to date",
    about: (row) => [
      row.Event,
      `${row.Date} · ${row["Players to date"]} players so far`,
      `${row["First-timers"]} at their first`,
    ],
  });
}

export function newcomersCard(rows) {
  const chart = barList(
    [...rows].sort((a, b) => a.Year - b.Year),
    {
      label: "Year",
      value: "Newcomers",
      color: "var(--bar-newcomers)",
      onPick: canSayWho() ? openNewcomers : null,
    },
  );
  return together(chart, table(rows));
}

export function eventsAttendedCard(rows) {
  const openPlayersWhoCame = (row, opener) => {
    openPlayers(`Came to ${row.Name}`, (events) => events.length === row.Events, opener);
  };
  const named = rows.map((row) => ({ ...row, Name: countOf(row.Events, "event") }));
  const chart = showSome(named, (shown) =>
    barList(shown, {
      label: "Name",
      value: "Players",
      color: "var(--bar-games)",
      onPick: canSayWho() ? openPlayersWhoCame : null,
    }),
  );
  return together(chart, table(rows));
}

// everyone who got to that event or further, like "3rd event"
export function returnVisitsCard(rows) {
  const open = (row, column, opener) => {
    const stage = parseInt(row.Reached, 10);
    openPlayers(`Reached their ${row.Reached}`, (events) => events.length >= stage, opener);
  };
  return table(rows, setting("Rows"), whoIn(["Players"], open));
}

export function retentionCard(rows) {
  const years = rows.map((row) => row.Year).sort((a, b) => a - b);
  const open = ({ Year: year }, column, opener) => {
    const lastYear = lastYearBefore(years, year);
    openPlayers(
      `${column} in ${year}`,
      (events) => inRetentionGroup(yearsPlayed(events), year, lastYear, column),
      opener,
    );
  };
  return table(rows, setting("Rows"), whoIn(["Active", "New", "Kept", "Back", "Lapsed"], open));
}

export function mostEventsCard(rows) {
  const open = (row, column, opener) => openEventsOf(row, "'s events", () => true, opener);
  return table(rows, setting("Rows"), whoIn(["Events"], open));
}

// what table() needs to make some columns clickable, or nothing when there's no saying who
export function whoIn(columns, open) {
  return canSayWho() ? { columns, open } : null;
}

// the players in this view whose events pass test, most events first
export function openPlayers(title, test, opener, people = eventsByPerson(detailRows("Event players"))) {
  const chosen = [...people.values()].filter(test);
  const rows = chosen.map((events) => {
    const dates = datesOf(events);
    const { Player, "Player link": url } = events[0];
    return { Player, "Player link": url, Events: events.length, First: dates[0], Latest: dates.at(-1) };
  });
  rows.sort((a, b) => b.Events - a.Events || compare(a.Player, b.Player));
  const list = rows.length ? table(rows) : el("p", { textContent: "Nobody in this view." });
  openPopup(`${title} (${rows.length})`, opener, list);
}

// everyone whose first event in this view was that year
// a school year has its own first day and label, and any other row is a calendar year
export function openNewcomers(
  { Year: year, Label: label = year, _from = `${year}-01-01`, _until = `${year + 1}-01-01` },
  opener,
) {
  const isNew = (events) => datesOf(events)[0] >= _from && datesOf(events)[0] < _until;
  openPlayers(`Newcomers in ${label}`, isNew, opener);
}

// one player's events in this view that pass test, newest first
export function openEventsOf(row, what, test, opener) {
  const events = eventsByPerson(detailRows("Event players")).get(String(row._person)) ?? [];
  const rows = events
    .filter(test)
    .map(({ Date, Event, "Event link": url, Place }) => ({ Date, Event, "Event link": url, Place }))
    .sort((a, b) => compare(b.Date, a.Date));
  const heading = openPopup(`${row.Player}${what} (${rows.length})`, opener, table(rows));
  // someone a TO typed in has no start.gg account to go to
  if (!row["Player link"]) return;
  const profile = link("start.gg", row["Player link"]);
  profile.ariaLabel = `Open ${row.Player}'s start.gg profile`;
  heading.after(profile);
}

// everyone at an event, by where they placed
export function openEntrants(row, column, opener) {
  const rows = detailRows("Event players")
    .filter((player) => player["Event link"] === row["Event link"])
    .map(({ Player, "Player link": url, Place }) => ({ Player, "Player link": url, Place }))
    .sort((a, b) => compare(a.Place, b.Place) || compare(a.Player, b.Player));
  if (!rows.length) {
    openPopup(row.Event, opener, el("p", { textContent: "start.gg has no player list for this one." }));
    return;
  }
  // the count is everyone who signed up, and the list is who came
  const noShows = row.Players - rows.length;
  const missing =
    noShows > 0 ? [note(`${countOf(noShows, "more person", "more people")} signed up and got DQ'd.`)] : [];
  openPopup(row.Event, opener, ...missing, table(rows));
}
