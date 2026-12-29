// Series history: the number in each event's name over time, and what the page adds up to by the event the play button
// is on.

import { dateChart } from "../charts/lines.js";
import { inPicked, totalsUpTo, winnersUpTo } from "../logic.js";
import { followPicked, picked, wholeSheet } from "../page.js";
import { el, note } from "../parts.js";
import { table } from "../table.js";

export function seriesHistory(numbers) {
  const box = el("div");
  followPicked(() => box.replaceChildren(...historyParts(numbers)));
  return box;
}

function historyParts(numbers) {
  // the ticked series when there are some, or else the few that the backend picked
  const isShown = picked.size ? (row) => picked.has(row._series ?? row._line) : (row) => row._main;
  const shown = numbers.filter(isShown);
  // these two count every game on the page, whichever view is showing
  const people = inPicked(wholeSheet("Event players"), picked);
  const everyEvent = wholeSheet("Every event").filter((row) => row.Where === "Both" && row.Weeks === "All");
  const events = inPicked(everyEvent, picked);

  const totals = el("dl", { className: "tally" });
  const winners = el("div", { className: "side-by-side" });
  const countUpTo = (row) => {
    const date = row?.Date;
    totals.replaceChildren(...Object.entries(totalsUpTo(events, people, date)).map(totalSoFar));
    winners.replaceChildren(...winnersUpTo(events, date).map(topWinners));
  };
  countUpTo(null);
  const soFar = [
    el("h4", { textContent: "Running totals" }),
    totals,
    el("h4", { textContent: "Top winners so far" }),
    winners,
  ];
  const above = events.length ? soFar : [];
  if (!shown.length) return [...above, el("p", { textContent: "The ticked series don't number their events." })];

  const about = (row) => [row.Event, row.Date, `Number ${row.Number}`];
  return [dateChart(shown, { value: "Number", about, onStep: countUpTo, above })];
}

function totalSoFar([label, value]) {
  return el("div", {}, el("dt", { textContent: label }), el("dd", { textContent: value.toLocaleString() }));
}

function topWinners({ game, rows }) {
  const list = rows.length ? table(rows.slice(0, 5)) : note("No wins recorded yet.");
  return el("div", {}, el("h5", { textContent: game }), list);
}
