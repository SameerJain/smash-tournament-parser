// The menu that jumps to a card, and the Menu and Dark buttons.

import { el } from "./parts.js";

let watcher = null; // sees which card is being read, and each page gets a new one

// groups are a heading and its cards, each as { title, card }
export function drawMenu(viewing, groups) {
  const links = new Map();
  const lists = groups.map(([heading, cards]) => [
    el("div", { className: "menu-head", textContent: heading }),
    ...cards.map(({ title, card }) => {
      const jump = () => card.scrollIntoView({ behavior: "smooth" });
      const link = el("button", { type: "button", className: "menu-link", textContent: title, onclick: jump });
      links.set(card, link);
      return link;
    }),
  ]);
  const picks = el("div", { className: "menu-viewing" }, el("small", { textContent: "Viewing" }), viewing);
  document.getElementById("menu").replaceChildren(picks, ...lists.flat());
  followReading(links);
}

// marks the card that's near the top of the screen, and keeps its link in sight
function followReading(links) {
  const menu = document.getElementById("menu");
  watcher?.disconnect();
  watcher = new IntersectionObserver(
    (entries) => {
      const reading = entries.find((entry) => entry.isIntersecting);
      if (!reading) return;
      for (const [card, link] of links) link.ariaCurrent = card === reading.target ? "true" : null;
      const link = links.get(reading.target);
      menu.scrollTo({
        top: link.offsetTop - menu.clientHeight / 2,
        left: link.offsetLeft - (menu.clientWidth - link.offsetWidth) / 2,
      });
    },
    { rootMargin: "-15% 0px -75% 0px" },
  );
  for (const card of links.keys()) watcher.observe(card);
}

export function setupMenuButton() {
  const button = document.getElementById("menu-button");
  button.addEventListener("click", () => {
    const hidden = document.body.classList.toggle("no-menu");
    button.setAttribute("aria-expanded", String(!hidden));
  });
}

export function setupDarkButton() {
  const theme = savedTheme() ?? (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  setTheme(theme);
  document.getElementById("dark-button").addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    setTheme(next);
    try {
      localStorage.setItem("theme", next);
    } catch {
      // private windows can refuse storage, and the button still works for this visit
    }
  });
}

function setTheme(theme) {
  const other = theme === "dark" ? "light" : "dark";
  const button = document.getElementById("dark-button");
  document.documentElement.dataset.theme = theme;
  button.textContent = other === "dark" ? "Dark" : "Light";
  button.setAttribute("aria-label", `Switch to ${other} theme`);
}

function savedTheme() {
  try {
    return localStorage.getItem("theme");
  } catch {
    return null;
  }
}
