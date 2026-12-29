"""Gets every result of one start.gg tournament series, as a website and Excel files.

    python start.py "Friday Night Smash"
    python start.py "Friday Night Smash" "FNS Online"             a series that has gone by more than one name
    python start.py "The Den" --near=42.8864,-78.8784             only the ones within 25 miles of there
    python start.py "Friday Night Smash" --view                   opens what's already there, without start.gg
    python start.py "Friday Night Smash" --no-view                only gets the results
    python start.py "Friday Night Smash" --deploy                 also puts it online, with [deploy] in config.toml
    python start.py "Friday Night Smash" --daily                  also does all this by itself every morning

Everything lands in my-series/, in a folder named after the series. Run it again to add what's new. It can be stopped
at any time, and the next run carries on from there. GUIDE.md has the rest.
"""

import sys

if sys.version_info < (3, 11):
    raise SystemExit("This needs Python 3.11 or newer. Get it at https://www.python.org/downloads/")

import argparse
import getpass
import os
import shlex
import shutil
import subprocess
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "backend"))
import settings


def read_arguments():
    parser = argparse.ArgumentParser(description="Gets every result of one start.gg tournament series.")
    parser.add_argument("names", nargs="*", metavar="NAME", help="the series' name, and any others it has gone by")
    parser.add_argument("--near", metavar="LAT,LNG", help="only tournaments around here, for a name others use too")
    parser.add_argument("--radius", default="25mi", help="how far around --near to look (25mi)")
    parser.add_argument("--view", action="store_true", help="open what's already there, without asking start.gg")
    parser.add_argument("--no-view", action="store_true", help="don't open the website at the end")
    parser.add_argument("--fewer", action="store_true", help="it's fine if there are fewer than last time")
    parser.add_argument("--deploy", action="store_true", help="put the site online too, with [deploy] in config.toml")
    parser.add_argument("--daily", action="store_true", help="run this every morning at 6 from now on")
    args = parser.parse_args()
    args.names = [name.strip() for name in args.names or [input("Series name, as it is on start.gg: ")]]
    if not all(args.names):
        parser.error("a series needs a name")
    # without {site} it would put the main folder's site online in place of this one. better to hear it before a long pull
    if args.deploy and "{site}" not in settings.option("deploy", "command", ""):
        parser.error("--deploy needs a command with {site} in it, under [deploy] in config.toml. GUIDE.md has some")
    return args


def daily_command(args):
    """The same run again, in words for a schedule."""
    command = [sys.executable, str(Path(__file__).resolve()), *args.names, "--no-view"]
    if args.near:
        command += [f"--near={args.near}", f"--radius={args.radius}"]
    return command + ["--deploy"] * args.deploy


def batch_file(command, log):
    """A .cmd that runs command. Every word is quoted, since a name can have an & in it, and % is doubled for cmd."""
    words = " ".join('"' + word.replace('"', "").replace("%", "%%") + '"' for word in command)
    return f'@echo off\nchcp 65001 > nul\n{words} >> "{str(log).replace("%", "%%")}" 2>&1\n'


def run_every_morning(args):
    folder = settings.SITE.parent
    log = folder / "update.log"
    if os.name != "nt":
        line = f"0 6 * * * {shlex.join(daily_command(args))} >> {shlex.quote(str(log))} 2>&1"
        print(f"To run this every morning at 6, run crontab -e and add this line:\n{line.replace('%', chr(92) + '%')}\n")
        return
    script = folder / "update.cmd"
    script.write_text(batch_file(daily_command(args), log), encoding="utf-8")
    name = f"start.gg {folder.name}"
    task = ["schtasks", "/Create", "/F", "/SC", "DAILY", "/ST", "06:00", "/TN", name, "/TR", f'"{script}"']
    if subprocess.run(task, check=False).returncode:
        raise SystemExit("Windows didn't take the schedule. What it said is above.")
    print(f"This runs every morning at 6 while the computer is on, and writes what it did in {log}")
    print(f'To stop it: schtasks /Delete /TN "{name}"\n')


def ask_for_token():
    """Asks for a start.gg token the first time, and keeps it in .env."""
    env_file = settings.ROOT / ".env"
    if os.environ.get("STARTGG_TOKEN") or env_file.exists():
        return
    if not sys.stdin.isatty():
        raise SystemExit(
            "No token yet, and nobody's there to type one. Run this in a terminal once, or set STARTGG_TOKEN in the environment."
        )
    print("You need a start.gg token. It's free: https://start.gg/admin/profile/developer, then Create new token.")
    token = getpass.getpass("Paste it here and press Enter (it won't show): ").strip()
    if not token:
        raise SystemExit("No token, so there's nothing to do yet.")
    env_file.write_text(f"STARTGG_TOKEN={token}\n", encoding="utf-8")


def main():
    args = read_arguments()
    template = settings.SITE
    settings.follow_one_series(args.names, args.near, args.radius)
    try:
        # these copy the folders out of settings as they load, so they come after it's pointed at the series
        import preview
        import serve
        import update
    except ModuleNotFoundError as error:
        raise SystemExit(f"{error.name} is missing. Run: python -m pip install -r requirements.txt")

    if not args.view:
        ask_for_token()
        data = update.update(["--fewer"] if args.fewer else [])
    elif not (settings.SITE / "index.html").exists():
        raise SystemExit("There's nothing to show yet. Run this again without --view.")
    # with --view too, so a change to the design shows without asking start.gg for anything
    last_tags = preview.saved_tags()
    not_the_site = shutil.ignore_patterns("data", ".*", "*.test.mjs", "preview.png")
    shutil.copytree(template, settings.SITE, ignore=not_the_site, dirs_exist_ok=True)
    if args.view:
        preview.put_tags(last_tags or preview.tags(settings.option("site", "description", "")))
    else:
        preview.save(data)

    print(f"\nEvery result, in Excel:     {settings.TABLES_FILE}")
    print(f"The site's stats, in Excel: {settings.SITE_DATA}")
    print(f"The website, to put online: {settings.SITE}\n")
    if args.deploy:
        update.deploy()
    if args.daily:
        run_every_morning(args)
    if not args.no_view:
        serve.serve(port=0, open_page=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit("\nStopped. Run the same command again to carry on.")
