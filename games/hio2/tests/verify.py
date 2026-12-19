"""Normal input and menu-loaded checkpoints on private game copies."""

import hashlib
import re
import struct
from concurrent.futures import ThreadPoolExecutor

from common.dos import checked_file, dos_file
from common.replay import replay

from . import gameplay, smoke
from .smoke import click, copy_game, frame, key


def load_slot(slot=1):
    return click(14500, 300, 186) + click(15500, 210, 100 + 20 * slot)


def opening(exe, game, work):
    run = copy_game(game, work)
    events = click(14500, 300, 206) + frame(26000) + frame(255000)
    trace = replay(exe, run, events, timeout=180)
    assert "frame 26000 module 2" in trace and "rb OP32.WLF " in trace
    assert trace.count("overlay 1\n") == 2 and "frame 255000 module 1" in trace


def advance(ms):
    # Unpause, then hold the game's Ctrl+S+F next-map chord for one logic tick.
    events = click(ms, 504, 344)
    presses = [(ms + 950 + 6*i, scan) for i, scan in enumerate((29, 31, 33))]
    for delay, mask in ((0, 0), (1300, 128)):
        for at, scan in presses:
            events += f"{at+delay} k 0 0 {scan+mask}\n"
    return events


SCENES = (1, 3, 6, 7, 12, 16, 19, 20)


def story(exe, game, work):
    """Advance the story player by mouse through every intermission."""
    run = copy_game(game, work)
    events = click(14500, 300, 166) + key(15500, 1)
    at = 18000
    for stage in range(1, 21):
        events += advance(at)
        if stage in SCENES:
            for ms in range(at + 3300, at + 33600, 320):
                events += click(ms, 290, 200)
            at += 34000
            events += key(at, 1)
        at += 6500
    trace = replay(exe, run, events + frame(at - 1000), timeout=360)
    assert trace.count("rb VIS.EXE ") == 9
    assert trace.count("next map") == 20 and "rb MP21.HMF " in trace
    assert f"frame {at-1000} module 1 06b1:" in trace


def credits(exe, run):
    trace = replay(exe, run, load_slot(6) + advance(18000) + frame(310000) + frame(450000),
                   timeout=360)
    assert "rb ED14.WLF " in trace and "frame 310000 module 3" in trace
    assert trace.count("overlay 1\n") == 2 and "frame 450000 module 1" in trace


def campaign(exe, game, work):
    run = copy_game(game, work)
    events = click(14500, 300, 166) + key(15500, 1)
    for stage in range(1, 21):
        at = 18000 + 6500 * (stage - 1)
        events += advance(at)
        if stage in SCENES:
            events += key(at + 3300, 1)
    events += save_six(148300) + advance(153000)
    events += frame(190000) + frame(330000) + key(331000, 1) + frame(335000)
    trace = replay(exe, run, events, timeout=240)
    assert re.findall(r"rb MP(\d+)\.HMF ", trace) == [f"{i:02}" for i in range(1, 22)]
    assert trace.count("next map\n") == 20
    assert "rb ED14.WLF " in trace and "frame 330000 module 3" in trace
    assert "frame 335000 module 1" in trace and "rb+ MAP6.HIO " in trace
    return run


def save_six(ms):
    return click(ms, 536, 376) + click(ms + 700, 315, 225) + click(ms + 1900, 208, 216)


def save_reload(exe, game, work):
    run = copy_game(game, work)
    trace = replay(exe, run, load_slot() + save_six(18300) + frame(23000))
    assert "rb+ WIND6.HIO " in trace and "rb+ WIND6.INI " in trace
    assert dos_file(run, "DATA.ATR").read_bytes()[176:181] == bytes.fromhex("96 01 01 00 00")
    for stem in ("MAP", "WIND"):
        assert dos_file(run, stem + "6.INI").read_bytes() == dos_file(run, stem + "0.TMP").read_bytes()
    trace = replay(exe, run, load_slot(6) + frame(21000))
    assert "rb+ MAP6.HIO " in trace and "rb+ WIND6.HIO " in trace
    assert "frame 21000 module 1 06b1:" in trace


def move(data, unit, row, column):
    """Move a unit, preserving the map tile, coordinates and movement goal."""
    offset = unit << 8
    old, = struct.unpack_from("<H", data, offset + 8)
    new = 0x610 + row * 96 + column
    assert data[old] == unit and data[new] < 0x40
    data[old], data[offset + 0x18], data[new] = data[offset + 0x18], data[new], unit
    struct.pack_into("<BBH", data, offset + 6, row, column, new)
    struct.pack_into("<BB", data, offset + 0x36, row, column)


def arena(run, weak):
    """Bring the four jailers to the party, preserving the underlying tiles."""
    path = dos_file(run, "MAP1.HIO")
    data = bytearray(path.read_bytes())
    for unit, row, column in ((0xC1, 29, 54), (0xC0, 28, 53), (0xC3, 30, 53), (0xC2, 28, 51)):
        move(data, unit, row, column)
    for unit in weak:
        data[(unit << 8) + 0xC0] = 1
    path.write_bytes(data)
    dos_file(run, "SET.TXT").write_bytes(b"Y13\r\n\x1a\0\0")


