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
        r"peak=[1-9]\d* pcm=[1-9]\d* midi=[1-9]\d* songs=2\b", log
    ):
        raise AssertionError(log)
    assert "INTRO returned 54 at 2748" in log
    for name, digest in (
        ("publisher", "450c271abbcdd3fd96279fc2f3fb79b571afd53ab0fcce9905218981b7f10f61"),
        ("intro1", "2e1efb689d2c94decc4b00cff5b4259359d21784169fa11407cdbce4637e55f0"),
        ("intro2", "3ba1aca8326f7dd1ce1cf744af57419476c1c37b90591850579c2a52c13d2d67"),
    ):
        assert hashlib.sha256((run / f"{name}.bmp").read_bytes()).hexdigest() == digest, name
    frame(run, 770, "48dc3499b2368b65b4d9b4292fbff3eb89d76b6102ae76ae51277af219606de9")
    print("Verified new game, secretary window, digital effects and music")
