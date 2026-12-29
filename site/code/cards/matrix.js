// The matchup matrix: each character against each other one, from the games where both were reported.

import { matchupRecords, shadeStrength } from "../logic.js";
import { followPicked, picked, setting } from "../page.js";
import { el, icon, note } from "../parts.js";
import { characterIcons } from "./characters.js";

export function matchupMatrix(games) {
  const box = el("div");
  followPicked(() => {
    const { names, records } = matchupRecords(games, picked, setting("Matrix characters"));
    if (names.length < 2)
      return box.replaceChildren(el("p", { textContent: "Not enough reported games for a matrix." }));

    box.replaceChildren(el("div", { className: "scroll" }, matrixTable(names, records)), colorKey());
    if (picked.size) box.prepend(note(`Showing ${[...picked].join(", ")}.`));
  });
  return box;
}

function matrixTable(names, records) {
  const icons = characterIcons();
  const pictureOf = (name) => icon(icons.get(name), name);
  const header = names.map((name) => el("th", { title: name }, pictureOf(name) ?? name));
  const lines = names.map((name) => {
    const head = el("th", { title: name }, pictureOf(name) ?? "", name);
    return el("tr", {}, head, ...names.map((other) => matrixCell(name, other, records)));
  });

  const top = el("tr", {}, el("th", { textContent: "vs" }), ...header);
  const matrix = el("table", { className: "matrix" }, el("thead", {}, top), el("tbody", {}, ...lines));
  matrix.addEventListener("click", (event) => {
    const cell = event.target.closest("td");
    if (cell) lightUp(matrix, cell);
  });
  return matrix;
}

// name's record against other, or a dash for a ditto and a dot when they never played
function matrixCell(name, other, records) {
  if (name === other) return el("td", { className: "empty", textContent: "—" });
  const record = records.get(`${name} vs ${other}`);
  if (!record) return el("td", { className: "empty", textContent: "·" });

  const [won, played] = record;
  const share = won / played;
  const cell = el("td", {
    textContent: `${Math.round(share * 100)}% (${played})`,
    title: `${name} vs ${other}: ${won}–${played - won} in ${played} games`,
  });
  shade(cell, share, played);
  return cell;
}

function shade(node, share, played) {
  node.classList.add(share >= 0.5 ? "good" : "bad");
  node.style.setProperty("--strength", shadeStrength(share, played));
}

// lights up a cell's row and column. a second click turns them off
function lightUp(matrix, cell) {
  const wasLit = cell.classList.contains("hl-cell");
  for (const node of matrix.querySelectorAll(".hl-line, .hl-cell")) node.classList.remove("hl-line", "hl-cell");
  if (wasLit) return;
  cell.classList.add("hl-cell");
  for (const node of cell.parentElement.children) node.classList.add("hl-line");
  for (const line of matrix.rows) line.children[cell.cellIndex].classList.add("hl-line");
}

function colorKey() {
  const key = el("div", { className: "matrix-key" }, "Win rate: ");
  for (const percent of [10, 30, 50, 70, 90]) {
    const swatch = el("span", { className: "swatch", textContent: `${percent}%` });
    shade(swatch, percent / 100, 10);
    key.append(swatch);
  }
  return key;
}
