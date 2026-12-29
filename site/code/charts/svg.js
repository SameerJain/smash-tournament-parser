// What every chart is drawn with: svg shapes, the box that follows the mouse, and dots and bars that open an event.

import { el } from "../parts.js";

export function svg(tag, attributes = {}, ...children) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  node.append(...children);
  return node;
}

export function text(x, y, words, attributes = {}) {
  return svg("text", { x, y, ...attributes }, words);
}

// a round number a little above the biggest value, so the numbers up the side are tidy
export function roundUp(value) {
  const step = 10 ** Math.floor(Math.log10(Math.max(value, 1)));
  return Math.ceil(value / step) * step;
}

// shows lines next to the mouse while it's over node
export function explain(node, lines) {
  const tip = document.getElementById("tip");
  node.addEventListener("mousemove", (event) => {
    tip.replaceChildren(...lines.map((line) => el("div", { textContent: line })));
    tip.hidden = false;
    tip.style.left = `${Math.min(event.clientX + 12, window.innerWidth - tip.offsetWidth - 8)}px`;
    tip.style.top = `${event.clientY + 14}px`;
  });
  node.addEventListener("mouseleave", () => {
    tip.hidden = true;
  });
}

// runs onPick on a click, or on Enter or Space once you've tabbed to it
export function clickable(node, onPick) {
  node.setAttribute("tabindex", "0");
  node.addEventListener("click", onPick);
  node.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" && event.key !== " ") return;
    event.preventDefault();
    onPick();
  });
}

export function openEvent(row) {
  const url = row["Event link"];
  if (/^https:\/\/www\.start\.gg\//.test(url)) window.open(url, "_blank", "noopener,noreferrer");
}

// a chart too wide for the card scrolls inside it
export function scrollBox(chart) {
  return el("div", { className: "scroll" }, chart);
}
