// The site. data/_pages.xlsx lists the pages and site settings; each page's numbers are in
// data/<page>.xlsx, which backend/stats.py makes.
//
// The address says what's showing: #/<page>/<game>/<where>/<weeks>, like
// #/the-den/Ultimate/Both/All

import { readWorkbook } from "./xlsx.js";
import { barChart, dateChart, eventStrip, lineChart, sideBars } from "./charts.js";
import { placeMap } from "./map.js";
// the counting behind the clicks, kept apart from the page so it can be tested on its own
import {
  charactersIn,
  compare,
  datesOf,
  detailRowsForView,
  eventsByPerson as groupEventsByPerson,
  inPicked,
  inRetentionGroup,
  lastYearBefore,
  matchupRecords,
  opponentsOf,
  playersByEvent as playersByEventFromRows,
  seriesLines,
  seriesTotals,
  sharesByYear,
  totalsUpTo,
  winnersUpTo,
  yearsPlayed,
} from "./logic.js";

// the sections of a page, and the cards in each. every card is a sheet in the page's Excel file,
// and a card whose sheet is not in the file (or has no rows in this view) is left out, along
// with its section if it is the only one. that is how config.toml's [sections] switches take
// effect on the site
const SECTIONS = [
  ["Next event", ["Next event"]],
  ["By the numbers", ["By the numbers", "Numbers"]],
  ["History", ["Series history", "Numbered runs"]],
  [
    "Entrants",
    [
      "Entrants",
      "Years",
      "Biggest brackets",
      "Cumulative unique players",
      "Map of where people are from",
      "Newcomers by year",
      "Events attended",
      "Return visits",
      "First and second visits",
      "Retention",
      "Usual venue by year",
      "Venues",
      "By month",
      "By weekday",
      "Recent results",
    ],
  ],
  ["Winners", ["Winners", "Consecutive wins", "First tournament wins"]],
  [
    "Characters",
    [
      "Characters",
      "One character's matchups",
      "Matchup matrix",
      "Characters by year",
    ],
  ],
  [
    "Competition",
    [
      "Most played head-to-heads",
      "Consistency",
      "Set records",
      "Upsets",
      "Notable upsets",
      "Side events",
      "Doubles",
      "Doubles results",
      "Doubles wins by partner",
    ],
  ],
  ["Community", ["Most events", "Plays elsewhere too", "Series", "Also plays at", "TOs"]],
  ["Full list", ["Every event"]],
  ["Where the numbers come from", ["Where the numbers come from"]],
];

const CARD_NOTES = {
  "By the numbers":
    "Totals for the whole page, whichever game and offline/online and " +
    "on/off-week picks are made below.",
  Numbers: "The numbers for the game, offline/online and weeks picked above.",
  "Numbered runs":
    "Each run is one count up from #1 under one name. A series that started over " +
    "or changed its name has a row for each run.",
  "Consecutive wins":
    "At least two singles wins in a row in the same series, in these picks. " +
    "A missing winner breaks the run. Players can appear more than once.",
  "Characters by year":
    "Each number is the character's share of that year's character " +
    "picks, not of all games played. A game can count twice when both " +
    "players picked a character.",
  Characters:
    "Players is how many different people picked the character, so when " +
    "it's one or two, the win rate is mostly about them. Low and high " +
    "are the 95% range: where the win rate would probably end up with a " +
    "lot more games.",
  "One character's matchups":
    "A character's record against each other character, in games where " +
    "both players picked one. Dittos and Random are left out.",
  "Cumulative unique players":
    "How many different people had played by each event. It only goes up, " +
    "since each event adds its first-timers.",
  Doubles:
    "Doubles stays separate from singles. The same two players are one " +
    "team, and a new partner makes a new team. A team missing one of its " +
    "players on start.gg isn't listed, and DQs don't count.",
  "First and second visits":
    "Every bracket entered that year, split by whether it was that player's " +
    "1st time in these picks, their 2nd, or a later one.",
  "Series history":
    "The number in each event's name, so a line climbs as a series goes on " +
    "and drops if it starts over. The numbers are what TOs typed. Off weeks " +
    "and series that don't number their events aren't on the chart. The " +
    "totals and winners count every game and every bracket, whichever picks are made.",
  "Notable upsets":
    "The chance is from a rating of each player's singles results before that " +
    "day, and both players needed a good number of them. Only sets in this " +
    "data count, so someone who mostly plays elsewhere can be better than " +
    "their rating says.",
  "Usual venue by year":
    "Where most events were that year. Online events count as one place. " +
    "Average is players per event across the whole year.",
  "Newcomers by year":
    "A newcomer's first recorded event in this view. Returned means " +
    "they played another event in this view, including later years.",
  Consistency:
    "Singles brackets only, for players who've entered at least 10. " +
    "Making top 8 at a small bracket still counts as making top 8.",
  "First tournament wins":
    "Each player's earliest recorded singles win in these picks. " +
    "Earlier results outside these picks aren't counted.",
  "Return visits":
    "How many players entered a 2nd, 3rd, 5th time in these picks, and so on. " +
    "Conversion is the share of the row above who got this far.",
  Retention:
    "Kept played last year and this year. Back played before but " +
    "skipped last year. Lapsed played last year but not this year. " +
    "Retention % is the share of last year's players who were kept.",
  "Most played head-to-heads":
    "Sets and games won between the two players in this view. " +
    "Games come from set scores, so a set entered without a score still " +
    "counts as a set played, just with no games.",
  "Most events":
    "Brackets entered in these picks, counting each player once per bracket.",
  "Plays elsewhere too":
    "Players from this series who also enter other series, with their " +
    "brackets, wins and top 8s across all of them together.",
  "Matchup matrix":
    "Each cell is the row character's record against the column " +
    "character, in games where both players picked a character. " +
    "The number in brackets is games played. Dittos show " +
    "a dash and Random is left out. Click a cell to light " +
    "up its row and column.",
};

