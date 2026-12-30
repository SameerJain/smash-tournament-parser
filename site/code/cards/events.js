// Every event, and the bar charts that narrow it down when a bar is clicked.

import { barList, eventStrip } from "../charts/bars.js";
import { countOf, groupBy } from "../logic.js";
import { followPicked, picked, redrawPicked, setting } from "../page.js";
import { el, format, note, together } from "../parts.js";
import { searchBox, table } from "../table.js";
import { openEntrants, whoIn } from "./players.js";

// narrows the Every event card down to the events that pass test, and goes to it
let filterEvents = () => {};

export function eventTable(rows) {
  return table(rows, setting("Rows"), whoIn(["Players"], openEntrants));
}

// newest year first, each with a bar per event and then the list
export function everyEvent(rows) {
  const biggest = Math.max(...rows.map((row) => row.Players));
  let filter = null;
  let search = "";
  const list = el("div");

  const drawEvents = () => {
    let shown = rows;
    if (filter) shown = shown.filter(filter.test);
    if (picked.size) shown = shown.filter((row) => picked.has(row.Series));
    if (search) shown = shown.filter((row) => String(row.Event).toLowerCase().includes(search));

    list.replaceChildren();
    const filteredBy = [filter?.label, [...picked].join(", ")].filter(Boolean).join(" · ");
    if (filteredBy) {
      const showAll = el("button", { type: "button", textContent: "Show all events", onclick: clearFilters });
      list.append(el("p", { className: "filter" }, `${filteredBy}: ${shown.length} events `, showAll));
    }
    for (const [year, events] of groupBy(shown, (row) => row.Date.slice(0, 4))) {
      list.append(
        el("h4", {}, year, el("span", { textContent: `${events.length} events` })),
        eventStrip([...events].reverse(), biggest),
        table(events, 10, whoIn(["Players"], openEntrants)),
      );
    }
    if (!shown.length) list.append(note("No events match."));
  };

  const clearFilters = () => {
    filter = null;
    if (!picked.size) return drawEvents();
    picked.clear();
    redrawPicked();
  };

  filterEvents = (label, test) => {
    filter = { label, test };
    drawEvents();
    list.closest(".card").scrollIntoView({ behavior: "smooth" });
  };

  const box = searchBox("Search events", (words) => {
    search = words;
    drawEvents();
  });
  followPicked(drawEvents);
  return el("div", {}, box, list);
}

export function yearsCard(rows) {
  const oldestFirst = [...rows].reverse();
  const bars = (value, color) =>
    barList(oldestFirst, {
      label: "Year",
      value,
      color,
      onPick: ({ Year: year }) => filterEvents(String(year), (event) => event.Date.startsWith(String(year))),
    });
  return together(
    el("h4", { textContent: "Events each year" }),
    bars("Events", "var(--bar-events)"),
    el("h4", { textContent: "Average players at an event" }),
    bars("Average", "var(--bar-games)"),
    table(rows),
  );
}

export function byMonthCard(rows) {
  return averageBars(rows, "Month", "_month");
}

export function byWeekdayCard(rows) {
  return averageBars(rows, "Day", "_weekday");
}

// eventColumn is where an event keeps its month or weekday
function averageBars(rows, label, eventColumn) {
  const bars = barList(rows, {
    label,
    value: "Average",
    words: (row) => `${format(row.Average)} over ${countOf(row.Events, "event")}`,
    color: "var(--bar-events)",
    onPick: (row) => filterEvents(row[label], (event) => event[eventColumn] === row[label]),
  });
  const byAverage = rows.filter((row) => row.Events).sort((a, b) => b.Average - a.Average);
  if (byAverage.length < 2) return bars;
  const [biggest, quietest] = [byAverage[0], byAverage.at(-1)];
  const bold = (row) => el("b", { textContent: row[label] });
  const words = ["Biggest: ", bold(biggest), `, ${format(biggest.Average)} average. Quietest: `, bold(quietest)];
  return together(el("p", {}, ...words, `, ${format(quietest.Average)}.`), bars);
}
