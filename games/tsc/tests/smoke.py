"""Start MAIN through the original keyboard prompt and title menu."""

import hashlib
import re

from common import replay
from ..generate import package_assets


def click(t, x, y, button=1):
    return f"{t} m {x} {y} 0\n{t+3} m {x} {y} {button}\n{t+8} m {x} {y} 0\n"


def key(t, scan):
    return f"{t} k {scan} 1\n{t+4} k {scan} 0\n"


def start():
    return "".join(key(360 + i * 7, i + 2) for i in range(6))


def frame(run, tick, expected):
    actual = hashlib.sha256((run / f"frame{tick}.bmp").read_bytes()).hexdigest()
    if actual != expected:
        raise AssertionError(f"Frame {tick}: {actual} != {expected}")


def check(exe, game, work):
    run = replay.directory(work)
    package_assets(game, run)
    events = start() + click(500, 310, 188) + click(720, 255, 16) + "770 f\n785 q\n"
    log = replay.replay(exe, run, events)
    if "exit 0 tick 785" not in log or not re.search(
        r"peak=[1-9]\d* pcm=[1-9]\d* midi=[1-9]\d* songs=1\b", log
    ):
        raise AssertionError(log)
    frame(run, 770, "48dc3499b2368b65b4d9b4292fbff3eb89d76b6102ae76ae51277af219606de9")
    print("Verified new game, secretary window, digital effects and music")
