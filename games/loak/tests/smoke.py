"""Normal launch with an empty SAVE directory."""

import hashlib

from common import replay as runs

from ..generate import package_assets


def key(t, scan=1):
    return f"{t} k {scan} 1\n{t + 6} k {scan} 0\n"


def click(t, x, y, button=1):
    return f"{t} m {x} {y} 0\n{t + 8} m {x} {y} {button}\n{t + 16} m {x} {y} 0\n"


BOOT = click(155, 300, 210, 2)
TITLE = "91f4f86c297db7cd3d0587cad33557c3f04d87e4e228034818ae6eca055b8770"


def frame(run, tick, expected):
    actual = hashlib.sha256((run / f"frame{tick}.bmp").read_bytes()).hexdigest()
    if actual != expected:
        raise AssertionError(f"frame {tick}: {actual}")


def check(exe, game, work):
    run = runs.directory(work, "loak-")
    package_assets(game, run)
    trace = runs.replay(exe, run, BOOT + "380 f\n385 q\n")
    if "exit 0 tick 385" not in trace or "first=16" not in trace or "pcm=0 " in trace:
        raise AssertionError(trace)
    frame(run, 380, TITLE)
