// The small pieces cards are built from.

import { setting } from "./page.js";

export function el(tag, properties = {}, ...children) {
  const node = Object.assign(document.createElement(tag), properties);
  node.append(...children);
  return node;
}

export function note(...words) {
  return el("p", { className: "note" }, ...words);
}

export function together(...parts) {
  return el("div", { className: "together" }, ...parts);
}

export function format(value) {
  if (value == null) return "";
  if (typeof value === "number") return Number.isInteger(value) ? String(value) : value.toFixed(1);
  return String(value);
}

// a link to start.gg, or to another page here. anything else stays plain text
export function link(words, url) {
  if (/^#\/[a-z0-9-]+$/.test(url ?? "")) return el("a", { href: url, textContent: words });
  if (/^https:\/\/www\.start\.gg\//.test(url ?? "")) return outsideLink(words, url);
  return document.createTextNode(words);
}

// a link that opens in a new tab
export function outsideLink(words, url) {
  return el("a", { href: url, textContent: words, target: "_blank", rel: "noopener noreferrer" });
}

// a character's picture from start.gg, or nothing when there isn't one
export function icon(url, alt = "") {
  if (!/^https:\/\/images\.start\.gg\//.test(url ?? "")) return null;
  return el("img", { src: url, alt, loading: "lazy", className: "icon" });
}

// a few more than the limit all show, since a button for two more rows is a waste of a click
export function fits(rows, shown) {
  return rows.length <= shown + 5;
}

export function showAllButton(rows, onclick) {
  return el("button", { type: "button", className: "more", textContent: `Show all ${rows.length}`, onclick });
}

// draws the first few rows with draw(rows), and a button that draws them all
export function showSome(rows, draw) {
  const shown = setting("Rows");
  if (fits(rows, shown)) return draw(rows);
  const box = el("div", {}, draw(rows.slice(0, shown)));
  box.append(showAllButton(rows, () => box.replaceChildren(draw(rows))));
  return box;
}
