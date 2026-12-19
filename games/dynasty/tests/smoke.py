"""Start the campaign through the game's own title screen."""

import hashlib
import struct

from common import replay as runs
from ..generate import package_assets


def key(t, scan):
    return f"{t} k {scan} 1\n{t + 4} k {scan} 0\n"


def click(t, x, y, button=1):
    return f"{t} m {x} {y} 0\n{t+4} m {x} {y} {button}\n{t+10} m {x} {y} 0\n"


START = click(980, 160, 102) + key(1250, 1) + key(1370, 1) + key(1500, 1)


def frame(run, tick, expected):
    digest = hashlib.sha256((run / f"frame{tick}.bmp").read_bytes()).hexdigest()
    if digest != expected:
        raise AssertionError(f"Frame {tick} changed: {digest}")


def prepare(game, run):
    package_assets(game, run)
    # Replays use a fixed game speed and both audio channels, independent
    # of the last settings saved by the owner.
    (run / "CONFIG.SYS").write_bytes(struct.pack("<3I", 25, 100, 100))
    with (run / "DYNASTY.CFG").open("r+b") as config:
        config.write(bytes((3, 1)))


def check(exe, game, work):
    run = runs.directory(work)
    prepare(game, run)
    trace = runs.replay(exe, run, START + "1740 f\n1780 q\n")
    if "exit 0 tick 1780" not in trace or "midi=0 " in trace or "pcm=0 " in trace:
        raise AssertionError(trace)
    frame(run, 1740, "79ce34decd98c1ca5a2e7d7de286468e6963a33c861e1f256d26a60a932ba170")
