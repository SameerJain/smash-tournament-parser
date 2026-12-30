# The how-to video: plan and handoff

Two things are in here: the plan for the video, and notes for any AI (Claude, ChatGPT, Gemini or another) helping make
it. If you're the AI, read "For the AI" first, then `GUIDE.md`, which is what the video teaches.

## The video in short

- **Promise:** a stats website for your weekly, or your whole city, with every result from start.gg.
- **Who it's for:** TOs, commentators and players anywhere. They don't need to know Python or have used a terminal.
- **Length:** about 15 minutes, landscape, 1080p or higher. It covers everything, so chapters matter.
- **Demo series:** Monday Night SmashBall. It's Buffalo's weekly and has about 190 tournaments, so the charts look full.
- **What a viewer leaves with:** their own site online, updating by itself, and the Excel file next to it.
- **Two ways through it:** let an AI tool do it (scene 3), or type the commands (scenes 4 to 6). Say early that either one
  is fine and both end up with the same site.

**Titles to pick from**
1. Make a stats website for your weekly or your whole city (free)
2. Turn your tournament series into a website with one command
3. Your scene has years of data. Here's how to get it

**Thumbnail:** the entrants chart in the new design on one side, an Excel sheet on the other, and the words "YOUR SCENE'S
STATS".

## Before recording

**Results and copies**
- [ ] Run Monday Night SmashBall once on your real token, off camera, so the site and Excel file are ready.
- [ ] Run `python start.py "Buffalo, NY" --city` off camera too, and write down how long it takes. Fix any series that comes
  out as two pages. Nobody has timed a full city yet, so don't say a number until you have one.
- [ ] Download a second, fresh copy to a short path like `C:\demo`, with no `.env` in it. Scenes 2 to 5 use this one.
- [ ] For scene 5, pick a small series with 5 to 10 tournaments if you want the pull to finish on camera.

**Wrapped only shows on certain days.** Calendar years show December 16 to January 10 and school years May 16 to May 31. To
film both on any other day:
- [ ] In `config.toml`, set `years = ["calendar", "academic"]`, and put today inside both `calendar_shows` and
  `academic_shows`, like `["07-01", "07-31"]`.
- [ ] Run it once without `--view`, and put the dates back afterwards. A calendar recap filmed in the summer is about the year
  so far.

**Accounts and keys**
- [ ] Make a start.gg token just for the video, and delete it on start.gg afterwards.
- [ ] Make a Twitch key the same way for scene 10, and run it once so there are clips.
- [ ] Log in to Netlify, and to Vercel with `npx vercel login`, before scene 13.
- [ ] Use a new project name for the upload. Never `monday-night-smashball` or `ub-smash`, since that replaces the live site.
- [ ] Try scene 3 once in the AI tool you'll use, so you know what it asks.

**Screen**
- [ ] Terminal font at 20 or more. Browser at 125%. Notifications off. Close other tabs.

**Keep these off screen**
- The token and the Twitch secret. Both sites show them in full, so cut or blur that. The script hides the token when you
  paste, but a text editor with `.env` open doesn't.
- The `.env` file.
- Anything in a `data` folder that isn't in `site`, above all `locations.json`, which ties accounts to where people live.

## Scenes

Times are targets. The voiceover is a first draft, so say it your own way.

