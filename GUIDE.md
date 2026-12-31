# Building a site for a tournament series or a city

This makes a site with the same kinds of stats as the ones for [Monday Night SmashBall](https://monday-night-smashball.vercel.app)
and [UB Smash](https://ub-smash.vercel.app): one page for the series, with entrants over time,
who wins, characters, head-to-heads and every bracket listed. You also get all of it as Excel files.

There are two ways to do it. `start.py` does one series or one city with one command, and it's the one most people want.
The second half of this guide is for a site that picks out certain series or covers several places.

**Would you rather not touch any of this?** Do step 1's download, open the folder in an AI coding tool like Claude Code or
Codex, and say "make a site for my series". In Claude Code, `/make-my-site` starts it too. It asks what you want, runs the
commands, and tells you when it needs you, like for the token. Never paste the token in the chat.

# One series or city, one command

## 1. Download it

The only thing you have to install yourself is [Python 3.11 or newer](https://www.python.org/downloads/). On Windows, if the
installer has an **Add python.exe to PATH** box, tick it. To check if you already have it, type `python --version` in a
terminal, or `python3 --version` on a Mac or Linux.

You don't need Node, Git, a database or an AI tool. Node is only for putting the site online with Vercel's `--deploy`, and
step 5 has a way without it.

Then get this project. Either press **Code → Download ZIP** on
[its GitHub page](https://github.com/SameerJain/smash-tournament-parser) and unzip it, or:

```
git clone https://github.com/SameerJain/smash-tournament-parser.git
```

Open a terminal in the folder that has `start.py` in it. On Windows, open the folder in File Explorer, type
`powershell` in the address bar and press Enter. On a Mac, open Terminal, type `cd` and a space, drag the folder onto the
window and press Enter. Then install what it needs, once. On Windows:

```
python -m pip install -r requirements.txt
```

On a Mac or Linux, where the middle line is needed again in every new terminal:

```
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

To see what you'll end up with, run this. It makes a site with made-up players in a few seconds, and needs no token:

```
python start.py --example
```

## 2. Get a start.gg token

A token is a free key that lets the script ask start.gg for results. Log in to start.gg, open
[Developer Settings](https://start.gg/admin/profile/developer), press **Create new token**, name it anything, and copy
it. start.gg only shows it once, and it lasts a year.

The script asks for it the first time and keeps it in a file called `.env`. Don't share that file.

## 3. Run it

Use the series' name as it is on start.gg, without the number:

```
python start.py "Monday Night SmashBall"
```

For every series in a city, give it the city and add `--city`:

```
python start.py "Buffalo, NY" --city
```

That looks for every tournament within 25 miles, whatever it's called. `--radius=40mi` or `--radius=60km`
changes how far. Each series gets its own page, with a page that compares them. It looks the city up on OpenStreetMap and
says where it found it, so add the state or country if it's the wrong one. A big city can take hours the first time. If
one series comes out as two pages, put its names under `[series_names]` in `config.toml` and run it again.

For one tournament, and nothing else, give it the start.gg link:

```
python start.py https://start.gg/tournament/the-den-12
```

A series' name finds every tournament with that in its name, pulls the brackets, works out the numbers and opens the site in your
browser. start.gg only allows 80 requests a minute, so the first run is slow: Monday Night SmashBall (188 tournaments,
255 brackets) took 19 minutes when timed on Dec 29, 2026. A bar shows how many brackets are done and about how long is left.
You can stop it with Ctrl+C, and the next run carries on from there.

Run the same command again whenever you want the new results. It re-searches and re-checks the map places, so a big
series took 8 minutes the second time on Dec 23, 2026 - but it only re-pulled 2 brackets, the ones under 14 days old.
On Windows, double-clicking `run-series.bat` in this folder does the same thing, and asks for the name. On a Mac
or Linux, `sh run-series.command` does, and it installs what it needs by itself.

| When | Command |
| --- | --- |
| The series has gone by more than one name. The first is the one on the site | `python start.py "UB Smash" "Smash Royale"` |
| Other people's tournaments have the same name | `python start.py "The Den" --near="Buffalo, NY" --radius=25mi` |
| You just want to open the site again | `python start.py "The Den" --view` |
| You want it online too, once step 5 is set up | `python start.py "The Den" --deploy` |
| You want it to run by itself every morning | `python start.py "The Den" --daily` |
| You want the site's code in a folder of its own | `python start.py "The Den" --output` |
| You want the results without opening the site | `python start.py "The Den" --no-view` |

`--near` takes a city, or a latitude and longitude. Right-click the venue on Google Maps to copy those. If you already ran it without
`--near`, add `--fewer` that one time. The script keeps the longer list otherwise, in case start.gg had a bad day.

## 4. What you get

Everything is in `my-series/`, in a folder named after the series:

```
my-series/monday-night-smashball/
  monday-night-smashball.xlsx     every tournament, bracket, placing, set, game and player
  site/                           the website. this is the folder to put online
  site/data/                      the numbers on the website, as Excel files
  data/                           what start.gg sent. keep this one to yourself
```

**For Excel,** open the `.xlsx` in the series' folder. It works in Google Sheets and LibreOffice too. Every sheet has
its headings frozen, so turn on **Data → Filter** to look someone up. The next run writes the file again, so save
your own changes under another name, and close it before you run the script.

**For the web view,** use `--view`. Opening `site/index.html` by double-clicking doesn't work, because browsers
don't let a page opened that way read the Excel files next to it.

## 5. Put it online

Only upload the `site` folder. `data/locations.json` ties accounts to where people live, so the `data` folder next to
it stays on your computer.

The easiest way needs no terminal: log in to Netlify, open [Netlify Drop](https://app.netlify.com/drop), and drag the
`site` folder onto it. To update it later, run the script again and drag the folder onto the box in your project's
**Deploys** page.

With Vercel's command line tool, log in once with `npx vercel login`. Then it's one command, and the same one updates it:

```
npx vercel deploy my-series/monday-night-smashball/site --prod --yes --project my-series --create-if-missing
```

Change `my-series` to the name you want in the address. **The upload replaces whatever that project has now**, so make sure
it isn't one you already use for something else. Always leave `--project` in: without it, the upload can go to a project
the folder was linked to before.

To have `start.py` do that part too, put the command under `[deploy]` in `config.toml`, with your name in it. It fills in
`{site}` with the series' folder:

```toml
[deploy]
command = "npx vercel deploy {site} --prod --yes --project my-series --create-if-missing"
```

Then add `--deploy`:

```
python start.py "Monday Night SmashBall" --deploy
```

When the link is posted in a chat, it shows the series' name and totals. For a picture of them too, put the site's
address in `address` under `[site]` in `config.toml`, run the script again and upload the folder again. The picture is
made with Edge or Chrome, so one of them has to be installed.

## 6. Change it

Change the files in the main folder, since each run copies `site/` over the series' own. To see a change to anything in
`site/`, run the command with `--view`, which doesn't ask start.gg for anything. The rest needs a normal run.

- **The design:** `DESIGN` in `site/design.js`. `"new"` is what you get to begin with: a band of color across the top and
  big numbers, like the two sites at the start of this guide. `"classic"` has every card in a box.
- **The colors:** `THEME` in the same file. Put in `"blue"`, `"green"`, `"teal"`, `"purple"`, `"red"`, `"orange"`, `"black"` or
  `"paper"`, or leave it empty for a different color for each game. Either design can have any of them.
- **Your links:** `LINKS` in `site/design.js`, for a Discord, Twitch, YouTube, X or Instagram. They go at the top with
  their logos, and a Twitch channel that's streaming says **Live now**. Any other site works too, without a logo.
- **Clips:** `CLIPS` in `site/design.js` takes links to Twitch clips, YouTube videos and X posts. They play in a window on
  the site. Step 9 finds them on your Twitch channel by itself. With no clips at all there is no Clips button.
- **Cards:** `site/layout.js` lists them in order. Move a line to move a card, or delete it to hide one.
- **Text:** `site/words.js`.
- **A color or font of your own:** `site/theme.css`. Each game has one `--game` color, and the rest are mixed from it. White words
  go on it, so pick a dark one.
- **Another game:** the list starts out as Smash and Rivals of Aether. For anything else, put its number in `games`
  under `[scraper]` in `config.toml`.
- **A tournament that shouldn't be there, or one that's missing:** put its start.gg link in `skip`
  under `[scraper]`, or in `add` under `[follow]`.
- **Time zone:** the site uses the one most of the tournaments are in. `time_zone` under `[site]` picks another.
- **Wrapped:** a recap of the year shows by itself from December 16 through January 10, once a year has 8 events and 100
  sets. For a series at a college, put `"academic"` in `years` under `[wrapped]` in `config.toml`, and set the day your
  school year starts. That one shows from May 16 through May 31. All of those dates and numbers are in the same place.
- **One person showing up as two:** `people.toml`.

## 7. Keep it fresh

Add `--daily`, and your computer runs the same command by itself every morning at 6, while it's on. With `--deploy`
too, the new results go online each time:

```
python start.py "Monday Night SmashBall" --deploy --daily
```

It says how to stop it, and what each run did is in `update.log` in the series' folder. It uses
Task Scheduler on Windows, launchd on a Mac and cron on Linux. If a Windows computer or a Mac was asleep at 6, it runs
once it wakes up. A Mac can block scheduled runs from reading Desktop,
Documents and Downloads, so keep the project somewhere else in your home folder there.

## 8. Get the code as a project of its own

```
python start.py "Monday Night SmashBall" --view --output
```

That makes `output/monday-night-smashball/`: the website, the code that updates it, and scripts to double-click. It needs
nothing from this folder, so you can move it, change it, put it on GitHub or give it to someone. `--view` uses the results
you already have. Leave it off to get new ones first.

- `view.bat` shows the site, `update.bat` gets new results, `put-online.bat` uploads it, and `every-morning.bat` keeps it
  updated. On a Mac, double-click the `.command` ones. On Linux, run them in a terminal, like `./view.command`.
- `config.toml` is already set to your series or city, under `[follow]`, so `python start.py` needs no name there.
- `put-online` needs a command under `[deploy]` first, from step 5.
- Its first update asks for your token and takes as long as the first pull did. To skip the wait, copy the `data` folder
  from `my-series/monday-night-smashball/` into it. Don't give that folder to anyone else or put it online.
- From then on, change the files in that folder and not in this one. Running `--output` again stops if it's there already,
  so it can't write over your changes.

## 9. Find clips by itself

Every update can look on your Twitch channel for clips people made at your events, and put the most viewed ones behind the
Clips button. It needs a free key from Twitch:

1. Log in at [dev.twitch.tv/console/apps](https://dev.twitch.tv/console/apps) and press **Register Your Application**. Twitch
   wants two-factor login turned on first.
2. Give it any name, put `http://localhost` as the redirect, and pick **Website Integration**.
3. Open it, copy the Client ID, press **New Secret**, and add both to `.env`, on lines of their own:

```
TWITCH_CLIENT_ID=your id here
TWITCH_CLIENT_SECRET=your secret here
```

Then put your channel in `twitch` under `[clips]` in `config.toml`, like `["your-channel"]`, and run it again. It takes
clips from the day of an event and the day after. Nobody checks them before they show, so look through them now and then,
and put the link of any you don't want in `HIDDEN_CLIPS` in `site/design.js`.

## If it doesn't work

- **`python` isn't recognized**: install Python again, tick **Add python.exe to PATH** if the installer has it, and open a new
  terminal.
- **A Mac won't open a `.command` file**: it does that with downloads. Run it in Terminal with `sh` and a space before its name.
- **It says something is missing**: run the `pip install` line from step 1.
- **`update.log` says No token yet**: a scheduled run can't ask for one, so it stops there and changes nothing. Run the same
  command in a terminal once, or open `update.bat` in an output folder, and paste your token when it asks.
- **start.gg didn't take the token**: delete `.env`, make a new token and run it again.
- **No tournaments**: copy the name from a tournament's page on start.gg, leave the number off, and check its game is in `games`.
- **Tournaments that aren't yours**: look at the Tournaments sheet to see which, then use `--near` or `skip`.
- **Access is denied on an .xlsx**: it's open in Excel. Close it and run it again.

# Certain series, or several places

This way everything comes from `config.toml`, and the results go in `data/` and `site/` in the main folder. `config.toml`
has no places in it to begin with, so add yours first.

## 1. Get ready

```
python -m pip install -r requirements.txt
```

Make a start.gg token (start.gg → your profile → Developer Settings → Personal Access Tokens) and put
it in a file called `.env` next to `config.toml`:

```
STARTGG_TOKEN=your token here
```

`.env` is in `.gitignore`, so your token never gets committed.

## 2. Say which tournaments

In `config.toml`, take the `#` off the example `[[areas]]` block and set it to your series' town:
right-click the place on Google Maps to copy its latitude and longitude. Then keep only your series'
tournaments by listing a bit of their name under `series`, like this:

```toml
[[areas]]
name = "Buffalo"
center = "42.8864,-78.8784"
radius = "25mi"
series = ["Monday Night Smash"]
```

Tournaments outside that circle still come in two other ways:

- a name under `[scraper] series` is pulled in wherever it is, useful for one series that travels, or
  with no areas at all
- an online tournament run by a TO who has already run `local_to` (3, by default) tournaments in your
  area counts as a local TO's tournament

Single tournaments can be added or skipped by their start.gg link under `[scraper] add` and `skip`.
The games pulled in are `[scraper] games`; the numbers for the common ones are written above that line.

A series needs `series_min` (2) tournaments for a page of its own. Smaller ones land together on the
Misc. events page, and the Compare series page holds the series with their own pages. To have nothing
but one series, or one city, put its name in `names` under `[follow]` instead, and the areas aren't used.

## 3. Fix the names it gets wrong

A tournament's series is its name with the number, week and subtitle taken off, so "Friday Night
Smash #142" is in Friday Night Smash. When that comes out wrong — a club that goes by three names,
say — say so under `[series_names]`: anything with the words on the left in its name goes in the series
on the right.

Under `[brackets]` you can say which words make a bracket the singles one, which make it a side event or one with
odd rules, and which words in a tournament's name make it an off week. Everyone in a side or odd-rules bracket counts
as being there, but its sets aren't in the set counts, head-to-heads or characters. An event is one game at one tournament, so
Ultimate singles and doubles at the same weekly are two events.

## 4. Run it

```
python backend/update.py    pulls tournaments from start.gg and rebuilds the site
python backend/serve.py     shows the site at http://127.0.0.1:4321
```

The first run pulls every bracket ever run in range. At start.gg's limit of 80 requests a minute that
takes about two hours for a big region, less for one series. After that it only asks for what's new.
The run can be stopped any time; the next one carries on.

While it goes, `data/` holds what start.gg sent and a workbook with every table, so you can check a
tournament's series, page, and the player ids `people.toml` asks for. That folder is in `.gitignore`:
it is big, and `data/locations.json` ties accounts to where people live, so it stays on this computer.

Two players who are really one person (a typed-in entry, or a new account) are folded together by
`backend/people.py`, and every merge is listed in the workbook. When it gets one wrong, fix it in
`people.toml`: ids that are one person, and ids to never merge.

## 5. What's on the pages

`site/layout.js` lists every card in order, by section. Delete a line to hide a card, or move it to put the card
somewhere else, then reload the page. A card with nothing to show for the view picked is left off that view anyway.

**Wrapped**, the recap of each year, is there all year in the page files, but the site only shows it on the days under
`[wrapped]` in `config.toml`. If it's missing on those days, the year has fewer than 8 events or 100 sets for the picks
showing.

Hiding a card doesn't take its numbers out of the Excel files. For that, put its name in `leave_out` under `[cards]` in
`config.toml` and run the update. The note above that line says what happens without the three lists behind the clicks.

To add a card of your own: write a function in one of the files in `backend/cards/` that takes a view
and returns a table (or nothing), list it in `CARDS` in `backend/cards/__init__.py` under its sheet
name, and add that name to `site/layout.js` where it should go on the page. The top of
`backend/cards/__init__.py` spells it out.

The text is in `site/words.js`, and colors and fonts are in `site/theme.css`. To recolor a game's pages, change its one
`--game` color. The design, your links and your clips are in `site/design.js`.

## 6. Put it online

The site is the `site/` folder: plain HTML, CSS and JavaScript reading the Excel files in `site/data/`.
Any static host serves it — point the host at `site/`. The Monday Night SmashBall and UB Smash sites don't come from this
project. They have their own code in a separate one, so nothing here should ever be uploaded to theirs.

Put the site's address in `address` under `[site]`, and posting its link shows a picture of the totals.

To deploy on every update, set `[deploy] command` and run `python backend/update.py --deploy`. Two
examples, for the command line tools of each host. Keep one of them:

```toml
[deploy]
# Vercel. change my-series to your own project's name. the upload replaces what that project has
command = "npx vercel deploy {site} --prod --yes --project my-series --create-if-missing"
# Netlify
# command = "npx netlify deploy --dir={site} --prod"
```

Whichever you use, run `update.py` on a schedule so the pages stay fresh. This runs it now and every
morning at 6. Leave `--deploy` off if you upload the site yourself:

```
python backend/update.py --deploy --daily
```

## When something looks wrong

- **A tournament is in the wrong series**: add a line to `[series_names]`, then run the update.
- **A series has no page**: it needs `series_min` tournaments, or its name is being split. The
  workbook in `data/` lists every tournament with its series and page.
- **A card is missing**: it only shows when its sheet has rows for the view picked, its line is in `site/layout.js`, and
  it isn't in `leave_out` in `config.toml`. The page files in `site/data/` show what was made.
- **Next event is empty**: only tournaments by a TO already in the data are kept, since anyone can
  make one with any name. One with none of your games posted yet waits for the next update.
- **Someone is two people, or two people are one**: check the "Merged accounts" sheet in the workbook
  in `data/`, then fix it in `people.toml`.
