// What's showing: the page, its numbers, the view picked on it, and the series ticked on the Compare series page.

import { detailRowsForView, eventIsOver, wrappedYear } from "./logic.js";

// the list of pages and the choices from config.toml, both from data/_pages.xlsx
export const site = { pages: [], settings: {} };

// page is a row of that list, book is its Excel file as { sheet name: rows }, and view is a row of its Views sheet
export const showing = { page: null, book: {}, view: null };

// the names of the ticked series
export const picked = new Set();

let redraws = []; // the cards that follow the ticked series
let rowsSoFar = new Map(); // each sheet's rows for this view, so they're only looked through once

export function show(page, book, view) {
  Object.assign(showing, { page, book, view });
  picked.clear();
  redraws = [];
  rowsSoFar = new Map();
}

// the view asked for, or else the same game with everything in it, or else the page's main game
export function findView(views, game, where, weeks) {
  const ofGame = views.filter((row) => row.Game === game);
  const choices = ofGame.length ? ofGame : views.filter((row) => row.Game === views[0].Game);
  return (
    choices.find((row) => row.Where === where && row.Weeks === weeks) ??
    choices.find((row) => row.Where === where && row.Weeks === "All") ??
    choices.find((row) => row.Where === "Both" && row.Weeks === "All")
  );
}

export function setting(name) {
  return site.settings[name];
}

// draws something now, and again whenever another series is ticked
export function followPicked(draw) {
  redraws.push(draw);
  draw();
}

export function redrawPicked() {
  for (const redraw of redraws) redraw();
}

// the cards that aren't simply their own sheet's rows for the view
const SPECIAL_ROWS = {
  Wrapped: () => {
    const years = yearsToWrap();
    return rowsInView("Wrapped").filter((row) => row.Year === years[row.Kind]);
  },
  "Every year wrapped": () => {
    const years = yearsToWrap();
    return rowsInView("Wrapped").filter((row) => years[row.Kind] != null);
  },
  // the page can be a few days old, so one that's over since comes off here
  "Next event": () => wholeSheet("Next event").filter((row) => !eventIsOver(row._starts, Date.now())),
  "By the numbers": () => wholeSheet("By the numbers"),
  "View buttons": () => wholeSheet("Views"),
  "Recent results": () => rowsOf("Every event").slice(0, 10),
  "Matchup matrix": () => detailRows("Character games"),
  "One character's matchups": () => detailRows("Character games"),
  "Where the numbers come from": () => [{}], // only words, so it always shows
};

// a card's rows for the view showing. a card with none is left off the page
export function rowsOf(card) {
  return remember(card, SPECIAL_ROWS[card] ?? (() => rowsInView(card)));
}

// the rows of one of the sheets behind the clicks, for the view showing
export function detailRows(sheet) {
  return remember(`${sheet} behind the clicks`, () => detailRowsForView(wholeSheet(sheet), showing.view));
}

export function wholeSheet(sheet) {
  return showing.book[sheet] ?? [];
}

// clicking a number can only say who it is when config.toml keeps the Event players sheet
export function canSayWho() {
  return wholeSheet("Event players").length > 0;
}

function rowsInView(sheet) {
  const { Game, Where, Weeks } = showing.view;
  return wholeSheet(sheet).filter((row) => row.Game === Game && row.Where === Where && row.Weeks === Weeks);
}

function remember(key, count) {
  if (!rowsSoFar.has(key)) rowsSoFar.set(key, count());
  return rowsSoFar.get(key);
}

// this goes by today and not by when the page was made, since that can be days ago
function yearsToWrap() {
  const [now, timeZone] = [Date.now(), setting("Time zone")];
  return {
    calendar: wrappedYear(now, timeZone, setting("Calendar Wrapped shows")),
    academic: wrappedYear(now, timeZone, setting("Academic Wrapped shows"), setting("Academic year starts")),
  };
}