def combat(exe, game, work):
    for weak in (range(0xC0, 0xC4), range(0x80, 0x82), ()):
        run = copy_game(game, work)
        arena(run, weak)
        events = load_slot() + click(18000, 504, 344)
        for at in range(20000, 48000, 1000):
            events += click(at, 314, 223, 2)
            if at == 22000:
                events += frame(22500)
        trace = replay(exe, run, events + frame(49000))
        # One-byte IRQ probes alone used to satisfy the PCM check.
        assert trace.count("PCM 02f31 1\n") == 1
        assert "ADPCM4 02ff2 712\n" in trace
        assert re.search(r"PCM [1-9]\d{4,} peak [1-9]", trace)
        if 0x80 in weak:
            assert "game over" in trace and "frame 49000 module 1 16b1:" in trace
        elif 0xC0 in weak:
            assert "game over" not in trace and "frame 49000 module 1 06b1:" in trace


def picture(exe, run, events, end, expected):
    trace = replay(exe, run, events + frame(end))
    assert f"frame {end} module 1" in trace
    pixels = (run / f"frame{end}.raw").read_bytes()
    actual = hashlib.sha256(pixels).hexdigest()
    assert actual.startswith(expected), (run, actual, expected)


def gestures(moves, ms=18000, step=750):
    events = ""
    for move_to in moves:
        if len(move_to) == 4:
            x, y, u, v = move_to
            events += (f"{ms-50} m {x} {y} 0\n{ms} m {x} {y} 1\n"
                       f"{ms+120} m {u} {v} 1\n{ms+250} m {u} {v} 0\n")
        else:
            events += click(ms, *move_to)
        ms += step
    return events


def title_controls(exe, game, work):
    events = click(14500, 300, 166)
    events += "".join(click(ms, 290, 200) for ms in range(18000, 102000, 850))
    picture(exe, copy_game(game, work), events, 106000, gameplay.INTRO)
    events = click(14500, 300, 206) + key(19000, 1)
    events += "23000 k 0 0 29\n23004 k 0 0 16\n23100 k 0 0 157\n23104 k 0 0 144\n"
    assert "exit 4c4c" in replay(exe, copy_game(game, work), events + frame(24000))


def no_mana(exe, game, work):
    run = copy_game(game, work)
    arena(run, ())
    path = dos_file(run, "MAP1.HIO")
    data = bytearray(path.read_bytes())
    for unit in (0x80, 0x81, 0xC0, 0xC1, 0xC2, 0xC3):
        data[(unit << 8) + 0xC1] = 0
    path.write_bytes(data)
    events = load_slot() + click(18000, 504, 344)
    events += "".join(click(ms, 314, 223, 2) for ms in range(20000, 82000, 1000))
    picture(exe, run, events, 83000, gameplay.NO_MANA)


def checkpoint(exe, game, work, cases, name):
    run = copy_game(game, work)
    path = dos_file(run, "MAP1.HIO")
    data = bytearray(path.read_bytes())
    events = load_slot()
    end = 39000
    if cases is gameplay.TILES:
        move(data, 0x80, *name)
        expected = cases[name]
        events += click(18500, 451, 124) + click(20000, 476, 130) + click(21200, 504, 344)
        for ms in (22800, 24500, 25900):
            events += click(ms, 316, 204, 2)
        events += click(28200, 450, 120) + click(30400, 451, 118, 2)
        end = 34000
    elif cases is gameplay.ITEMS:
        # The mage's six stacks follow the equipped weapon. Leave room to heal.
        data[0x81E9:0x81EF] = bytes([1] * 6)
        data[0x81F1:0x81F7] = bytes(range(name, name + 6))
        data[0x81C0:0x81C2] = bytes((20, 5))
        moves = [(410, 257)]
        for x in range(328, 424, 16):
            moves.extend([(x, 234, 290, 238), (315, 204, 2), (315, 204, 2), (410, 257)])
        events += gestures(moves, step=630)
        expected = cases[name]
    else:
        expected, moves = cases[name]
        if cases is gameplay.UNDERWORLD:
            move(data, 0x80, 8, 52)
            if name in ("return", "stranded"):
                # A key carrier left in the other world blocks the return.
                data[0x81F1:0x81F7] = data[0x80F1:0x80F7] = bytes(range(1, 7))
            events += click(18000, 430, 124) + click(19200, 314, 230)
            events += gestures(moves, ms=22200, step=800)
        else:
            if name == "keys":
                move(data, 0x81, 27, 52)
                move(data, 0x80, 28, 52)
                data[0x81F1:0x81F7] = bytes(range(31, 37))
                data[0x81E9:0x81EF] = bytes([1] * 6)
            elif name in ("pickup", "drag_pickup"):
                # Free object 30. Type 1 represents a loose item on the floor.
                tile = 0x610 + 29 * 96 + 54
                assert data[tile] < 0x40 and data[0x3DE0] == 0
                struct.pack_into("<BBBBHBBBB", data, 0x3DE0, 1, 0, 29, 54, tile, 0, data[tile], 1, 0)
                data[tile] = 0x5E
            events += gestures(moves)
    path.write_bytes(data)
    picture(exe, run, events, end, expected)


