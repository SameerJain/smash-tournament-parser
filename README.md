# start.gg tournament series parser

Give it the name of a Smash series, or your city, and it makes that a website: who won, who shows up, head-to-heads, characters,
and how it has grown. The results come from start.gg, and you get them all as Excel files too.

![The top of a series' site, with its year in review and totals](screenshots/page-top.jpg)

[Monday Night SmashBall](https://monday-night-smashball.vercel.app) and [UB Smash](https://ub-smash.vercel.app) are two
sites with the same kinds of stats. They have their own code, in a separate project.

**[Look around a site this project made](https://smash-parser-demo.vercel.app)**, from Monday Night SmashBall's real results.

## Make one for your series or city

### What you need first

| | Do you need it? |
| --- | --- |
| [Python](https://www.python.org/downloads/) 3.11 or newer | **Yes.** It's the only thing to install by hand. On Windows, tick "Add python.exe to PATH" if its installer asks |
| Five Python add-ons | Yes. The `pip install` line below gets them all, once |
| A free [start.gg token](https://start.gg/admin/profile/developer) | Yes, for your own site. The example works without one |
| Node | **No.** Only `--deploy` with Vercel uses it, and you can drag the site onto Netlify Drop instead |
| Git, a database, a web server, an AI tool | No. "Code > Download ZIP" on GitHub is enough |

Not sure if you have Python? Type `python --version` in a terminal (`python3 --version` on a Mac or Linux).

### Then run it

Open a terminal in this folder:

```
python -m pip install -r requirements.txt
python start.py --example
```

That opens a site with made-up players, so you can look around before you have a start.gg token. Then make yours:

```
python start.py "Friday Night Smash"
```

For a whole city, with a page for each series in it and one that compares them:

```
python start.py "Buffalo, NY" --city --radius=40mi
```

For one tournament, give it the start.gg link:

```
python start.py https://start.gg/tournament/the-den-12
```

It asks for a free start.gg token the first time, gets every result, and opens the site. A big series takes a while, so it
says how far along it is and how long is left:

```
Brackets [########----------------] 33%  85 of 254, 13 min left  Friday Night Smash #61, Ultimate Singles
```

On Windows, double-clicking
`run-series.bat` does it all, and asks which of these you want. On a Mac or Linux, `sh run-series.command` does. **[GUIDE.md](GUIDE.md)** goes through it step by step, from the download to
putting the site online. It works on Windows, Mac and Linux, and every change is [tested](https://github.com/SameerJain/smash-tournament-parser/actions) on all three.

You can do all of it by typing these commands and changing a few short files. **Would you rather not?** Open this folder in an AI coding tool, like Claude Code or Codex, and say "make a site for my series". It
has [instructions](.claude/skills/make-my-site/SKILL.md) for doing the whole thing with you, and it never needs to see your
token.

Add any of these to your command:

| Add | What it does |
| --- | --- |
| `--output` | also makes the site a project of its own, with all its code and scripts to click |
| `--deploy` | also puts the site online |
| `--daily` | also runs again by itself every morning |
| `--view` | opens what's already there, without asking start.gg |
| `--near="Buffalo, NY"` | only looks around there, for a name other people use too. A latitude,longitude works too |
| `--radius=40mi` | how far around the city or place to look, in miles or km, instead of 25 miles |

### The output folder

`--output` makes `output/`, with a folder in it that needs nothing from this one. Move it, put it on GitHub, or give it to
whoever runs the series:

```
output/monday-night-smashball/
  view.bat             shows the site on this computer
  update.bat           gets new results
  put-online.bat       uploads the site
  every-morning.bat    updates it at 6 each morning from now on
  config.toml          already set to your series or city
  site/                the website's code and its numbers
  backend/             the code that updates it
  README.md            what each file is for
```

Each script has a `.command` for Mac and Linux too. A Mac opens it with a double-click. Your token isn't copied, and neither is the `data/` folder start.gg's
answers go in, since that ties accounts to where people live. A folder that's already there is never written over.

The rest of this page is about following many series at once, and how it all works.

## More pictures

These are all the example site, so every player in them is made up. On a phone, in light and dark:

![Three phone screens: the totals, the entrants chart in dark, and character win rates](screenshots/phone.jpg)

The combined page's entrants chart: tick a few series to compare just those, press Play and the
totals count up with the chart. Each kind of line has its own color, and so do its words and its checkbox.

![Combined page](screenshots/all-page.jpg)

A series page: the entrants line with its 10-bracket average and yearly trend lines.

![A series page](screenshots/series-page.jpg)

The same page in the classic design. One line in `site/design.js` picks which one you get.

![The classic design](screenshots/classic.jpg)

The map of where players are from. The colors go out from the town most of them are from, and a small town only counts
toward its state, so a pin never points at one person's home.

![The player map, with a key for its colors](screenshots/map.jpg)

The matchup matrix on the Characters cards: each cell is the row character's record against the column
character, green or red by win rate. Clicking a cell lights up its row and column.

![Matchup matrix](screenshots/matchup-matrix.jpg)

The themes: green, purple, red, teal, black and paper. There are blue and orange too, and without one each game has a color
of its own.

![Six of the themes](screenshots/themes.jpg)

## Setup

You need Python 3.11 or newer.

```
pip install -r requirements.txt
```

Then get a start.gg API token (start.gg → Developer Settings → Personal Access Tokens) and put it in a file
called `.env` in this folder:

```
STARTGG_TOKEN=your token here
```

`.env` is in `.gitignore`, so it never gets committed.

## Running it

```
python backend/update.py    pulls anything new from start.gg and rebuilds everything
python backend/serve.py     shows the site at http://127.0.0.1:4321
```

The first update pulls every bracket ever run in range, which can take hours for several cities, because start.gg only
allows 80 requests a minute. After that it only asks for what's new, so it takes a few minutes.

Add `--daily` to the first one, and it runs again every morning at 6, on Windows, Mac or Linux.

## How it works

There are three steps, and `update.py` runs them in order.

1. **`backend/scrape.py`** asks start.gg for tournaments and saves them in `data/`, unchanged.
2. **`backend/tables.py`** turns that into tables: who's who, which series each tournament is in, and every
   placing, set and game. It saves them in the workbook in `data/` (named after your project), so you can look at all of it in Excel.
3. **`backend/stats.py`** works out each page's numbers and saves one Excel file per page in `site/data/`.

The site, in `site/`, reads those files. The things you'd want to change are in four small files at the top of that
folder, and the code is in `site/code/`.

There is no database and no build step on purpose: the Excel files are the database. You can open one and
see every number on the page, and any plain static host can put the site online with nothing to run.

### The two designs

**New** is the look of the two live sites: a band of color across the top, big numbers, no boxes, and a color for each
Wrapped year. It's the default. **Classic** is the first one, with every card in a box. Both have the same cards and
numbers, a phone layout, and light and dark. The new one is a second stylesheet, `site/code/new-design.css`, loaded over
the first, so there's nothing to install or build for either. On a phone, a table too wide for the screen turns each row
into a few lines, so the matchup matrix is the only thing that scrolls sideways.

`DESIGN` in `site/design.js` picks one. `THEME` under it picks the colors: blue, green, teal, purple, red, orange,
black, or paper, which is cream with a book's letters. Leave it empty and each game has a color of its own. Your links and
clips are in that file too, and both designs show all of it.

### How tournaments are found

A tournament gets in one of four ways. The `Tournaments` sheet in the workbook in `data/` says which one
for each tournament, in the "Found by" column.

- **area**: it's within `radius` of an `[[areas]]` entry's center in `config.toml`. Delete every area to follow only named series instead, wherever they are.
- **TO**: it's an online tournament run by a TO who's run at least 3 in the area. Online tournaments have no
  address, so this is the only way to find them.
- **series**: its name has one of the series names listed in `config.toml`.
- **added**: its link is listed in `config.toml`.

Only the `games` in `config.toml` count. They start out as Melee, P+/PM, Smash 64, Brawl, Smash 4, Ultimate, and both
Rivals of Aether games. A bracket with fewer than 2 entrants never ran, so it's left out.

### How they're sorted into series

A tournament's series is its name without the number, week or subtitle. "Friday Night Smash #142" goes in Friday
Night Smash, and "TPG Off-Week 3 (Online)" goes in TPG. Two series are one when one name is inside the other
and the same TO ran both, like "GG Friday Night Smash" and "Friday Night Smash".

A series with 2 or more tournaments gets its own page. The rest are one-offs, and go on the Misc. events page
instead of the others, the way casual one-off events are kept apart on the UB Smash site.

An event is one game at one tournament, so Ultimate singles and doubles at the same weekly are two events.
Its singles bracket — the biggest one with "singles" in the name — is the one that counts for winners and
upsets. A tournament with one of the `off_week` words from
`config.toml` in its name is an off week.

Everyone in any bracket of an event counts as being there, unless all their sets were DQs. Sets, head-to-heads and
characters only come from the normal singles brackets, so redemption, squad strike and other side or odd-rules
brackets are left out of those. The words that mark them are `side` and `odd_rules` in `config.toml`.

### Who's who

start.gg gives every player an id, but the same person can end up with more than one: a TO can type someone in
by hand instead of picking their account, and people sometimes make a new account. `backend/people.py` only
folds the obvious cases together:

- a player a TO typed in by hand (no start.gg account), under the same tag as someone's account
- a new account under the same tag, that started after the old one stopped being used

Two people with the same tag are never merged if they were in the same bracket, or used their accounts at the
same time. Every merge is in the `Merged accounts` sheet of the workbook in `data/`.

### What some of the cards count

- **Newcomers and return rates** go by the first time someone shows up in the games and weeks picked, and **First
  tournament wins** by their first singles win there. It isn't about their whole career.
- **Consistency** counts singles brackets, for players who entered at least 10.
- **Wrapped** is a small recap of a year: who won most, the most played head-to-head, the best newcomer and so on, for
  the game and picks showing. Clicking one lists the ten that came closest. It can go by the calendar year, the school
  year or both. The one in season opens the page, and **Every year wrapped** near the bottom has them all. Calendar years
  show from December 16 through January 10 and school years from May 16 through May 31, by the day someone opens the page.
  `[wrapped]` in `config.toml` has those dates, the day a school year starts, and how much a year needs to get one: 8
  events and 100 sets, and 100 games with a character reported for Top character. The Misc. events page has none.
- **Next event** is the soonest tournament still to come, with any others after it. `scrape.py` looks for them on
  every update and keeps the ones run by a TO who's already in the data, since anyone can make a tournament with any
  name. Once it starts it's the current event, and it comes off the page 6 hours later. With nothing posted there's no card.
- **Series history** reads the number out of each event's name, like the 142 in "Friday Night Smash #142", the 3 in
  "The Den 3" or the 23 in "The Hive XXIII". A name without one counts as the next number. Press Play and the totals
  and top winners count up with the chart. Those two cover every game on the page.
- **First and second visits** splits each year's entrants by whether it was their 1st bracket entered, their 2nd, or a later one.
- **Doubles** goes by the two people on a team, so it's the same team however they signed up. A win counts for both
  of them in the by-partner card. Triples and teams with someone who isn't on start.gg only show in the results.
- **Characters** has a 95% range next to each win rate: where it would probably end up with a lot more games. The
  chart leaves out characters with under 20 games.
- **Upsets** goes by seed. **Notable upsets** goes by results: `backend/ratings.py` rates every player in each game
  from their earlier sets, and the card lists the wins that were least likely that day. Tried on 40,000 sets, players
  it gave 60 to 70% won 68% of the time, and players it gave 80 to 90% won 88%.

- **Every event** has a search box, and a tag button to see only some of them: a series, offline or online, on or off weeks,
  or what was on that day, like doubles or a side bracket. Pick as many as you like. Only the kinds a page has more than one
  of are there, so a page with nothing to choose from has no button.

## Building a site for your own series

**[GUIDE.md](GUIDE.md)** walks through it: one series or city with `start.py`, or several places with `config.toml`, then fixing the
names it gets wrong, switching cards off, and putting the site online.

## Changing things

| To change | Open | Then |
| --- | --- | --- |
| This whole folder to be one series' or city's site | `[follow]` in `config.toml` | run `python start.py` |
| Calendar or school years in Wrapped, and when it shows | `[wrapped]` in `config.toml` | run `python backend/update.py` |
| The Twitch channel clips come from | `[clips]` in `config.toml` | run `python backend/update.py` |
| Which tournaments, series names, and what gets counted | `config.toml` | run `python backend/update.py` |
| One person who shows up as two, or two as one | `people.toml` | run `python backend/update.py` |
| The design, the theme, your links, the clips you pick and the ones to hide | `site/design.js` | reload the page |
| Which cards and sections show, their order and their names | `site/layout.js` | reload the page |
| The notes on the cards, the view buttons' names, the text at the bottom | `site/words.js` | reload the page |
| Colors, fonts, page width and corners | `site/theme.css` | reload the page |
| How a card works | its file in `site/code/cards/` | reload the page |
| What's in a card's numbers | its file in `backend/cards/` | run `python backend/update.py` |

Each file starts with how to use it. A card with nothing to show for the game and weeks picked is left off by itself, and
so is a section with no cards.

Hiding a card in `site/layout.js` still leaves its numbers in the Excel files. To leave them out of those too, put its
name in `leave_out` under `[cards]` in `config.toml`. Three names there aren't cards but the lists behind the clicks:
`Event players`, `Character games` and `Head-to-head sets`. They're most of each file's size. Without the first, clicking
a number no longer says who it is and the Compare series boxes go away. Without the second there are no matchups, and
without the third a pair's sets can't be opened.

To pull one series' brackets again without searching for new tournaments:

```
python backend/scrape.py --only "Friday Night Smash"
```

The counting the site does in the browser (who is behind a number, the series compare totals, the
matrix records) lives in `site/code/logic.js` with nothing about the page in it, so it can be checked
without a browser. The backend checks are in `backend/test_stats.py`, the browser-side ones in
`site/code/logic.test.mjs`:

```
cd backend && python -m unittest test_stats
node --test site/code/logic.test.mjs
```

`npm run format` puts all the code in one style, with [Ruff](https://docs.astral.sh/ruff/) for the Python and Prettier for
the rest. It needs Node, and Ruff from `pip install ruff`.

## Files

```
start.py             one series or city with one command, in a folder of its own
AGENTS.md            tells AI tools where to start. the steps are in .claude/skills/make-my-site/
run-series.bat       the same, for double-clicking on Windows
run-series.command   the same, for a Mac or Linux
.github/workflows/   runs the checks on all three systems after every push
config.toml          what to pull from start.gg
package.json         says the site's JavaScript is ES modules, for the node tests, and has the format command
ruff.toml            how wide a line of Python can be
pytest.ini           where the Python checks are, for anyone who runs them with pytest
people.toml          fixes for who's who
backend/
  settings.py        where everything is, and the two files above
  startgg.py         every request to start.gg
  progress.py        the bar that says how long is left
  example.py         makes up the players and results --example shows
  scrape.py          step 1: finds tournaments, past and upcoming, and pulls their brackets
  people.py          who's who
  tables.py          step 2: the tables, and the workbook in data/
  ratings.py         how likely each set's winner was to win it, for Notable upsets
  find.py            which tournaments config.toml asks for, past and upcoming
  pages.py           which pages there are: one per series, the combined page, the one-offs
  series.py          a tournament's series and number, from its name
  places.py          a profile's hometown, as place names
  geocode.py         where a place is on a map
  clips.py           clips people made at the events, from your Twitch channel
  cards/             every card on a page, one file per kind of card
  files.py           reading and writing the JSON and Excel files
  workbook.py        saves all the tables in one workbook in data/, for looking things up
  stats.py           step 3: every page's numbers, in site/data/, plus the detail sheets
  test_stats.py      checks on all three steps
  preview.py         what a chat shows when the site's link is posted
  update.py          runs all three steps, and the upload
  output.py          makes a site a project of its own
  schedule.py        runs it every morning
  serve.py           shows the site on this computer
data/                what start.gg sent, as it sent it (not committed)
my-series/           what start.py makes, one folder for each series (not committed)
output/              what start.py --output makes (not committed)
site/
  design.js          new or classic, the theme, and your links and clips
  layout.js          which cards show, and in what order
  words.js           the text on the page
  theme.css          colors, fonts and sizes
  index.html         the empty page the cards go in
  vercel.json        security headers for Vercel, and _headers has them for Netlify and Cloudflare Pages
  code/
    app.js           starts the site and draws the header
    page.js          what's showing: the page, its numbers and the view picked
    sections.js      draws the cards in layout.js
    menu.js          the menu, and the Menu and Dark buttons
    links.js         your links at the top, with a Live now light on Twitch
    clips.js         the Clips button and its window
    logos.js         the logos on those links
    cards/           one file per kind of card
    charts/          line charts with their play button, and bars
    table.js         every table
    popup.js         the lists that open over the page
    parts.js         small pieces the cards are built from
    logic.js         the counting behind the clicks, with checks in logic.test.mjs
    map.js           the people and venue maps
    xlsx.js          reads the Excel files
    style.css        where everything goes
    new-design.css   what the new design changes about that
    fonts/           the new design's font, Archivo, and its license
  data/              _pages.xlsx (the pages and site settings, read first) and one Excel file per page
screenshots/         the pictures at the top of this readme
VIDEO.md             the plan for the how-to video, and notes for an AI helping make it
```

The people map uses the location on each player's start.gg profile. It only shows a town with at least 3
players in it, and counts anyone else toward their state, so it never points at one person.
`data/locations.json` ties accounts to where they live, so it stays on the computer that ran the update.
