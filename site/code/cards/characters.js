// Win rates, shares by year, and one character's matchups. The matrix is in matrix.js.

import { barList } from "../charts/bars.js";
import { dateChart } from "../charts/lines.js";
import { charactersIn, countOf, inPicked, opponentsOf, sharesByYear } from "../logic.js";
import { followPicked, picked, rowsOf, setting } from "../page.js";
import { el, icon, note, showSome, together } from "../parts.js";
import { table } from "../table.js";

export function charactersCard(rows) {
  const coverage = note(`${rows[0]._both_pct}% of scored games have both characters reported.`);
  const fewest = setting("Win rate games");
  const enough = rows
    .filter((row) => row.Games >= fewest)
    .sort((a, b) => b["Game win %"] - a["Game win %"] || b.Games - a.Games);
  if (!enough.length) return together(coverage, table(rows));

  const bars = showSome(enough, (shown) =>
    barList(shown, {
      label: "Character",
      value: "Game win %",
      color: "var(--bar-rate)",
      words: (row) => `${row["Game win %"]}% (${row.Games})`,
      pictureOf: (row) => icon(row["Character icon"]),
    }),
  );
  return together(coverage, el("h4", { textContent: `Win rate (${fewest}+ games)` }), bars, table(rows));
}

const MOST_LINES = 5;

// a chart of a few characters' share of each year's picks, with boxes to choose them, and a table with everyone's
export function charactersByYear(rows) {
  const shares = sharesByYear(rows);
  const list = table(withIcons(shares, "Character"));
  const years = [...new Set(rows.map((row) => row.Year))];
  if (years.length < 2) return list;

  const boxes = el("div", { className: "character-boxes" });
  const ticks = shares.map(({ Character: name }, i) => {
    const tick = el("input", { type: "checkbox", value: name, checked: i < MOST_LINES, onchange: () => drawLines() });
    boxes.append(el("label", {}, tick, ` ${name}`));
    return tick;
  });

  const chart = el("div");
  const drawLines = () => {
    const chosen = ticks.filter((tick) => tick.checked).map((tick) => tick.value);
    for (const tick of ticks) tick.disabled = !tick.checked && chosen.length >= MOST_LINES;
    const lines = shares.filter((row) => chosen.includes(row.Character));
    const points = lines.flatMap((row) =>
      // the middle of the year, since the chart marks where each one starts
      years.map((year) => ({ Date: `${year}-07-01`, _line: row.Character, "Share %": row[`${year} %`] })),
    );
    const about = (row) => [row._line, `${row.Date.slice(0, 4)}: ${row["Share %"]}% of picks`];
    chart.replaceChildren(dateChart(points, { value: "Share %", about }));
  };
  drawLines();
  const title = `Choose up to ${MOST_LINES} of ${countOf(shares.length, "character")}`;
  const picker = el("details", {}, el("summary", { textContent: title }), boxes);
  return together(picker, chart, list);
}

// a character to pick, and its record against everyone else
export function characterMatchups(games) {
  const picker = el("select", { onchange: () => drawList() });
  const list = el("div");

  const drawList = () => {
    const opponents = opponentsOf(inPicked(games, picked), picker.value);
    const nobody = el("p", { textContent: "No reported games against another character." });
    list.replaceChildren(opponents.length ? table(withIcons(opponents, "Opponent")) : nobody);
  };
  followPicked(() => {
    // ticking a series can drop the character showing, and then the most played one takes over
    const showing = picker.value;
    const names = charactersIn(inPicked(games, picked));
    picker.replaceChildren(...names.map((name) => el("option", { value: name, textContent: name })));
    if (names.includes(showing)) picker.value = showing;
    drawList();
  });
  return el("div", {}, el("label", {}, "Character: ", picker), list);
}

// each character's picture, from the Characters card when there is one
export function characterIcons() {
  return new Map(rowsOf("Characters").map((row) => [row.Character, row["Character icon"]]));
}

// the same rows with a picture for the character in column
function withIcons(rows, column) {
  const icons = characterIcons();
  return rows.map((row) => ({ ...row, [`${column} icon`]: icons.get(row[column]) }));
}
