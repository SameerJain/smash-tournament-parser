# The how-to video: plan and handoff

Two things are in here: the plan for the video, and notes for any AI (Claude, ChatGPT, Gemini or another) helping make
it. If you're the AI, read "For the AI" first, then `GUIDE.md`, which is what the video teaches.

## The video in short

- **Promise:** any start.gg series or city, all its results, as a website and an Excel file, with one command.
- **Who it's for:** TOs, commentators and players who have never used a terminal. They don't need to know Python.
- **Length:** about 7 minutes, landscape, 1080p or higher.
- **Demo series:** Monday Night SmashBall. It's Buffalo's weekly and has about 190 tournaments, so the charts look full.
- **What a viewer leaves with:** their own series' site open on their computer, and the Excel file next to it.

**Titles to pick from**
1. Get every result from any start.gg series (free website + Excel)
2. Turn your weekly into a stats website with one command
3. Your tournament series has years of data. Here's how to get it

**Thumbnail:** the entrants chart from the site, in the new design, on one side, an Excel sheet on the other, and the words "ONE COMMAND".

## Before recording

- [ ] Push `start.py` to GitHub. Viewers download from there, and the video doesn't work without it.
- [ ] Do the whole thing once on your real token, off camera, so the site and Excel file are ready for scenes 1, 6 and 7.
- [ ] Download a second, fresh copy to a short path like `C:\demo`, with no `.env` in it. Scenes 2 to 5 use this one.
- [ ] For scene 5, pick a small series with 5 to 10 tournaments if you want the pull to finish on camera.
- [ ] Make a token just for the video, and delete it on start.gg afterwards.
- [ ] Terminal font at 20 or more. Browser at 125%. Notifications off. Close other tabs.

**Keep these off screen**
- The token. start.gg shows it in full when you make it, so cut or blur that. The script hides it when you paste.
- The `.env` file.
- Anything in the `data` folder, above all `locations.json`, which ties accounts to where people live.

## Scenes

Times are targets. The voiceover is a first draft, so say it your own way.

| # | Time | On screen | Voiceover |
| --- | --- | --- | --- |
| 1. Hook | 0:00–0:25 | The finished site. Press Play on the entrants chart and let the totals count up. Cut to the Excel file. | "This is every result from a Smash weekly that's run since 2023. Who won, who showed up, every head-to-head. It took one command, it's free, and it works for your series too." |
| 2. Download | 0:25–1:15 | python.org, with the **Add python.exe to PATH** box circled. Then GitHub, **Code → Download ZIP**, and unzip. | "You need two things. Python, and make sure you tick this box, because most problems come from skipping it. Then the project itself. Download the ZIP and unzip it." |
| 3. Install | 1:15–1:45 | Open the folder, type `powershell` in the address bar, Enter. Run the pip line. | "Open the folder, type powershell up here, and press Enter. Paste this line. You only do this once." |
| 4. Token | 1:45–2:30 | start.gg Developer Settings, **Create new token**. Blur the token. | "start.gg needs to know who's asking, so make a free token here. Copy it now, because it only shows once. It works like a password, so don't share it." |
| 5. Run it | 2:30–3:40 | Run the command and paste the token at the prompt. Let a few "Bracket 12 of 254" lines go by, then speed it up with a clock in the corner. The browser opens by itself. | "Type python start.py and your series' name in quotes, spelled like it is on start.gg, without the number. The first run is slow, because start.gg only allows 80 requests a minute. A big weekly took about half an hour when I timed it. If you stop it, it picks up where it left off." |
| 6. The site | 3:40–4:50 | Entrants chart, Winners, click a number to see who's behind it, matchup matrix, head-to-heads. Switch the game. Then change `"new"` to `"classic"` in `site/design.js`, run it with `--view`, and change it back. Point at `LINKS` in the same file. | "Here's your site. You can click almost any number to see who's in it. There are two designs, and one word in this file switches them. Your Discord and Twitch links go here too." |
| 7. Excel | 4:50–5:30 | `my-series`, the series' folder, open the `.xlsx`. Go through the sheet tabs. Data → Filter, then look up one player in Placings. | "If you'd rather work in Excel, it's all here. Every tournament, placing, set and game. Turn on filters and you can look up anyone." |
| 8. Put it online | 5:30–6:15 | Log in to Netlify, drag the `site` folder onto Netlify Drop, open the link on a phone. | "To share it, drag this one folder, site, onto Netlify Drop. Only that one. The data folder next to it stays with you. Now it has a link." |
| 9. Updates and fixes | 6:15–6:55 | Run the same command again. Show the `--near` line as text on screen. Run it with `--output` and open the folder it makes. | "After next week's event, run the same command again and it only gets what's new. If somebody else's tournaments show up because they share your name, add near, and it only looks around your venue. And if you add daily, your computer runs it by itself every morning. Want your whole city? Type the city and add city, and every series gets its own page. Want the code? Add output, and you get a folder with the whole site and scripts to click." |
| 10. Close | 6:55–7:10 | The site again, with the GitHub link. | "The link and every command are in the description. Post your series' site in the comments." |

