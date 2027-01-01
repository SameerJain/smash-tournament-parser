// The counting the site does itself: who's behind a number, comparing series, the matchup matrix and Wrapped.
// Nothing here touches the page, so logic.test.mjs can check it without a browser.

export function compare(a, b) {
  if (a == null) return b == null ? 0 : 1;
  if (b == null) return -1;
  return typeof a === "number" ? a - b : String(a).localeCompare(String(b));
}

// a detail sheet's rows that belong in the view. their Where is Offline or Online and their
// Weeks is On or Off, so a view of Both or All weeks keeps every row
export function detailRowsForView(rows, view) {
  return rows.filter(
    (row) =>
      row.Game === view.Game &&
      (view.Where === "Both" || row.Where === view.Where) &&
      (view.Weeks === "All" || row.Weeks === view.Weeks),
  );
}

export function datesOf(events) {
  return events.map((event) => event.Date).sort();
}

// rows in a Map by what keyOf says each one belongs to, in the order they first come up
export function groupBy(rows, keyOf) {
  const groups = new Map();
  for (const row of rows) {
    const key = keyOf(row);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(row);
  }
  return groups;
}

// the columns of an event to narrow a list down by. an event can have more than one kind of bracket
const TAG_COLUMNS = ["Series", "Held", "Week", "Brackets"];

function tagsIn(row, column) {
  if (!row[column]) return [];
  return column === "Brackets" ? row[column].split(", ") : [row[column]];
}

// each tag these events have, with how many have it. a column where they're all the same has nothing to pick
export function tagsOf(rows) {
  return TAG_COLUMNS.flatMap((column) => {
    const counts = new Map();
    for (const row of rows) for (const tag of tagsIn(row, column)) counts.set(tag, (counts.get(tag) ?? 0) + 1);
    return counts.size < 2 ? [] : [...counts].map(([tag, events]) => ({ column, tag, events }));
  });
}

// whether an event has any of the tags picked in each column, so two series and Online is either one's online events
export function hasTags(row, wanted) {
  return [...groupBy(wanted, ({ column }) => column)].every(([column, tags]) =>
    tags.some(({ tag }) => tagsIn(row, column).includes(tag)),
  );
}

// each player's events, by who they are
export function eventsByPerson(rows) {
  return groupBy(rows, (row) => String(row._person));
}

// the years one player's events fall in
export function yearsPlayed(events) {
  const played = new Set();
  for (const event of events) played.add(Number(event.Date.slice(0, 4)));
  return played;
}

// the year before this one in a sorted list of years, which skips years with no events,
// the same way the Retention card's counts were worked out
export function lastYearBefore(years, year) {
  return years[years.indexOf(year) - 1];
}

// whether a player who played in these years is in one of the Retention card's counts for year.
// kept played last year too, back played before but skipped last year, and lapsed played last
// year but not this one
export function inRetentionGroup(played, year, lastYear, column) {
  const thisYear = played.has(year);
  const last = played.has(lastYear);
  let before = false;
  for (const other of played) {
    if (other < year) before = true;
  }
  if (column === "Active") return thisYear;
  if (column === "New") return thisYear && !before;
  if (column === "Kept") return thisYear && last;
  if (column === "Back") return thisYear && before && !last;
  return last && !thisYear; // lapsed
}

// who went to each event, by the event's start.gg link
export function playersByEvent(rows) {
  const players = new Map();
  for (const row of rows) {
    const key = row["Event link"];
    if (!players.has(key)) players.set(key, new Set());
    players.get(key).add(String(row._person));
  }
  return players;
}

// the events in date order with the line each one is on, and how many different people had come to any of them by then
export function seriesLines(events, players) {
  const seen = new Set();
  const ordered = [...events].sort((a, b) => compare(a.Date, b.Date));
  return ordered.map((row) => {
    for (const person of players.get(row["Event link"]) || []) seen.add(person);
    return { ...row, _line: row.Series, _joined: true, _distinct: seen.size };
  });
}

// one series' totals. its players are the different people who went to its events, so nobody is
// counted twice for going to two of them
export function totalsOf(name, events, players) {
  const people = new Set();
  let entrants = 0;
  let biggest = 0;
  let first = null;
  let latest = null;
  for (const event of events) {
    entrants += event.Players;
    biggest = Math.max(biggest, event.Players);
    if (first === null || event.Date < first) first = event.Date;
    if (latest === null || event.Date > latest) latest = event.Date;
    for (const person of players.get(event["Event link"]) || []) {
      people.add(person);
    }
  }
  const average = events.length ? Math.round((entrants / events.length) * 10) / 10 : 0;
  return {
    Series: name,
    "Series link": events[0]?.["Series link"] ?? null,
    Events: events.length,
    Players: people.size,
    Entrants: entrants,
    Average: average,
    Biggest: biggest,
    First: first,
    Latest: latest,
  };
}

