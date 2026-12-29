"""Gets every result of one start.gg tournament series, as a website and Excel files.

    python start.py "Friday Night Smash"
    python start.py "Friday Night Smash" "FNS Online"             a series that has gone by more than one name
    python start.py "The Den" --near=42.8864,-78.8784             only the ones within 25 miles of there
    python start.py "Friday Night Smash" --view                   opens what's already there, without start.gg
    python start.py "Friday Night Smash" --no-view                only gets the results
    python start.py "Friday Night Smash" --deploy                 also puts it online, with [deploy] in config.toml
    python start.py "Friday Night Smash" --daily                  also does all this by itself every morning
    python start.py "Friday Night Smash" --output                 also makes the site a project of its own, in output/

Everything lands in my-series/, in a folder named after the series. Run it again to add what's new. It can be stopped
at any time, and the next run carries on from there. With a name under [one_series] in config.toml, this folder is that
series' site, and none of these need the name. GUIDE.md has the rest.
"""

import sys

if sys.version_info < (3, 11):
    raise SystemExit("This needs Python 3.11 or newer. Get it at https://www.python.org/downloads/")

import argparse
import getpass
import os
import shutil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "backend"))
import settings


def read_arguments():
    parser = argparse.ArgumentParser(description="Gets every result of one start.gg tournament series.")
    parser.add_argument("names", nargs="*", metavar="NAME", help="the series' name, and any others it has gone by")
    parser.add_argument("--near", metavar="LAT,LNG", default="", help="only tournaments around here, for a name others use too")
    parser.add_argument("--radius", default="25mi", help="how far around --near to look (25mi)")
    parser.add_argument("--view", action="store_true", help="open what's already there, without asking start.gg")
    parser.add_argument("--no-view", action="store_true", help="don't open the website at the end")
    parser.add_argument("--fewer", action="store_true", help="it's fine if there are fewer than last time")
    parser.add_argument("--deploy", action="store_true", help="put the site online too, with [deploy] in config.toml")
    parser.add_argument("--daily", action="store_true", help="run this every morning at 6 from now on")
    parser.add_argument("--output", action="store_true", help="make the site a project of its own too, in output/")
    args = parser.parse_args()
    if not args.names and not settings.option("one_series", "names", []):
        args.names = [input("Series name, as it is on start.gg: ")]
    args.names = [name.strip() for name in args.names]
    if not all(args.names):
        parser.error("a series needs a name")
    if not args.names and (args.near or args.output):
        parser.error("this folder is one series' site already. near is in config.toml, and --output needs a name")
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


def ask_for_token():
    """Asks for a start.gg token the first time, and keeps it in .env."""
    env_file = settings.ROOT / ".env"
    if os.environ.get("STARTGG_TOKEN") or env_file.exists():
        return
    # both, since Windows says an empty input is a terminal too. when nobody sees the question it would wait forever
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise SystemExit(
            "No token yet, and nobody's there to type one. Run this in a terminal once, or set STARTGG_TOKEN in the environment."
        )
    print("You need a start.gg token. It's free: https://start.gg/admin/profile/developer, then Create new token.")
    token = getpass.getpass("Paste it here and press Enter (it won't show): ").strip()
    if not token:
        raise SystemExit("No token, so there's nothing to do yet.")
    env_file.write_text(f"STARTGG_TOKEN={token}\n", encoding="utf-8")


def copy_site(template):
    """Puts the main folder's site in the series' own, so a change to the design shows on the next run."""
    not_the_site = shutil.ignore_patterns("data", ".*", "*.test.mjs", "preview.png")
    shutil.copytree(template, settings.SITE, ignore=not_the_site, dirs_exist_ok=True)


def main():
    args = read_arguments()
    template = settings.SITE
    if args.names:
        settings.follow_one_series(args.names, args.near, args.radius)
        settings.use_folder_of(args.names[0])
    try:
        # these copy the folders out of settings as they load, so they come after it's pointed at the series
        import output
        import preview
        import schedule
        import serve
        import update
    except ModuleNotFoundError as error:
        raise SystemExit(f"{error.name} is missing. Run: python -m pip install -r requirements.txt")

    if args.output:
        output.check()
    if not args.view:
        ask_for_token()
        data = update.update(["--fewer"] if args.fewer else [])
    elif not (settings.SITE / "index.html").exists():
        raise SystemExit("There's nothing to show yet. Run this again without --view.")

    last_tags = preview.saved_tags()
    if args.names:
        copy_site(template)
    if args.view:
        preview.put_tags(last_tags or preview.tags(settings.option("site", "description", "")))
    else:
        preview.save(data)

    print()
    if settings.TABLES_FILE.exists():
        print(f"Every result, in Excel:     {settings.TABLES_FILE}")
    print(f"The site's stats, in Excel: {settings.SITE_DATA}")
    print(f"The website, to put online: {settings.SITE}")
    if args.output:
        output.write(args.names, args.near, args.radius)
    print()
    if args.deploy:
        update.deploy()
    if args.daily:
        schedule.every_morning(daily_command(args))
    if not args.no_view:
        serve.serve(port=0, open_page=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit("\nStopped. Run the same command again to carry on.")
