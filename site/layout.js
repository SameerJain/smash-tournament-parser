// What's on a page, and in what order. Change a line, save, and reload the page.
//
// - To move a card or a section, move its line.
// - To hide one, delete its line or put // in front of it.
// - To rename a section, change its name before the colon.
// - To rename a card, add it to CARD_TITLES at the bottom.
//
// A card with nothing to show for the game and weeks picked is left out by itself, and so is a section with no cards.

// the cards above the sections
export const TOP = [
  "Wrapped", // the recap of the year. [wrapped] in config.toml says which years and when it shows
  "Next event",
  "By the numbers", // the whole page
  "View buttons", // the game, weeks and place to show, and the numbers for them
];

export const SECTIONS = {
  History: ["Series history", "Numbered runs"],
  Entrants: [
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
  Winners: ["Winners", "Consecutive wins", "First tournament wins"],
  Characters: ["Characters", "One character's matchups", "Matchup matrix", "Characters by year"],
  Competition: [
    "Most played head-to-heads",
    "Consistency",
    "Set records",
    "Upsets", // by seed
    "Notable upsets", // by everyone's results up to that day
    "Side events",
    "Doubles",
    "Doubles results",
    "Doubles wins by partner",
  ],
  Community: ["Most events", "Plays elsewhere too", "Series", "Also plays at", "TOs"],
  "Full list": ["Every event"],
  // every year's recap, on the same days as the one at the top
  Wrapped: ["Every year wrapped"],
  About: ["Where the numbers come from"],
};

// a card's name on the page, when it should be something else than its name above
export const CARD_TITLES = {
  "View buttons": "Options",
};
