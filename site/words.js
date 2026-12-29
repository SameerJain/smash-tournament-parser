// The words on the page. Change one, save, and reload the page. Text between ` marks can go over several lines.
// The site's own name and description are in config.toml.

// the note under a card's title. a card without one here has none
export const CARD_NOTES = {
  "By the numbers":
    "Totals for the whole page, whichever game and offline/online and on/off-week picks are made below.",
  "Numbered runs":
    `Each run is one count up from #1 under one name. A series that started over or changed its name has a row
    for each run.`,
  "Consecutive wins":
    `At least two singles wins in a row in the same series, in these picks. A missing winner breaks the run.
    Players can appear more than once.`,
  "Characters by year":
    `Each number is the character's share of that year's character picks, not of all games played. A game can
    count twice when both players picked a character.`,
  Characters:
    `Players is how many different people picked the character, so when it's one or two, the win rate is mostly
    about them. Low and high are the 95% range: where the win rate would probably end up with a lot more games.`,
  "One character's matchups":
    `A character's record against each other character, in games where both players picked one. Dittos and Random
    are left out.`,
  "Cumulative unique players":
    "How many different people had played by each event. It only goes up, since each event adds its first-timers.",
  Doubles:
    `Doubles stays separate from singles. The same two players are one team, and a new partner makes a new team.
    A team missing one of its players on start.gg isn't listed, and DQs don't count.`,
  "First and second visits":
    `Every bracket entered that year, split by whether it was that player's 1st time in these picks, their 2nd,
    or a later one.`,
  "Series history":
    `The number in each event's name, so a line climbs as a series goes on and drops if it starts over. The
    numbers are what TOs typed. Off weeks and series that don't number their events aren't on the chart. The
    totals and winners count every game and every bracket, whichever picks are made.`,
  "Notable upsets":
    `The chance is from a rating of each player's singles results before that day, and both players needed a good
    number of them. Only sets in this data count, so someone who mostly plays elsewhere can be better than their
    rating says.`,
  "Usual venue by year":
    `Where most events were that year. Online events count as one place. Average is players per event across the
    whole year.`,
  "Newcomers by year":
    `A newcomer's first recorded event in this view. Returned means they played another event in this view,
    including later years.`,
  Consistency:
    `Singles brackets only, for players who've entered at least 10. Making top 8 at a small bracket still counts
    as making top 8.`,
  "First tournament wins":
    `Each player's earliest recorded singles win in these picks. Earlier results outside these picks aren't
    counted.`,
  "Return visits":
    `How many players entered a 2nd, 3rd, 5th time in these picks, and so on. Conversion is the share of the row
    above who got this far.`,
  Retention:
    `Kept played last year and this year. Back played before but skipped last year. Lapsed played last year but
    not this year. Retention % is the share of last year's players who were kept.`,
  "Most played head-to-heads":
    `Sets and games won between the two players in this view. Games come from set scores, so a set entered
    without a score still counts as a set played, just with no games.`,
  "Most events": "Brackets entered in these picks, counting each player once per bracket.",
  "Plays elsewhere too":
    `Players from this series who also enter other series, with their brackets, wins and top 8s across all of
    them together.`,
  "Matchup matrix":
    `Each cell is the row character's record against the column character, in games where both players picked a
    character. The number in brackets is games played. Dittos show a dash and Random is left out. Click a cell
    to light up its row and column.`,
};

// added to that note on the cards where clicking a number says who it is
export const CLICK_HINTS = {
  Winners: "Click a count to see the events.",
  "Biggest brackets": "Click a player count to see who.",
  "Recent results": "Click a player count to see who.",
  "Every event": "Click a player count to see who.",
  "Newcomers by year": "Click a bar to see who.",
  "Events attended": "Click a bar to see who.",
  "Return visits": "Click a count to see who.",
  Retention: "Click a count to see who.",
  "Most events": "Click someone's events to list them.",
};

// the view buttons that say something else than their name in the Excel files
export const VIEW_NAMES = {
  All: "On and off weeks",
  On: "On weeks only",
  Off: "Off weeks only",
  Both: "Online and offline",
  Offline: "Offline only",
  Online: "Online only",
};

// the last card on a page
export const ABOUT_THE_NUMBERS = [
  `Results come from start.gg. An event here is one game at one tournament, so Ultimate singles and doubles at
  the same weekly are two events.`,
  `An event's player count is everyone who signed up, in any of its brackets. Players anywhere else are the ones
  who came, so someone who only got DQ'd isn't in them.`,
  `Wins, sets, characters and head-to-heads come from the normal singles brackets. Redemption, squad strike and
  other side or odd-rules brackets only count toward who came.`,
  `Player accounts are merged only when the saved data says it's the same person. Missing results and games with
  no character picked stay missing. Picking a different game, offline/online or on/off weeks also changes the
  records shown here.`,
];

// the sites this one got its ideas from, named under that card
export const CREDITS = {
  "Monday Night SmashBall": "https://monday-night-smashball.vercel.app/",
  "UB Smash": "https://ub-smash.vercel.app/",
};
