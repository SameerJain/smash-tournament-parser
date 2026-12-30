// Charts over time: players at every event, and any one number by date. Both can have a play button that moves through
// the events in date order. The colors are named in theme.css.

import { groupBy } from "../logic.js";
import { el } from "../parts.js";
import { clickable, explain, openEvent, roundUp, svg, text } from "./svg.js";

const PHONE = matchMedia("(max-width: 640px)"); // the same as in style.css
const HEIGHT = 320;
const LEFT = 34;
const FLOOR = HEIGHT - 22;
const EVERYTHING_ELSE = "Everything else"; // what the backend calls the dots of the series without a line of their own

let chartCount = 0;

// Players at every event. Rows with the same _line share a color, and _joined ones are joined up. Each line also has
// its 10-event average, one straight trend line, and one for each year.
export function lineChart(rows) {
  const top = roundUp(Math.max(...rows.map((row) => row.Players)));
  const { chart, draw, revealTo } = timeChart(rows, top);

  // the lines with the most events first, and the gray one last
  const lines = [...groupBy(rows, (row) => row._line)];
  lines.sort(([nameA, a], [nameB, b]) => {
    if (nameA === EVERYTHING_ELSE) return 1;
    if (nameB === EVERYTHING_ELSE) return -1;
    return b.length - a.length;
  });
  const groups = {};
  lines.forEach(([name, events], i) => {
    groups[name] = lineOfEvents(events, lineColor(i, name), draw, top);
    chart.append(groups[name]);
  });
  chart.append(...biggestCrowd(rows, draw));

  const steps = inDateOrder(rows);
  const { tally, countUpTo } = attendanceTally(steps);
  const box = el("div");
  const player = playButton(steps, box, (i) => {
    const row = steps[i];
    revealTo(i < steps.length - 1 ? row : null);
    countUpTo(i);
    return `${row.Date} · ${row.Event} · ${row.Players} players`;
  });
  box.append(layerBoxes(chart), player, tally, chart, ...lineNames(chart, groups));
  return box;
}

// The value column by date, with a line for each _line. about(row) is what hovering a dot says. onStep, when there is
// one, adds a play button. It gets the event that's on, or null once it's at the end. above goes over the chart.
export function dateChart(rows, { value, about, onStep, above = [] }) {
  const top = roundUp(Math.max(...rows.map((row) => row[value]), 1));
  const { chart, draw, revealTo } = timeChart(rows, top);
  const steps = inDateOrder(rows);

  const groups = {};
  [...groupBy(steps, (row) => row._line)].forEach(([name, points], i) => {
    const path = svg("path", { d: pathThrough(points, (row) => row[value], draw) });
    const dots = points.map((row) => dot(row, row[value], about(row), draw));
    groups[name] = lineGroup(lineColor(i, name), draw, path, ...dots);
    chart.append(groups[name]);
  });

  const box = el("div");
  if (onStep) {
    const player = playButton(steps, box, (i) => {
      const row = i < steps.length - 1 ? steps[i] : null;
      revealTo(row);
      onStep(row);
      return about(steps[i]).join(" · ");
    });
    box.append(player);
  }
  box.append(...above, chart, ...lineNames(chart, groups));
  return box;
}

function inDateOrder(rows) {
  return [...rows].sort((a, b) => Date.parse(a.Date) - Date.parse(b.Date));
}

// ---- the empty chart

// an empty chart, what turns a date and a value into a spot on it, and revealTo(row), which hides everything after that
// event. revealTo(null) shows it all
function timeChart(rows, top) {
  const times = rows.map((row) => Date.parse(row.Date));
  const first = Math.min(...times);
  const last = Math.max(...times) + 1;
  const width = PHONE.matches ? 360 : 900; // a phone gets a narrow chart, so its words stay big enough to read
  const right = width - 10;
  const draw = {
    right,
    first,
    last,
    clipId: `chart-clip-${++chartCount}`,
    x: (time) => LEFT + ((time - first) / (last - first)) * (right - LEFT),
    y: (value) => FLOOR - (value / top) * (FLOOR - 10),
  };

  const shown = svg("rect", { x: 0, y: 0, width, height: HEIGHT });
  const revealTo = (row) => {
    shown.setAttribute("width", row ? draw.x(Date.parse(row.Date)) + 5 : width);
  };
  const chart = svg(
    "svg",
    { viewBox: `0 0 ${width} ${HEIGHT}` },
    ...yearBands(draw),
    ...grid(draw, top),
    ...yearLabels(draw),
    svg("clipPath", { id: draw.clipId }, shown),
  );
  return { chart, draw, revealTo };
}

function yearsOn({ first, last }) {
  const firstYear = new Date(first).getUTCFullYear();
  const count = new Date(last).getUTCFullYear() - firstYear + 1;
  return Array.from({ length: count }, (_, i) => firstYear + i);
}

