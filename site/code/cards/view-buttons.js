// The buttons that pick a game, offline or online, and on or off weeks, with the numbers for what's picked.

import { VIEW_NAMES } from "../../words.js";
import { findView, rowsOf, showing } from "../page.js";
import { el } from "../parts.js";
import { numberTiles } from "./numbers.js";

export function viewButtons(views) {
  const { view } = showing;
  const ofGame = views.filter((row) => row.Game === view.Game);
  const heldThere = ofGame.filter((row) => row.Where === view.Where);
  const rows = [choices("Game", views), choices("Weeks", heldThere), choices("Where", ofGame)];
  return el("div", {}, ...rows.filter(Boolean), numberTiles(rowsOf("Numbers")));
}

// a button for each value in a column. it keeps the other picks when it can. one choice isn't a choice, so it's left out
function choices(column, views) {
  const values = [...new Set(views.map((row) => row[column]))];
  if (values.length < 2) return null;
  const links = values.map((value) => {
    const wanted = { ...showing.view, [column]: value };
    const { Game, Where, Weeks } = findView(showing.book.Views, wanted.Game, wanted.Where, wanted.Weeks);
    const href = `#/${showing.page.Slug}/${encodeURIComponent(Game)}/${Where}/${Weeks}`;
    const picked = value === showing.view[column];
    return el("a", { href, textContent: VIEW_NAMES[value] ?? value, ariaCurrent: picked ? "page" : null });
  });
  return el(
    "div",
    { className: "view-row" },
    el("span", { className: "view-label", textContent: column }),
    el("div", { className: "view-choices" }, ...links),
  );
}

// what's picked in a few words, like "Ultimate · On weeks only"
export function viewInWords() {
  const { view, book } = showing;
  const hasChoice = (column) => new Set(book.Views.map((row) => row[column])).size > 1;
  const picks = ["Weeks", "Where"].filter(hasChoice).map((column) => VIEW_NAMES[view[column]] ?? view[column]);
  return [view.Game, ...picks].join(" · ");
}