// a row per series, and a Together row when more than one is given. together's players are
// everyone who went to any of them, counted once each, and it has no page of its own to link to
export function seriesTotals(names, events, players) {
  const totals = [];
  for (const name of names) {
    const own = events.filter((event) => event.Series === name);
    totals.push(totalsOf(name, own, players));
  }
  if (names.length > 1) {
    const together = totalsOf("Together", events, players);
    together["Series link"] = null;
    totals.push(together);
  }
  return totals;
}

// what a page adds up to by a date, every game together, from its Every event and Event players
// rows. players are different people, so someone who plays two games counts once. some old events
// have no player list on start.gg, so only the events know about those
export function totalsUpTo(events, people, date) {
  const soFar = (row) => !date || row.Date <= date;
  const held = events.filter(soFar);
  const tournaments = new Set(held.map((event) => event["Event link"]));
  const totals = {
    Tournaments: tournaments.size,
    Events: held.length,
    Entrants: held.reduce((sum, event) => sum + event.Players, 0),
  };
  if (people.length) {
    const different = new Set(people.filter(soFar).map((row) => String(row._person)));
    totals["Unique players"] = different.size;
  }
  return totals;
}

// each game's players by singles wins up to a date, from its Every event rows. games with
// the most events come first
export function winnersUpTo(events, date) {
  const games = new Map();
  for (const event of events) {
    if (!games.has(event.Game)) games.set(event.Game, { events: 0, players: new Map() });
    const game = games.get(event.Game);
    game.events += 1;
    if (!event.Winner || (date && event.Date > date)) continue;
    const who = event["Winner link"] ?? event.Winner; // two people can share a tag
    if (!game.players.has(who)) {
      game.players.set(who, {
        Player: event.Winner,
        "Player link": event["Winner link"],
        Wins: 0,
      });
    }
    game.players.get(who).Wins += 1;
  }

  const ordered = [...games.entries()].sort((a, b) => b[1].events - a[1].events);
  return ordered.map(([game, { players }]) => {
    const rows = [...players.values()];
    rows.sort((a, b) => b.Wins - a.Wins || compare(a.Player, b.Player));
    return { game, rows };
  });
}

// how strong a matrix cell's color is: barely there for a few games, stronger as the win rate moves away from half
export function shadeStrength(share, played) {
  if (played < 3) return "6%";
  return `${Math.round(Math.min(0.45, Math.abs(share - 0.5) * 1.6 + 0.05) * 100)}%`;
}

// the rows from the ticked series. picked is the set of their names, or empty to keep them all
export function inPicked(rows, picked) {
  return picked.size ? rows.filter((row) => picked.has(row.Series)) : rows;
}

// the characters in these games, most played first, counting a game for both characters in it
export function charactersIn(games) {
  const counts = new Map();
  for (const game of games) {
    const winner = game["Winner character"];
    const loser = game["Loser character"];
    counts.set(winner, (counts.get(winner) || 0) + 1);
    counts.set(loser, (counts.get(loser) || 0) + 1);
  }
  return [...counts.entries()].sort((a, b) => b[1] - a[1] || compare(a[0], b[0])).map((entry) => entry[0]);
}

// one character's record against every other character it played, most played first
export function opponentsOf(games, character) {
  const opponents = new Map();
  const record = (name, won) => {
    if (!opponents.has(name)) opponents.set(name, { Opponent: name, Games: 0, Won: 0, Lost: 0 });
    const row = opponents.get(name);
    row.Games += 1;
    if (won) row.Won += 1;
    else row.Lost += 1;
  };
  for (const game of games) {
    const winner = game["Winner character"];
    const loser = game["Loser character"];
    if (winner === loser) continue; // a ditto says nothing about the matchup
    if (winner === character) record(loser, true);
    if (loser === character) record(winner, false);
  }

  const rows = [...opponents.values()];
  for (const row of rows) row["Win %"] = Math.round((100 * row.Won) / row.Games);
  return rows.sort((a, b) => b.Games - a.Games || compare(a.Opponent, b.Opponent));
}

// the Characters by year rows turned sideways: a row per character, most picked first, with its
// share of each year's picks. a year nobody picked it is a 0
export function sharesByYear(rows) {
  const years = [...new Set(rows.map((row) => row.Year))].sort();
  const characters = new Map();
  for (const row of rows) {
    if (!characters.has(row.Character)) {
      characters.set(row.Character, { picks: 0, shares: new Map() });
    }
    const character = characters.get(row.Character);
    character.picks += row.Selections;
    character.shares.set(row.Year, row["Share %"]);
  }
  const ordered = [...characters.entries()].sort((a, b) => b[1].picks - a[1].picks || compare(a[0], b[0]));
  return ordered.map(([name, { shares }]) => {
    const line = { Character: name };
    for (const year of years) line[`${year} %`] = shares.get(year) ?? 0;
    return line;
  });
}