// what a click shows on the cards that can say who is behind a number. these need the Event players sheet, so
// with it switched off in config.toml the cards don't offer it
const WHO_HINTS = {
  "Newcomers by year": "Click a bar to see who.",
  "Events attended": "Click a bar to see who.",
  "Return visits": "Click a count to see who.",
  Retention: "Click a count to see who.",
  "Most events": "Click someone's events to list them.",
};
const RETENTION_COLUMNS = ["Active", "New", "Kept", "Back", "Lapsed"];

const BUTTON_NAMES = {
  All: "All weeks",
  On: "On weeks",
  Off: "Off weeks",
};

// the pages and site settings from _pages.xlsx, loaded once
const site = { pages: [], settings: {} };

// the page currently showing, and what is ticked or open on it. openPage resets these when
// the page or view changes, drawCards resets the redraw list, and openPopup owns the popup
// pair. everything that can be counted without the page lives in logic.js instead
let slug = null; // the page showing
let book = null; // its Excel file, as { sheet name: rows }
let view = null; // the row of its Views sheet that's showing
let eventFilter = null; // set by clicking a bar, to narrow down the Every event list
let eventSearch = ""; // typed into the Every event search box
let drawEvents = null; // draws the Every event list again
let picked = new Set(); // the series ticked under the combined page's chart
let redrawPicks = []; // the cards that follow the ticked series, drawn again when they change
let sheetCache = new Map(); // sheet rows for the view showing, counted once per draw
let detailCache = new Map(); // detail sheet rows for the view showing, counted once per draw
let loadTicket = 0; // keeps a slow page load from overwriting a newer one

setupTheme();
setupMenuButton();
window.addEventListener("hashchange", openPage);
loadSite();

async function loadSite() {
  try {
    const global = await readWorkbook("data/_pages.xlsx");
    site.pages = global.Pages ?? [];
    site.settings = global["Site settings"]?.[0] ?? {};
  } catch (error) {
    console.error(error);
    showError("Couldn't load the site's data. Run python backend/update.py, then reload.");
    return;
  }
  if (!site.pages.length) {
    showError("There are no pages yet. Check config.toml, then run python backend/update.py.");
    return;
  }
  await openPage();
}

function showError(message) {
  document.getElementById("cards").replaceChildren(
    el("div", { className: "card", textContent: message }),
  );
}

function currentPage() {
  return site.pages.find((page) => page.Slug === slug) ?? site.pages[0];
}

async function openPage() {
  if (!site.pages.length) return;
  const ticket = ++loadTicket;
  const parts = partsOfHash();
  let wanted = parts[0];
  if (!site.pages.some((page) => page.Slug === wanted)) {
    wanted = site.pages[0].Slug;
    history.replaceState(null, "", `#/${wanted}`);
  }

  if (wanted !== slug) {
    try {
      const loaded = await readWorkbook(`data/${wanted}.xlsx`);
      if (ticket !== loadTicket) return;
      book = loaded;
      slug = wanted;
    } catch (error) {
      if (ticket !== loadTicket) return;
      console.error(error);
      showError(`Couldn't load the page's data. Run python backend/update.py, then reload.`);
      return;
    }
  } else if (ticket !== loadTicket) {
    return;
  }

  view = findView(parts[1], parts[2], parts[3]);
  eventFilter = null;
  eventSearch = "";
  picked = new Set();
  sheetCache = new Map();
  detailCache = new Map();
  closePopup();
  draw();
}

