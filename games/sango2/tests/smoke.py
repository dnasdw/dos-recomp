"""Play the introduction, start with an empty book and save through the game."""

import hashlib
import re
import shutil
import struct

from common.replay import directory, replay

ENTER, ESC, UP, DOWN, RIGHT, SAVE = 28, 1, 72, 80, 77, 31
TITLE = [(10700, ENTER), (12000, ENTER), (15500, ENTER)]
BOOK = TITLE + [(19000, ENTER), (20000, ENTER)]


def fresh(game, work, name=None):
    if name is None:
        run = directory(work)
    else:
        run = work / name
        run.mkdir()
    for path in game.iterdir():
        if path.is_file() and path.suffix.upper() not in (".EXE", ".DLL", ".INI"):
            shutil.copyfile(path, run / path.name.upper())
    # Six empty chapter/difficulty/level triples followed by the slot records.
    (run / "SAVEFILE").write_bytes(struct.pack("<3H", 0, 1, 1) * 6 + bytes(9000))
    return run


def repeat(t, key, count, interval=300):
    return [(t + i * interval, key) for i in range(count)]


def play(exe, run, keys, frames, *, entry=None):
    events = [(t, "f 0 0", t) for t in frames]
    for t, key in keys:
        if isinstance(key, tuple):
            x, y, buttons = key
            events.append((t, f"m {x} {y}", buttons))
        else:
            events.extend([(t, "k 0 0", key), (t + 60, "k 0 0", key + 128)])
    if entry is not None:
        events.append((0, "e 0 0", entry))
    script = "".join(f"{t} {op} {arg}\n" for t, op, arg in sorted(events))
    log = replay(exe, run, script, special=entry is not None)
    for t, expected in frames.items():
        if f"frame {t} module " not in log:
            raise RuntimeError(f"Stopped before frame {t}")
        digest = hashlib.sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()
        if expected is not None and digest != expected:
            raise RuntimeError(f"Unexpected frame {t} in {run}")
    return log


def first_slot(exe, game, work):
    run = fresh(game, work)
    keys = BOOK + repeat(20400, UP, 2, 400) + [(21200, ENTER)]
    keys += repeat(21600, UP, 2, 400) + [(22400, ENTER), (23000, ENTER), (24000, ENTER)]
    keys += repeat(24500, ENTER, 21)
    keys += [(31200, ESC), (32000, ENTER), (32600, UP), (33200, ENTER), (34000, ESC)]
    keys += repeat(34600, DOWN, 2, 600) + repeat(35800, SAVE, 3, 500)
    keys += [(37800, ENTER), (38800, ENTER), (39800, ENTER)]
    log = play(exe, run, keys, {
        10000: "db7560082ffc0a97f398492d154654951594f5720b29a29090fe0705f395fb15",
        17000: "0d26ad298403454f0c50a84bd276f2ddb430f2237977adc470f7aae354a26375",
        19500: "55354fd644438487f06dcf6329dd9f1ac120cd519bab0fa9d1acd6488d7863ba",
        31000: "b60073677b995ee9b7695c60f23d7b3f56d67ad5775d3dbf102f28303e859f8c",
        37300: "9f92aa94a42600fb24cfd51c64d3a6a3df2caf467583d2331931bb433d250704",
        40300: "3e6eca5c3fd9bac49bb62e67c8c09a30e2d5f049b2976a357aad86b7e1ac8749",
    })
    if re.findall(r"^\d+ load (\d+)$", log, re.M) != ["0", "2", "4", "5", "6"]:
        raise RuntimeError("Unexpected MAIN child sequence")
    if not re.search(r"OPL [1-9]\d+ PCM [1-9]\d{5,} peak [1-9]", log):
        raise RuntimeError("Expected FM music and digitized speech")
    data = (run / "SAVEFILE").read_bytes()
    if len(data) != 9036 or struct.unpack_from("<3H", data) != (1, 1, 1) or not any(data[36:1536]):
        raise RuntimeError("First slot was not written")
    return run


def check(exe, game, work):
    first_slot(exe, game, work)
