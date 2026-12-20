"""Reopen the first slot for each independent toolbar or calendar route."""

import struct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common import replay
from ..generate import package_assets
from .smoke import click, frame, key

# Each click is 90 ticks apart after the cold menu load.
ROUTES = {
    "working": [
        (320, 15), (419, 117), (380, 282), (222, 111), (335, 323), (245, 318), (245, 318),
        (447, 435), (468, 63), (289, 15), (324, 234), (41, 90), (256, 257), (172, 245),
        (252, 173), (255, 16), (246, 155), (320, 265),
    ],
    "bank": [
        (483, 15), (174, 225), (174, 245), (380, 295), (489, 296), (489, 296), (489, 326),
        (209, 160), (380, 295), (489, 296), (489, 326),
    ],
    "limit": [
        (483, 15), (411, 295), (489, 296), (489, 296), (489, 296), (489, 326), (430, 326),
        (410, 296), (441, 296), (489, 296), (489, 296), (489, 326),
    ],
    "report": [
        (515, 15), (498, 116), (498, 136), (498, 154),
    ],
    "ledger": [
        (515, 15), (480, 135), (478, 121), (480, 119), (475, 231), (517, 15), (492, 168),
    ],
    "invest": [
        (515, 15), (493, 172), (442, 207), (180, 419), (342, 418), (555, 421),
    ],
    "rank": [
        (547, 15), (440, 117), (440, 138),
    ],
    "permits": [
        (450, 15), (336, 155), (399, 373), (343, 173), (399, 373), (303, 175), (399, 373),
        (399, 442), (515, 15), (487, 153),
    ],
    "route": [
        (417, 15), (536, 396), (336, 155), (302, 174), (399, 372),
    ],
    "goods2": [
        (386, 15), (213, 364), (150, 386), (342, 156), (342, 175), (339, 363), (568, 444),
        (372, 391), (338, 187), (579, 379),
    ],
    "inspect": [
        (289, 15), (324, 234), (41, 90), (256, 257), (172, 245), (252, 173), (374, 92),
        (171, 245), (179, 246),
    ],
    "town": [
        (289, 15), (324, 234), (275, 90), (451, 454), (436, 453), (440, 452), (23, 451),
        (146, 259), (146, 259, 2), (410, 90), (410, 90), (437, 91),
    ],
    "trade": [
        (320, 15), (418, 153), (381, 282), (206, 124), (336, 323), (245, 318), (446, 432),
    ],
    "supply": [
        (320, 15), (419, 117), (380, 282), (222, 111), (335, 323), (245, 318), (245, 318),
        (447, 435), (468, 63), (289, 15), (324, 234), (41, 90), (256, 257), (172, 245),
        (252, 173), (452, 454), (120, 108), (222, 143), (209, 197),
    ],
    "research2": [
        (289, 15), (324, 234), (160, 91), (253, 220), (172, 245), (250, 171), (176, 245),
        (353, 16), (285, 127), (335, 144), (231, 182), (236, 205), (275, 252),
    ],
    "exchange": [
        (289, 15), (324, 234), (81, 92), (255, 250), (172, 245), (246, 172), (178, 246),
    ],
    "buyback": [
        (289, 15), (324, 234), (41, 90), (256, 257), (172, 245), (252, 173), (235, 91),
        (174, 245),
    ],
    "about": [
        (615, 15), (310, 310), (255, 15), (245, 173), (245, 173), (245, 190), (245, 190),
        (245, 117),
    ],
    "map": [
        (289, 15), (337, 163), (386, 161), (434, 161), (483, 161), (339, 247),
    ],
    "account": [
        (483, 15), (490, 118), (490, 136), (490, 153),
    ],
    "buy": [
        (289, 15), (324, 234), (197, 91), (331, 238),
    ],
    "diagram": [
        (320, 15), (419, 117), (313, 165), (380, 282), (145, 288), (192, 285), (301, 287),
        (200, 158), (335, 323), (247, 319), (447, 436),
    ],
    "network": [
        (289, 15), (324, 234), (118, 91), (265, 253), (172, 245), (246, 172), (178, 246),
        (352, 15), (417, 15), (540, 392), (336, 155), (302, 174),
    ],
    "app": [
        (450, 15), (337, 154), (399, 372), (400, 445), (415, 15), (536, 449), (337, 154),
        (399, 374), (530, 391), (337, 154), (302, 176), (399, 374),
    ],
    "equipmentlist": [
        (320, 15), (418, 117), (380, 282), (143, 287), (40, 263), (210, 113), (334, 320),
        (244, 318), (244, 318), (325, 282), (334, 320), (245, 318), (410, 283),
    ],
    "research3": [
        (289, 15), (324, 234), (160, 91), (253, 220), (172, 245), (250, 171), (176, 245),
        (353, 16), (285, 127), (334, 144), (231, 182), (247, 243), (240, 295), (218, 263),
        (332, 187), (332, 187),
    ],
    "ownedRefresh": [
        (289, 15), (324, 234), (452, 454), (120, 108), (570, 318), (245, 318), (244, 316),
        (244, 318), (448, 434),
    ],
    "ownedInfo": [
        (289, 15), (324, 234), (452, 454), (120, 108), (120, 105),
    ],
    "ownedRemove": [
        (289, 15), (324, 234), (452, 454), (120, 108), (492, 318), (242, 171), (242, 189),
    ],
    "ownedSell": [
        (289, 15), (324, 234), (236, 90), (174, 245), (245, 135), (197, 89), (168, 242),
        (245, 135), (245, 173),
    ],
    "ownedSmaller": [
        (289, 15), (324, 234), (452, 454), (120, 108), (570, 318), (199, 318), (445, 434),
        (239, 152),
    ],
    "threshold": [
        (289, 15), (324, 234), (41, 90), (256, 257), (172, 245), (252, 173),
    ],
    "loanclock": [
        (483, 15), (380, 296), (490, 296), (490, 296), (490, 326), (526, 124),
    ],
    "labtime": [
        (289, 15), (324, 234), (160, 91), (253, 220), (172, 245), (250, 171), (176, 245),
        (353, 16), (285, 127), (335, 144), (231, 182), (236, 205), (275, 252), (230, 241),
        (331, 185), (331, 185), (331, 185),
    ],
    "demolish": [
        (289, 15), (324, 234), (160, 91), (253, 220), (172, 245), (250, 171), (176, 245),
        (353, 16), (353, 15), (479, 56), (160, 244), (244, 172), (246, 128),
    ],
    "transport": [
        (386, 15), (576, 452), (210, 376), (100, 382), (245, 378), (390, 380), (580, 388),
    ],
    "tech": [
        (320, 15), (416, 137), (380, 282), (225, 127), (335, 323), (245, 318), (445, 434),
    ],
    "convey": [
        (289, 15), (324, 234), (118, 91), (265, 253), (172, 245), (246, 172), (161, 219),
        (452, 453), (299, 276),
    ],
    "factory": [
        (289, 15), (324, 234), (41, 90), (180, 247), (260, 403), (450, 452),
    ],
    "goods": [
        (386, 15), (90, 386), (340, 156), (330, 360), (200, 384), (91, 361), (577, 449),
        (577, 449), (577, 415), (586, 375),
    ],
    "network2": [
        (417, 15), (536, 447), (336, 155), (399, 372), (303, 174), (399, 372), (532, 390),
        (336, 155), (303, 174), (399, 372), (399, 442),
    ],
    "ownedEdit": [
        (289, 15), (324, 234), (452, 454), (120, 108), (570, 318), (245, 318), (445, 434),
        (239, 152), (239, 172), (239, 135),
    ],
    "business2": [
        (289, 15), (324, 234), (41, 90), (256, 257), (172, 245), (252, 173), (452, 454),
        (309, 241), (264, 220), (172, 245),
    ],
    "factoryView": [
        (320, 15), (419, 117), (380, 282), (44, 261), (200, 265), (330, 324), (247, 319),
        (247, 319), (247, 319), (247, 319), (247, 319), (247, 319), (247, 319), (197, 316),
        (448, 434),
    ],
    "repay": [
        (483, 15), (380, 296), (490, 296), (490, 296), (490, 326), (211, 160), (216, 226),
        (491, 325),
    ],
}