| # | Time | On screen | Voiceover |
| --- | --- | --- | --- |
| 1. Hook | 0:00–0:35 | The finished site. Press Play on the entrants chart and let the totals count up. Flash the matchup matrix, the map, Wrapped and a clip. Cut to the city site's list of series. | "This is every result from a Smash weekly that's run since 2023. Who won, who showed up, every head-to-head. This one's a whole city. It's free, and you can make one for your scene today." |
| 2. Download | 0:35–1:30 | GitHub, **Code → Download ZIP**, unzip. Then python.org, with **Add python.exe to PATH** circled if the installer has it. Text on screen: works on Windows, Mac and Linux. | "Download the project and unzip it. Then get Python, and on Windows tick this box, because most problems come from skipping it. This works on a Mac and Linux too." |
| 3. The easy way: let an AI do it | 1:30–2:50 | Open the folder in Claude Code. Type "make a site for my weekly". It asks for the series, opens the token file, and starts the run. Show `/make-my-site` as text. Blur the token file. | "If you're not technical, start here. The project comes with instructions for AI tools. Open the folder in one, say what you want, and it does the typing. It'll ask a few questions, and it'll tell you when it needs you, like for the token. Paste that in the file it opens and never in the chat. If you don't use AI, or you just want to see how it works, keep watching." |
| 4. Token and install | 2:50–3:50 | start.gg Developer Settings, **Create new token**, blurred. Then the terminal: `powershell` in the address bar on Windows, `cd` and drag the folder in on a Mac. Run the install line. Mac and Linux lines as text on screen. | "start.gg needs to know who's asking, so make a free token. Copy it now, because it only shows once. It works like a password, so don't share it. Now open a terminal in the folder and paste this line. You only do that once." |
| 5. One series | 3:50–5:05 | Run the command, paste the token. Let a few "Bracket 12 of 254" lines go by, then speed it up with a clock in the corner. The site opens by itself. Then the `run-series.bat` double-click, and the second-name and `--near` lines as text. | "Type python start.py and your series' name in quotes, spelled like it is on start.gg, without the number. The first run is slow, because start.gg only allows 80 requests a minute. A big weekly took about half an hour. If you stop it, it picks up where it left off. If your series changed names, put the old one after it. If somebody else uses your name, add near and it only looks around your venue. Or skip all that and double-click this." |
| 6. A whole city | 5:05–5:50 | Run the `--city` line, show where it says it found the city, then cut to the finished one. Open the series list, then **Compare series**: tick a few and press Play. Show two pages for one series and the `[series_names]` line that joins them. | "Now the whole city. Type the city and add city. Every series around it gets its own page, whatever it's called, and this page puts them side by side. If one series comes out as two, one line here joins them." |
| 7. Tour of the site | 5:50–7:50 | In menu order: By the numbers, the game and week buttons, Entrants, Map of where people are from, Newcomers and Retention, Winners, Characters and the matchup matrix, head-to-heads, Notable upsets, Doubles, Every event. Click a number to see who's behind it. Finish on a phone, then in dark. | "You can click almost any number to see who's in it. Entrants over time. Where people travel from, and it never points at one person. How many new players came back. Who wins. Every character and every matchup. The most played rivalries, and the upsets nobody saw coming. Switch the game up here and it all changes. It works on a phone, and there's a dark mode." |
| 8. Wrapped | 7:50–8:35 | The calendar recap, then the school-year one. Click an award for the ten that came closest. Then `[wrapped]` in `config.toml`: `years`, `academic_year_starts` and the days each one shows. | "At the end of the year it makes a Wrapped. Most wins, best newcomer, the most played set. If your series is at a college, it can go by the school year too. You pick when your year starts and when each one shows up." |
| 9. Make it yours | 8:35–9:55 | `site/design.js`: `"new"` to `"classic"` and back, then a Discord and Twitch link, with **Live now** on the page. `site/layout.js`: delete one line and move another. `site/theme.css`: change one `--game` color. Run with `--view` each time. Show the list at the top of `config.toml`. | "Everything you'd want to change is in a few small files, and each one says how to use it. Two designs, one word switches them. Your links go here, and Twitch lights up when you're live. Delete a line to hide a card. Change this one color and the page follows. Then run it with view, which takes seconds because it doesn't ask start.gg again." |
| 10. Clips | 9:55–10:55 | Open the **Clips** window and use the arrows. Add one clip in `CLIPS`. Then the Twitch console, **Register Your Application**, the two lines in `.env` (blurred), and the channel under `[clips]`. Show `HIDDEN_CLIPS`. | "This plays clips right on the site. You can paste links from Twitch, YouTube or X. Or give it a free Twitch key and your channel, and it finds the clips people made at your events. Nobody checks those first, so look through them, and hide one by pasting its link here." |
| 11. Excel and fixes | 10:55–11:40 | `my-series`, the series' folder, open the `.xlsx`. Go through the sheet tabs. Data → Filter, then look up one player in Placings. Then `people.toml`. | "If you'd rather work in Excel, it's all here. Every tournament, placing, set and game. Turn on filters and you can look up anyone. If one person shows up as two, you fix that in this file." |
| 12. A folder of your own | 11:40–12:25 | Run it with `--view --output`. Open the folder: `site`, `backend`, the README and the scripts. Double-click `view.bat`, then show the `.command` ones on a Mac. | "Add output and you get the whole website as its own folder. The code, the updater, and scripts you can double-click. Put it on GitHub or hand it to whoever runs your series. The AI instructions are in there too." |
| 13. Put it online | 12:25–13:25 | Drag the `site` folder onto Netlify Drop and open the link on a phone. Then `[deploy]` in `config.toml` and `--deploy`. Post the link in Discord to show the preview. | "To share it, drag this one folder, site, onto Netlify Drop. Only that one. The data folder next to it stays with you. Or put your host's command here once, and add deploy from then on. Pick a new name, because it replaces whatever has that name already." |
| 14. Keep it fresh | 13:25–14:05 | Run it with `--deploy --daily`. Show the line that says how to stop it, then `update.log`. | "After next week's event, run the same command and it only gets what's new. Or add daily, and your computer does it every morning at 6, as long as it's on. This works on Windows, Mac and Linux." |
| 15. Close | 14:05–14:30 | The site again, with the GitHub link. | "The link and every command are in the description. Post your scene's site in the comments, I want to see them." |