function partsOfHash() {
  try {
    return location.hash
      .replace(/^#\/?/, "")
      .split("/")
      .map(decodeURIComponent);
  } catch {
    return [];
  }
}

// the view asked for, or else the same game with everything in it, or else the page's main game
function findView(game, where, weeks) {
  const views = book.Views ?? [];
  if (!views.length) return { Game: "", Where: "Both", Weeks: "All", Events: 0 };
  game = views.some((row) => row.Game === game) ? game : views[0].Game;
  const sameGame = views.filter((row) => row.Game === game);
  return (
    sameGame.find((row) => row.Where === where && row.Weeks === weeks) ||
    sameGame.find((row) => row.Where === where && row.Weeks === "All") ||
    sameGame.find((row) => row.Where === "Both" && row.Weeks === "All") ||
    sameGame[0]
  );
}

function addressOf(row) {
  return `#/${slug}/${encodeURIComponent(row.Game)}/${row.Where}/${row.Weeks}`;
}

// the rows of a sheet that belong to the view showing. the page-level sheets don't have view columns
const PAGE_SHEETS = new Set(["Next event", "By the numbers"]);

function rowsOf(sheet) {
  if (sheetCache.has(sheet)) return sheetCache.get(sheet);

  let rows;
  if (sheet === "Recent results") {
    rows = rowsOf("Every event").slice(0, 10);
  } else if (sheet === "Where the numbers come from") {
    rows = [{ source: true }];
  } else if (sheet === "Matchup matrix" || sheet === "One character's matchups") {
    rows = detailRows("Character games");
  } else if (sheet === "Next event") {
    // the page can be a few days old, so one that's started since comes off here
    const now = Date.now() / 1000;
    rows = (book["Next event"] ?? []).filter((row) => row._starts > now);
  } else {
    rows = book[sheet] ?? [];
    if (!PAGE_SHEETS.has(sheet)) {
      rows = rows.filter(
        (row) =>
          row.Game === view.Game &&
          row.Where === view.Where &&
          row.Weeks === view.Weeks,
      );
    }
  }
  sheetCache.set(sheet, rows);
  return rows;
}

// a detail sheet's rows that belong to the view showing. the keeping is in logic.js
function detailRows(sheet) {
  if (!detailCache.has(sheet)) {
    detailCache.set(sheet, detailRowsForView(book[sheet] ?? [], view));
  }
  return detailCache.get(sheet);
}

// a config.toml choice the site reads itself, from the site settings workbook
function setting(name, fallback) {
  const value = site.settings?.[name];
  return value ?? fallback;
}

function rowsShown() {
  const rows = Number(setting("Rows", 15));
  return Number.isFinite(rows) && rows > 0 ? rows : 15;
}

// clicking a number can only say who it is when config.toml keeps the Event players sheet
function canSayWho() {
  return Boolean(book["Event players"]?.length);
}

function draw() {
  const page = currentPage();
  document.documentElement.dataset.game = view.Game;
  document.title = [...new Set([page.Page, setting("Name", "Tournament series")])].join(" | ");
  document.getElementById("project-name").textContent = setting("Name", "");
  document.getElementById("title").textContent = page.Page;
  const lede = page.About || setting("Description", "");
  const ledeNode = document.getElementById("lede");
  ledeNode.textContent = lede;
  ledeNode.hidden = !lede;
  document.getElementById("updated").textContent =
    `Data from start.gg, updated ${setting("Updated", "")}`;

  drawPagePicker();
  drawViewPicker();
  drawCards();
}

function drawPagePicker() {
  const picker = document.getElementById("pages");
  const options = site.pages.map((page) =>
    el("option", { value: page.Slug, textContent: `${page.Page} (${page.Events})` }),
  );
  picker.replaceChildren(...options);
  picker.value = slug;
  picker.onchange = () => {
    location.hash = `#/${picker.value}`;
  };
}

// rows of buttons: the game, then offline / online / both, then which weeks
function drawViewPicker() {
  const box = document.getElementById("options");
  const views = book.Views ?? [];
  const sameGame = views.filter((row) => row.Game === view.Game);
  const sameWhere = sameGame.filter((row) => row.Where === view.Where);
  const rows = [
    ["Game", views, (game) => findView(game)],
    ["Where", sameGame, (where) => findView(view.Game, where, "All")],
    ["Weeks", sameWhere, (weeks) => findView(view.Game, view.Where, weeks)],
  ];

  box.replaceChildren();
  for (const [column, options, viewFor] of rows) {
    const choices = [...new Set(options.map((row) => row[column]))];
    if (choices.length < 2) continue;

    const row = el("div", { className: "view-row" });
    row.append(el("span", { className: "view-label", textContent: column }));
    const links = el("div", { className: "view-choices" });
    for (const choice of choices) {
      const choiceLink = el("a", {
        href: addressOf(viewFor(choice)),
        textContent: BUTTON_NAMES[choice] ?? choice,
      });
      if (choice === view[column]) choiceLink.className = "on";
      links.append(choiceLink);
    }
    row.append(links);
    box.append(row);
  }
  box.hidden = !box.children.length;
}

function sectionId(section) {
  return section
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
}

function drawCards() {
  const page = currentPage();
  const cards = document.getElementById("cards");
  const menu = document.getElementById("menu");
  cards.replaceChildren();
  redrawPicks = [];

  const visible = [];
  for (const [section, sheets] of SECTIONS) {
    const shown = sheets
      .map((sheet) => ({ sheet, rows: rowsOf(sheet) }))
      .filter((card) => card.rows.length);
    if (shown.length) visible.push({ section, sheets: shown });
  }

  menu.replaceChildren(el("div", { className: "menu-viewing", textContent: page.Page }));
  if (visible.length) {
    menu.append(el("div", { className: "menu-head", textContent: "Sections" }));
  }
  for (const { section } of visible) {
    const button = el("button", { type: "button", className: "menu-link", textContent: section });
    button.addEventListener("click", () => {
      document.getElementById(sectionId(section))?.scrollIntoView({ behavior: "smooth" });
      if (window.matchMedia("(max-width: 800px)").matches) setMenuOpen(false);
    });
    menu.append(button);
  }

  for (const { section, sheets } of visible) {
    cards.append(el("h2", {
      className: "section-head",
      id: sectionId(section),
      textContent: section,
    }));

    for (const { sheet, rows } of sheets) {
      const card = el("div", { className: "card" });
      if (sheet !== section) card.append(el("h3", { textContent: sheet }));

      const notes = [];
      if (CARD_NOTES[sheet]) notes.push(CARD_NOTES[sheet]);
      if (WHO_HINTS[sheet] && canSayWho()) notes.push(WHO_HINTS[sheet]);
      if (notes.length) card.append(el("p", { className: "note", textContent: notes.join(" ") }));
      card.append(drawCard(sheet, rows));
      cards.append(card);
    }
  }
}

function drawCard(sheet, rows) {
  switch (sheet) {
    case "By the numbers":
    case "Numbers":
      return numberTiles(rows);
    case "Next event":
      return nextEvent(rows);
    case "Series history":
      return seriesHistory(rows);
    case "Entrants":
      return canCompare() ? compareSeries(rows) : lineChart(rows);
    case "Recent results":
      return table(rows, 10);
    case "Where the numbers come from":
      return whereNumbersComeFrom();
    case "Newcomers by year":
      return newcomersCard(rows);
    case "Events attended":
      return eventsAttendedCard(rows);
    case "Return visits":
      return table(rows, rowsShown(), whoIn(["Players"], reachedStage));
    case "Retention":
      return retentionCard(rows);
    case "Most events":
      return table(rows, rowsShown(), whoIn(["Events"], openPersonEvents));
    case "Matchup matrix":
      return matchupMatrix(rows);
    case "One character's matchups":
      return characterMatchups(rows);
    case "Characters by year":
      return table(withIcons(sharesByYear(rows), "Character"));
    case "Characters":
      return charactersCard(rows);
    case "Years":
      return yearsCard(rows);
    case "Cumulative unique players":
      return uniquePlayersCard(rows);
    case "By month":
      return byMonthCard(rows);
    case "By weekday":
      return byWeekdayCard(rows);
    case "Map of where people are from":
      return peopleMapCard(rows);
    case "Venues":
      return venuesCard(rows);
    case "Series":
      return seriesCard(rows);
    case "Every event":
      return everyEvent(rows);
    default:
      return table(rows);
  }
}

// ---- the cards with more than a table in them, one builder each

function whereNumbersComeFrom() {
  const lines = [
    "Results come from start.gg. An event here is one game at one " +
      "tournament, so Ultimate singles and doubles at the same weekly are " +
      "two events.",
    "Wins, first wins and consistency use the singles bracket. Entrants " +
      "counts each player once per bracket, including players who only " +
      "entered a side event. DQ'd sets are left out of set records and upsets.",
    "Player accounts are merged only when the saved data says it's the " +
      "same person. Missing results and games with no character picked stay " +
      "missing. Picking a different game, offline/online or on/off weeks " +
      "also changes the records shown here.",
  ];
  const coverage = el(
    "div",
    { className: "coverage" },
    ...lines.map((line) => el("p", { textContent: line })),
  );
  const ideas = el(
    "p",
    { className: "note" },
    "Section ideas from ",
    outsideLink("Monday Night SmashBall", "https://monday-night-smashball.vercel.app/"),
    " and ",
    outsideLink("UB Smash", "https://ub-smash.vercel.app/"),
    ".",
  );
  return together(coverage, ideas);
}

function newcomersCard(rows) {
  const chart = barChart(rows, {
    label: "Year",
    value: "Newcomers",
    details: ["Returned", "Players to date"],
    onPick: canSayWho() ? newcomersIn : null,
  });
  return together(chart, table(rows));
}

function eventsAttendedCard(rows) {
  const chart = barChart(rows, {
    label: "Events",
    value: "Players",
    onPick: canSayWho() ? cameTo : null,
  });
  return together(chart, table(rows));
}

function retentionCard(rows) {
  const open = (row, column, opener) =>
    openRetention(rows, row, column, opener);
  return table(rows, rowsShown(), whoIn(RETENTION_COLUMNS, open));
}

function yearsCard(rows) {
  const oldestFirst = [...rows].reverse();
  const onPick = (row) =>
    filterEvents(String(row.Year), (event) => event.Date.startsWith(String(row.Year)));
  const events = barChart(oldestFirst, {
    label: "Year",
    value: "Events",
    details: ["Players", "Average"],
    onPick,
    color: "var(--bar-events)",
  });
  const average = barChart(oldestFirst, {
    label: "Year",
    value: "Average",
    details: ["Events", "Players"],
    onPick,
    color: "var(--bar-games)",
  });
  return together(
    el("h4", { textContent: "Events each year" }),
    events,
    el("h4", { textContent: "Average players at an event" }),
    average,
    table(rows),
  );
}

function uniquePlayersCard(rows) {
  return dateChart(rows, {
    value: "Players to date",
    about: (row) => [
      row.Event,
      `${row.Date} · ${row["Players to date"]} players so far`,
      `${row["First-timers"]} at their first`,
    ],
  });
}

function byMonthCard(rows) {
  return barChart(rows, {
    label: "Month",
    value: "Average",
    details: ["Events"],
    color: "var(--bar-events)",
    onPick: (row) =>
      filterEvents(row.Month, (event) => event._month === row.Month),
  });
}

function byWeekdayCard(rows) {
  return barChart(rows, {
    label: "Day",
    value: "Average",
    details: ["Events"],
    color: "var(--bar-events)",
    onPick: (row) =>
      filterEvents(row.Day, (event) => event._weekday === row.Day),
  });
}

function peopleMapCard(rows) {
  const note = el("p", {
    className: "note",
    textContent:
      "Based on the entered location on every start.gg profile that has one.",
  });
  const map = placeMap(rows, { name: "Place", count: "Players" });
  return together(note, map, table(rows));
}

function venuesCard(rows) {
  const map = placeMap(rows, { name: "Venue", count: "Events" });
  return together(map, table(rows));
}

function charactersCard(rows) {
  const note = el("p", {
    className: "note",
    textContent:
      `${rows[0]._both_pct}% of scored games have both characters reported.`,
  });

  const fewest = Number(setting("Win rate games", 20)) || 20;
  const enough = rows
    .filter((row) => row.Games >= fewest)
    .sort((a, b) => b["Game win %"] - a["Game win %"] || b.Games - a.Games);
  if (!enough.length) return together(note, table(rows));

  const title = el("h4", { textContent: `Win rate (${fewest}+ games)` });
  return together(note, title, winRateBars(enough), table(rows));
}

// a bar for each character's win rate, and the games behind it in brackets
function winRateBars(rows) {
  return showSome(rows, (shown) =>
    sideBars(shown, {
      label: "Character",
      value: "Game win %",
      full: 100,
      color: "var(--bar-rate)",
      words: (row) => `${row["Game win %"]}% (${row.Games})`,
      pictureOf: (row) => icon(row["Character icon"]),
    }),
  );
}

// draws the first few rows with draw(rows), and a button that draws them all
function showSome(rows, draw) {
  const shown = rowsShown();
  if (rows.length <= shown + 5) return draw(rows);
  const more = el("button", {
    type: "button",
    className: "more",
    textContent: `Show all ${rows.length}`,
  });
  const box = el("div", {}, draw(rows.slice(0, shown)), more);
  more.addEventListener("click", () => box.replaceChildren(draw(rows)));
  return box;
}

let popup = null; // the popup showing
let popupOpener = null; // what opened it, which gets the focus back when it closes

function numberTiles(rows) {
  const tiles = el("div", { className: "tiles" });
  for (const row of rows) {
    const value =
      typeof row.Value === "number" ? row.Value.toLocaleString() : row.Value;
    const parts = [
      el("span", { textContent: row.Stat }),
      el("b", { textContent: value }),
    ];
    if (row.Event) {
      const tile = el("button", { type: "button", className: "tile" }, ...parts);
      tile.addEventListener("click", () => openNumber(row, tile));
      tiles.append(tile);
    } else {
      tiles.append(el("div", { className: "tile" }, ...parts));
    }
  }
  return tiles;
}

function openNumber(row, tile) {
  const value =
    typeof row.Value === "number" ? row.Value.toLocaleString() : row.Value;
  const parts = [el("b", { className: "popup-value", textContent: value })];
  if (row.Event) parts.push(link(row.Event, row["Event link"]));
  openPopup(row.Stat, tile, ...parts);
}

// something opened over the page, like a number or a list of players. the page behind it stops scrolling
function openPopup(title, opener, ...content) {
  closePopup();
  popupOpener = opener;

  const close = el("button", {
    type: "button",
    className: "popup-close",
    textContent: "×",
  });
  close.setAttribute("aria-label", "Close");
  close.addEventListener("click", closePopup);

  const panel = el("div", { className: "popup" });
  panel.setAttribute("role", "dialog");
  panel.setAttribute("aria-modal", "true");
  panel.setAttribute("aria-labelledby", "popup-title");
  panel.append(
    el(
      "div",
      { className: "popup-head" },
      el("h3", { id: "popup-title", textContent: title }),
      close,
    ),
    ...content,
  );

  const backdrop = el("div", { className: "popup-backdrop" }, panel);
  backdrop.addEventListener("click", (event) => {
    if (event.target === backdrop) closePopup();
  });

  document.documentElement.classList.add("popup-open");
  document.addEventListener("keydown", escapePopup);
  document.body.append(backdrop);
  popup = backdrop;
  close.focus();
}

function closePopup() {
  if (!popup) return;
  popup.remove();
  popup = null;
  document.documentElement.classList.remove("popup-open");
  document.removeEventListener("keydown", escapePopup);
  popupOpener?.focus?.();
}

function escapePopup(event) {
  if (event.key === "Escape") closePopup();
}

// ---- who is behind a number, from the Event players sheet

// what table() needs to make some columns clickable, or nothing when there's no saying who
function whoIn(columns, open) {
  return canSayWho() ? { columns, open } : null;
}

// each player's events in this view, by who they are. grouping them is in logic.js
function eventsByPerson() {
  return groupEventsByPerson(detailRows("Event players"));
}

// a list of the players in this view whose events pass test, most events first
function openPlayers(title, test, opener) {
  const rows = [];
  for (const events of eventsByPerson().values()) {
    if (!test(events)) continue;
    const dates = datesOf(events);
    rows.push({
      Player: events[0].Player,
      "Player link": events[0]["Player link"],
      Events: events.length,
      First: dates[0],
      Latest: dates[dates.length - 1],
    });
  }
  rows.sort((a, b) => b.Events - a.Events || compare(a.Player, b.Player));

  const list = rows.length
    ? table(rows)
    : el("p", { textContent: "Nobody in this view." });
  openPopup(`${title} (${rows.length})`, opener, list);
}

// a Newcomers by year bar: everyone whose first event in this view was that year
function newcomersIn(row, opener) {
  const year = String(row.Year);
  const isNew = (events) => datesOf(events)[0].startsWith(year);
  openPlayers(`Newcomers in ${year}`, isNew, opener);
}

// an Events attended bar: everyone who came to exactly that many events
function cameTo(row, opener) {
  const events = row.Events === 1 ? "event" : "events";
  const title = `Came to ${row.Events} ${events}`;
  openPlayers(title, (their) => their.length === row.Events, opener);
}

// a Return visits count: everyone who got to that event or further, like "3rd event"
function reachedStage(row, column, opener) {
  const stage = parseInt(row.Reached, 10);
  const title = `Reached their ${row.Reached}`;
  openPlayers(title, (events) => events.length >= stage, opener);
}

// a Retention count. last year is the year above it in the table, which skips any year this view had no events,
// the same way the counts were worked out. what each count means is in logic.js
function openRetention(rows, row, column, opener) {
  const years = rows.map((other) => other.Year).sort((a, b) => a - b);
  const year = row.Year;
  const lastYear = lastYearBefore(years, year);
  const counts = (events) =>
    inRetentionGroup(yearsPlayed(events), year, lastYear, column);
  openPlayers(`${column} in ${year}`, counts, opener);
}

// a Most events count: that player's events in this view, newest first
function openPersonEvents(row, column, opener) {
  const events = eventsByPerson().get(String(row._person)) ?? [];
  const rows = events.map((event) => ({
    Date: event.Date,
    Event: event.Event,
    "Event link": event["Event link"],
  }));
  rows.sort((a, b) => compare(b.Date, a.Date));
  openPopup(`${row.Player}'s events (${rows.length})`, opener, table(rows));
}

// ---- the combined page's series picker, and the matchup matrix

// ticking series on the combined page redraws every card that follows them
function redrawPicked() {
  for (const redraw of [...redrawPicks]) redraw();
}

// series comparing is only on the Compare series page, and only when config.toml keeps both detail
// sheets and the picker itself. without Event players nobody could be counted just once
function canCompare() {
  const page = currentPage();
  if (!page || page.Kind !== "compare") return false;
  if (!setting("Compare series", true)) return false;
  if (!rowsOf("Every event").length) return false;
  return canSayWho();
}

// who went to each event in this view. grouping them is in logic.js
function playersByEvent() {
  return playersByEventFromRows(detailRows("Event players"));
}

// the chart on the combined page, with boxes to tick series and compare just those
function compareSeries(chartRows) {
  const box = el("div");
  const events = rowsOf("Every event");

  // how many events each series has, biggest first
  const counts = new Map();
  for (const event of events) {
    counts.set(event.Series, (counts.get(event.Series) || 0) + 1);
  }
  const names = [...counts.entries()].sort(
    (a, b) => b[1] - a[1] || compare(a[0], b[0]),
  );

  const ticks = [];
  const tickBoxes = el("div", { className: "series-boxes" });
  for (const [name, count] of names) {
    const tick = el("input", { type: "checkbox", checked: picked.has(name) });
    tick.addEventListener("change", () => {
      if (tick.checked) picked.add(name);
      else picked.delete(name);
      redrawPicked();
    });
    ticks.push({ name, tick });
    const label = el(
      "label",
      {},
      tick,
      document.createTextNode(` ${name} (${count})`),
    );
    tickBoxes.append(label);
  }

  const clear = el("button", {
    type: "button",
    className: "more",
    textContent: "Clear",
  });
  clear.addEventListener("click", () => {
    picked.clear();
    redrawPicked();
  });

  const shown = el("div");
  const drawCompare = () => {
    for (const { name, tick } of ticks) tick.checked = picked.has(name);
    if (!picked.size) {
      shown.replaceChildren(lineChart(chartRows));
      return;
    }
    const players = playersByEvent();
    const chosen = events.filter((event) => picked.has(event.Series));
    const pickedNames = names
      .map(([name]) => name)
      .filter((name) => picked.has(name));
    const totals = seriesTotals(pickedNames, chosen, players);
    const note = el("p", {
      className: "note",
      textContent:
        "Together counts each player once, however many of these series they went to.",
    });
    const lines = seriesLines(chosen, players);
    shown.replaceChildren(lineChart(lines), note, table(totals));
  };
  redrawPicks.push(drawCompare);

  box.append(
    el("h4", { textContent: "Compare series" }),
    tickBoxes,
    clear,
    shown,
  );
  drawCompare();
  return box;
}

// each character's picture, from the Characters card when there is one
function characterIcons() {
  const icons = new Map();
  for (const row of rowsOf("Characters")) {
    icons.set(row.Character, row["Character icon"]);
  }
  return icons;
}

// the same rows with each one's picture, for a table to show next to the character in column
function withIcons(rows, column) {
  const icons = characterIcons();
  return rows.map((row) => ({
    ...row,
    [`${column} icon`]: icons.get(row[column]),
  }));
}

// a character to pick, and its record against everyone else. it follows the ticked series too
function characterMatchups(games) {
  const picker = el("select", {});
  const list = el("div");
  const label = el("label", {}, "Character: ", picker);

  const drawList = () => {
    const opponents = opponentsOf(inPicked(games, picked), picker.value);
    if (opponents.length) {
      list.replaceChildren(table(withIcons(opponents, "Opponent")));
    } else {
      list.replaceChildren(
        el("p", { textContent: "No reported games against another character." }),
      );
    }
  };
  // ticking a series can drop the character showing, and then the most played one takes over
  const drawPicker = () => {
    const showing = picker.value;
    const names = charactersIn(inPicked(games, picked));
    picker.replaceChildren(
      ...names.map((name) => el("option", { value: name, textContent: name })),
    );
    if (names.includes(showing)) picker.value = showing;
    drawList();
  };

  picker.addEventListener("change", drawList);
  redrawPicks.push(drawPicker);
  drawPicker();
  return el("div", {}, label, list);
}

// the number on each event over time, and what the page had added up to by the event the player is on
function seriesHistory(numbers) {
  const box = el("div");

  const drawHistory = () => {
    // the ticked series when there are some, or else the few that the backend picked
    const shown = picked.size
      ? numbers.filter((row) => picked.has(row._series ?? row._line))
      : numbers.filter((row) => row._main);
    const people = inPicked(book["Event players"] ?? [], picked);
    const events = inPicked(book["Every event"] ?? [], picked).filter(
      (row) => row.Where === "Both" && row.Weeks === "All",
    );

    const totals = el("dl", { className: "tally" });
    const winners = el("div", { className: "side-by-side" });
    const countUpTo = (row) => {
      const date = row?.Date ?? null;
      totals.replaceChildren(...tallyOf(totalsUpTo(events, people, date)));
      winners.replaceChildren(...winnersUpTo(events, date).map(topWinners));
    };
    countUpTo(null);

    box.replaceChildren();
    if (shown.length) {
      const chart = dateChart(shown, {
        value: "Number",
        about: (row) => [row.Event, row.Date, `Number ${row.Number}`],
        onStep: countUpTo,
      });
      box.append(chart);
    } else {
      box.append(el("p", { textContent: "The ticked series don't number their events." }));
    }
    if (events.length) {
      box.append(el("h4", { textContent: "Running totals" }), totals);
      box.append(el("h4", { textContent: "Top winners so far" }), winners);
    }
  };

  redrawPicks.push(drawHistory);
  drawHistory();
  return box;
}

// each total as a label with its number under it
function tallyOf(totals) {
  return Object.entries(totals).map(([label, value]) =>
    el(
      "div",
      {},
      el("dt", { textContent: label }),
      el("dd", { textContent: value.toLocaleString() }),
    ),
  );
}

function topWinners({ game, rows }) {
  const list = rows.length
    ? table(rows, 5)
    : el("p", { className: "note", textContent: "No wins recorded yet." });
  return el("div", {}, el("h5", { textContent: game }), list);
}

function seriesCard(rows) {
  const byAverage = [...rows].sort((a, b) => b.Average - a.Average);
  const chart = showSome(byAverage, (shown) =>
    sideBars(shown, {
      label: "Series",
      value: "Average",
      full: byAverage[0]?.Average ?? 1,
      color: "var(--bar-games)",
      words: (row) => `${format(row.Average)} over ${row.Events} events`,
    }),
  );
  return together(
    el("h4", { textContent: "Average players at an event" }),
    chart,
    table(rows),
  );
}

// the matrix's top row: "vs", then each character, by picture when there is one
function matrixHeader(names, pictureOf) {
  const header = el("tr", {}, el("th", { textContent: "vs" }));
  for (const name of names) {
    const th = el("th", { title: name });
    const picture = pictureOf(name);
    if (picture) th.append(picture);
    else th.textContent = name;
    header.append(th);
  }
  return header;
}

// how strong a matrix cell's color is: barely there for a few games, stronger as the
// win rate moves away from half
function shadeStrength(share, played) {
  const strength = played >= 3 ? Math.min(0.45, Math.abs(share - 0.5) * 1.6 + 0.05) : 0.06;
  return `${Math.round(strength * 100)}%`;
}

function shade(node, share, played) {
  node.classList.add(share >= 0.5 ? "good" : "bad");
  node.style.setProperty("--strength", shadeStrength(share, played));
}

// one cell: the row character's record against the column character, or a dash for a ditto
function matrixCell(rowName, columnName, records) {
  const td = el("td");
  if (rowName === columnName) {
    td.textContent = "—";
    td.className = "empty";
    return td;
  }
  const record = records.get(`${rowName} vs ${columnName}`);
  if (!record) {
    td.textContent = "·";
    td.className = "empty";
    return td;
  }
  const [won, playedTotal] = record;
  const share = won / playedTotal;
  td.textContent = `${Math.round(share * 100)}% (${playedTotal})`;
  td.title =
    `${rowName} vs ${columnName}: ${won}–${playedTotal - won}` +
    ` in ${playedTotal} games`;
  shade(td, share, playedTotal);
  return td;
}

// clicking a cell lights up its row and column, and clicking it again turns them off
function lightMatrixCell(matrix, spot) {
  const wasLit = spot.classList.contains("hl-cell");
  const lit = matrix.querySelectorAll(".hl-line, .hl-cell");
  for (const node of lit) node.classList.remove("hl-line", "hl-cell");
  if (wasLit) return;
  spot.classList.add("hl-cell");
  const rowCells = spot.parentElement.querySelectorAll("th, td");
  for (const node of rowCells) node.classList.add("hl-line");
  const column = spot.cellIndex;
  for (const lineRow of matrix.querySelectorAll("tr")) {
    lineRow.children[column]?.classList.add("hl-line");
  }
}

// the matrix itself: header, one row per character, and the click that lights a cell up
function matrixTable(names, records, pictureOf) {
  const body = el("tbody");
  for (const rowName of names) {
    const line = el("tr");
    const head = el("th", { title: rowName });
    const picture = pictureOf(rowName);
    if (picture) head.append(picture);
    head.append(document.createTextNode(rowName));
    line.append(head);
    for (const columnName of names) {
      line.append(matrixCell(rowName, columnName, records));
    }
    body.append(line);
  }

  const header = matrixHeader(names, pictureOf);
  const matrix = el(
    "table",
    { className: "matrix" },
    el("thead", {}, header),
    body,
  );
  matrix.addEventListener("click", (event) => {
    const spot = event.target.closest("td");
    if (spot) lightMatrixCell(matrix, spot);
  });
  return matrix;
}

// what the colors mean
function matrixKeyLine() {
  const keyLine = el(
    "div",
    { className: "matrix-key" },
    document.createTextNode("Win rate: "),
  );
  for (const pct of [10, 30, 50, 70, 90]) {
    const swatch = el("span", {
      className: "swatch",
      textContent: `${pct}%`,
    });
    shade(swatch, pct / 100, 10);
    keyLine.append(swatch);
  }
  return keyLine;
}

// each character against each other character, from the games where both were reported
function matchupMatrix(games) {
  const box = el("div");

  const drawMatrix = () => {
    // which characters, and each pairing's record, are counted in logic.js
    const limit = Number(setting("Matrix characters", 20)) || 20;
    const { names, records } = matchupRecords(games, picked, limit);

    if (names.length < 2) {
      box.replaceChildren(
        el("p", { textContent: "Not enough reported games for a matrix." }),
      );
      return;
    }

    const icons = characterIcons();
    const pictureOf = (name) => icon(icons.get(name), name);

    const matrix = matrixTable(names, records, pictureOf);
    const keyLine = matrixKeyLine();

    box.replaceChildren();
    if (picked.size) {
      const pickedNames = [...picked].join(", ");
      box.append(el("p", { className: "note", textContent: `Showing ${pickedNames}.` }));
    }
    box.append(el("div", { className: "scroll" }, matrix), keyLine);
  };

  redrawPicks.push(drawMatrix);
  drawMatrix();
  return box;
}

// a table that sorts by any column when its name is clicked, and shows the first few rows until asked for all.
// pick, when there is one, makes the cells in its columns buttons that open a list of who is behind the number
function table(rows, shown = rowsShown(), pick = null) {
  const columns = Object.keys(rows[0]).filter(
    (column) =>
      !["Game", "Where", "Weeks"].includes(column) &&
      !column.startsWith("_") &&
      !/ (link|icon)$/.test(column),
  );
  let showAll = rows.length <= shown + 5;
  let sortColumn = null;
  let ascending = false;

  const box = el("div");
  const drawTable = () => {
    const header = el("tr");
    for (const column of columns) {
      const th = el("th", { textContent: column });
      th.addEventListener("click", () => sortBy(column));
      header.append(th);
    }

    const body = el("tbody");
    for (const row of showAll ? rows : rows.slice(0, shown)) {
      body.append(
        el("tr", {}, ...columns.map((column) => cell(row, column, pick))),
      );
    }

    box.replaceChildren(
      el(
        "div",
        { className: "scroll" },
        el("table", {}, el("thead", {}, header), body),
      ),
    );
    if (!showAll) {
      const more = el("button", {
        type: "button",
        className: "more",
        textContent: `Show all ${rows.length}`,
      });
      more.addEventListener("click", () => {
        showAll = true;
        drawTable();
      });
      box.append(more);
    }
  };

  const sortBy = (column) => {
    // a column sorts numbers biggest first and words a to z, and the other way on a second click
    if (column === sortColumn) {
      ascending = !ascending;
    } else {
      const sample = rows.find((row) => row[column] != null)?.[column];
      ascending = typeof sample !== "number";
    }
    sortColumn = column;
    rows = [...rows].sort(
      (a, b) => compare(a[column], b[column]) * (ascending ? 1 : -1),
    );
    drawTable();
  };

  drawTable();
  return box;
}

// a cell's link and icon are in the columns named after it, like "Player link" and "Main icon"
function cell(row, column, pick = null) {
  const value = row[column];
  const classes = [];
  if (typeof value === "number") classes.push("number");
  if (/^(Date|First|Latest|Last met)$/.test(column)) classes.push("day");
  const td = el("td", { className: classes.join(" ") });

  // a picked column's number is a button, so clicking it can list who it counts
  if (pick && pick.columns.includes(column) && value) {
    const button = el("button", {
      type: "button",
      className: "cell-pick",
      textContent: format(value),
    });
    button.addEventListener("click", () => pick.open(row, column, button));
    td.append(button);
    return td;
  }

  const picture = icon(row[`${column} icon`]);
  if (picture) td.append(picture);
  td.append(link(format(value), row[`${column} link`]));
  return td;
}

// a character's picture from start.gg, or nothing when there isn't one
function icon(url, alt = "") {
  if (!/^https:\/\/images\.start\.gg\//.test(url ?? "")) return null;
  return el("img", { src: url, alt, loading: "lazy", className: "icon" });
}

function format(value) {
  if (value == null) return "";
  if (typeof value === "number")
    return Number.isInteger(value) ? String(value) : value.toFixed(1);
  return String(value);
}

// a link to start.gg, or to another page here. anything else stays plain text
function link(words, url) {
  if (/^#\/[a-z0-9-]+$/.test(url ?? "")) {
    return el("a", { href: url, textContent: words });
  }
  if (/^https:\/\/www\.start\.gg\//.test(url ?? "")) {
    return outsideLink(words, url);
  }
  return document.createTextNode(words);
}

// a link that opens in a new tab
function outsideLink(words, url) {
  return el("a", {
    href: url,
    textContent: words,
    target: "_blank",
    rel: "noopener noreferrer",
  });
}

// the soonest tournament as a card of its own, and any after it in a table
function nextEvent([next, ...later]) {
  const facts = el("dl", { className: "next-facts" });
  const addFact = (label, value) => {
    if (!value) return;
    facts.append(el("dt", { textContent: label }), el("dd", {}, value));
  };
  addFact("Date", next.Date);
  addFact("Time", next.Time);
  addFact("Games", next.Games);
  addFact("Venue", next.Venue);
  if (next.Address) {
    const mapSearch = "https://www.google.com/maps/search/?api=1&query=";
    const url = mapSearch + encodeURIComponent(next.Address);
    addFact("Address", outsideLink(next.Address, url));
  }

  const signUp = link("Register on start.gg", next["Event link"]);
  const box = el(
    "div",
    { className: "next-event" },
    el("p", { className: "next-name", textContent: next.Event }),
    facts,
    el("p", { className: "next-go" }, signUp),
  );
  if (later.length) {
    box.append(el("h4", { textContent: "After that" }), table(later));
  }
  return box;
}

// every event, newest year first, each year with a bar per event and then the list
function everyEvent(rows) {
  const box = el("div");
  const list = el("div");
  const biggest = Math.max(...rows.map((row) => row.Players));
  const search = el("input", {
    type: "search",
    className: "search",
    placeholder: "Search events",
    value: eventSearch,
  });
  search.setAttribute("aria-label", "Search events");
  search.addEventListener("input", () => {
    eventSearch = search.value;
    drawEvents();
  });

  drawEvents = () => {
    let shown = rows;
    if (eventFilter) shown = shown.filter(eventFilter.test);
    if (picked.size) shown = shown.filter((row) => picked.has(row.Series));
    const query = eventSearch.trim().toLowerCase();
    if (query) shown = shown.filter((row) => String(row.Event).toLowerCase().includes(query));
    list.replaceChildren();

    const filterNames = [];
    if (eventFilter) filterNames.push(eventFilter.label);
    if (picked.size) filterNames.push([...picked].join(", "));
    if (filterNames.length) {
      const clear = el("button", {
        type: "button",
        textContent: "Show all events",
      });
      clear.addEventListener("click", () => {
        eventFilter = null;
        if (picked.size) {
          picked.clear();
          redrawPicked();
        } else {
          drawEvents();
        }
      });
      list.append(
        el(
          "p",
          { className: "filter" },
          `${filterNames.join(" · ")}: ${shown.length} events `,
          clear,
        ),
      );
    }

    const years = new Map();
    for (const row of shown) {
      const year = row.Date.slice(0, 4);
      if (!years.has(year)) years.set(year, []);
      years.get(year).push(row);
    }
    for (const [year, events] of years) {
      list.append(
        el(
          "h4",
          {},
          year,
          el("span", { textContent: `${events.length} events` }),
        ),
      );
      list.append(eventStrip([...events].reverse(), biggest));
      list.append(table(events, 10));
    }
    if (!shown.length) {
      list.append(el("p", { className: "note", textContent: "No events match." }));
    }
  };

  redrawPicks.push(drawEvents);
  box.append(search, list);
  drawEvents();
  return box;
}

function filterEvents(label, test) {
  eventFilter = { label, test };
  drawEvents?.();
  document
    .getElementById("full-list")
    ?.scrollIntoView({ behavior: "smooth" });
}

function together(...parts) {
  return el("div", { className: "together" }, ...parts);
}

function el(tag, properties = {}, ...children) {
  const node = Object.assign(document.createElement(tag), properties);
  node.append(...children);
  return node;
}

// ---- small pieces of the page itself

function setupTheme() {
  const button = document.getElementById("dark-button");
  const stored = readStoredTheme();
  const dark = stored ? stored === "dark" : window.matchMedia("(prefers-color-scheme: dark)").matches;
  setTheme(dark);
  button.addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    setTheme(next === "dark");
    try {
      localStorage.setItem("theme", next);
    } catch {
      // private windows can refuse storage, and the button still works for this visit
    }
  });

  function setTheme(isDark) {
    document.documentElement.dataset.theme = isDark ? "dark" : "light";
    button.textContent = isDark ? "Light" : "Dark";
    button.setAttribute("aria-label", isDark ? "Switch to light theme" : "Switch to dark theme");
  }
}

function readStoredTheme() {
  try {
    return localStorage.getItem("theme");
  } catch {
    return null;
  }
}

function setupMenuButton() {
  const button = document.getElementById("menu-button");
  setMenuOpen(window.innerWidth > 800);
  button.addEventListener("click", () => setMenuOpen(document.body.classList.contains("no-menu")));
}

function setMenuOpen(open) {
  document.body.classList.toggle("no-menu", !open);
  document.getElementById("menu-button")?.setAttribute("aria-expanded", String(open));
}
