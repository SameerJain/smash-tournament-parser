"""Makes a series' or city's site into a project of its own, in output/: the website, the code that updates it, and scripts to click.

The folder needs nothing from here, so it can be moved, given to someone or put on GitHub. What start.gg sent stays out
of it, since that ties accounts to where people live, and so does the token.
"""

import json
import re
import shutil

from settings import ROOT, SITE, SITE_NAME, describe

FOLDER = ROOT / "output" / SITE.parent.name
CODE = [
    "start.py",
    "backend",
    "config.toml",
    "people.toml",
    "requirements.txt",
    "GUIDE.md",
    "AGENTS.md",
    ".claude",
    ".gitignore",
    ".gitattributes",
]
NOT_CODE = shutil.ignore_patterns("__pycache__", ".*", "test_*")

# what each script runs, for a double-click on Windows (.bat) and on a Mac (.command). Linux runs the .command ones in a terminal
SCRIPTS = {
    "view": ("--view", "Shows the site on this computer."),
    "update": ("--no-view", "Gets new results from start.gg."),
    "put-online": ("--view --no-view --deploy", "Uploads the site to the place under [deploy] in config.toml."),
    "every-morning": ("--no-view --daily", "Updates now and at 6 every morning. Add --deploy below to upload it too."),
}

BAT = """@echo off
rem {about}
cd /d "%~dp0"
python --version >nul 2>&1
if errorlevel 1 (
  echo Python isn't installed, or this can't find it. Get it at https://www.python.org/downloads/
  echo If its installer has an "Add python.exe to PATH" box, tick it. Then open this again.
  pause
  exit /b 1
)
python -m pip install -q -r requirements.txt
python start.py {options}
pause
"""

SH = """#!/bin/sh
# {about}
cd "$(dirname "$0")" || exit 1
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
  echo "This needs Python 3.11 or newer. Get it at https://www.python.org/downloads/"
  exit 1
fi
# a Mac or Linux can refuse to install packages for the whole computer, so they go in a folder here
if ! .venv/bin/python -m pip --version >/dev/null 2>&1; then
  python3 -m venv --clear .venv || exit 1
fi
.venv/bin/python -m pip install -q -r requirements.txt && .venv/bin/python start.py {options}
"""

README = """# {title}

The website for {title}, with everything that updates it. Results are from start.gg.

| Double-click | What it does |
| --- | --- |
| `view.bat` | shows the site on this computer |
| `update.bat` | gets new results from start.gg |
| `put-online.bat` | uploads the site, once `[deploy]` in `config.toml` says where |
| `every-morning.bat` | updates now, then again at 6 each morning. To upload each time too, run `python start.py --deploy --daily` |

On a Mac, double-click the `.command` one with the same name. On Linux, run it in a terminal, like `./view.command`.

They need [Python](https://www.python.org/downloads/) 3.11 or newer. The first update asks for a free start.gg token, and
takes as long as the very first pull did, since what start.gg sent isn't in this folder.

| To change | Open |
| --- | --- |
| New or classic design, the theme, your links and clips | `site/design.js` |
| Which cards show, and their order | `site/layout.js` |
| The words on the page | `site/words.js` |
| Colors, fonts and sizes | `site/theme.css` |
| Names, games, what gets counted, Wrapped's years and the Twitch channel for clips | `config.toml` |
| One person who shows up as two | `people.toml` |

`site/` is the whole website: plain HTML, CSS and JavaScript with no build step, so any static host can show it. Don't
upload or share `data/` or `.env`. The first ties accounts to where people live, and the second is your token.
Rather have an AI do it? Open this folder in Claude Code, Codex or a tool like them and say what you want.
`GUIDE.md` has more. Where it says `python start.py "Series name"`, leave the name off here.
"""


def set_option(text, section, name, value):
    """config.toml's text with one choice changed and its notes left alone. A missing line or section gets added."""
    line = f"{name} = {json.dumps(value, ensure_ascii=False)}"
    header = re.search(rf"^\[{section}\].*$", text, re.MULTILINE)
    if not header:
        return f"{text.rstrip()}\n\n[{section}]\n{line}\n"
    following = re.compile(r"^\[", re.MULTILINE).search(text, header.end())
    end = following.start() if following else len(text)
    old_line = re.compile(rf"^{name}\s*=\s*(\[[^\]]*\]|.*)", re.MULTILINE)
    body, found = old_line.subn(lambda _: line, text[header.end() : end], count=1)
    return text[: header.end()] + (body if found else f"\n{line}{body}") + text[end:]


def settings_for_one(text, names, near, radius, city=False):
    """config.toml's text for a folder that only follows this series or city, without the others in it."""
    text = re.sub(r"^(?:#[^\n]*\n)?\[\[areas\]\]\n.*?(?=^\[|\Z)", "", text, flags=re.MULTILINE | re.DOTALL)
    # these two are a list of names each, up to the first empty line
    text = re.sub(r"^(\[(?:series_names|about)\]\n)(?:.+\n)*", r"\1", text, flags=re.MULTILINE)
    text = set_option(text, "site", "name", names[0])
    text = set_option(text, "site", "description", describe(names[0], city))
    for name, value in {"names": names, "city": city, "near": near, "radius": radius}.items():
        text = set_option(text, "follow", name, value)
    return set_option(text, "scraper", "add", [])


def check():
    """Stops before a long pull when the folder is there already, since someone may have changed what's in it."""
    if FOLDER.exists():
        raise SystemExit(
            f"{FOLDER} is there already. Use the scripts in it to update it, or rename it to get a new one."
        )


def write(names, near, radius, city=False):
    FOLDER.mkdir(parents=True)
    # the code from the main folder, since the series' own can have old files left in it, and then what's only its own
    shutil.copytree(ROOT / "site", FOLDER / "site", ignore=shutil.ignore_patterns("data", ".*", "*.test.mjs"))
    shutil.copytree(SITE / "data", FOLDER / "site" / "data")
    for name in ["index.html", "preview.png"]:
        if (SITE / name).exists():
            shutil.copyfile(SITE / name, FOLDER / "site" / name)
    for name in CODE:
        source = ROOT / name
        if source.is_dir():
            shutil.copytree(source, FOLDER / name, ignore=NOT_CODE)
        else:
            shutil.copyfile(source, FOLDER / name)
    config = FOLDER / "config.toml"
    config.write_text(settings_for_one(config.read_text(encoding="utf-8"), names, near, radius, city), encoding="utf-8")
    (FOLDER / "README.md").write_text(README.format(title=SITE_NAME), encoding="utf-8")
    for name, (options, about) in SCRIPTS.items():
        (FOLDER / f"{name}.bat").write_text(BAT.format(options=options, about=about), encoding="utf-8", newline="\r\n")
        script = FOLDER / f"{name}.command"
        script.write_text(SH.format(options=options, about=about), encoding="utf-8", newline="\n")
        script.chmod(0o755)
    print(f"The site's own project:     {FOLDER}")
