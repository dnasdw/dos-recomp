"""Check Pingyuan orders, then load the actual results and advance to January."""

import struct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import smoke
from .scenarios import CITIES, END_TURN, LOAD, PINGYUAN, officer

CITY = CITIES[5]
TRAINING = 0x7755
SLOT_SIZE = 45675


def save(t):
    return [
        (t, 756, 68),
        (t + 1000, 647, 123),
        (t + 2000, 396, 232),
        (t + 3000, 425, 318),
    ]


def command(menu, item):
    return [
        PINGYUAN,
        (22000, menu, 146),
        (23500, item, 212),
        (25800, 120, 150),
        (28100, 401, 345),
        (30500, 405, 265),
        (32400, 464, 326),
    ]


def orders(name, months):
    if name in ("control", "idle"):
        return save(24000)
    if name == "levy":
        return command(541, 616) + save(47100)
    if name in ("rice", "food"):
        menu, item = (681, 630) if name == "rice" else (576, 653)
        return (
            command(menu, item) + [(37500, 418, 304), (39300, 407, 265)] + save(43500)
        )
    # Zhang Fei is selected in the second row. Enter a duration using
    # the ones and tens digit arrows and confirm the assignment.
    actions = command(541, 653) + [(37500, 245, 66)]
    if months == 12:
        actions += [
            (39300, 452, 264),
            (40500, 478, 264),
            (42200, 465, 325),
            (44000, 410, 302),
        ]
    else:
        if months > 1:
            actions += [(39500, 478 if months == 2 else 452, 264)]
        actions += [(41200, 465, 325), (43100, 410, 302)]
    return actions + save(49300)


def check(exe, game, root, army):
    frames = {}
    for line in Path(__file__).with_suffix(".sha256").read_text().splitlines():
        name, time, digest = line.split()
        frames.setdefault(name, {})[int(time)] = digest

    def play(name, before, actions, date):
        folder = root / ("orders-" + name)
        smoke.stage(game, folder)
        path = folder / "SAVEDAT.S4"
        path.write_bytes(before)
        trace = smoke.play(exe, folder, LOAD + actions, frames[name])
        assert "rb+ SAVEDAT.S4" in trace.partition("rb SAVEDAT.S4")[2], name
        after = path.read_bytes()
        assert len(after) == len(before) and after[SLOT_SIZE:] == before[SLOT_SIZE:]
        assert after[:3] == after[16:19] == struct.pack("<HB", *date), name
        return after

    def run(case):
        name, months = case
        before = bytearray(army)
        if name in ("near-cap", "idle"):
            before[CITY + 30 : CITY + 33] = bytes([99] * 3)
        saved = play(name, before, orders(name, months), (189, 12))
        next_turn = (
            END_TURN + [(30000 + 3200 * i, 380, 310) for i in range(5)] + save(48500)
        )
        january = play(name + "-january", saved, next_turn, (190, 1))
        # Population, gold, food and troops are consecutive words.
        resources = {
            "levy": ((3599, 29990, 49990, 601), (3670, 33199, 49990, 601)),
            "rice": ((3600, 30077, 48999, 600), (3672, 33289, 48999, 600)),
            "food": ((3600, 30000, 49999, 600), (3672, 33212, 49999, 600)),
        }
        initial, final = resources.get(
            name, ((3600, 30000, 50000, 600), (3672, 33212, 50000, 600))
        )
        assert struct.unpack_from("<4H", saved, CITY + 15) == initial, name
        assert struct.unpack_from("<4H", january, CITY + 15) == final, name
        # The high nibble holds the announced duration and the low
        # nibble counts down. Both clear on completion.
        if name in ("near-cap", "idle"):
            assert saved[CITY + 30 : CITY + 33] == bytes([99] * 3)
            expected = (100, 100, 99) if months else (99, 99, 99)
            assert january[CITY + 30 : CITY + 33] == bytes(expected)
        assert saved[TRAINING] == months * 17
        assert january[TRAINING] == (months * 17 - 1 if months > 1 else 0)
        assert saved[officer(104) + 19] == (
            0x50 if months else 0x40 if name in ("levy", "rice") else 0
        )
        assert january[officer(104) + 19] == (0x50 if months > 1 else 0)
        assert saved[officer(26) + 19] == (0x40 if name == "food" else 0)
        assert january[officer(26) + 19] == 0
        return name

    cases = [
        ("control", 0),
        ("levy", 0),
        ("rice", 0),
        ("food", 0),
        ("near-cap", 2),
        ("idle", 0),
    ]
    cases += [(f"training-{m}", m) for m in (1, 2, 11, 12)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        names = list(pool.map(run, cases))
    assert sorted(frames) == sorted(names + [n + "-january" for n in names])
    print(f"Verified {len(names)} Pingyuan saves and January settlements")
