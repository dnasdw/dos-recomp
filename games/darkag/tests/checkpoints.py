"""Construct reproducible story and combat saves, then play them through MAIN."""

import re
import struct

from common import replay
from common.dos import dos_file, word
from common.replay import directory

from . import reference
from .smoke import play, prepare

# random.Random(20261217).sample(pool, 4), first for story, then for fields.
# Keep the draw fixed so that each slot has stable input and expected results.
# Story pool: 17 18 33 3c 42 4b 4c 51. Field pool: 03 04 06 09 0e 0f 10 11.
# Each event begins with E5 02 <flag index> <mask> in DKIBANK.
STORY = (
    (0x18, 0x12, 0x04, False),
    (0x42, 0x1A, 0x04, True),
    (0x33, 0x15, 0x08, False),
    (0x3C, 0x1B, 0x10, False),
)
FIELDS = ((3, 72, 69), (6, 79, 77), (9, 79, 76), (4, 71, 68))
HERO = 0x0A9A


def checkpoint(source, area, x, y, *, flag=0, mask=0, hp=None, party=False):
    slot = bytearray(source)
    # Header, event state at DS:9124, and party location at SS:2a02.
    for offset in (8, 0x37B, 0x2E52):
        struct.pack_into("<H", slot, offset, area)
    slot[0x1C] &= ~8  # Resume on the local field.
    slot[0x2E54:0x2E56] = bytes((x, y))
    slot[0x280 + flag] |= mask
    if hp is not None:
        leader = word(slot, 0x2E60)
        struct.pack_into("<H", slot, 0x650 + leader + 0x1A, hp)
    if party:
        slot[0x2E51] = 4
        for offset in (0x2E62, 0x2E72):
            struct.pack_into("<3H", slot, offset, 0x80, 0x100, 0x180)
    return bytes(slot)


def saves(source):
    for group, active in (("story", True), ("alternate", False)):
        yield group, [
            checkpoint(source, area, 48, 48, flag=flag, mask=mask if active == on else 0)
            for area, flag, mask, on in STORY
        ]
    for group in ("battle", "control"):
        yield group, [
            checkpoint(source, *field, hp=1 if group == "battle" and i == 2 else None)
            for i, field in enumerate(FIELDS)
        ]
    yield "special", [
        checkpoint(source, 0x17, 48, 144, flag=0x11, mask=4),
        checkpoint(source, 0x1D, 46, 47, party=True),
        checkpoint(source, 0x50, 79, 84),
        checkpoint(source, 0x2CB, 60, 24),
    ]


def inputs(group, index):
    actions = [(800, 211, 214 + 16 * index), (2350, 12, 16)]
    keys = []
    if group in ("story", "alternate") or (group == "special" and index in (0, 3)):
        actions += [(t, 28) for t in range(3700, 12700, 350)]
    elif group == "battle" or (group, index) == ("control", 2):
        if index == 0:
            actions += [(5000, 590, 10), (8500, 590, 10)]
        elif index == 1:
            keys = [(4200, 75), (5650, 203)]
        elif index == 2:
            actions += [(6650, 28), (9500, 28)]
        else:
            actions += [(4150, 323, 85, 1), (5150, 323, 85, 0)]
    return actions, keys


