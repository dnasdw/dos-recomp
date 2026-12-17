"""Enter the title via keyboard input, with all resources local to the replay."""

import hashlib

from common import replay as runs
from common.dos import checked_file

from ..generate import HASHES, package_assets

BOOT = "600 k 1 1\n604 k 1 0\n900 k 1 1\n905 k 1 0\n1090 f\n"
MENU = "5cb85e2a69c6f0f6149c7dca6f6a7fe429cd86172a760331924b34b5b53f2517"


def prepare(game, work):
    run = runs.directory(work, "super-")
    package_assets(game, run)
    return run


def frame(run, tick, expected):
    data = (run / f"frame{tick}.bmp").read_bytes()
    actual = hashlib.sha256(data).hexdigest()
    if actual != expected:
        raise AssertionError(f"Frame {tick} changed: {actual}")


def check(exe, game, work):
    checked_file(game, "SUPER.EXE", HASHES)
    run = prepare(game, work)
    trace = runs.replay(exe, run, BOOT + "1100 q\n")
    if "exit 0 tick 1100" not in trace:
        raise AssertionError(trace)
    frame(run, 1090, MENU)
