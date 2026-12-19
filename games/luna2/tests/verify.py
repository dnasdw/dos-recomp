"""Menu-loaded saves and ordinary mouse input on private copies."""

import re
import shutil
import struct
from concurrent.futures import ThreadPoolExecutor

from common.replay import replay

from . import smoke
from .routes import CASES


def load():
    events = smoke.Inputs(21500)
    events.click(318, 301)
    events.ms = 24500
    events.click(191, 191)
    events.ms = 30000
    return events


def check_save(name, slot):
    char = (slot / "LUNACHAR.SAV").read_bytes()
    party = (slot / "OYABUN.SAV").read_bytes()
    money, = struct.unpack_from("<I", char, 20)
    if name == "arm_save":
        assert money == 6460 - 3503 and char[0x4A] == 0
        assert struct.unpack_from("<H", (slot / "CHRITEM.SAV").read_bytes())[0] == 1
    elif name == "hire_save":
        assert struct.unpack_from("<H", party, 0x2C)[0] == 36
        assert char[36 * 192 + 1] == 0
    elif name == "bought":
        assert money == 0
        assert struct.unpack_from("<H", (slot / "KOBUN.SAV").read_bytes(), 0x120)[0] == 1
    elif name == "east_save":
        assert struct.unpack_from("<3H", party, 12) == (971, 7, 14)
        assert struct.unpack_from("<H", party, 22)[0] == 5
    else:
        raise AssertionError(name)


def play(exe, run, saves, case):
    name, source, digest, steps = case
    slot = run / "USER0"
    if source == "title":
        events = smoke.Inputs(21500)
    else:
        events = load()
        seed = saves["armed" if source == "armed" else None]
        if seed != slot:
            shutil.copytree(seed, slot, dirs_exist_ok=True)
        if source == "mage":
            # Each school has a proficiency byte and a mask of learned spells.
            with (slot / "LUNACHAR.SAV").open("r+b") as out:
                out.seek(130)
                out.write(struct.pack("<4B", 80, 80, 80, 80))
                out.seek(136)
                out.write(struct.pack("<4H", 0x1FF, 0xFF, 0x3FF, 0xFF))
        elif isinstance(source, tuple):
            record, offset, fmt, value = source
            with (slot / (record + ".SAV")).open("r+b") as out:
                out.seek(offset)
                out.write(struct.pack("<" + fmt, value))
    for step in steps:
        if isinstance(step, int):
            events.ms += step
        else:
            events.click(*step)
    events.ms += 1000
    events.frame(1)
    (run / "frame1.raw").unlink(missing_ok=True)
    trace = replay(exe, run, str(events), timeout=180)
    assert "console " not in trace and "frame 1 " in trace, (name, run)
    if source != "title":
        assert "rb USER0/CHRITEM.SAV" in trace, (name, run)
    if digest:
        smoke.expect_frame(run, 1, digest)
    else:
        assert "rb+ USER1/LUNAHEAD.SAV" in trace, (name, run)
        check_save(name, run / "USER1")


def check(exe, game, work):
    run = smoke.check(exe, game, work)
    smoke.sound(run, 2, 1)
    events = load()
    events.frame(2)
    trace = replay(exe, run, str(events))
    assert "rb USER0/CHRITEM.SAV" in trace and "rb D/TOWN.PLT" in trace
    assert "sample " in trace and re.search(r"MIDI [1-9]", trace) and re.search(r"peak [1-9]", trace)
    smoke.expect_frame(run, 2, "b1cae32b2a79a41728f0b8d6")
    smoke.sound(run, 0, 0)

    # Exercise both CRT shutdown tables and the final return to DOS.
    events = load()
    events.click(251, 359)
    events.click(222, 373)
    events.click(335, 378)
    events.ms += 15000
    events.frame(3)
    trace = replay(exe, run, str(events))
    assert "quit 0" in trace, (run, trace.splitlines()[-5:])

    # Create the armed slot through the shop, equipment and save menus.
    saves = {None: run / "USER0"}
    play(exe, run, saves, CASES[0])
    saves["armed"] = run / "USER1"

    def batch(cases):
        copy = smoke.prepare(game, work)
        for case in cases:
            try:
                play(exe, copy, saves, case)
            except Exception:
                print(f"Failed {case[0]} in {copy}", flush=True)
                raise

    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(batch, (CASES[i::5] for i in range(1, 6))))
