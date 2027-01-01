// A list or a number that opens over the page.

import { el } from "./parts.js";

let popup = null;
let opener = null; // what opened it, which gets the focus back when it closes

export function openPopup(title, openedBy, ...content) {
  closePopup();
  opener = openedBy;

  const close = el("button", { type: "button", className: "popup-close", textContent: "✕", onclick: closePopup });
  close.setAttribute("aria-label", "Close");
  const heading = el("h3", { id: "popup-title", textContent: title });
  const panel = el("div", { className: "popup" }, el("div", { className: "popup-head" }, heading, close), ...content);
  panel.setAttribute("role", "dialog");
  panel.setAttribute("aria-modal", "true");
  panel.setAttribute("aria-labelledby", "popup-title");

  popup = el("div", { className: "popup-backdrop" }, panel);
  popup.addEventListener("click", (event) => {
    if (event.target === event.currentTarget) closePopup();
  });
  // the page behind it stops scrolling
  document.documentElement.classList.add("popup-open");
  document.addEventListener("keydown", closeOnEscape);
  document.body.append(popup);
  close.focus();
  return heading;
}

export function closePopup() {
  if (!popup) return;
  popup.remove();
  popup = null;
  document.documentElement.classList.remove("popup-open");
  document.removeEventListener("keydown", closeOnEscape);
  opener.focus();
}

function closeOnEscape(event) {
  if (event.key === "Escape") closePopup();
}
