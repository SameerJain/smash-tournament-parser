"""Gets every result of one start.gg tournament series, or of a whole city, as a website and Excel files.

    python start.py --example                                     a site with made-up players, to look around without a token
    python start.py "Friday Night Smash"
    python start.py "Friday Night Smash" "FNS Online"             a series that has gone by more than one name
    python start.py "The Den" --near="Buffalo, NY"                only the ones within 25 miles of there
    python start.py "Buffalo, NY" --city                          every tournament around a city, with a page for each series
    python start.py "Buffalo, NY" --city --radius=60mi            the same, from farther around. km works too
    python start.py https://start.gg/tournament/the-den-12        one tournament
    python start.py "Friday Night Smash" --view                   opens what's already there, without start.gg
    python start.py "Friday Night Smash" --no-view                only gets the results
    python start.py "Friday Night Smash" --deploy                 also puts it online, with [deploy] in config.toml
    python start.py "Friday Night Smash" --daily                  also does all this by itself every morning
    python start.py "Friday Night Smash" --output                 also makes the site a project of its own, in output/

Everything lands in my-series/, in a folder named after the series. Run it again to add what's new. It can be stopped
at any time, and the next run carries on from there. With a name under [follow] in config.toml, this folder is that
site, and none of these need the name. GUIDE.md has the rest.
"""

import sys

if sys.version_info < (3, 11):
    raise SystemExit("This needs Python 3.11 or newer. Get it at https://www.python.org/downloads/")

import argparse
import getpass
import os
import re
import shutil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "backend"))
import settings


def read_arguments():
    parser = argparse.ArgumentParser(description="Gets every result of one start.gg tournament series.")
    parser.add_argument(
        "names", nargs="*", metavar="NAME", help="the series' name and any others it has gone by, or a city"
    )
    parser.add_argument("--city", action="store_true", help="the name is a city, and every tournament around it counts")
    parser.add_argument(
        "--near",
        metavar="PLACE",
        default="",
        help="only tournaments around here: a city, or its latitude,longitude",
    )
    parser.add_argument("--radius", default="25mi", help="how far around there to look, like 40mi or 60km (25mi)")
    parser.add_argument("--view", action="store_true", help="open what's already there, without asking start.gg")
    parser.add_argument("--no-view", action="store_true", help="don't open the website at the end")
    parser.add_argument("--example", action="store_true", help="show a site with made-up players, without a token")
    parser.add_argument("--fewer", action="store_true", help="it's fine if there are fewer than last time")
    parser.add_argument("--deploy", action="store_true", help="put the site online too, with [deploy] in config.toml")
    parser.add_argument("--daily", action="store_true", help="run this every morning at 6 from now on")
    parser.add_argument("--output", action="store_true", help="make the site a project of its own too, in output/")
    args = parser.parse_args()
    if args.example:
        if args.names or args.view or args.daily or args.deploy or args.output:
            parser.error("--example goes by itself, or with --no-view")
        args.names, args.city, args.near = ["Example City"], True, "39.799,-89.644"
    if not args.names and not settings.option("follow", "names", []):
        if not sys.stdin.isatty():
            parser.error("it needs a name")
        print(
            "What do you want a site for?\n  1. One series\n  2. A whole city, with every series in it\n  3. One tournament"
        )
        choice = "2" if args.city else input("Type 1, 2 or 3: ").strip()
        args.city = choice == "2"
        asks = {"2": "City, like Buffalo, NY: ", "3": "Its start.gg link: "}
        args.names = [input(asks.get(choice, "Series name, as it is on start.gg: "))]
        if args.city:
            args.radius = input(f"How far around it to look (Enter for {args.radius}): ").strip() or args.radius
    args.names = [name.strip() for name in args.names]
    if not all(args.names):
        parser.error("it needs a name")
    args.radius = args.radius.replace(" ", "").lower()
    if args.radius.isdigit():
        args.radius += "mi"
    if not re.fullmatch(r"[1-9]\d*(mi|km)", args.radius):
        parser.error("--radius takes a whole number of miles or km, like 40mi or 60km")
    args.links = [name for name in args.names if "start.gg/" in name]
    if args.links and (len(args.links) < len(args.names) or args.city or args.near or args.output):
        parser.error("a tournament's link goes by itself, without a name, --city, --near or --output")
    if args.city and len(args.names) > 1:
        parser.error('--city takes one name. put quotes around it, like "Buffalo, NY"')
    if not args.names and (args.near or args.city or args.output):
        parser.error("this folder is one site already. its place is in config.toml, and --output needs a name")
    # without {site} it would put the main folder's site online in place of this one. better to hear it before a long pull
    if args.deploy and "{site}" not in settings.option("deploy", "command", ""):
        parser.error("--deploy needs a command with {site} in it, under [deploy] in config.toml. GUIDE.md has some")
    return args


