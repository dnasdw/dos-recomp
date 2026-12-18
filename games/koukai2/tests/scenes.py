"""Build playable ten-slot samples and exercise them through the native load menu."""

import struct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common.replay import directory

from . import smoke

# MAIN 14EA:6F71 writes the index and 14EA:6FC1 writes the data segment and map.
SAVE = "KOUKAI2.DAT"
INDEX = 1 + 10 * 15
SLOT = 0x8A18 - 0xCA4 + 0x300
FLEET = 0x2E76
SHIP = FLEET + 43
CAPTAINS = [(90, 262), (136, 364), (218, 135), (312, 163), (360, 343), (549, 236)]
SAVE_FIRST = [(33000, 630, 390), (35000, 578, 413), (37000, 570, 334), (39000, 28), (41000, 28)]


def field(address):
    return INDEX + address - 0xCA4


def start_captain(exe, game, root, captain):
    run = smoke.prepare(game, root)
    actions = [
        (13000, 80),
        (13600, 28),
        (16600, *CAPTAINS[captain]),
        (18500, 28),
        (21000, 31, 63),
        (23000, 28),
    ]
    smoke.play(exe, run, smoke.BOOT + actions + SAVE_FIRST, {}, 43000)
    data = (run / SAVE).read_bytes()
    assert len(data) == INDEX + 10 * SLOT and data[field(0x12B5)] == captain
    return data


def town(base, port, x, y, chapter=255, step=0, cash=0):
    data = bytearray(base)
    data[field(0xCAE)] = port
    left, top = min(72, max(0, x - 12)), min(72, max(0, y - 14))
    struct.pack_into("<4H", data, field(0xCB4), left, top, x - left, y - top)
    struct.pack_into("BB", data, field(0xCD4), chapter, step)
    struct.pack_into("<I", data, field(0x12AE), cash)
    return data


def stories(captains):
    # Fixed draws from SNR1..6, seed 15220517. Each pair covers separate chapter
    # ranges. Positions are the walkable tiles immediately south of the entrances.
    joao, catalina, otto, ernst, pietro, ali = captains
    seville = town(catalina, 1, 17, 58, 0, 0)
    # A pedestrian otherwise intercepts the first step into the tavern.
    struct.pack_into("BB", seville, field(0xCBF), 24, 60)
    return [
        ("lisbon-news", town(joao, 0, 54, 35, 2, 1)),
        ("lisbon-visitor", town(joao, 0, 54, 35, 5, 3)),
        ("seville-tavern", seville),
        ("seville-inn", town(catalina, 1, 27, 58, 7, 1)),
        ("london-harbour", town(otto, 29, 58, 63, 2, 1)),
        ("london-palace", town(otto, 29, 32, 17, 5, 2)),
        ("amsterdam-1", town(ernst, 33, 63, 44, 1, 0)),
        ("amsterdam-2", town(ernst, 33, 63, 44, 2, 0)),
        ("cartagena", town(pietro, 43, 82, 50, 1, 0, 20000)),
        ("aden", town(pietro, 72, 54, 44, 2, 1, 20000)),
        ("istanbul-news", town(ali, 2, 60, 59, 0, 1)),
        ("istanbul-family", town(ali, 2, 60, 59, 5, 0)),
    ]


def equip(data):
    # Borrow an existing ship record from the first NPC fleet in this fresh save.
    src = field(SHIP + 133)
    data[field(SHIP) : field(SHIP) + 9] = data[src : src + 9]
    return data


def ocean(base, x=107, enemy=False, slow=False):
    data = equip(bytearray(base))
    data[field(0xCAE)] = 255
    struct.pack_into("<HH", data, field(FLEET), x, 347)
    if enemy:
        other = field(FLEET + 6 * 133)
        struct.pack_into("<HH", data, other, x + 1, 347)
        if slow:
            # Give a human player more time to open the command menu in A1.
            for i in range(6):
                data[other + 43 + 9 * i + 5] = 1
    return data


