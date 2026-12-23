# Building a site for a tournament series

This makes a site like the ones for [Monday Night SmashBall](https://monday-night-smashball.vercel.app)
and [UB Smash](https://ub-smash.vercel.app): one page for the series, with entrants over time,
who wins, characters, head-to-heads and every bracket listed. You also get all of it as Excel files.

There are two ways to do it. `start.py` does one series with one command, and it's the one most people want. The second
half of this guide is for following several series, or a whole city, on one site.

# One series, one command

## 1. Download it

You need [Python 3.11 or newer](https://www.python.org/downloads/). On Windows, tick **Add python.exe to PATH** in the
installer.

Then get this project. Either press **Code → Download ZIP** on
[its GitHub page](https://github.com/SameerJain/smash-tournament-parser) and unzip it, or:

```
git clone https://github.com/SameerJain/smash-tournament-parser.git
```

Open a terminal in the folder that has `start.py` in it. On Windows, open the folder in File Explorer, type
`powershell` in the address bar and press Enter. Then install what it needs, once:

```
python -m pip install -r requirements.txt
```

On a Mac or Linux, use `python3`, and make a virtual environment first if pip says the environment is externally managed:

```
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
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

It finds every tournament with that in its name, pulls the brackets, works out the numbers and opens the site in your
browser. start.gg only allows 80 requests a minute, so the first run is slow: Monday Night SmashBall (187 tournaments,
254 brackets) took 30 minutes when timed on Dec 23, 2026. You can stop it with Ctrl+C, and the next run carries on
from there.

Run the same command again whenever you want the new results. It re-searches and re-checks the map places, so a big
series took 8 minutes the second time on Dec 23, 2026 - but it only re-pulled 2 brackets, the ones under 14 days old.
On Windows, double-clicking `run-series.bat` in this folder does the same thing.

| When | Command |
| --- | --- |
| The series has gone by more than one name. The first is the one on the site | `python start.py "UB Smash" "Smash Royale"` |
| Other people's tournaments have the same name | `python start.py "The Den" --near=42.8864,-78.8784 --radius=25mi` |
| You just want to open the site again | `python start.py "The Den" --view` |
| You want the results without opening the site | `python start.py "The Den" --no-view` |

For `--near`, right-click the venue on Google Maps to copy its latitude and longitude. If you already ran it without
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

With Vercel's command line tool it's one command, which asks a few questions the first time. The same one updates it:

```
npx vercel deploy my-series/monday-night-smashball/site --prod
```

## 6. Change it

These are read by `start.py` too, and each one takes effect the next time you run it:

- **Cards:** set any of them to `false` under `[sections]` in `config.toml`.
- **Another game:** the list starts out as Smash and Rivals of Aether. For anything else, put its number in `games`
  under `[scraper]`.
- **A tournament that shouldn't be there, or one that's missing:** put its start.gg link in `skip` or `add` there.
- **Time zone:** `time_zone` under `[site]`.
- **Colors and fonts:** `site/theme.css`. Change the one in the main folder, since each run copies it over the
  series' own.
- **One person showing up as two:** `people.toml`.

To keep it fresh on Windows, this runs it every morning at 6:

```
schtasks /Create /SC DAILY /ST 06:00 /TN "My series" /TR "cmd /c cd /d \"C:\path\to\this\folder\" && python start.py \"Monday Night SmashBall\" --no-view >> update.log 2>&1"
```

## If it doesn't work

- **`python` isn't recognized**: install Python again with **Add python.exe to PATH** ticked, and open a new terminal.
- **It says something is missing**: run the `pip install` line from step 1.
- **start.gg didn't take the token**: delete `.env`, make a new token and run it again.
- **No tournaments**: copy the name from a tournament's page on start.gg, leave the number off, and check its game is in `games`.
- **Tournaments that aren't yours**: look at the Tournaments sheet to see which, then use `--near` or `skip`.
- **Access is denied on an .xlsx**: it's open in Excel. Close it and run it again.

# Several series, or a whole city

This way everything comes from `config.toml`, and the results go in `data/` and `site/` in the main folder. This repo's
own `config.toml` follows series around upstate New York, so change these before you run it:

- `[[areas]]` and `[series_names]`, which are about those series
- `command` under `[deploy]`, which puts the site on this repo's own Vercel projects. Make it `""`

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

In `config.toml`, delete every `[[areas]]` block but one, and set that one to your series' town:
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
but your series, set `pages combined = false` and delete the other areas, and keep `series_min` at 2.

## 3. Fix the names it gets wrong

A tournament's series is its name with the number, week and subtitle taken off, so "Friday Night
Smash #142" is in Friday Night Smash. When that comes out wrong — a club that goes by three names,
say — say so under `[series_names]`: anything with the words on the left in its name goes in the series
on the right.

Under `[brackets]` you can say which words make a bracket the singles one, which make it a side event,
and which words in a tournament's name make it an off week. An event is one game at one tournament, so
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

Every card on a page can be turned off under `[sections]` in `config.toml`; set it to `false`, run the
update, and the card is gone. A card with nothing to show for the view picked is left off that view
anyway.

`Event players` and `Character games` are not cards. They are the lists the site works things out from
as you click: clicking a bar or a count lists who is behind it, and the matchup matrix comes from the
characters both players picked in each game. Turning `Event players` off takes those clicks away (the numbers
stay); turning `Character games` off takes the matrix and one-character matchups away.

To add a card of your own: write a function in one of the files in `backend/cards/` that takes a view
and returns a table (or nothing), list it in `CARDS` in `backend/cards/__init__.py` under its sheet
name, and add that name to `SECTIONS` in `site/app.js` where it should go on the page. The header of
`backend/cards/__init__.py` spells it out.

Colors and fonts are in `site/theme.css`. To recolor a game's pages, change its one `--game` color.

## 6. Put it online

The site is the `site/` folder: plain HTML, CSS and JavaScript reading the Excel files in `site/data/`.
Any static host serves it — point the host at `site/`. The two sites built from this template so far
live at ub-smash.vercel.app and monday-night-smashball.vercel.app, each deployed with
`vercel deploy site --prod` after linking that folder to the project.

To deploy on every update, set `[deploy] command` and run `python backend/update.py --deploy`. Two
examples, for the command line tools of each host:

```toml
[deploy]
command = "npx vercel deploy site --prod"        # Vercel
command = "npx netlify deploy --dir=site --prod"  # Netlify
```

Whichever you use, run `update.py` on a schedule so the pages stay fresh. On Windows, this runs it
every morning at 6 (`schtasks` task names are yours to pick):

```
schtasks /Create /SC DAILY /ST 06:00 /TN "start.gg parser update" /TR "cmd /c cd /d \"C:\path\to\this\folder\" && python backend\update.py >> update.log 2>&1"
```

Put a `--deploy` in that command too if your host is one of the above.

## When something looks wrong

- **A tournament is in the wrong series**: add a line to `[series_names]`, then run the update.
- **A series has no page**: it needs `series_min` tournaments, or its name is being split. The
  workbook in `data/` lists every tournament with its series and page.
- **A card is missing**: it only shows when its sheet has rows for the view picked, and it is on under
  `[sections]`. The page files in `site/data/` show what was made.
- **Next event is empty**: only tournaments by a TO already in the data are kept, since anyone can
  make one with any name. One with none of your games posted yet waits for the next update.
- **Someone is two people, or two people are one**: check the "Merged accounts" sheet in the workbook
  in `data/`, then fix it in `people.toml`.
