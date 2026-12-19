"""Replay settings, load the supplied story slot and enter the forest."""

import re
import shutil
import struct
from hashlib import sha256

from common.replay import directory, replay


def click(ms, x, y, button=1, duration=55):
    return [(ms - 100, "m", x, y, 0), (ms, "m", x, y, button),
            (ms + duration, "m", x, y, 0)]


def events(inputs):
    return "".join("%d %s %d %d %d\n" % event for event in sorted(inputs))


def frame(ms):
    return ms, "f", 0, 0, ms


def boot(music=False):
    keys = click(450, 360, 181) + click(750, 360, 204)
    if music:
        keys += click(910, 360, 222)
    return keys + click(1050, 340, 243) + click(1350, 320, 260)


def load(slot=1):
    return click(12000, 320, 200) + click(12600, 180, 90 + 20 * slot) + click(13100, 495, 200)


def depart():
    return click(14000, 64, 175) + click(14500, 398, 151)


def advance(start, end, interval=360):
    return [event for t in range(start, end, interval) for event in click(t, 282, 118)]


def reset_settings(run):
    (run / "GAME.ENV").write_bytes(struct.pack("<12H", 4, 1, 1, 0, 0, 0, 1, 0, 0xFFFF, 1, 0, 0))


def prepare(game, work):
    run = directory(work, "gse-")
    shutil.copytree(game, run, dirs_exist_ok=True)
    (run / "DATA/SAVEUSER.TMP").unlink(missing_ok=True)
    reset_settings(run)
    # Reconstruct the supplied forest slot, even on a played installation.
    for slot in range(2, 13):
        (run / f"DATA/USER{slot:02}.DAT").unlink(missing_ok=True)
    forest = bytearray((run / "TBL/STORY02.TBL").read_bytes())
    struct.pack_into("<H", forest, 2, 33)
    struct.pack_into("<H", forest, 0xB4, 1)
    struct.pack_into("<10H", forest, 0xCA, 2, 1, 4, 1, 3, 3, 1, 1, 3, 2)
    for unit in range(4):
        struct.pack_into("<H", forest, 0x19B + 175 * unit, 3)
    assert sha256(forest).hexdigest() == "0a0ce1a44b34751a9bf773791c3e642f52e5fcaf11a066dd5a0d84e7bdb4578a"
    (run / "DATA/USER01.DAT").write_bytes(forest)
    return run


def check(exe, game, work):
    run = prepare(game, work)
    frames = {
        380: "c219ce31eb7e4a6721302062fd17738180c3156320a64656fe910bc5387d582b",
        11800: "1b89758ab28f0af7dbfab521acb2dfe27a08eacd891f77bb96d21dcb5b3e8e22",
        12500: "5449bd33abd0c09456d2920f16e7c9d2c4957f6a337e500db8dc4fcc2bf43719",
        14000: "aa6b140eb7a4fa033a27b24b55d50b1b09562553f7489d0c737c12db4743e8ba",
        18000: "02c119f1edccc544ce76bc63bac48c7f64309a1012f84f3b57658535fc502aad",
        26400: "b7ad383989908483a8ecc3ca94805c900b18f66f505bee20a036e776b28d15c0",
    }
    inputs = boot(True) + load() + depart() + advance(17300, 26300)
    trace = replay(exe, run, events(inputs + list(map(frame, frames))))
    assert "rb MDP/GS4.MDP" in trace and "rb src/GS030.SCC" in trace
    assert re.search(r"OPL [1-9]\d+ PCM \d+ peak [1-9]", trace)
    for ms, digest in frames.items():
        actual = sha256((run / f"frame{ms}.raw").read_bytes()).hexdigest()
        assert actual == digest, (ms, actual)