def packs(base, captains):
    def lisbon(x, y):
        return equip(town(captains[0], 0, x, y, cash=25000))

    events = stories(captains)
    night = lisbon(31, 60)
    night[field(0xCAD)] = 66  # 22:00
    return {
        "A": [
            ("battle", ocean(base, enemy=True, slow=True)),
            ("sailing", ocean(base)),
            ("landing", ocean(base, 120)),
            ("roundtrip", lisbon(54, 68)),
            *events[::2],
        ],
        "B": [
            *events[1::2],
            ("market", lisbon(41, 60)),
            ("shipyard", lisbon(79, 65)),
            ("bank", lisbon(31, 60)),
            ("church", lisbon(12, 63)),
        ],
        "C": [
            ("tavern", lisbon(54, 35)),
            ("inn", lisbon(36, 47)),
            ("palace", lisbon(48, 8)),
            ("guild", lisbon(38, 36)),
            ("house", lisbon(69, 50)),
            ("shop", lisbon(14, 48)),
            ("counterattack", ocean(base, enemy=True)),
            ("offshore", ocean(base, 119)),
            ("closed", night),
            ("no-enemy", ocean(base)),
        ],
    }


def combine(cases):
    assert len(cases) == 10
    result = bytearray(INDEX + 10 * SLOT)
    for i, (_, data) in enumerate(cases):
        head = 1 + 15 * i
        body = INDEX + SLOT * i
        result[head : head + 15] = data[1:16]
        result[head + 12] = data[field(0xCAE)]
        result[body : body + SLOT] = data[INDEX : INDEX + SLOT]
    return result


ENTER = [(26000, 72), (29000, 28), (31900, 28), (35000, 28)]
COMMAND = [(23000, 630, 300), (24000, 577, 335)]
ENGAGE = COMMAND + [(t, 28) for t in (26000, 30000, 32100, 34400, 37000, 40000)]
LAND = [(23000, 630, 390), (24200, 575, 359), (27000, 28)]
BUY_SHIP = ENTER + [(t, 28) for t in (40000, 42700, 45700, 48000, 51000)]


def choose(row):
    # Walk in, move down from the default option, then advance the dialogue.
    return ENTER + [(38400 + i * 650, 80) for i in range(row)] + [
        (42000 + i * 2700, 28) for i in range(8)
    ]


# At sea, compare commands before the adjacent fleet leaves range.
SEA_COMMANDS = {
    "chart": (120, 279),
    "ship-status": (120, 135),
    "navigator": (120, 159),
    "assets": (120, 183),
    "crew": (225, 247),
    "stations": (225, 271),
    "captain": (225, 295),
    "cargo": (225, 319),
    "formation": (300, 359),
    "rations": (300, 383),
    "parley": (300, 311),
    "preferences": (390, 407),
    "auto-sail": (390, 287),
    "sail": (390, 311),
}


ROUTES = {
    **{
        name: [(23000, 630, tab), (24200, 575, row)]
        + [(27000 + i * 2300, 28) for i in range(11)]
        for name, (tab, row) in SEA_COMMANDS.items()
    },
    "voyage": choose(1),
    "guild-info": choose(3),
    "inn-hire": choose(3),
    "dismiss": choose(1),
    "barmaid": choose(4),
    "talk": choose(3),
    "shop-buy": choose(3),
    "loan": choose(2),
    "drink": choose(2),
    "battle": ENGAGE + [(43000, 576, 312), (45000, 335, 215), (47600, 28)],
    "counterattack": ENGAGE + [(43000, 576, 312), (45000, 335, 181), (47600, 28)],
    "move": ENGAGE + [(43000, 28), (45000, 207, 211), (48000, 1), (50500, 28)],
    "ship-info": ENGAGE + [(43000, 576, 325), (45500, 334, 184)] + [
        (t, 28) for t in (48500, 51700, 55000, 57900)
    ],
    "stop": ENGAGE + [(43000, 576, 375), (45500, 210, 246)] + [
        (t, 28) for t in (48500, 51700, 55000, 57900)
    ],
    "deposit": ENTER + [(40000, 28), (43700, 527, 397), (46400, 527, 397), (49000, 28)],
    "lodging": ENTER + [(40000 + i * 2900, 28) for i in range(5)],
    "quote": ENTER + [(40000 + i * 2900, 28) for i in range(5)],
    "no-enemy": COMMAND,
    "sailing": [(23000, 593, 373)],
    "landing": LAND + [(31500, 28), (35000, 555, 384), (38000, 28), (42000, 555, 402)],
    "offshore": LAND,
    "roundtrip": ENTER + [(40200, 630, 390), (42000, 575, 335), (44900, 28)],
    "market": ENTER + [(40000, 28), (43300, 28)],
    "short-funds": BUY_SHIP,
    "exact-funds": BUY_SHIP + [(54000, 45, 85)],  # Switch the name editor to Latin letters.
}


