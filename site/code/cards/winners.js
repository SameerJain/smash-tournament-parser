// Winners and Most played head-to-heads.

import { barList } from "../charts/bars.js";
import { rowsOf, setting } from "../page.js";
import { el, showSome, together } from "../parts.js";
import { openPopup } from "../popup.js";
import { table } from "../table.js";
import { openEventsOf, whoIn } from "./players.js";

const PLACES = ["1st", "2nd", "3rd", "4th", "5th", "7th", "Top 8s"];

// bars for everyone who's won, and a table with every top 8
export function winnersCard(rows) {
  const open = (row, column, opener) => {
    const placed = ({ Place: place }) => (column === "Top 8s" ? place && place <= 8 : place === parseInt(column, 10));
    openEventsOf(row, ` · ${column}`, placed, opener);
  };
  const list = table(rows, setting("Rows"), whoIn(PLACES, open));

  const won = rows.filter((row) => row["1st"]);
  if (!won.length) return list;
  const bars = showSome(won, (shown) =>
    barList(shown, {
      label: "Player",
      value: "1st",
      color: "var(--bar-wins)",
    }),
  );
  return together(el("h4", { textContent: "Most wins" }), bars, list);
}

export function headToHeadsCard(rows) {
  const sets = rowsOf("Head-to-head sets");
  const open = (row, column, opener) => {
    const theirs = sets.filter((set) => set._pair === row._pair);
    openPopup(`${row.Player} vs. ${row.Opponent} (${row.Sets})`, opener, table(theirs));
  };
  return table(rows, setting("Rows"), sets.length ? { columns: ["Sets"], open } : null);
}
