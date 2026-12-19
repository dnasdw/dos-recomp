"""Skip the movie, check the title and exit through the last menu item."""

import hashlib
import re

from common import replay
from ..generate import executable, package_assets


def skip(title):
    return f"{title-70} k 1 1\n{title-60} k 1 0\n"


def click(t, x, y, button=1):
    return f"{t} m {x} {y} 0\n{t+3} m {x} {y} {button}\n{t+7} m {x} {y} 0\n"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(exe, game, work):
    dest = replay.directory(work)
    package_assets(game, dest)
    title, end = (420, 433) if executable(game) == "M3K2.EXE" else (370, 382)
    events = skip(title) + f"{title-10} f\n" + click(title, 450, 344) + "495 q\n"
    trace = replay.replay(exe, dest, events)
    if f"exit 0 tick {end}" not in trace or not re.search(r"peak=[1-9]\d* .*songs=2 ", trace):
        raise AssertionError(trace)
    if digest(dest / f"frame{title-10}.bmp") != "d98e9dbabe645f37ece038cb42ddc89e064a884f4d10903bc8a04a5382279fb6":
        raise AssertionError("Title menu changed")
    print("Verified title, XMIDI playback and menu exit")