# INTRO leaves the mouse polling loop at a different phase. Allow the
# toolbar to settle before the first click. Repeating the same clicks
# at different phases also selects different research options and machines.
FIRST_CLICK = {
    "ownedInfo": 838, "ownedRefresh": 838, "ownedRemove": 838,
    "ownedSmaller": 838, "ownedEdit": 838, "invest": 838, "network": 842,
    "researchTransport": 840, "researchBudget": 854, "factorySmall": 838, "supplyList": 842,
}
ROUTES.update({
    "researchTransport": ROUTES["research3"], "researchBudget": ROUTES["research3"],
    "factorySmall": ROUTES["factoryView"], "supplyList": ROUTES["supply"],
    # Choose the active loan instead of the empty row, then pay it off.
    "repayFirst": ROUTES["repay"][:6] + [(216, 171), (490, 266), (491, 325)],
})

# PLAYER.1 stores the calendar, capital magnitude and consecutive
# deficit months separately. The site and empty factory cost 673,632.
STATES = {
    "wealth": (7002, 3_000_000_001), "wealthlow": (7002, 3_000_000_000),
    "future": (6754, 2030), "news": (6754, 2034),
    "loanYear": (6758, 12), "roll": (6758, 12), "loanclock": (6758, 12),
    "zero": (7002, 0), "below": (7002, 673631), "threshold": (7002, 673632),
    "above": (7002, 673633), "debt": (7230, 12), "late": (7230, 13), "debtor": (7230, 13),
}
EXITS = {"winexit": (4780, 4797), "debtor": (4380, 4403)}


