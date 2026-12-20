"""Exercise the launcher, menu-loaded saves and real input on independent copies."""

import hashlib
import re
import shutil
import struct
from concurrent.futures import ThreadPoolExecutor

from common import replay
from common.dos import checked_file

from .routes import routes
from .smoke import TITLE, play, stage, start

SLOT = "APPARE01.SAV"
SAVES = {SLOT: "3555c02e440f4d212f5e5387f6ca75069daa8b6a3173dc51397bc5905b0978b7"}
LOAD = TITLE + [(5500, "dzz", 800, 130)]


def prepare(run, original, location, changes=()):
    save = bytearray(original)
    if location:
        struct.pack_into("<5H", save, 0xBB0, *location)
    for offset, value in changes:
        struct.pack_into("<H", save, offset, value)
    (run / SLOT).write_bytes(save)


def round_trip(exe, run, original):
    # Use the shrine in scene 4200, save to slot two and load it after a cold restart.
    prepare(run, original, (15, 4200, 44, 9, 10))
    trace = play(exe, run, LOAD + [(12100, "u"), (13000, "zzdzz", 800, 180)],
                 {16200: "dce1b8326fc5f67e6a5d"})
    assert "wb+ appare02.sav " in trace
    saved = (run / "APPARE02.SAV").read_bytes()
    assert hashlib.sha256(saved).hexdigest() == (
        "d5d4f463916478627369216059e5c5d559f14140e0bcf3d34f7f9d1658723d57"
    )
    trace = play(exe, run, TITLE + [(5500, "dzdz", 800, 130)], {12600: "e3b9d33701c4"})
    assert "rb appare02.sav " in trace and "frame 12600 module 2" in trace


def check(exe, game, work):
    original = checked_file(game, SLOT, SAVES)
    run = stage(game, work)
    start(exe, run)
    trace = play(exe, run, [(1300, "ddz", 700, 160), (4500, "s"), (7000, "uz", 700, 160)],
                 {7550: "1da9263db748"})
    assert "vector 09=f000:0009" in trace and "vector 08=f000:0008" in trace
    assert "CD play " not in trace

    # Share only the two read-only files from the staged copy. Each worker
    # owns its saves, binary, input stream, trace, frames and coverage bitmap.
    runs = [run]
    for _ in range(5):
        dest = replay.directory(work, "orfd-")
        for name in ("OR.DAT", "ORFD.BIN"):
            try:
                (dest / name).hardlink_to(run / name)
            except OSError:
                shutil.copyfile(run / name, dest / name)
        runs.append(dest)
    cases = list(routes())

    def batch(index):
        dest = runs[index]
        for name, location, edits, actions, frames, modules in cases[index::len(runs)]:
            if location is not None:
                prepare(dest, original, location, edits)
                actions = LOAD + actions
            try:
                trace = play(exe, dest, actions, frames, timeout=240 if max(frames) > 200000 else 90)
                assert "".join(re.findall(r" load (\d)", trace)) == modules
                if location is not None:
                    assert "rb appare01.sav " in trace
            except Exception as exc:
                raise AssertionError(f"Failed {name} in {dest}") from exc

    with ThreadPoolExecutor(len(runs)) as pool:
        list(pool.map(batch, range(len(runs))))
    round_trip(exe, run, original)
