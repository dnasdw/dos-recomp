"""Normal launch with an empty SAVE directory."""

import hashlib

from common import replay as runs

from ..generate import package_assets


def key(t, scan=1):
    return f"{t} k {scan} 1\n{t + 6} k {scan} 0\n"


def click(t, x, y, button=1):
    return f"{t} m {x} {y} 0\n{t + 8} m {x} {y} {button}\n{t + 16} m {x} {y} 0\n"


BOOT = click(400, 315, 236, 2) + key(475, 28) + click(570, 315, 236)
TITLE = "a80cb10f2ae6fcb51da999809621f6bbf173218756e5bf9c744fd88d4675c357"


def frame(run, tick, expected):
    actual = hashlib.sha256((run / f"frame{tick}.bmp").read_bytes()).hexdigest()
    if actual != expected:
        raise AssertionError(f"frame {tick}: {actual}")


def check(exe, game, work):
    run = runs.directory(work, "super2sp-")
    package_assets(game, run)
    trace = runs.replay(exe, run, BOOT + "760 f\n780 q\n")
    if "exit 0 tick 780" not in trace or "first=17" not in trace or "pcm=0 " in trace:
        raise AssertionError(trace)
    frame(run, 760, TITLE)