// a faint band behind every other year
function yearBands(draw) {
  const everyOther = yearsOn(draw).filter((year, i) => i % 2 === 1);
  return everyOther.map((year) => {
    const start = draw.x(Date.UTC(year, 0, 1));
    const end = draw.x(Math.min(draw.last, Date.UTC(year + 1, 0, 1)));
    return svg("rect", { x: start, y: 6, width: end - start, height: FLOOR - 6, class: "band" });
  });
}

function grid({ y, right }, top) {
  return [0, 1, 2, 3, 4].flatMap((quarter) => {
    const value = (top / 4) * quarter;
    return [
      svg("line", { x1: LEFT, x2: right, y1: y(value), y2: y(value), class: "grid" }),
      text(LEFT - 6, y(value) + 4, Math.round(value), { "text-anchor": "end" }),
    ];
  });
}

// each year where it starts, or every other one when there are too many to fit
function yearLabels(draw) {
  const [, ...years] = yearsOn(draw);
  const step = years.length * 36 > draw.right ? 2 : 1;
  return years
    .filter((year, i) => i % step === 0)
    .map((year) => text(draw.x(Date.UTC(year, 0, 1)), HEIGHT - 6, year, { "text-anchor": "middle" }));
}

// ---- what's on it

// there are eight line colors in theme.css, and they start over after the last
function lineColor(i, name) {
  return name === EVERYTHING_ELSE ? "var(--chart-rest)" : `var(--chart-${(i % 8) + 1})`;
}

function lineGroup(color, { clipId }, ...shapes) {
  const group = svg("g", { "clip-path": `url(#${clipId})`, class: "line" }, ...shapes);
  group.style.setProperty("--color", color);
  return group;
}

function pathThrough(rows, valueOf, { x, y }) {
  const spots = rows.map((row, i) => `${x(Date.parse(row.Date)).toFixed(1)},${y(valueOf(row, i)).toFixed(1)}`);
  return `M${spots.join("L")}`;
}

function dot(row, value, about, { x, y }) {
  const node = svg("circle", { cx: x(Date.parse(row.Date)), cy: y(value), r: 3, class: "dot" });
  explain(node, about);
  clickable(node, () => openEvent(row));
  return node;
}

function lineOfEvents(events, color, draw, top) {
  const group = lineGroup(color, draw);
  if (events.some((row) => row._joined)) {
    group.append(svg("path", { d: pathThrough(events, (row) => row.Players, draw), class: "raw" }));
  }
  for (const row of events) {
    group.append(dot(row, row.Players, [row.Event, `${row.Date} · ${row.Players} players`], draw));
  }

  const ordered = inDateOrder(events);
  // the average of an event and the nine before it, or as many as there are
  const averageSoFar = (row, i) => {
    const lastTen = ordered.slice(Math.max(0, i - 9), i + 1);
    return lastTen.reduce((sum, event) => sum + event.Players, 0) / lastTen.length;
  };
  group.append(svg("path", { d: pathThrough(ordered, averageSoFar, draw), class: "average" }));

  if (ordered.length < 2) return group;
  const [first, last] = [ordered[0], ordered.at(-1)].map((row) => Date.parse(row.Date));
  group.append(trendLine(ordered, first, last, draw, top, "trend"));
  for (const [year, itsEvents] of groupBy(ordered, (row) => Number(row.Date.slice(0, 4)))) {
    if (itsEvents.length < 2) continue;
    const start = Math.max(Date.UTC(year, 0, 1), draw.first);
    const end = Math.min(Date.UTC(year + 1, 0, 1), draw.last);
    const line = trendLine(itsEvents, start, end, draw, top, "year-trend");
    group.append(line, triangle(line, 1), triangle(line, 2));
  }
  return group;
}

// the straight line that fits the events best, from one time to another
function trendLine(events, from, to, { x, y }, top, name) {
  const times = events.map((row) => Date.parse(row.Date));
  const meanTime = times.reduce((sum, time) => sum + time, 0) / times.length;
  const meanPlayers = events.reduce((sum, row) => sum + row.Players, 0) / events.length;
  let across = 0;
  let up = 0;
  events.forEach((row, i) => {
    across += (times[i] - meanTime) ** 2;
    up += (times[i] - meanTime) * (row.Players - meanPlayers);
  });
  const slope = across ? up / across : 0; // flat when they're all on one day
  // it can run over the top or under the floor on a few events, so its ends stay on the chart
  const heightAt = (time) => y(Math.min(top, Math.max(0, meanPlayers + slope * (time - meanTime))));
  return svg("line", { x1: x(from), y1: heightAt(from), x2: x(to), y2: heightAt(to), class: name });
}

// the little triangle on end 1 or 2 of a year's trend line
function triangle(line, end) {
  const x = Number(line.getAttribute(`x${end}`));
  const y = Number(line.getAttribute(`y${end}`));
  return svg("polygon", { points: `${x},${y - 6} ${x - 5},${y + 4} ${x + 5},${y + 4}`, class: "year-trend" });
}