# Only bind key visual milestones to pixels. Branches, movement, damage,
# and dialogue order are checked independently below.
FRAMES = {
    ("story", 0): {10600: "7d80b971a49300c64d67debca4d0399ecf36c0443de0d062de745578f37796c0"},
    ("story", 1): {10600: "aa2384e56f9d3dae356290929444f14340a88577c8d08c221ffae95a950cc3a0"},
    ("story", 2): {13400: "23c7ce4419ee22ef5eecdfd6d39167958e03349f5742d42ee489468a0a43de02"},
    ("story", 3): {
        4200: "bcb67e36c25e4cd11af883595ac26ef7502c993c5df97edaf0f245cdd85cfdf1",
        13400: "e2e4ed40c0f7ea2ec859719d5ab9f94be7ae71f5ab4acfbb561317783735cdaf",
    },
    ("battle", 0): {
        5700: "4f19d009b8e75c0087be3759c1f8db0ef742fabe607c1d52069622a466afcd36",
        10200: "458bd804e969992f53ab677c4bd814113ecdd24032d80beadf7d9871099db199",
    },
    ("battle", 1): {5700: "d751b467cb57805cafe50e170b6f86653026aa31020c873e9b947b14227cd769"},
    ("battle", 2): {
        8550: "c7f0f9e44640c725b9ff0015c4e9d03206724fa141f5db06619318edd69cac11",
        12600: "3d4ed987e03a46132829daaa7d94e8dcb5e99165e14ce2bc5a96bd58fb9de9aa",
    },
    ("battle", 3): {27000: "0a4242156de583881f8a46705ac97f4416add973385fd9a5fa23fa94a72e9de3"},
    ("special", 0): {12600: "319d147b60ca598382da1e09794b2412f35a3bac4f595b7287c4b3b541f54376"},
    ("special", 1): {4000: "150f35e53dc17ad7850b235cf1fe87e84799783218ede45d4503a28f3d2fb157"},
    ("special", 2): {8400: "93df6cdf32f6518e480c5516c27884f6e13279aa6020711d219f9e842ba85025"},
    ("special", 3): {
        15000: "c1a4d8b50a1c6f51f3890f86b38e2a07c2d813e7672f3c3956cf4f4673db9290",
        20500: "54341d357ff5d603c65424f940bf31acf2789bdb79b526616e98858edb67b007",
        141000: "d4ace8ad9cc579715d6bb48e7c3e0000b7a7d41c3697dd716d51b30c5d144c33",
    },
}
SCENES = {
    ("story", 0): ([0x18], [1250, 1251, 1252]),
    ("story", 1): ([0x42, 0x1DE, 0x1C1], [548, *range(1405, 1411)]),
    ("story", 2): ([0x33, 0x1B8], list(range(470, 481))),
    ("story", 3): ([0x3C, 0x1B7, 0x3C], list(range(930, 940))),
    ("special", 0): ([0x17, 0x1E7, 0x1E5], [1210, 1211]),
    ("special", 3): ([0x2CB, 0x2CC], [*range(1542, 1550), 1566, 1560, 1561]),
}


def check_field(index, control, hits, trace):
    locations = re.findall(r"^position \d+ (\d+) (\d+)$", trace, re.M)
    _, x, y = FIELDS[index]
    assert locations[0] == (str(x), str(y)) and hits
    if control:
        assert len(locations) == 1
        assert not any(h.target == HERO and h.hp == 0 for h in hits)
        if index == 0:
            assert any(5200 < h.ms < 8500 for h in hits)
        if index == 2:
            assert (hits[0].target, hits[0].hp) == (HERO, 248)
    elif index == 0:
        assert hits[0].ms < 5000 and hits[-1].ms > 8500
        assert not any(5200 < h.ms < 8500 for h in hits)
    elif index == 1:
        assert int(locations[-1][0]) <= x - 10
        assert any(h.source == HERO for h in hits) and any(h.target == HERO for h in hits)
    elif index == 2:
        assert len(hits) == 1 and (hits[0].target, hits[0].hp) == (HERO, 0)
    else:
        assert int(locations[-1][1]) <= y - 8
        assert any(h.source == HERO and h.hp == 0 for h in hits)


def check_slot(uc, bank, group, i, slot, trace):
    maps = [int(x, 16) for x in re.findall(r"^map (\w+)$", trace, re.M)]
    lines = [int(x) for x in re.findall(r"^dialogue (\d+)$", trace, re.M)]
    expected = SCENES.get((group, i), ([word(slot, 8)], []))
    assert (maps, lines) == expected, (group, i, maps, lines)
    conditional = group in ("story", "alternate") or (group, i) == ("special", 0)
    reference.check_event(uc, bank, slot, trace, conditional=conditional)
    hits = reference.check_damage(uc, trace)
    if group in ("battle", "control"):
        check_field(i, group == "control", hits, trace)
    elif (group, i) == ("special", 1):
        assert {HERO + n * 0x60 for n in (1, 2, 3)} <= {h.source for h in hits}
        assert any(h.kind == "special" and h.target == HERO and h.hp == 173 for h in hits)
    elif (group, i) == ("special", 2):
        assert len(hits) >= 100 and len({h.target for h in hits}) >= 8
    elif (group, i) == ("special", 3):
        assert "rb END.ASV" in trace and "overlay 3" in trace and "rb SARA2.G" in trace
    return hits


