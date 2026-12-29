// The cards with only a few facts in them: number tiles, the next event, and where the numbers come from.

import { ABOUT_THE_NUMBERS, CREDITS } from "../../words.js";
import { el, link, note, outsideLink, together } from "../parts.js";
import { openPopup } from "../popup.js";
import { table } from "../table.js";

export function numberTiles(rows) {
  return el("div", { className: "tiles" }, ...rows.map(numberTile));
}

// a number that belongs to one event opens a link to it
function numberTile(row) {
  const value = typeof row.Value === "number" ? row.Value.toLocaleString() : row.Value;
  const words = [el("span", { textContent: row.Stat }), el("b", { textContent: value })];
  if (!row.Event) return el("div", { className: "tile" }, ...words);

  const tile = el("button", { type: "button", className: "tile" }, ...words);
  tile.addEventListener("click", () => {
    const number = el("b", { textContent: value });
    openPopup(row.Stat, tile, el("p", {}, number, " · ", link(row.Event, row["Event link"])));
  });
  return tile;
}

// the soonest tournament, and any after it in a table
export function nextEvent([next, ...later]) {
  const started = next._starts * 1000 <= Date.now();
  const mapSearch = `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(next.Address)}`;
  const facts = {
    Date: next.Date,
    Time: next.Time,
    Games: next.Games,
    Venue: next.Venue,
    Address: next.Address && outsideLink(next.Address, mapSearch),
  };
  const known = Object.entries(facts).filter(([, fact]) => fact);
  const list = known.map(([label, fact]) => el("div", {}, el("dt", { textContent: label }), el("dd", {}, fact)));

  const box = el(
    "div",
    { className: "next-event" },
    el("h3", { textContent: started ? "Current event" : "Next event" }),
    el("p", { className: "next-name", textContent: next.Event }),
    el("dl", { className: "next-facts" }, ...list),
    el(
      "p",
      { className: "next-go" },
      link(started ? "See brackets on start.gg" : "Register on start.gg", next["Event link"]),
    ),
  );
  if (later.length) box.append(el("h4", { textContent: "After that" }), table(later));
  return box;
}

export function whereNumbersComeFrom() {
  const lines = ABOUT_THE_NUMBERS.map((words) => el("p", { textContent: words }));
  const [first, second] = Object.entries(CREDITS).map(([name, url]) => outsideLink(name, url));
  const credits = note("Section ideas from ", first, " and ", second, ".");
  return together(el("div", { className: "coverage" }, ...lines), credits);
}
