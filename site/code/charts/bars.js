// Bars that lie down, and a thin bar for every event in a year.

import { el, format } from "../parts.js";
import { clickable, explain, openEvent, scrollBox, svg } from "./svg.js";

// a bar for each row, with its name before it and words(row) after it. label and value are column names. clicking a bar
// calls onPick(row, bar), when there is one
export function barList(
  rows,
  { label, value, words = (row) => format(row[value]), pictureOf = () => null, color, onPick },
) {
  const most = Math.max(...rows.map((row) => row[value])) || 1;
  const longest = Math.max(...rows.map((row) => words(row).length));
  const box = el("div", { className: "bars" });
  box.style.setProperty("--color", color);
  box.style.setProperty("--room", `${longest * 0.6 + 1}em`); // what the longest bar leaves for its words

  for (const row of rows) {
    const bar = el(onPick ? "button" : "span", { className: "bar" }, el("i"), el("span", { textContent: words(row) }));
    bar.style.setProperty("--share", row[value] / most);
    if (onPick) {
      bar.type = "button";
      bar.ariaLabel = `${row[label]}: ${words(row)}`;
      bar.addEventListener("click", () => onPick(row, bar));
    }
    box.append(el("span", { className: "bar-name" }, row[label], pictureOf(row) ?? ""), bar);
  }
  return box;
}

// a thin bar for every event, as tall as its crowd. most is the biggest crowd on the page, so years compare
export function eventStrip(rows, most) {
  const height = 44;
  const step = 7;
  const width = rows.length * step;
  const chart = svg("svg", { viewBox: `0 0 ${width} ${height}`, class: "strip" });
  // drawn at its real size, so a bar is as tall in a quiet year as in a busy one
  chart.style.width = `${width}px`;
  chart.style.height = `${height}px`;

  rows.forEach((row, i) => {
    const barHeight = Math.max(2, (row.Players / most) * height);
    const spot = { x: i * step, y: height - barHeight, width: step - 2, height: barHeight };
    const bar = svg("rect", spot);
    explain(bar, [row.Event, `${row.Date} · ${row.Players} players`]);
    clickable(bar, () => openEvent(row));
    chart.append(bar);
  });
  return scrollBox(chart);
}
