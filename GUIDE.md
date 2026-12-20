# Building a site for a tournament series

This makes a site like the ones for [Monday Night SmashBall](https://monday-night-smashball.vercel.app)
and [UB Smash](https://ub-smash.vercel.app): one page for the series, with entrants over time,
who wins, characters, head-to-heads and every bracket listed. It works for any series on start.gg,
Smash or not.

To follow one series, you only change `config.toml`. Everything else is already set up.

## 1. Get ready

```
pip install -r requirements.txt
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