def check(exe, game, work, image, source):
    root = directory(work, "darkag-checkpoints-")
    bank = dos_file(game, "DKIBANK").read_bytes()
    count = melee = 0
    for group, slots in saves(source):
        run = prepare(game, root, name=group)
        paths = [run / f"DKGD.{i}" for i in range(4)]
        for path, slot in zip(paths, slots, strict=True):
            path.write_bytes(slot)
        for i, slot in enumerate(slots):
            actions, keys = inputs(group, i)
            frames = FRAMES.get((group, i), {})
            until = 13400
            if group in ("battle", "control"):
                until = (12700, 12500, 12600, 27000)[i]
            if frames and max(frames) >= until:
                until = None
            trace = play(exe, run, actions, frames, until, keys=keys)
            assert [p.read_bytes() for p in paths] == slots
            hits = check_slot(reference.machine(image), bank, group, i, slot, trace)
            count += len(hits)
            melee += sum(hit.kind == "melee" for hit in hits)
            evidence = run / f"slot-{i + 1}"
            evidence.mkdir()
            for name in ["trace.txt", "replay.txt", *(f"frame{t}.raw" for t in frames)]:
                (run / name).rename(evidence / name)
        print(f"Verified all four {group} slots in {run}", flush=True)
    print(f"Verified 20 checkpoint replays, {melee} DOS melee rolls and {count} HP results")

    party_menu(exe, game, root, source)
    empty_slots(exe, game, root, source)
    if replay.coverage_dir is not None:
        fields(exe, game, root, source, image, bank)


def empty_slots(exe, game, root, source):
    # Select empty stone and inventory cells, cancel the formation dialog,
    # inspect the load list and save to the second row. The low HP makes
    # accidental use of the party's single medicine visible in the payload.
    slot = checkpoint(source, 5, 48, 48, party=True, hp=15)
    run = prepare(game, root, name="empty-slots")
    first = run / "DKGD.0"
    first.write_bytes(slot)
    clicks = [
        (800, 211, 214), (2400, 16, 48), (3500, 108, 78), (4600, 385, 265),
        (5700, 55, 134), (6800, 385, 265), (7900, 55, 134), (9000, 81, 45),
        (10100, 108, 78), (11200, 80, 148), (11900, 16, 80), (13000, 16, 144),
        (14000, 443, 262), (15100, 81, 45), (16300, 16, 176), (17500, 75, 246),
        (18600, 81, 45), (19700, 16, 176), (20800, 16, 176), (21900, 16, 176),
        (23900, 81, 231), (25000, 128, 248), (26100, 266, 232),
    ]
    frames = {
        11100: "aff7bff8d83c0bd2b919505eda230bed703d0b0bb29a0602f72c940ace3aeb97",
        16000: "47cce18cd7326caf9696d86c2090c7a80d71fdd936fd3154f893f80129634aff",
        19200: "0ce3a7b6bed2cc72d0a63f2c785c6ebfceb0882b1399fc9e317faaf1dca599d3",
        23500: "0416a64d2c9d72c9440d7fc94f08b028c4a6fb361d22d1b4952cb56a4491e528",
        27300: "287fd89f66000ccb8db8f1bf4cebf07680fc9bc5581e1add9b105133f8ef8beb",
    }
    trace = play(exe, run, clicks, frames)
    assert trace.lower().count("rb+ dkgd.0 ") >= 2 and first.read_bytes() == slot
    saved = (run / "DKGD.1").read_bytes()
    assert int.from_bytes(saved[0x32:0x36], "little") == int.from_bytes(slot[0x32:0x36], "little") + 1
    assert saved[0x100:] == slot[0x100:]


def party_menu(exe, game, root, source):
    # Load four members, distribute bonus points, bench the second member
    # and save to the next row. Compare the entire persistent payload.
    slot = checkpoint(source, 5, 48, 48, party=True)
    run = prepare(game, root, name="inventory")
    path = run / "DKGD.0"
    path.write_bytes(slot)
    # Inspect the medicine, select it and switch to the party statistics.
    clicks = [
        (800, 211, 214), (2400, 16, 48), (3450, 60, 118), (4450, 80, 43),
        (5600, 15, 80), (6700, 83, 43), (7900, 16, 80),
    ]
    frames = {
        4110: "d5c5b5179194336a35b25c79f031c80d1aaf21c26ee9e628575e01dc681a446d",
        5150: "5d459af9ab553f3d8933fd5ebe53e0055d729a3c73cf513287630f682422322c",
        6300: "c1129b0caafc80e3967914d65f76d8687b982f81124f046906e98af76233f458",
        8700: "16aeab222aa13c5ad56e958be1baea1be6f569933b2e363f4ec31dc3cca35e01",
    }
    trace = play(exe, run, clicks, frames, 8700)
    assert trace.lower().count("rb+ dkgd.0 ") >= 2 and path.read_bytes() == slot

    manual = [(3300, 331, 150), (4000, 331, 150)]
    for name, clicks, points, increases in (
        ("manual", manual, 3, {0x21E2: 2}),
        ("undo", manual + [(4700, 391, 280)], 5, {}),
        ("auto", [(3300, 326, 280)], 0, {0x6E1: 1, 0x761: 1, 0x7DA: 1, 0x7E0: 1, 0x7E1: 1}),
    ):
        run = prepare(game, root, name=name)
        path = run / "DKGD.0"
        path.write_bytes(slot)
        actions = [(800, 211, 214), (2450, 16, 110)] + clicks + [
            (5500, 451, 280), (7050, 16, 144), (8000, 143, 210), (9000, 521, 262),
            (10800, 16, 176), (11800, 81, 231), (12700, 128, 248), (13700, 266, 232),
        ]
        trace = play(exe, run, actions, {}, 15300)
        assert trace.lower().count("rb+ dkgd.0 ") >= 2 and path.read_bytes() == slot
        saved = (run / "DKGD.1").read_bytes()
        assert (slot[0x14], saved[0x14]) == (5, points)
        expected = bytearray(slot)
        for at, delta in increases.items():
            expected[at] += delta
        expected[0x2E51] = 3
        # The reserve remains in the roster, outside the active formation.
        struct.pack_into("<2H", expected, 0x2E62, 0x100, 0x180)
        struct.pack_into("<3H", expected, 0x2E72, 0x100, 0x180, 0x80)
        assert saved[0x100:] == expected[0x100:], name


