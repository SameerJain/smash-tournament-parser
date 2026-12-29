"""What people see when the site's link is posted in a chat: its name, its totals and a picture of them.

The tags go in site/index.html. The picture is site/preview.png, a small page screenshotted by Edge or Chrome, since
chats don't show an svg. A chat only takes a picture with a full web address, so there's none until config.toml has the
site's address.
"""

import hashlib
import re
import shutil
import subprocess
import tempfile
from html import escape
from pathlib import Path

from cards.numbers import page_numbers
from settings import SITE, SITE_NAME, option

WIDTH, HEIGHT = 1200, 630
MARKS = re.compile(r"(<!-- link preview[^>]*-->)(.*?)(<!-- /link preview -->)", re.DOTALL)
BROWSERS = [
    "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
    "C:/Program Files/Google/Chrome/Application/chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
    "microsoft-edge",
]

# the numbers get shrunk to about a third in a chat, so they stay big
PICTURE = """<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="{theme}"><style>
* {{ box-sizing: border-box; margin: 0 }}
body {{ height: 100vh; padding: 48px 56px; background: var(--game); color: #fff; font-family: var(--font);
  display: flex; flex-direction: column; gap: 28px }}
h1 {{ font-size: {title_size}px; line-height: 1.05 }}
main {{ flex: 1; display: grid; grid-template-columns: 1fr 1fr; gap: 18px }}
div {{ background: #fff2; padding: 12px 28px; display: flex; flex-direction: column; justify-content: center }}
b {{ font-size: 78px; line-height: 1.05 }}
span, footer {{ font-size: 30px }}
</style><h1>{title}</h1><main>{boxes}</main><footer>All from start.gg</footer>"""


def draw_picture(totals):
    """Saves preview.png. When there's no browser or it fails, the last picture stays."""
    browser = next(filter(None, map(shutil.which, BROWSERS)), None)
    if not browser:
        print("No Edge or Chrome here, so the link preview's picture wasn't made")
        return
    boxes = "".join(f"<div><b>{value}</b><span>{label}</span></div>" for label, value in totals.items())
    page = PICTURE.format(
        theme=(SITE / "theme.css").resolve().as_uri(),
        title=escape(SITE_NAME),
        title_size=46 if len(SITE_NAME) > 30 else 68,
        boxes=boxes,
    )
    # the browser can hold its files for a moment after it quits, and a leftover in the temp folder hurts nothing
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        source = Path(folder, "preview.html")
        picture = Path(folder, "preview.png")
        source.write_text(page, encoding="utf-8")
        command = [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run"]
        # its own profile, or an open browser takes the job over and no picture comes back
        command += [f"--user-data-dir={folder}/profile", f"--window-size={WIDTH},{HEIGHT}"]
        command += [f"--screenshot={picture}", source.as_uri()]
        try:
            subprocess.run(command, capture_output=True, timeout=120, check=True)
            shutil.copyfile(picture, SITE / "preview.png")
        except (OSError, subprocess.SubprocessError) as error:
            print(f"The link preview's picture wasn't made: {error}")


def meta(kind, name, value):
    """One tag, over more lines when it's long, the way the formatter leaves it."""
    words = [f'{kind}="{name}"', f'content="{escape(str(value))}"']
    line = f"<meta {' '.join(words)} />"
    return line if len(line) <= 116 else "<meta\n      {}\n      {}\n    />".format(*words)


def tags(description):
    properties = {
        "og:type": "website",
        "og:title": SITE_NAME,
        "og:description": description,
    }
    address = option("site", "address", "").rstrip("/")
    picture = SITE / "preview.png"
    if address:
        properties["og:url"] = f"{address}/"
    if address and picture.exists():
        # chats keep a picture by its address, so a new one needs a new address
        version = hashlib.sha256(picture.read_bytes()).hexdigest()[:8]
        properties["og:image"] = f"{address}/preview.png?v={version}"
        properties["og:image:width"] = WIDTH
        properties["og:image:height"] = HEIGHT
        properties["og:image:alt"] = f"{SITE_NAME}. {description}"

    lines = [f"<title>{escape(SITE_NAME)}</title>", meta("name", "description", description)]
    lines += [meta("property", name, value) for name, value in properties.items()]
    if "og:image" in properties:
        lines.append(meta("name", "twitter:card", "summary_large_image"))
    return "\n    ".join(lines)


def save(t):
    totals = dict(page_numbers(t, t.events).values)
    shown = {
        "tournaments": f"{totals['Tournaments']:,}",
        "players": f"{totals['Unique players']:,}",
        "sets": f"{totals['Sets played']:,}",
        "first year": totals["Running since"],
    }
    if option("site", "address", ""):
        draw_picture(shown)

    counts = "{tournaments} tournaments, {players} players and {sets} sets since {first year}.".format(**shown)
    description = f"{option('site', 'description', '')} {counts}".strip()
    put_tags(tags(description))


def saved_tags():
    """What the site's index.html has between its marks, or None when there's no page or no marks yet."""
    index = SITE / "index.html"
    found = index.exists() and MARKS.search(index.read_text(encoding="utf-8"))
    return found[2].strip() if found else None


def put_tags(lines):
    index = SITE / "index.html"
    html, found = MARKS.subn(lambda mark: f"{mark[1]}\n    {lines}\n    {mark[3]}", index.read_text(encoding="utf-8"))
    if found:
        index.write_text(html, encoding="utf-8")