**Commands to paste, in order**

```
python -m pip install -r requirements.txt
python start.py "Monday Night SmashBall"
python start.py "UB Smash" "Smash Royale"
python start.py "The Den" --near=42.8864,-78.8784 --radius=25mi
python start.py "Buffalo, NY" --city
python start.py "Monday Night SmashBall" --view
python start.py "Monday Night SmashBall" --view --output
python start.py "Monday Night SmashBall" --deploy
python start.py "Monday Night SmashBall" --deploy --daily
```

On a Mac or Linux, these go in place of the first one:

```
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

**Editing notes**
- Zoom in on the address bar in scene 4, the prompt in scene 5, the one line that changes in scenes 8 to 10, and the folder
  names in scenes 12 and 13. Those are the places a beginner gets lost.
- Show every command as text on screen for at least 4 seconds.
- Say on screen when the footage is sped up.
- Chapters go at the start of each scene.
- If it runs long, scenes 11 and 12 can lose the most. Don't cut 2, 4 or 13, or people get stuck.

## Description to post

```
Make a stats website for your tournament series or your whole city, with every result from start.gg. Free, on Windows, Mac and Linux.

Download: https://github.com/SameerJain/smash-tournament-parser
Written guide: https://github.com/SameerJain/smash-tournament-parser/blob/main/GUIDE.md
Python: https://www.python.org/downloads/  (on Windows, tick "Add python.exe to PATH" if the installer has it)
start.gg token: https://start.gg/admin/profile/developer
Twitch key, only for finding clips: https://dev.twitch.tv/console/apps

Not technical? Open the folder in an AI coding tool and say "make a site for my series".

Commands:
python -m pip install -r requirements.txt
python start.py "Your Series Name"

For every series in your city:
python start.py "Your City, State" --city

If other tournaments share your series' name:
python start.py "Your Series Name" --near=LATITUDE,LONGITUDE

