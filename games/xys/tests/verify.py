"""Cold boots with ordinary mouse and keyboard input. See docs/port.md."""

import hashlib
import struct
from itertools import chain, cycle
from pathlib import Path

from common import replay
from common.dos import checked_file

from ..generate import package_assets
from . import paths, smoke

SAVES = {
    "FINDGOD.SAV": "6340410522b7c03322595f3f466f8ca8fba3c1f19dc5a9f48e8b0b03200807b8",
    "TEST1.SAV": "1e5e7377d6717456dc72a215c3f762c268fc19d26380c092f280531c0b4b2949",
}
LOAD = [(450, 320, 100, 1, 0), (510, 320, 180, 1, 0), (590, 320, 180, 16), (770, 270, 240, 15)]
PLAY = LOAD + [(1010, 300, 220), (1050, 301, 220)]
MENU = PLAY + [(1100, 1)]
SYSTEM = MENU + [(1190, 40, 468)]
ATTACK = PLAY + [(1120, 320, 134), (1200, 320, 135), (1290, 40, 42)]
END = MENU + [(1190, 40, 405)]


def clicks(start, count, gap=30, x=300, y=220):
    return [(start + i * gap, x, y, 8) for i in range(count)]


def events(actions, frames):
    result = []
    for tick, key, *mouse in actions:
        if not mouse:
            result.extend([(tick, "k", key, 1), (tick + 9, "k", key, 0)])
            continue
        x, y = key, mouse[0]
        duration = mouse[1] if len(mouse) > 1 else 10
        buttons = mouse[2] if len(mouse) > 2 else 1
        result.append((tick - 5, "m", x, y, 0))
        if buttons:
            result.extend([(tick, "m", x, y, buttons), (tick + duration, "m", x, y, 0)])
    result.extend((tick, "f") for tick in frames)
    result.append((max(frames) + 3, "q"))
    return "".join(" ".join(map(str, row)) + "\n" for row in sorted(result))


def adjacent(original, enemy=100, hp=None, turn=1, column=23):
    # MAP.EXE 429441 reads the 64 x 64 occupant grid before the unit records.
    data = bytearray(original)
    occupants = struct.unpack_from("<4096H", data)
    dest = 22 * 64 + column
    if occupants[dest] != 0xFFFF or occupants.count(enemy) != 1:
        raise ValueError("Unexpected unit placement")
    struct.pack_into("<H", data, occupants.index(enemy) * 2, 0xFFFF)
    struct.pack_into("<H", data, dest * 2, enemy)
    struct.pack_into("<I", data, 57355, turn)
    if hp is not None:
        struct.pack_into("<H", data, 59236 + 79 * enemy + 2, hp)
    return data


def cases(first, tutorial):
    start = [(660, 320, 370)] + [(900 + i * 100, 28) for i in range(5)] + [(1450, 95, 165)]
    yield (
        "new",
        None,
        start + clicks(1600, 36, 50, 160, 164) + clicks(3500, 136, 55, 153, 142),
        (4200, 7600, 11000),
    )
    yield "tutorial", tutorial, END + clicks(1300, 90, 40), (1490, 4900)
    yield "map", first, MENU + [(1190, 40, 355), (1310, 40, 42)], (1240, 1390)
    yield "report", first, MENU + [(1190, 40, 227), (1270, 320, 110), (1380, 40, 100)], (1230, 1460)
    yield (
        "spells",
        first,
        MENU + [(1190, 40, 28), (1270, 320, 110), (1360, 313, 130), (1460, 320, 161)],
        (1230, 1540),
    )
    yield (
        "move",
        first,
        PLAY + [(1120, 359, 137), (1160, 359, 137), (1240, 361, 133, 9, 2)],
        (1210, 1300),
    )
    yield "attack", adjacent(first), ATTACK + clicks(1700, 60, 50, 126, 120), (1380, 3240, 4680)
    yield "low-hp", adjacent(first, hp=1), ATTACK + clicks(1700, 60, 50, 126, 120), (1380, 3240, 4680)
    for turn in (39, 40):
        yield (
            f"turn-{turn}",
            adjacent(first, turn=turn),
            END + clicks(1300, 90, 50),
            (1550, 3260, 5610),
        )
    for enemy in (100, 103, 110):
        yield (
            f"enemy-{enemy}",
            adjacent(first, enemy),
            END + clicks(1300, 130, 45, 125, 134),
            (1580, 4000, 7300),
        )
    yield "enemy-turn", adjacent(first), END + clicks(1300, 380, 45, 125, 134), (8100, 12000, 18500)
    yield (
        "save",
        first,
        SYSTEM + [(1300, 40, 45), (1380, 320, 100), (1510, 300, 80), (1620, 130, 100)],
        (1750,),
    )
    yield (
        "continue",
        None,
        [(460, 320, 100, 1, 0), (510, 320, 310, 1, 0), (590, 320, 310, 16), (770, 320, 85)],
        (1080,),
    )


