// Starts the site: loads the page the address asks for, and draws the top of it. sections.js draws the rest.
//
// data/_pages.xlsx lists the pages and has the site's settings. Each page's numbers are in data/<page>.xlsx, which
// backend/stats.py makes. The address says what's showing: #/<page>/<game>/<where>/<weeks>, like
// #/the-den/Ultimate/Both/All

import { DESIGN, THEME } from "../design.js";
import { drawLinks } from "./links.js";
import { setupDarkButton, setupMenuButton } from "./menu.js";
import { findView, setting, show, showing, site } from "./page.js";
import { el } from "./parts.js";
import { closePopup } from "./popup.js";
import { drawSections } from "./sections.js";
import { readWorkbook } from "./xlsx.js";

let newestLoad = 0; // keeps a slow page from drawing over one that was opened after it

setupDarkButton();
setupMenuButton();
start();

async function start() {
  await loadDesign();
  const pages = await load("_pages");
  drawLinks(pages?.Clips);
  if (!pages) return;
  site.settings = pages["Site settings"][0];
  site.pages = pages.Pages;
  if (!site.pages.length) {
    showError("There are no pages yet. Check config.toml, then run python backend/update.py.");
    return;
  }
  window.addEventListener("hashchange", openPage);
  await openPage();
}

// the new design is a second stylesheet over style.css, so classic is the site without it
async function loadDesign() {
  document.documentElement.dataset.design = DESIGN;
  document.documentElement.dataset.colors = THEME;
  if (DESIGN === "classic") return;
  const sheet = el("link", { rel: "stylesheet", href: "code/new-design.css" });
  const loaded = new Promise((done) => {
    sheet.onload = sheet.onerror = done;
  });
  document.head.append(sheet);
  await loaded;
}

// a file in data/, or null and a message on the page when it isn't there
async function load(name) {
  try {
    return await readWorkbook(`data/${name}.xlsx`);
  } catch (error) {
    console.error(error);
    showError("Couldn't load the numbers. Run python backend/update.py, then reload.");
    return null;
  }
}

function showError(message) {
  document.getElementById("cards").replaceChildren(el("div", { className: "card", textContent: message }));
}

async function openPage() {
  const thisLoad = ++newestLoad;
  const [slug, ...wanted] = partsOfAddress();
  let page = site.pages.find((row) => row.Slug === slug);
  if (!page) {
    page = site.pages[0];
    history.replaceState(null, "", `#/${page.Slug}`);
  }

  const book = page === showing.page ? showing.book : await load(page.Slug);
  if (!book || thisLoad !== newestLoad) return;
  closePopup();
  show(page, book, findView(book.Views, ...wanted));
  drawHeader();
  drawSections();
}

function partsOfAddress() {
  try {
    return location.hash.replace(/^#\/?/, "").split("/").map(decodeURIComponent);
  } catch {
    return []; // a stray % in a link someone typed
  }
}

function drawHeader() {
  const { page, view } = showing;
  const about = page.About || setting("Description");
  document.documentElement.dataset.game = THEME ? "" : view.Game; // a theme takes the place of the games' colors
  document.title = [...new Set([page.Page, setting("Name")])].join(" | ");
  const name = document.getElementById("project-name");
  name.textContent = setting("Name");
  name.hidden = setting("Name") === page.Page; // a site with one series is named after it
  document.getElementById("title").textContent = page.Page;
  document.getElementById("lede").textContent = about;
  document.getElementById("lede").hidden = !about;
  document.getElementById("updated").textContent = `Data from start.gg, updated ${setting("Updated")}`;

  const picker = document.getElementById("pages");
  const options = site.pages.map(({ Slug, Page, Events }) =>
    el("option", { value: Slug, textContent: `${Page} (${Events})` }),
  );
  picker.replaceChildren(...options);
  picker.value = page.Slug;
  picker.parentElement.hidden = site.pages.length < 2;
  picker.onchange = () => {
    location.hash = `#/${picker.value}`;
  };
}
