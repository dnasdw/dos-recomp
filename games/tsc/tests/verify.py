"""Check the original menus, a seven-file save and a cold reload."""

import struct

from common import replay
from ..generate import package_assets
from . import smoke
from .smoke import click, frame, start

SIZES = {"citys": 284160, "towers": 150240, "maps": 193020, "nodes": 1680,
         "designs": 2160, "player": 7250, "npcs": 1081}


def load():
    return start() + click(500, 310, 238) + "550 f\n" + click(580, 320, 244)


def check(exe, game, work):
    smoke.check(exe, game, work)
    run = replay.directory(work, "verify-")
    package_assets(game, run)
    trace = replay.replay(exe, run, start() + "480 f\n" + click(500, 310, 285) + "600 q\n")
    if "exit 0 tick 515" not in trace:
        raise AssertionError(trace)
    frame(run, 480, "677ed16ddb49197672050624d72e6241a6ba8e152961a196dbb8654a3f8b1932")

    events = (start() + click(500, 310, 188) + click(720, 255, 16) + click(795, 246, 155)
              + click(860, 320, 244) + "965 f\n" + click(990, 580, 16)
              + click(1080, 510, 118) + "1200 q\n")
    trace = replay.replay(exe, run, events)
    if "exit 0 tick 1100" not in trace:
        raise AssertionError(trace)
    frame(run, 965, "2af35d2a78bec6e0ca5281645efd6ca671d24d2bf72fe2816a4f55335e50b946")
    for stem, size in SIZES.items():
        if (run / f"{stem}.1").stat().st_size != size:
            raise AssertionError(stem)
    if not (run / "SAVE.LOG").read_bytes().startswith(b"1998/01 $80000000\0"):
        raise AssertionError("Slot one label")
    if struct.unpack_from("<I", (run / "player.1").read_bytes(), 7002)[0] != 80000000:
        raise AssertionError("Starting capital")

    trace = replay.replay(exe, run, load() + click(830, 289, 15) + "890 f\n910 q\n")
    if "exit 0 tick 910" not in trace:
        raise AssertionError(trace)
    frame(run, 550, "fbb2ad36f06c3121a598be5e181c5dc575746cbf3c4d03a6a4d0c5d0d8799a2f")
    frame(run, 890, "df72dde8c307fb5b2fffc6c7a58a8dab1cb7a3a6a9ad2d0ca98a3aab3fe6d55a")
    print("Verified menu exit, save, restart, reload and world map")
    from . import campaign

    saved = {f"{stem}.1": (run / f"{stem}.1").read_bytes() for stem in SIZES}
    saved["SAVE.LOG"] = (run / "SAVE.LOG").read_bytes()
    campaign.check(exe, game, work, saved, load())
    if replay.coverage_dir:
        from . import paths

        return paths.check(exe, game, replay.coverage_dir)