def remove_rival_centers(run, keep):
    npcs = bytearray((run / "npcs.1").read_bytes())
    maps = bytearray((run / "maps.1").read_bytes())
    for company in range(3):
        base = company * 292
        first = 0x3260 + 0x1009 * company
        for city in range(60):
            index = base + 128 + city
            if not npcs[index] or (keep and not city):
                continue
            # Each center occupies nine tiles on a 40 by 40 city map.
            offset = 3216 * city + 16
            tiles = struct.unpack_from("<1600H", maps, offset)
            site = [i for i, tile in enumerate(tiles) if first <= tile < first + 9]
            if sorted(tiles[i] for i in site) != list(range(first, first + 9)):
                raise AssertionError("Unexpected research site")
            for i in site:
                struct.pack_into("<H", maps, offset + 2 * i, 14)
            npcs[index] = 0
        struct.pack_into("<H", npcs, base + 252, sum(npcs[base + 128:base + 188]))
    remaining = sum(struct.unpack_from("<H", npcs, k * 292 + 252)[0] for k in range(3))
    if remaining != int(keep):
        raise AssertionError("Rival center count")
    (run / "npcs.1").write_bytes(npcs)
    (run / "maps.1").write_bytes(maps)


def prepare(run, name):
    if name.startswith("npc"):
        # Hold the date constant and vary all three rivals' cash reserves.
        rivals = run / "npcs.1"
        data = bytearray(rivals.read_bytes())
        for company in range(3):
            struct.pack_into("<I", data, company * 292 + 4, int(name[3:]))
        rivals.write_bytes(data)
        name = "news"
    pos, value = STATES[name]
    player = run / "player.1"
    data = bytearray(player.read_bytes())
    struct.pack_into("<I", data, pos, value)
    player.write_bytes(data)
    year, month = struct.unpack_from("<II", data, 6754)
    cash, = struct.unpack_from("<I", data, 7002)
    sign = "-" if pos == 7230 else "$"
    index = run / "SAVE.LOG"
    label = f"{year:04d}/{month:02d} {sign}{cash}".encode("ascii") + b"\0"
    index.write_bytes(label + index.read_bytes()[len(label):])