// the top characters by games played, and each pairing's record both ways round: games won by
// the first character, and games played
export function matchupRecords(games, picked, limit) {
  const rows = inPicked(games, picked);
  const names = charactersIn(rows).slice(0, limit);
  const inMatrix = new Set(names);
  const records = new Map();
  const recordGame = (rowName, columnName, won) => {
    const key = `${rowName} vs ${columnName}`;
    if (!records.has(key)) records.set(key, [0, 0]);
    const record = records.get(key);
    record[1] += 1;
    if (won) record[0] += 1;
  };
  for (const game of rows) {
    const winner = game["Winner character"];
    const loser = game["Loser character"];
    if (!inMatrix.has(winner) || !inMatrix.has(loser)) continue;
    recordGame(winner, loser, true);
    recordGame(loser, winner, false);
  }
  return { names, records };
}

export function countOf(number, one, many = `${one}s`) {
  return `${number.toLocaleString("en-US")} ${number === 1 ? one : many}`;
}

// the year Wrapped is about on this day, or null when it isn't showing. shows is its first and last day, like 12-16 to
// 01-10, and starts is the day its years start. a year goes by when it started, so may of 2026 is in the 2025 school year
export function wrappedYear(now, timeZone, shows = "12-16 to 01-10", starts = "01-01") {
  // sweden writes its dates like 2026-12-16
  const today = new Date(now).toLocaleDateString("sv-SE", { timeZone });
  const [year, day] = [Number(today.slice(0, 4)), today.slice(5)];
  const [first, last] = shows.split(" to ");
  const showing = first <= last ? day >= first && day <= last : day >= first || day <= last;
  if (!showing) return null;
  const opened = day >= first ? year : year - 1;
  return first >= starts ? opened : opened - 1;
}

// a Wrapped award's row as a few words: the player, both players in a pair, or an event's day
export function wrappedName(row) {
  if (row.Date) {
    const day = { month: "short", day: "numeric", timeZone: "UTC" };
    return new Date(row.Date).toLocaleDateString("en-US", day);
  }
  return row.Opponent ? `${row.Name} vs. ${row.Opponent}` : row.Name;
}

// who won one of Wrapped's awards, with everyone tied for it. more than a few names won't fit in
// a tile, so those read as a count
export function wrappedWinners(rows) {
  const most = Math.max(...rows.map((row) => row.Amount));
  const names = new Map();
  for (const row of rows) {
    if (row.Amount !== most) continue;
    // one player can have the longest streak twice, and two people can share a tag
    const name = wrappedName(row);
    names.set(`${row.Date ?? row["Name link"]} ${name}`, name);
  }
  return names.size > 3 ? `${names.size} tied` : [...names.values()].join(", ");
}

// how a year's average compares with the year before's, or nothing without one
export function comparedToLastYear({ Average: average, "Average before": before, "Label before": lastYear }) {
  if (before == null) return "";
  const change = average - before;
  if (!change) return `, the same as ${lastYear}`;
  return `, ${Math.abs(change)} ${change > 0 ? "more" : "fewer"} than ${lastYear}`;
}

// whether an event that started then is over. start.gg's end times are often left blank, so it gets 6 hours
export function eventIsOver(starts, now) {
  return (starts + 6 * 3600) * 1000 <= now;
}

// where a clip can come from: what its links look like, and the address that plays only the video
const CLIP_PLAYERS = {
  Twitch: [
    /^https:\/\/(?:(?:www\.|m\.)?twitch\.tv\/\w+\/clip|clips\.twitch\.tv)\/([\w-]+)/,
    // Twitch only plays on the site the address names
    (id, host) => `https://clips.twitch.tv/embed?clip=${id}&parent=${host}&autoplay=true`,
  ],
  YouTube: [
    /^https:\/\/(?:(?:www\.|m\.)?youtube\.com\/(?:watch\?(?:.*&)?v=|shorts\/)|youtu\.be\/)([\w-]+)/,
    (id) => `https://www.youtube-nocookie.com/embed/${id}?autoplay=1`,
  ],
  X: [/^https:\/\/(?:x|twitter)\.com\/\w+\/status\/(\d+)/, (id) => `https://twitter.com/i/videos/tweet/${id}`],
};

// the clips in the order they play: the picked ones marked first, the ones found on Twitch, then the other picked ones
export function clipOrder(picked, found, hidden) {
  const rest = found
    .map(({ Title, Link }) => ({ title: Title, url: Link }))
    .filter(({ url }) => !hidden.includes(url) && !picked.some((clip) => clip.url === url));
  return [...picked.filter((clip) => clip.first), ...rest, ...picked.filter((clip) => !clip.first)];
}

// the site a clip is on and the address that plays it, or null for a link that can't play here
export function clipPlayer(url, host) {
  for (const [site, [pattern, address]] of Object.entries(CLIP_PLAYERS)) {
    const id = pattern.exec(url)?.[1];
    if (id) return { site, src: address(id, host) };
  }
  return null;
}
