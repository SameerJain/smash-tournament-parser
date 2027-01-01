// Every table: it sorts by a column when its name is clicked, and shows the first few rows until asked for all.

import { compare } from "./logic.js";
import { setting } from "./page.js";
import { el, fits, format, icon, link, showAllButton } from "./parts.js";

const VIEW_COLUMNS = ["Game", "Where", "Weeks"];
const DAY_COLUMNS = ["Date", "First", "Latest", "Last met"];

// marks the tables too wide for their box, and style.css stacks those on a phone. waiting a frame lets the page settle, so
// this isn't told about its own change halfway through
const boxes = new ResizeObserver((entries) =>
  requestAnimationFrame(() => {
    const targets = entries.map((entry) => entry.target);
    for (const box of targets) box.classList.remove("stacked");
    const wide = targets.filter((box) => box.scrollWidth > box.clientWidth);
    for (const box of wide) box.classList.add("stacked");
  }),
);

// pick, when there is one, is { columns, open }: numbers in those columns are buttons, and open(row, column, button)
// lists what's behind one
export function table(rows, shown = setting("Rows"), pick = null) {
  const columns = Object.keys(rows[0]).filter(isShown);
  let showAll = fits(rows, shown);
  let search = "";
  let sortedBy = null;
  let ascending = false;

  const list = el("div");
  const drawTable = () => {
    let visible = showAll ? rows : rows.slice(0, shown);
    if (search) visible = rows.filter((row) => String(row.Player).toLowerCase().includes(search));

    const header = columns.map((column) => el("th", { textContent: column, onclick: () => sortBy(column) }));
    const lines = visible.map((row) => el("tr", {}, ...columns.map((column) => cell(row, column, pick))));
    const drawn = el("table", {}, el("thead", {}, el("tr", {}, ...header)), el("tbody", {}, ...lines));
    const box = el("div", { className: "scroll" }, drawn);
    list.replaceChildren(box);
    boxes.observe(box);

    if (!showAll && !search) {
      const showThemAll = () => {
        showAll = true;
        drawTable();
      };
      list.append(showAllButton(rows, showThemAll));
    }
  };

  // numbers go biggest first and words a to z, and the other way on a second click
  const sortBy = (column) => {
    if (column === sortedBy) {
      ascending = !ascending;
    } else {
      const sample = rows.find((row) => row[column] != null)?.[column];
      ascending = typeof sample !== "number";
    }
    sortedBy = column;
    rows = [...rows].sort((a, b) => compare(a[column], b[column]) * (ascending ? 1 : -1));
    drawTable();
  };

  drawTable();
  if (showAll || !columns.includes("Player")) return el("div", {}, list);
  const box = searchBox("Search players", (words) => {
    search = words;
    drawTable();
  });
  return el("div", {}, box, list);
}

export function searchBox(label, onSearch) {
  const box = el("input", { type: "search", className: "search", placeholder: label });
  box.setAttribute("aria-label", label);
  box.addEventListener("input", () => onSearch(box.value.trim().toLowerCase()));
  return box;
}

// columns starting with _ are for the code, and "Player link" and "Main icon" go with the column they're named after
function isShown(column) {
  return !VIEW_COLUMNS.includes(column) && !column.startsWith("_") && !/ (link|icon)$/.test(column);
}

// 2026-12-29 with a bold year, so a list of dates is quicker to scan
function boldYear(date) {
  const [year, ...rest] = format(date).split("-");
  return el("span", {}, el("b", { textContent: year }), rest.map((part) => `-${part}`).join(""));
}

function cell(row, column, pick) {
  const value = row[column];
  const td = el("td");
  td.dataset.column = column;
  if (DAY_COLUMNS.includes(column)) td.className = "day";
  if (String(value).length > 30) td.className = "long";

  if (pick?.columns.includes(column) && value) {
    const button = el("button", { type: "button", className: "cell-pick", textContent: format(value) });
    button.addEventListener("click", () => pick.open(row, column, button));
    td.append(button);
    return td;
  }

  const picture = icon(row[`${column} icon`]);
  if (picture) td.append(picture);
  const url = row[`${column} link`];
  td.append(DAY_COLUMNS.includes(column) && !url ? boldYear(value) : link(format(value), url));
  if (column === "Year" && value === new Date().getFullYear()) {
    td.className = "day";
    td.append(" ", el("small", { textContent: "so far" }));
  }
  return td;
}
