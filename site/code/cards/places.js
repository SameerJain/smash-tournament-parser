// The two maps, and the numbers over the one of where players are from.

import { placeMap } from "../map.js";
import { el, note, together } from "../parts.js";
import { table } from "../table.js";
import { numberTiles } from "./numbers.js";

export function peopleMapCard(rows) {
  const about = note("Based on the entered location on every start.gg profile that has one.");
  const places = el(
    "details",
    {},
    el("summary", { textContent: `Every place on the map (${rows.length})` }),
    table(rows),
  );
  return together(about, numberTiles(mapNumbers(rows)), placeMap(rows, { name: "Place", count: "Players" }), places);
}

function mapNumbers(rows) {
  const biggestTown = rows.find((row) => row._town); // the rows come biggest first
  const numbers = {
    "On the map": rows.reduce((sum, row) => sum + row.Players, 0),
    "US states": rows[0]._states,
    Countries: rows[0]._countries,
    "Biggest town": biggestTown?.Place.split(",")[0],
  };
  const known = Object.entries(numbers).filter(([, value]) => value);
  return known.map(([Stat, Value]) => ({ Stat, Value }));
}

export function venuesCard(rows) {
  return together(placeMap(rows, { name: "Venue", count: "Events" }), table(rows));
}
