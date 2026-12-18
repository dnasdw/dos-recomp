"""Normal launch with a blank save index."""

import hashlib

from common import replay as runs

from ..generate import package_assets


def key(t, scan=1):
    return f"{t} k {scan} 1\n{t + 6} k {scan} 0\n"


def click(t, x, y, button=1):
    return f"{t} m {x} {y} 0\n{t + 8} m {x} {y} {button}\n{t + 16} m {x} {y} 0\n"


BOOT = "".join(key(t) for t in (380, 600, 800, 1100)) + "2400 f\n"
TITLE = "5a9269d12f2632aca6e9206198ab73d9f91af9c5c1b3b1257ff2abf6c377e2ce"


def frame(run, tick, expected):
    actual = hashlib.sha256((run / f"frame{tick}.bmp").read_bytes()).hexdigest()
    if actual != expected:
        raise AssertionError(f"frame {tick}: {actual}")


def check(exe, game, work):
    run = runs.directory(work, "super2-")
    package_assets(game, run)
    trace = runs.replay(exe, run, BOOT + "2450 q\n")
    if "exit 0 tick 2450" not in trace or "midi=0 " in trace:
        raise AssertionError(trace)
    frame(run, 2400, TITLE)