def fields(exe, game, root, source, image, bank):
    # Start with all four party members. The event and every damage roll
    # are checked against MAIN, including fights between non-player units.
    cases = {
        16: ([16], 58), 27: ([27], 0), 70: ([70], 0),
        5: ([5], 92), 11: ([11], 37), 21: ([21], 51), 22: ([22], 18),
        51: ([51, 0x1B8, 0x1EE], 0), 55: ([55], 39), 61: ([61, 0x1B5], 18),
        63: ([63, 0x2E8], 0), 69: ([69], 10), 80: ([80], 260),
        0x100: ([0x100, 0x001], 0),
        0x10E: ([0x10E], 53),
        0x10F: ([0x10F], 0),
        0x117: ([0x117], 5),
        0x11E: ([0x11E], 70),
        0x120: ([0x120], 47),
        0x122: ([0x122], 0),
        0x14A: ([0x14A], 0),
        0x1A4: ([0x1A4], 59),
        0x1A9: ([0x1A9, 0x1ED, 0x31], 0),
        0x1B0: ([0x1B0], 0),
        0x1B1: ([0x1B1], 1),
        0x1BA: ([0x1BA, 0x22A], 0),
        0x1BE: ([0x1BE], 8),
        0x1C2: ([0x1C2, 0x1C3], 20),
        0x1C3: ([0x1C3], 34),
        0x1C7: ([0x1C7, 0x1EF, 0x1EC, 0x5A], 0),
        0x1CB: ([0x1CB, 0x5B], 0),
        0x1CC: ([0x1CC, 0x1E], 0),
        0x1E8: ([0x1E8, 0x1E6, 0x1E6], 2),
        0x206: ([0x206], 53),
        0x20F: ([0x20F], 43),
        0x211: ([0x211], 0),
        0x217: ([0x217], 0),
        0x262: ([0x262], 69),
        0x299: ([0x299], 49),
    }
    # Some interiors occupy only part of the map. Use MAIN's entry
    # tile or a point inside the saved bounds for that room.
    entrances = {
        0x10E: (24, 32),
        0x10F: (24, 32),
        0x117: (100, 32),
        0x11E: (80, 80),
        0x120: (100, 32),
        0x122: (20, 144),
        0x14A: (20, 116),
        0x206: (88, 112),
        0x20F: (28, 24),
        0x211: (60, 20),
        0x217: (40, 144),
        0x262: (68, 24),
        0x299: (60, 96),
        0x1BA: (81, 22), 0x1BE: (37, 65), 0x1C2: (97, 97), 0x1C3: (97, 97),
        0x1C7: (97, 97), 0x1CB: (58, 29), 0x1E8: (42, 36),
    }
    keys = [(t, 28) for t in range(3700, 18200, 350)]
    for area, (maps, count) in cases.items():
        run = prepare(game, root, name=f"party-{area}")
        x, y = entrances.get(area, (48, 48))
        slot = checkpoint(source, area, x, y, party=True)
        path = run / "DKGD.0"
        path.write_bytes(slot)
        trace = play(exe, run, [(800, 211, 214), (2350, 12, 16)] + keys, {}, 19000)
        assert path.read_bytes() == slot
        assert [int(x, 16) for x in re.findall(r"^map (\w+)$", trace, re.M)] == maps
        uc = reference.machine(image)
        reference.check_event(uc, bank, slot, trace, conditional=False)
        assert len(reference.check_damage(uc, trace)) == count, area