def changed_fort(original, fort, side):
    data = bytearray(original)
    struct.pack_into("<H", data, 75641 + fort * 25 + 16, side)
    return data


def extended(first, dest):
    yield (
        "surrender",
        changed_fort(first, 17, 1),
        LOAD + clicks(1010, 160, 55, 122, 130),
        (1410, 2750, 5140, 9700),
    )
    yield (
        "dragon",
        first,
        PLAY
        + [(1120, 316, 213), (1200, 316, 213), (1320, 40, 46), (1420, 120, 72), (1520, 130, 175)],
        (1160, 1240, 1370, 1610),
    )
    for name, line in (("equipment", 134), ("roster", 295)):
        yield (
            name,
            first,
            MENU + [(1190, 40, line), (1290, 100, 65), (1380, 230, 150), (1480, 180, 90, 8, 2)],
            (1230, 1320, 1450),
        )
    for name, line in (("music", 145), ("sound", 190), ("watch", 240), ("restart", 346)):
        yield name, first, SYSTEM + [(1300, 40, line), (1420, 310, 90)], (1360, 1610)
    for n in (1, 3, 4):
        col = n % 3
        x, y = 320 + col * 35, 134 + 34 * (n // 3)
        yield (
            f"class-{n}",
            adjacent(first, 100, column=23 + col),
            PLAY
            + [(1120, x, y), (1210, x, y), (1300, 40, 42), (1390, x, 96)]
            + clicks(1500, 48, 49, 125, 123),
            (1250, 1450, 2170, 3860),
        )
    for direction, x, y in (("left", 1, 142), ("right", 638, 142), ("up", 310, 1)):
        yield (
            direction,
            first,
            PLAY + [(1110, x, y, 20, 0), (1420, 310, 140), (1540, 310, 140, 10, 2)],
            (1320, 1610),
        )
    yield (
        "fort",
        first,
        PLAY
        + [(1120, 350, 239), (1200, 350, 239), (1320, 40, 46), (1420, 120, 72), (1520, 130, 175)],
        (1160, 1240, 1370, 1610),
    )
    for i in (2, 4):
        yield (
            f"city-{i}",
            first,
            PLAY
            + [
                (1120, 350, 239),
                (1240, 40, 438 if i == 4 else 249),
                (1340, 160, 100),
                (1450, 190, 130),
                (1530, 270, 150),
            ],
            (1180, 1280, 1490, 1620),
        )
    data = bytearray(first)
    struct.pack_into("<I", data, 57355, 2)
    yield (
        "spell-5",
        data,
        MENU + [(1190, 40, 28), (1280, 210, 442), (1370, 332, 165), (1490, 310, 114)],
        (1320, 1460, 1760),
    )
    # Enable one inventory entry in the 256-byte list read into 485AB8h.
    data = bytearray(first)
    data[57517] = 1
    yield (
        "gear-1",
        data,
        MENU + [(1190, 40, 134), (1280, 60, 40), (1370, 180, 90), (1450, 190, 110), (1620, 320, 170)],
        (1230, 1420, 1680),
    )
    # 41BABC checks ownership in 25-byte building records. Prepare the
    # objective, let the game save the next level and reopen it via Load.
    data = bytearray(first)
    for stage, (fort, filename) in enumerate(
        ((3, "Green.SAV"), (7, "Night.SAV"), (30, "DeadKeep.SAV"), (8, "Gamble.SAV"))
    ):
        if data[57354] != stage or data[75641 + fort * 25 + 16] != 1:
            raise AssertionError(f"Unexpected objective in stage {stage}")
        data = changed_fort(data, fort, 0)
        if stage == 2:
            data[75541 + 14] = 1  # Additional event flag tested at 41BC4E.
        frames = (1400, 3600, 6500)
        if stage == 3:
            frames += (13800,)
        yield (
            f"win-{stage}",
            data,
            LOAD + clicks(1010, 232 if stage == 3 else 99, 55, 122, 130),
            frames,
        )
        path = dest / filename
        data = bytearray(path.read_bytes())
        path.unlink()
    # 40E6B0 dispatches four directions and keypad 5. Repeat each command
    # on a fresh load of the same duel, including vertical selection changes.
    for scan in (77, 72, 75, 76, 80):
        (dest / "Gamble.SAV").unlink(missing_ok=True)
        duel = LOAD + clicks(1010, 174, 55, 122, 130) + [(t, scan) for t in range(1120, 10500, 27)]
        yield f"duel-{scan}", data, duel, (1400, 3600, 6500, 10600)
    # Carry input through the fight and the return to the map.
    for name, sequence, count, frames in (
        ("duel-rotate", (72, 77, 80, 75, 76), 775, (6500, 14000, 22000, 30500, 44000)),
        ("duel-strike", (77, 76), 390, (4500, 7500, 12500, 16000, 22000)),
        ("duel-hold", (76,), 775, (6500, 14000, 22000, 30500, 44000)),
        ("duel-cross", (72, 76, 77, 76, 80, 76, 75, 76), 1250, (10300, 25500, 41500, 69900)),
    ):
        (dest / "Gamble.SAV").unlink(missing_ok=True)
        keys = cycle(sequence)
        duel = LOAD + clicks(1010, count, 55, 122, 130)
        # Leave the last hundred retraces of the counterattack free of
        # keys so the final key-up completes before the map checkpoint.
        stop = frames[-1] - 100 if name == "duel-cross" else frames[-1]
        duel += [(t, next(keys)) for t in range(1120, stop, 35)]
        yield name, data, duel, frames


def check(exe, game, work):
    smoke.check(exe, game, work)
    dest = replay.directory(work, "campaign-")
    package_assets(game, dest)
    slot = dest / "FINDGOD.SAV"
    saved = dest / "TmpSave1.SAV"
    report = dest / "observed.txt"
    observed = []
    first, tutorial = (checked_file(game, f, SAVES) for f in SAVES)
    for name, data, actions, frames in chain(cases(first, tutorial), extended(first, dest)):
        if name == "duel-cross":
            # This route writes HitBack.SAV, which takes precedence on
            # later loads. Start with the duel slot alone.
            dest = replay.directory(work, "counterattack-")
            package_assets(game, dest)
            slot = dest / "FINDGOD.SAV"
        if data:
            slot.write_bytes(data)
        print(f"Playing {name}", flush=True)
        trace = replay.replay(exe, dest, events(actions, frames), timeout=180)
        if f"exit 0 tick {max(frames) + 3}" not in trace:
            raise AssertionError(trace[-500:])
        for tick in frames:
            frame = dest / f"frame{tick}.bmp"
            digest = hashlib.sha256(frame.read_bytes()).hexdigest()
            observed.append(f"{name} {tick} {digest}")
            frame.replace(dest / f"{name}-{tick}.bmp")
        if name == "duel-cross":
            counter = (dest / "HitBack.SAV").read_bytes()
            if (
                len(counter) != 85000
                or hashlib.sha256(counter[:81377]).hexdigest()
                != "eccaccab364722ec8c80a2a5129afa63b0008a94707a6968e0dde82d5a56154b"
            ):
                raise AssertionError("Counterattack checkpoint changed")
        if name == "save":
            # 429441..429856 reads exactly 81377 bytes. Watcom pads the
            # fixed-size file with scratch bytes that vary across runs.
            slot_data = saved.read_bytes()
            if (
                len(slot_data) != 85000
                or hashlib.sha256(slot_data[:81377]).hexdigest()
                != "5ebea5ee61aad08be93752c486dead7b6d9daaf9c03e4d7d61eaf92d90860520"
            ):
                raise AssertionError("Save slot 1 changed")
    report.write_text("\n".join(observed) + "\n")
    expected = Path(__file__).with_name("frames.txt").read_text().splitlines()
    if observed != expected:
        changed = set(observed).symmetric_difference(expected)
        raise AssertionError(f"Frame mismatches in {dest}: {sorted(changed)[:4]}")
    print(f"Verified {len(observed)} campaign frames and cold continuation")
    if replay.coverage_dir:
        return paths.check(exe, game, replay.coverage_dir)