**Commands to paste, in order**

```
python -m pip install -r requirements.txt
python start.py "Monday Night SmashBall"
python start.py "Monday Night SmashBall" --view
python start.py "The Den" --near=42.8864,-78.8784 --radius=25mi
python start.py "Buffalo, NY" --city
python start.py "Monday Night SmashBall" --view --output
```

**Editing notes**
- Zoom in on the address bar in scene 3, the prompt in scene 5 and the folder names in scenes 7 and 8. Those are the
  places a beginner gets lost.
- Show every command as text on screen for at least 4 seconds.
- Say on screen when the footage is sped up.
- Chapters go at the start of each scene.

## Description to post

```
Get every result from any start.gg tournament series as a website and an Excel file.

Download: https://github.com/SameerJain/smash-tournament-parser
Written guide: https://github.com/SameerJain/smash-tournament-parser/blob/main/GUIDE.md
Python: https://www.python.org/downloads/  (tick "Add python.exe to PATH")
start.gg token: https://start.gg/admin/profile/developer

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
- Python 3.11 or newer. Windows, Mac and Linux. Tested on Windows and Ubuntu, not on a Mac.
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
- With a free Twitch key, each update finds the clips people made at the events on the series' own channel.
- `--deploy` puts the site online with the command under `[deploy]` in `config.toml`. `--daily` runs it every morning at 6
  on Windows, and prints a crontab line on a Mac or Linux.
- `--output` makes `output/<series>/`, a project of its own with the site's code, the code that updates it, and `.bat` and
  `.sh` scripts. It leaves out the token and the `data` folder, and never writes over a folder that's there.
- `--view` also picks up changes to anything in `site/`, without asking start.gg.
- The game list starts as Smash and Rivals of Aether. Other games need their number added in `config.toml`.

**Don't say**
- That it's made or approved by start.gg.
- That it's instant or live. It updates when someone runs it, or every morning at 6 with `--daily` while that computer is on.
- That it catches everything. It finds tournaments by name, so one with a different name needs a second name or `add`.
- That it always knows who's who. It merges obvious duplicate accounts and lists each one in the Merged accounts sheet.
- Any number about the demo series that isn't on the site or in the Excel file. Ask Sameer for it.

**How it should sound:** a local player showing a friend something useful. Short sentences and everyday words. Explain
"terminal" and "token" the first time in one line each. No hype words, no "in today's video", no long intro.

**Rules:** never ask for the token, the `.env` file or anything in `data/`. Keep every command exactly as written
here. If a command changes in `GUIDE.md`, change it in the scenes, the paste list and the description.

**Still up to Sameer**
- Voiceover or talking to camera, and which editor.
- Which small series to use if scene 5 runs in full.
- Whether to make a vertical cut. If so, use scenes 1, 5 and 6 in under 45 seconds.

**A prompt to start with**

> Read VIDEO.md and GUIDE.md in this project. Rewrite the voiceover for scenes 1 to 5 in my voice, keeping the facts,
> commands and time targets. Give me each scene as: what's on screen, what I say, and the text on screen. List anything
> you weren't sure about at the end.
