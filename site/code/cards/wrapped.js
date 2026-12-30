// Wrapped: a small recap of a year, at the top of the page, and one for every year near the bottom.

import { comparedToLastYear, countOf, eventsByPerson, groupBy, wrappedWinners } from "../logic.js";
import { canSayWho, detailRows, rowsOf, showing } from "../page.js";
import { el } from "../parts.js";
import { openPopup } from "../popup.js";
import { table } from "../table.js";
import { openNewcomers, openPlayers } from "./players.js";
import { viewInWords } from "./view-buttons.js";

// what each award counts: the heading over its names, then one of what it counts and many
const AWARDS = {
  "Most Wins": ["Player", "win", "wins"],
  "Most events": ["Player", "event", "events"],
  "Best newcomer": ["Player", "top 8", "top 8s"],
  "Most Played H2H": ["Player", "set", "sets"],
  "Top character": ["Character", "game", "games"],
  "Most sets played": ["Player", "set", "sets"],
  "Longest win streak": ["Player", "win", "wins"],
  "Biggest event": ["Event", "player", "players"],
};

// the calendar year and the school year can both be up at once
export function thisYearWrapped(rows) {
  const name = showing.page.Kind === "compare" ? "" : `${showing.page.Page} `;
  const recaps = eachYear(rows).map((year) => {
    const { Label: label, Year: number } = year[0];
    const heading = el("h3", {}, name, el("b", { textContent: label }), " Wrapped");
    const only = el("p", { className: "wrapped-only", textContent: `Only ${label} · ${viewInWords()}` });
    return el("div", { className: yearClass(number) }, heading, only, yearWrapped(year));
  });
  return el("div", {}, ...recaps);
}

export function everyYearWrapped(rows) {
  const recaps = eachYear(rows).map((year) => {
    const heading = el("h4", {}, el("b", { textContent: year[0].Label }), " Wrapped");
    return el("div", { className: yearClass(year[0].Year) }, heading, yearWrapped(year));
  });
  return el("div", {}, ...recaps);
}

// the rows of each recap, in the order they came
function eachYear(rows) {
  return [...groupBy(rows, (row) => `${row.Kind} ${row.Year}`).values()];
}

// theme.css has 8 pairs of colors for these, and they go around again after the last
function yearClass(year) {
  return `year-panel year-${year % 8}`;
}

function yearWrapped(rows) {
  const awards = [...new Set(rows.map((row) => row.Award))];
  const tiles = awards.map((award) => awardTile(rows.filter((row) => row.Award === award)));
  return el("div", {}, yearInNumbers(rows[0]), el("div", { className: "tiles wrapped" }, ...tiles));
}

// who won an award. clicking it lists the ten that came closest
function awardTile(rows) {
  const { Award: award, Label: year, Amount: most } = rows[0];
  const [, one, many] = AWARDS[award];
  const winner = `${wrappedWinners(rows)} (${countOf(most, one, many)})`;
  const words = [el("span", { textContent: award }), el("b", { textContent: winner })];
  const tile = el("button", { type: "button", className: "tile" }, ...words);
  tile.addEventListener("click", () => openPopup(`${award} · ${year}`, tile, table(rows.map(awardRow), rows.length)));
  return tile;
}

// a Wrapped row as a line in its award's list, with only the columns that award has
function awardRow(row) {
  const [heading, , many] = AWARDS[row.Award];
  const line = row.Date ? { Date: row.Date } : {};
  line[heading] = row.Name;
  line[`${heading} link`] = row["Name link"];
  line[`${heading} icon`] = row["Name icon"];
  if (row.Opponent) {
    line["Sets won"] = row.Record;
    line.Opponent = row.Opponent;
    line["Opponent link"] = row["Opponent link"];
  }
  line[many[0].toUpperCase() + many.slice(1)] = row.Amount;
  return line;
}

// a year's events, players and sets in one line. each opens its list, when the page has that list
function yearInNumbers(row) {
  const line = el("p", { className: "wrapped-year" });
  const addFact = (words, canOpen, open) => {
    const button = el("button", { type: "button", className: "cell-pick", textContent: words });
    button.addEventListener("click", () => open(button));
    line.append(canOpen ? button : words, " · ");
  };

  const year = row.Label;
  const inYear = (event) => event.Date >= row._from && event.Date < row._until;
  const events = rowsOf("Every event").filter(inYear);
  const sets = events
    .filter((event) => event._sets)
    .map(({ Date, Event, "Event link": url, _sets }) => ({ Date, Event, "Event link": url, Sets: _sets }));

  const eventCount = countOf(row.Events, "event");
  addFact(eventCount, events.length, (button) => openPopup(`${eventCount} · ${year}`, button, table(events)));
  addFact(countOf(row.Players, "player"), canSayWho(), (button) => {
    openPlayers(`Players in ${year}`, () => true, button, eventsByPerson(detailRows("Event players").filter(inYear)));
  });
  // everyone was new the first year
  if (row["First-timers"]) {
    addFact(countOf(row["First-timers"], "first-timer"), canSayWho(), (button) => openNewcomers(row, button));
  }
  const setCount = countOf(row.Sets, `${showing.view.Game} set`);
  addFact(setCount, sets.length, (button) => openPopup(`${setCount} · ${year}`, button, table(sets)));

  line.append(`${row.Average} average entrants${comparedToLastYear(row)}`);
  return line;
}