Don't share your .env file, and only upload the site folder.
```

## For the AI

**Your job:** help Sameer make this video. That can mean rewriting the voiceover, a shot list, captions, a thumbnail
brief, chapters, the description, or a short vertical cut. `GUIDE.md` is right when it and this file disagree. If you
can open the project, check the code too.

**Read, in this order:** this file, `GUIDE.md`, the comment at the top of `start.py`, then `README.md` for what each
card on the site means.

**Facts you can use**
- `python start.py "NAME"` finds past tournaments with NAME in their name, pulls their brackets, and builds the site
  and the Excel files in `my-series/<name>/`.
- Python 3.11 or newer. Windows, Mac and Linux. Tested on all three.
- It's free. The start.gg token is free too, lasts a year, and is shown once.
- start.gg allows 80 requests a minute. A real run on Dec 23, 2026 found 187 Monday Night SmashBall tournaments and
  254 brackets and took 30 minutes elapsed, search included. Smaller series are faster; don't promise a number for
  someone else's series.
- The site is plain files with no server or database, so any static host works.
- Double-clicking `index.html` doesn't work. `--view` does.
- There are two designs, new and classic, with the same cards and numbers. `DESIGN` in `site/design.js` picks one, and new
  is the default. Links and clips are in that file too, and start out empty.
- `python start.py "CITY" --city` finds every tournament within 25 miles of a city and gives each series a page, with one
  that compares them. A full pull of a city hasn't been timed, so don't give a number.
- Wrapped is a recap of a year. `[wrapped]` in `config.toml` picks calendar years, school years or both, when a school year
  starts, and when each one shows.
- The project comes with instructions for AI tools, in `.claude/skills/make-my-site/SKILL.md`, and `AGENTS.md` points to them.
  Claude Code finds them by itself, and `/make-my-site` starts them. They tell the AI never to ask for a token in the chat.
- Changes in `site/` only need `--view`. Changes in `config.toml` or `people.toml` need a normal run.
- Every change to the code is tested on Windows, a Mac and Linux by GitHub.
- With a free Twitch key, each update finds the clips people made at the events on the series' own channel.
- `--deploy` puts the site online with the command under `[deploy]` in `config.toml`. `--daily` runs it every morning at 6
  on all three.
- `--output` makes `output/<series>/`, a project of its own with the site's code, the code that updates it, and `.bat` and
  `.command` scripts. It leaves out the token and the `data` folder, and never writes over a folder that's there.
- `--view` also picks up changes to anything in `site/`, without asking start.gg.
- The game list starts as Smash and Rivals of Aether. Other games need their number added in `config.toml`.

**Don't say**
- That it's made or approved by start.gg.
- That it's instant or live. It updates when someone runs it, or every morning at 6 with `--daily` while that computer is on.
- That the AI tool is free, or that it never makes a mistake. Tell people to look over what it did.
- How long a whole city takes, until Sameer has timed one.
- That it catches everything. It finds tournaments by name, so one with a different name needs a second name or `add`.
- That it always knows who's who. It merges obvious duplicate accounts and lists each one in the Merged accounts sheet.
- Any number about the demo series that isn't on the site or in the Excel file. Ask Sameer for it.

**How it should sound:** a local player showing a friend something useful. Short sentences and everyday words. Explain
"terminal" and "token" the first time in one line each. No hype words, no "in today's video", no long intro.

**Rules:** never ask for the token, the `.env` file or anything in `data/`. Keep every command exactly as written
here. If a command changes in `GUIDE.md`, change it in the scenes, the paste list and the description.

**Still up to Sameer**
- Voiceover or talking to camera, and which editor.
- Which small series to use if scene 5 runs in full, and which AI tool to show in scene 3.
- Whether to make a vertical cut. If so, use scenes 1, 5 and 7 in under 45 seconds.

**A prompt to start with**

> Read VIDEO.md and GUIDE.md in this project. Rewrite the voiceover for scenes 1 to 6 in my voice, keeping the facts,
> commands and time targets. Give me each scene as: what's on screen, what I say, and the text on screen. List anything
> you weren't sure about at the end.