function biggestCrowd(rows, { x, y, right }) {
  const biggest = rows.reduce((best, row) => (row.Players > best.Players ? row : best));
  const cx = x(Date.parse(biggest.Date));
  const cy = y(biggest.Players);
  const [side, gap] = cx < right / 2 ? ["start", 9] : ["end", -9]; // the words go where there's room
  const room = PHONE.matches ? 14 : 40;
  const name = biggest.Event.length > room ? `${biggest.Event.slice(0, room).trim()}…` : biggest.Event;
  const words = `max ${biggest.Players} · ${name} (${biggest.Date})`;
  return [
    svg("circle", { cx, cy, r: 5, class: "top-dot" }),
    text(cx + gap, Math.max(12, cy + 4), words, { class: "top-words", "text-anchor": side }),
  ];
}

// ---- around it

// the names of the lines, when there's more than one. clicking a name fades the others
function lineNames(chart, groups) {
  const names = Object.keys(groups);
  if (names.length < 2) return [];
  const legend = el("div", { className: "line-legend" });
  for (const name of names) {
    const swatch = el("i");
    swatch.style.setProperty("--color", groups[name].style.getPropertyValue("--color"));
    const button = el("button", { type: "button" }, swatch, name);
    button.addEventListener("click", () => {
      const on = !button.classList.contains("on");
      for (const other of [...legend.children, ...Object.values(groups)]) other.classList.remove("on");
      chart.classList.toggle("focused", on);
      button.classList.toggle("on", on);
      groups[name].classList.toggle("on", on);
    });
    legend.append(button);
  }
  return [legend];
}

// what each box above the chart hides, and the color of both
const LAYERS = {
  entrants: [".raw, .dot, .top-dot, .top-words", "var(--chart-1)"],
  "10-event average": [".average", "var(--chart-average)"],
  "whole trend": [".trend", "var(--chart-trend)"],
  "yearly trends": [".year-trend", "var(--chart-year)"],
};

function layerBoxes(chart) {
  const boxes = Object.entries(LAYERS).map(([name, [shapes, color]]) => {
    const tick = el("input", { type: "checkbox", checked: true });
    tick.addEventListener("change", () => {
      for (const shape of chart.querySelectorAll(shapes)) shape.style.display = tick.checked ? "" : "none";
    });
    const label = el("label", {}, tick, ` ${name}`);
    label.style.setProperty("--color", color);
    return label;
  });
  return el("div", { className: "toggles" }, "Show: ", ...boxes);
}

// the totals under the entrants chart, and countUpTo(i), which moves them to an event
function attendanceTally(steps) {
  const tally = el("dl", { className: "tally" });
  const countUpTo = (i) => {
    const crowds = steps.slice(0, i + 1).map((row) => row.Players);
    const total = crowds.reduce((sum, players) => sum + players, 0);
    const totals = {
      Events: crowds.length.toLocaleString(),
      "Total entrants": total.toLocaleString(),
      "Average entrants": Math.round(total / crowds.length).toLocaleString(),
      "Biggest bracket": Math.max(...crowds).toLocaleString(),
      "Unique players": `~${(steps[i]._distinct ?? 0).toLocaleString()}`,
    };
    const items = Object.entries(totals).map(([label, value]) =>
      el("div", {}, el("dt", { textContent: label }), el("dd", { textContent: value })),
    );
    tally.replaceChildren(...items);
  };
  return { tally, countUpTo };
}

// a play button, a slider and a speed. showStep(i) draws event i and returns the words next to the slider. playing stops
// by itself once box, which the chart is in, is off the page
function playButton(steps, box, showStep) {
  const lastStep = steps.length - 1;
  const play = el("button", { type: "button", className: "play", textContent: "Play" });
  const slider = el("input", { type: "range", min: "0", max: String(lastStep) });
  slider.setAttribute("aria-label", "Move through the events");
  const speeds = ["0.25", "0.5", "1", "2"].map((times) => el("option", { value: times, textContent: `${times}x` }));
  const speed = el("select", {}, ...speeds);
  speed.value = "1";
  speed.setAttribute("aria-label", "Playback speed");
  const now = el("span");
  now.setAttribute("aria-live", "polite");

  const goTo = (i) => {
    slider.value = String(i);
    now.textContent = showStep(i);
  };
  let timer = null;
  const stop = () => {
    clearInterval(timer);
    timer = null;
    play.textContent = "Play";
  };
  // the compare page can have over a thousand events, so playing moves several at a time there
  const stride = Math.max(1, Math.round(steps.length / 200));
  const start = () => {
    clearInterval(timer);
    play.textContent = "Pause";
    timer = setInterval(
      () => {
        const next = Math.min(Number(slider.value) + stride, lastStep);
        if (document.contains(box)) goTo(next);
        if (next === lastStep || !document.contains(box)) stop();
      },
      100 / Number(speed.value),
    );
  };

  play.addEventListener("click", () => {
    if (timer) return stop();
    if (Number(slider.value) === lastStep) goTo(0);
    start();
  });
  speed.addEventListener("change", () => {
    if (timer) start();
  });
  slider.addEventListener("input", () => {
    stop();
    goTo(Number(slider.value));
  });

  goTo(lastStep);
  return el("div", { className: "playbar" }, play, slider, el("label", {}, "Speed ", speed), now);
}
