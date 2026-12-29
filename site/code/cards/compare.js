// The cards that put series side by side: the entrants chart, with boxes to compare a few on the Compare series page,
// and the average crowd at each one.

import { barList } from "../charts/bars.js";
import { lineChart } from "../charts/lines.js";
import { compare, groupBy, playersByEvent, seriesLines, seriesTotals } from "../logic.js";
import { canSayWho, detailRows, followPicked, picked, redrawPicked, rowsOf, setting, showing } from "../page.js";
import { el, format, note, showSome, together } from "../parts.js";
import { table } from "../table.js";

export function entrantsCard(rows) {
  const comparing = showing.page.Kind === "compare" && setting("Compare series") && canSayWho();
  return comparing ? compareSeries(rows) : lineChart(rows);
}

function compareSeries(chartRows) {
  const events = rowsOf("Every event");
  const bySeries = [...groupBy(events, (event) => event.Series)];
  bySeries.sort(([nameA, a], [nameB, b]) => b.length - a.length || compare(nameA, nameB));

  const boxes = el("div", { className: "series-boxes" });
  const ticks = bySeries.map(([name, its]) => {
    const tick = el("input", { type: "checkbox", value: name });
    tick.addEventListener("change", () => {
      if (tick.checked) picked.add(name);
      else picked.delete(name);
      redrawPicked();
    });
    boxes.append(el("label", {}, tick, ` ${name} (${its.length})`));
    return tick;
  });
  const untickAll = () => {
    picked.clear();
    redrawPicked();
  };
  const clear = el("button", { type: "button", className: "more", textContent: "Clear", onclick: untickAll });

  const shown = el("div");
  followPicked(() => {
    for (const tick of ticks) tick.checked = picked.has(tick.value);
    if (!picked.size) return shown.replaceChildren(lineChart(chartRows));

    const names = ticks.map((tick) => tick.value).filter((name) => picked.has(name));
    const chosen = events.filter((event) => picked.has(event.Series));
    const players = playersByEvent(detailRows("Event players"));
    shown.replaceChildren(
      lineChart(seriesLines(chosen, players)),
      note("Together counts each player once, however many of these series they went to."),
      table(seriesTotals(names, chosen, players)),
    );
  });
  return el("div", {}, el("h4", { textContent: "Compare series" }), boxes, clear, shown);
}

export function seriesCard(rows) {
  const byAverage = [...rows].sort((a, b) => b.Average - a.Average);
  const chart = showSome(byAverage, (shown) =>
    barList(shown, {
      label: "Series",
      value: "Average",
      color: "var(--bar-games)",
      words: (row) => `${format(row.Average)} over ${row.Events} events`,
    }),
  );
  return together(el("h4", { textContent: "Average players at an event" }), chart, table(rows));
}

export function numberedRunsCard(rows) {
  return rows.length > 1 ? seriesCard(rows) : table(rows);
}
