"""Says how far along a long step is: a bar with the time left in a terminal, and plain lines in a log file."""

import shutil
import sys
import time


def track(items, what, name=str):
    """Goes through items, and shows how many are done. name says what to call one."""
    items = list(items)
    start = time.monotonic()
    for i, item in enumerate(items):
        if sys.stdout.isatty():
            draw(bar(what, i, len(items), time.monotonic() - start), name(item))
        else:
            print(": ".join(filter(None, [f"{what} {i + 1} of {len(items)}", name(item)])))
        yield item
    if items and sys.stdout.isatty():
        note(f"{what}: {len(items)} done in {spell(time.monotonic() - start)}")


def bar(what, done, total, seconds):
    filled = 24 * done // total
    # the first few are too few to go by
    left = f", {spell(seconds / done * (total - done))} left" if done > 2 else ""
    return f"{what} [{'#' * filled}{'-' * (24 - filled)}] {100 * done // total}%  {done} of {total}{left}"


def spell(seconds):
    minutes = round(seconds / 60)
    if minutes < 1:
        return "under a minute"
    return f"{minutes // 60} h {minutes % 60} min" if minutes >= 60 else f"{minutes} min"


def draw(text, name):
    # a line that wraps would leave a trail of bars, and the letters of some alphabets are two wide
    room = shutil.get_terminal_size().columns - len(text) - 3
    if not name.isascii():
        room //= 2
    # the spaces cover what's left of the last one. older Windows terminals don't know the code for clearing a line
    print(f"\r{text}  {name[: max(0, room)].ljust(room)}", end="", flush=True)


def note(text):
    """Prints a line of its own while a bar is up."""
    if sys.stdout.isatty():
        text = "\r" + text.ljust(shutil.get_terminal_size().columns - 1)
    print(text, flush=True)
