// The two maps.

import { placeMap } from "../map.js";
import { note, together } from "../parts.js";
import { table } from "../table.js";

export function peopleMapCard(rows) {
  const about = note("Based on the entered location on every start.gg profile that has one.");
  return together(about, placeMap(rows, { name: "Place", count: "Players" }), table(rows));
}

export function venuesCard(rows) {
  return together(placeMap(rows, { name: "Venue", count: "Events" }), table(rows));
}