def spell(exe, game, work, number, mana, expected):
    run = copy_game(game, work)
    path = dos_file(run, "MAP1.HIO")
    data = bytearray(path.read_bytes())
    data[0x80C0] = 10
    data[0x8182] = 100  # Maximum MP
    data[0x81C1] = mana
    data[0x81D0:0x81D8] = bytes([number]) + bytes(7)
    path.write_bytes(data)
    events = load_slot() + gestures([
        (410, 257), (455, 233), (312, 234, 430, 123), (318, 222),
        (314, 206, 2), (504, 344), (317, 211, 2), (327, 213, 2),
    ])
    picture(exe, run, events, 39000, expected)


def recruit(exe, run):
    events = load_slot(6) + click(18000, 430, 124) + click(19200, 314, 230)
    for expected, moves in gameplay.FINAL_FLOOR:
        picture(exe, run, events + gestures(moves, 22200, 800), 43000, expected)
    # Drag all four creatures from the summoning circle to the two squads.
    events += gestures(gameplay.RECRUIT, 22200, 800) + save_six(28000)
    picture(exe, run, events, 31900, "ea8313263e23dda549cd1603bc47c379")
    data = dos_file(run, "MAP6.HIO").read_bytes()
    for unit in range(0x80, 0x86):
        tile, = struct.unpack_from("<H", data, unit * 256 + 8)
        assert data[tile] == unit


def boss(exe, run, squad, first, weak, expected=None):
    path = dos_file(run, "MAP6.HIO")
    original = path.read_bytes()
    data = bytearray(original)
    # Avoid the tile occupied by the newly summoned party member at 10,29.
    positions = ((10, 30 if squad else 29), (11, 30), (12, 30), (11, 28))
    for unit, (row, column) in enumerate(positions, first):
        move(data, unit, row, column)
        if weak:
            data[unit * 256 + 0xC0] = 1
    path.write_bytes(data)
    events = load_slot(6) + click(18000, 504, 344)
    for ms in range(20000, 48000, 1000):
        events += click(ms, 314, 223, 2)
        if ms == 24000:
            events += frame(24500)
    trace = replay(exe, run, events + frame(49000))
    assert "game over" in trace and "frame 49000 module 1 16b1:" in trace
    if expected:
        pixels = (run / "frame24500.raw").read_bytes()
        assert hashlib.sha256(pixels).hexdigest().startswith(expected)
    path.write_bytes(original)


def check(exe, game, work):
    # Only verification needs the reference first-slot save. Refuse to apply
    # layout-dependent changes to an unknown revision of that checkpoint.
    hashes = {
        "MAP1.HIO": "e0fc3be62ec40f3e1956d08ebd48dfb649b4c411c57676775b7a5440dabbf92d",
        "WIND1.HIO": "bd7e06af9dc880c03bbac38ec6e23b687b514004fb74c105d242942cdbcf87ce",
    }
    for name in hashes:
        checked_file(game, name, hashes)
    with ThreadPoolExecutor(max_workers=4) as pool:
        final_floor = pool.submit(campaign, exe, game, work)
        runs = [pool.submit(case, exe, game, work)
                for case in (story, opening, combat, save_reload, smoke.check, title_controls, no_mana)]
        for cases in (gameplay.PANELS, gameplay.TILES, gameplay.ITEMS, gameplay.OBJECTS, gameplay.UNDERWORLD):
            runs.extend(pool.submit(checkpoint, exe, game, work, cases, name) for name in cases)
        for number, mana, expected in gameplay.SPELLS:
            runs.append(pool.submit(spell, exe, game, work, number, mana, expected))
        last = final_floor.result()
        # The ending and the battle branches must never share mutable saves.
        ending = copy_game(game, work)
        for name in ("MAP6.HIO", "WIND6.HIO", "MAP6.INI", "WIND6.INI", "DATA.ATR"):
            dos_file(ending, name).write_bytes(dos_file(last, name).read_bytes())
        runs.append(pool.submit(credits, exe, ending))
        for first, weak in ((0xC0, False), (0xC0, True), (0xC4, True)):
            boss(exe, last, False, first, weak)
        recruit(exe, last)
        boss(exe, last, True, 0xC0, False, "934eed6e256429cff25e4419baa80f06")
        boss(exe, last, True, 0xC0, True, "6b6ad28a2ed753b9a6f598e5e537053d")
        for run in runs:
            run.result()