def title_of(link):
    """The Den 12, from a link with tournament/the-den-12 in it."""
    found = re.search(r"tournament/([^/?#]+)", link)
    if not found:
        raise SystemExit(f"{link} isn't a tournament's link. They look like https://start.gg/tournament/the-den-12")
    return found[1].replace("-", " ").title()


def find_city(name):
    """A city's latitude and longitude, as --near takes them."""
    import geocode

    try:
        place = geocode.look_up(name)
    except (OSError, ValueError):
        raise SystemExit("OpenStreetMap didn't answer. Try again, or put the place in yourself with --near")
    if not place:
        raise SystemExit(f"OpenStreetMap doesn't know {name}. Add the state or country, or use --near")
    near = f"{place['lat']:.4f},{place['lng']:.4f}"
    print(f"{name} is at {near}. If that's the wrong one, add the state or country to its name")
    return near


def daily_command(args):
    """The same run again, in words for a schedule."""
    command = [sys.executable, str(Path(__file__).resolve()), *args.names, "--no-view"]
    if args.near:
        command += [f"--near={args.near}", f"--radius={args.radius}"]
    return command + ["--city"] * args.city + ["--deploy"] * args.deploy


def ask_for_token():
    """Asks for a start.gg token the first time, and keeps it in .env."""
    if settings.secret("STARTGG_TOKEN"):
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
    # added at the end, since a Twitch key can be in there already. nobody else on the computer gets to read it
    with open(settings.ROOT / ".env", "a", encoding="utf-8", opener=lambda *file: os.open(*file, 0o600)) as env_file:
        env_file.write(f"\nSTARTGG_TOKEN={token}\n")


def copy_site(template):
    """Puts the main folder's site in the series' own, so a change to the design shows on the next run."""
    not_the_site = shutil.ignore_patterns("data", ".*", "*.test.mjs", "preview.png")
    shutil.copytree(template, settings.SITE, ignore=not_the_site, dirs_exist_ok=True)


def main():
    args = read_arguments()
    template = settings.SITE
    if args.names:
        place = args.near or (args.names[0] if args.city else "")
        # it's only needed to search, or for a later run to
        if place and (args.output or args.daily or not args.view):
            args.near = place if re.fullmatch(r"\s*-?[\d.]+\s*,\s*-?[\d.]+\s*", place) else find_city(place)
        names = [title_of(link) for link in args.links] or args.names
        settings.follow(names, args.near, args.radius, args.city, args.links)
        settings.use_folder_of(names[0], args.city)
    try:
        # these copy the folders out of settings as they load, so they come after it's pointed at the series
        import example
        import preview
        import schedule
        import serve
        import update

        import output
    except ModuleNotFoundError as error:
        raise SystemExit(f"{error.name} is missing. Run: python -m pip install -r requirements.txt")

    if args.output:
        output.check()
    if args.example:
        example.make()
        data = update.build()
    elif not args.view:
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
        output.write(args.names, args.near, args.radius, args.city)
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
