// Draws the cards in layout.js, and the menu that jumps to them. This is where a card's name meets its code.

import { CARD_TITLES, SECTIONS, TOP } from "../layout.js";
import { CARD_NOTES, CLICK_HINTS } from "../words.js";
import { characterMatchups, charactersByYear, charactersCard } from "./cards/characters.js";
import { entrantsCard, numberedRunsCard, seriesCard } from "./cards/compare.js";
import { byMonthCard, byWeekdayCard, eventTable, everyEvent, yearsCard } from "./cards/events.js";
import { seriesHistory } from "./cards/history.js";
import { matchupMatrix } from "./cards/matrix.js";
import { nextEvent, numberTiles, whereNumbersComeFrom } from "./cards/numbers.js";
import { peopleMapCard, venuesCard } from "./cards/places.js";
import {
  eventsAttendedCard,
  mostEventsCard,
  newcomersCard,
  retentionCard,
  returnVisitsCard,
  uniquePlayersCard,
} from "./cards/players.js";
import { viewButtons, viewInWords } from "./cards/view-buttons.js";
import { headToHeadsCard, winnersCard } from "./cards/winners.js";
import { everyYearWrapped, thisYearWrapped } from "./cards/wrapped.js";
import { drawMenu } from "./menu.js";
import { canSayWho, rowsOf } from "./page.js";
import { el, note } from "./parts.js";
import { table } from "./table.js";

// what draws each card from its rows. a card that isn't here is a plain table
const DRAW_CARD = {
  Wrapped: thisYearWrapped,
  "Every year wrapped": everyYearWrapped,
  "Next event": nextEvent,
  "By the numbers": numberTiles,
  "View buttons": viewButtons,
  "Series history": seriesHistory,
  "Numbered runs": numberedRunsCard,
  Entrants: entrantsCard,
  Years: yearsCard,
  "Biggest brackets": eventTable,
  "Cumulative unique players": uniquePlayersCard,
  "Map of where people are from": peopleMapCard,
  "Newcomers by year": newcomersCard,
  "Events attended": eventsAttendedCard,
  "Return visits": returnVisitsCard,
  Retention: retentionCard,
  Venues: venuesCard,
  "By month": byMonthCard,
  "By weekday": byWeekdayCard,
  "Recent results": eventTable,
  Winners: winnersCard,
  Characters: charactersCard,
  "One character's matchups": characterMatchups,
  "Matchup matrix": matchupMatrix,
  "Characters by year": charactersByYear,
  "Most played head-to-heads": headToHeadsCard,
  "Most events": mostEventsCard,
  Series: seriesCard,
  "Every event": everyEvent,
  "Where the numbers come from": whereNumbersComeFrom,
};

const OWN_TITLE = ["Wrapped", "Next event", "View buttons"]; // these write their own, or have none

export function drawSections() {
  const top = drawCards(TOP, "Top");
  const sections = Object.entries(SECTIONS)
    .map(([name, cards]) => [name, drawCards(cards, name)])
    .filter(([, cards]) => cards.length);

  document.getElementById("top").replaceChildren(...top.map(({ card }) => card));
  const parts = sections.map(([name, cards]) => [
    el("h2", { className: "section-head", textContent: name }),
    ...cards.map(({ card }) => card),
  ]);
  document.getElementById("cards").replaceChildren(...parts.flat());
  drawMenu(viewInWords(), [["Top", top], ...sections]);
}

// the cards that have something to show, each with its title for the menu
function drawCards(names, section) {
  return names
    .filter((name) => rowsOf(name).length)
    .map((name) => {
      const title = CARD_TITLES[name] ?? name;
      return { title, card: drawCard(name, title, section) };
    });
}

function drawCard(name, title, section) {
  const card = el("div", { className: "card" });
  card.dataset.card = name;
  // a section's only card often has the same name, and saying it twice helps nobody
  if (title !== section && !OWN_TITLE.includes(name)) card.append(el("h3", { textContent: title }));

  const notes = [CARD_NOTES[name], canSayWho() && CLICK_HINTS[name]].filter(Boolean);
  if (notes.length) card.append(note(notes.join(" ")));
  card.append((DRAW_CARD[name] ?? table)(rowsOf(name)));
  return card;
}