def load_slot(index):
    select = (15000, 300, 144 + index * 16) if index else (15000, 28)
    return smoke.BOOT + [(13000, 28), select, (17000, 28)]


def progression(exe, game, root, seville):
    # Only the game can update this copy. Finish the dialogue, exit the inn,
    # save through the UI and verify that the next substage survives restart.
    run = smoke.prepare(game, root)
    path = run / SAVE
    path.write_bytes(seville)
    advance = [(t, 28) for t in range(38000, 57200, 2400)] + [(58000, 1), (62000, 1)]
    save = [(t + 33000, *args) for t, *args in SAVE_FIRST]
    trace = smoke.play(exe, run, load_slot(0) + ENTER + advance + save, {}, 76500)
    saved = path.read_bytes()
    stage = field(0xCD4)
    assert seville[stage : stage + 2] == b"\x07\x01"
    assert "rb+ KOUKAI2.DAT" in trace and saved[stage : stage + 2] == b"\x07\x02"
    for file in ("replay.txt", "trace.txt"):
        (run / file).rename(run / ("advance-" + file))
    return run, saved


def check(exe, game, work, base):
    root = directory(work, "scenes-")
    with ThreadPoolExecutor(max_workers=3) as pool:
        captains = list(pool.map(lambda i: start_captain(exe, game, root, i), range(6)))
    groups = packs(base, captains)
    expected = {}
    for line in Path(__file__).with_suffix(".sha256").read_text().splitlines():
        digest, name, time = line.split()
        expected.setdefault(name, {})[int(time)] = digest

    def play(run, name, index, original):
        frames = expected.pop(name)
        actions = load_slot(index) + ROUTES.get(name, ENTER)
        smoke.play(exe, run, actions, frames, max(frames) + 100)
        assert (run / SAVE).read_bytes() == original
        evidence = run / name
        evidence.mkdir()
        for file in ["replay.txt", "trace.txt", *(f"frame{t}.raw" for t in frames)]:
            (run / file).rename(evidence / file)

    def play_pack(group):
        cases = groups[group]
        run = root / group
        run.mkdir()
        smoke.copy_resources(game, run)
        original = combine(cases)
        (run / SAVE).write_bytes(original)
        for index, (name, _) in enumerate(cases):
            play(run, name, index, original)
        # Reuse the original slots. Each extra route starts a new process.
        extra = {
            "battle": ("move", "ship-info", "stop", *SEA_COMMANDS),
            "roundtrip": ("voyage",),
            "guild": ("guild-info",),
            "tavern": ("dismiss", "drink", "talk", "barmaid"),
            "shop": ("shop-buy",),
            "bank": ("deposit", "loan"),
            "market": ("quote",),
            "inn": ("lodging", "inn-hire"),
        }
        for index, (scene, _) in enumerate(cases):
            for route in extra.get(scene, ()):
                play(run, route, index, original)
        if group == "B":
            # Repeat the Lisbon shipyard visit with one coin below the
            # quoted price and the exact amount. Keep the original pack.
            for name, cash in (("short-funds", 959), ("exact-funds", 960)):
                run = smoke.prepare(game, root)
                slot = bytearray(original)
                index = 7
                assert cases[index][0] == "shipyard"
                struct.pack_into("<I", slot, field(0x12AE) + index * SLOT, cash)
                (run / SAVE).write_bytes(slot)
                play(run, name, index, slot)
    # Each pack uses a private directory. Keep its repeated cold starts serial.
    with ThreadPoolExecutor(max_workers=len(groups)) as pool:
        list(pool.map(play_pack, groups))
    run, saved = progression(exe, game, root, dict(groups["B"])["seville-inn"])
    play(run, "seville-reload", 0, saved)
    assert not expected, expected.keys()
    print(f"Verified 30 save slots, battle movement and persistent Seville progress in {root}")
    return root, captains