def actions(name):
    if name in ("ownedYear", "labYear", "loanYear"):
        name = {"ownedYear": "ownedtime", "labYear": "labtime", "loanYear": "loanclock"}[name]
    if name in ("below", "above"):
        name = "threshold"
    if name == "news":
        return {830: key(830, 25), **{t: click(t, 355, 247) for t in range(1430, 5671, 530)}}
    events = {}
    if name not in ROUTES and name not in STATES and not name.startswith("npc") and name not in (
        "rival", "victory", "winexit", "ownedtime", "throughJune",
    ):
        raise ValueError(f"Unknown route {name}")
    for i, point in enumerate(ROUTES.get(name, ())):
        t = FIRST_CLICK.get(name, 830) + i * 90
        events[t] = click(t, *point)
    if not events or name in ("labtime", "loanclock"):
        t = {"labtime": 2410, "loanclock": 1420}.get(name, 830)
        events[t] = key(t, 25)  # P resumes the simulation.
    if name == "zero":
        # Save after the balance first turns negative. The game's
        # unsigned magnitude is still zero when it applies the sign.
        events[5440] = click(5440, 255, 15)
        events[5500] = click(5500, 246, 155)
        events[5580] = click(5580, 315, 265)
    if name in EXITS:
        t, _ = EXITS[name]
        events[t] = key(t, 28)
    return events


def check(exe, game, work, saved, load_events):
    checks = {}
    for line in Path(__file__).with_name("checkpoints.txt").read_text("ascii").splitlines():
        name, tick, digest = line.split()
        checks.setdefault(name, {})[int(tick)] = digest

    equipped = {}

    def play(name):
        run = replay.directory(work, f"{name}-")
        package_assets(game, run)
        source = equipped if name.startswith("owned") else saved
        for path, data in source.items():
            (run / path).write_bytes(data)
        if name in STATES or name.startswith("npc"):
            prepare(run, name)
        if name in ("rival", "victory", "winexit"):
            remove_rival_centers(run, keep=name == "rival")
        events = actions(name)
        for tick in checks[name]:
            events[tick] = f"{tick} f\n"
        end = max(events) + (100 if name in EXITS else 12)
        script = load_events + "".join(events[t] for t in sorted(events)) + f"{end} q\n"
        trace = replay.replay(exe, run, script, timeout=300 if end > 20000 else 90)
        expected = EXITS[name][1] if name in EXITS else end
        if f"exit 0 tick {expected}" not in trace:
            raise AssertionError(f"{name}: {trace}")
        for tick, digest in checks[name].items():
            frame(run, tick, digest)
        if name == "zero":
            if not (run / "SAVE.LOG").read_bytes()[20:40].startswith(b"1998/03 -0\0"):
                raise AssertionError("Negative balance in slot two")
        if name == "working":
            capital, = struct.unpack_from("<I", (run / "player.2").read_bytes(), 7002)
            if capital != 79_287_968:
                raise AssertionError(f"Equipped factory cost: {capital}")

            # Feed the actual second slot, including the installed machines,
            # to the same first-slot load route in a fresh directory.
            for path in saved:
                if path == "SAVE.LOG":
                    index = (run / path).read_bytes()
                    equipped[path] = index[20:40] + saved[path][20:]
                else:
                    equipped[path] = (run / path).with_suffix(".2").read_bytes()

    play("working")
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(play, (name for name in checks if name != "working")))
    print(f"Verified {len(checks)} cold loads and {sum(map(len, checks.values()))} frames")
