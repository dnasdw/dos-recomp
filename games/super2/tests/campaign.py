"""Palace, town and later campaign saves loaded through slot ten."""

import hashlib
from pathlib import Path
from struct import pack_into, unpack_from

from common import replay as runs

from .controls import BATTLE, SWORD, SYSTEM, USE_ITEM, auto_turn
from .smoke import BOOT, TITLE, click, frame, key

UNIT = 0x127
FIRST = 190
TEAM = 503  # Second roster offset before counting the first team's units.
TOWN_GOLD = FIRST + 2 * UNIT


def down(data, unit):
    data[unit + 33] = 1
    data[unit + 51] |= 0x20
    pack_into("<H", data, unit + 273, 0)


def town(data, current, following, gold):
    """Keep the two playable leaders and both inventory trailers."""
    assert (len(data), data[186], data[6403]) == (11755, 20, 17)
    data[:60] = bytes(60)
    data[89] = 1
    data[93] = data[109] = current
    data[101] = following
    data[186] = 2
    data[6403] = 0
    del data[-20:]  # No active battlefield event list in town.
    del data[6407 : 6407 + 17 * UNIT]
    del data[TOWN_GOLD : FIRST + 20 * UNIT]
    pack_into("<I", data, TOWN_GOLD, gold)
    assert len(data) == 1410


def clicks(t, *points):
    return "".join(click(t + 450 * i, *point) for i, point in enumerate(points))


def advance(start, stop, step=140):
    return "".join(key(t) for t in range(start, stop, step))


# Stage numbers refer to the unmodified SUPER2.BIN directory.
ROUTES = {
    "north": (2, None),
    "farm": (36, 80),
    "guard": (69, 72),
    "duel": (69, 80),
    "immortal": (71, None),
    "route_north": (78, 72),
    "route_east": (78, 80),
    "chamber": (99, None),
}
# The next process loads an auto-save made by the preceding replay.
PARENTS = {
    "north_attack": "north",
    "take_weapons": "north",
    "take_pass": "north",
    "farm_victory": "farm",
    "duel_victory": "duel",
    "duel_loss": "duel",
    "immortal_loss": "immortal",
    "immortal_victory": "immortal",
    "north_auto": "north",
    "farm_auto": "farm",
}
ENEMIES = {"north": 7, "guard": 7, "duel": 1, "immortal": 1, "farm": 15}
ENDING = {"chamber": 14106, "duel_victory": 8216, "immortal_victory": 8216}

# Each pair shares the input sequence and varies just one stat.
CLOTH = [(180, 95), (320, 215), (222, 330), (366, 306), (396, 247)]
REVIVE = [(495, 330), (320, 210), (298, 267), (401, 235)]
PROMOTE = [(495, 330), (520, 170), (290, 270)]
TOWN = {
    "cloth59": (59, CLOTH),
    "cloth60": (60, CLOTH),
    "revive53": (53, REVIVE),
    "revive54": (54, REVIVE),
    "herbs": (
        25000,
        [
            (180, 95),
            (490, 130),
            (222, 330),
            (470, 428),
            (470, 428),
            (509, 428),
            (394, 248),
        ],
    ),
    "pool": (
        25000,
        [(180, 95), (170, 155), (222, 330), (350, 270), (395, 249), (395, 249)],
    ),
    "sell": (
        10000,
        [(180, 95), (407, 360), (218, 322), (465, 428), (509, 426), (388, 244)],
    ),
    "donate": (
        25000,
        [(495, 330), (112, 185), (383, 297), (382, 297), (420, 165), (160, 243)],
    ),
    "unequip": (25000, [(505, 100), (95, 310), (300, 275), (156, 310), (400, 350)]),
    "map": (
        25000,
        [(505, 100), (155, 85), (270, 206), (310, 335), (390, 315), (310, 220)],
    ),
    "party_list": (10000, [(505, 100), (487, 260), (315, 108), (382, 300)]),
    "innkeeper": (10000, [(505, 100), (374, 370), (300, 145), (420, 248)]),
    "level9": (10000, PROMOTE),
    "short_exp": (10000, PROMOTE),
    "caster": (10000, PROMOTE + [(100, 150), (113, 430), (395, 245)]),
    "fighter": (10000, PROMOTE + [(232, 150), (113, 430), (395, 245)]),
}

# School, learned spell mask, icon index and target in the original spell picker.
SPELLS = {
    "radiance": (9, 80, 0, 319, 214),
    "armor": (1, 10, 0, 319, 251),
    "earth": (1, 200, 2, 318, 208),
    "beam": (2, 116, 0, 320, 208),
    "dark": (5, 200, 0, 319, 212),
    "poison": (5, 200, 1, 320, 212),
    "heal": (6, 200, 0, 319, 254),
    "water_elemental": (7, 200, 0, 320, 280),
    "earth_elemental": (7, 1, 0, 320, 285),
    "insects": (8, 2, 0, 320, 205),
    "illusion": (9, 2, 0, 320, 205),
    "storm": (3, 160, 0, 320, 228),
    "ice": (4, 116, 0, 320, 220),
    "curse": (8, 80, 0, 321, 220),
}
# Select one learned spell by its one-based position in its school.
EFFECTS = {
    "teleport": (1, 6, 257, 270),
    "teleport_self": (1, 6, 320, 270),
    "invisibility": (1, 5, 320, 270),
    "petrify": (1, 7, 351, 280),
    "strength": (2, 2, 320, 270),
    "weaken": (2, 4, 258, 270),
    "glare": (2, 6, 258, 270),
    "vapor": (2, 7, 258, 270),
    "focus": (3, 2, 320, 270),
    "cloud": (3, 7, 320, 270),
    "technique": (4, 2, 320, 270),
    "freeze": (4, 4, 258, 270),
    "brittle": (4, 7, 258, 270),
    "decay": (5, 2, 258, 270),
    "silence": (5, 5, 258, 270),
    "dark_prayer": (5, 6, 258, 270),
    "drain": (5, 8, 258, 270),
    "sight": (6, 7, 258, 270),
    "puppet": (8, 6, 258, 270),
    "barrier": (9, 8, 258, 270),
}
SPELLS.update(
    {
        name: (school, 1 << (number - 1), 0, x, y)
        for name, (school, number, x, y) in EFFECTS.items()
    }
)
HOTKEYS = {"f2": 60, "f3": 61, "f5": 63, "f6": 64, "f7": 65}
PARENTS.update(dict.fromkeys(SPELLS, "caster"))


# Select a deployment slot, preview the map or place the swordsman manually.
DEPLOY = {
    "gear": [(76, 25), (191, 131), (354, 242), (473, 250), (120, 210)],
    "preview": [(544, 452), (380, 227), (485, 130), (248, 99), (340, 222, 2)],
    "solo": [(315, 452), (320, 235), (350, 210), (380, 240), (200, 120)],
    "cancel": [(200, 130), (200, 130), (318, 452), (380, 233), (340, 220)],
    "place": [(200, 130), (200, 130), (318, 452), (379, 404), (318, 452)],
}
ARROWS = [71, 72, 73, 75, 77, 79, 80, 81]
DIRECTIONS = {
    "arrows": ARROWS * 5,
    "march": [75] * 10 + [80] * 12 + [77] * 10 + [72] * 8,
}
SWORDS = {f"sword{i}": i for i in (1, 3, 5, 6, 7, 8)}


# Original item IDs and (unit offset, expected value) after using one and saving.
INVENTORY = FIRST + 20 * UNIT + 14
ITEMS = {
    "item215": (215, [[275, 10]]),
    "item219": (219, [[273, 80], [275, 10], [277, 9]]),
    "item220": (220, [[273, 1]]),
    "item221": (221, [[273, 1]]),
    "item222": (222, [[273, 1]]),
    "item223": (223, [[273, 1]]),
    "item224": (224, [[222, 500]]),
    # The DOS damage handler tests for zero, including on self-targets.
    "item226": (226, [[273, -19]]),
    "leech19": (226, [[273, -1]]),
    "leech20": (226, None),
    "leech21": (226, [[273, 1]]),
    "item227": (227, [[56, 1], [289, 75]]),
    "item228": (228, [[176, 55]]),
    "item229": (229, [[178, 34]]),
    "item230": (230, [[174, 23]]),
    "item231": (231, [[170, 14]]),
    "item232": (232, [[182, 22]]),
    "item233": (233, [[180, 12]]),
    "item234": (234, [[164, 92], [273, 13]]),
    "item235": (235, [[166, 18], [275, 9]]),
    "item236": (236, [[172, 62]]),
    "item237": (237, [[60, 128], [130, 3]]),
    "item238": (238, [[48, 1]]),
    "item239": (239, None),
    "item240": (240, None),
    "item243": (243, None),
    "item244": (244, [[273, 1]]),
    "item249": (249, [[277, 9]]),
    "item252": (252, [[164, 180], [166, 50], [168, 49], [273, 101]]),
}
LEECH_HP = {"leech19": 19, "leech20": 20, "leech21": 21}
BUFFS = ("buff_leader", "buff_enemies", "buff_allies")
PARENTS.update(dict.fromkeys(BUFFS, "item227"))

ROSTER = {
    "roster_keys": [80, 80, 77, 75, 81, 73, 72, 28, 1, 1],
    "roster_page": [81, 81, 81, 81, 80, 72, 73, 71, 79, 28, 1],
}
INSPECT = {
    "roster_enemy": [
        (623, 462),
        (625, 345),
        (625, 14),
        (282, 186),
        (574, 86),
        (255, 298),
        (310, 221, 2),
    ],
    "roster_ally": [
        (283, 42),
        (483, 162),
        (102, 197),
        (292, 226, 2),
        (548, 56),
        (562, 170),
    ],
}
EQUIPMENT = {
    "sword_swap": [
        (125, 272),
        (310, 326),
        (334, 315),
        (371, 293),
        (122, 328),
        (336, 332),
        (360, 245),
    ],
    "armor_swap": [
        (31, 370),
        (115, 314),
        (375, 316),
        (344, 405),
        (303, 326),
        (360, 246),
        (240, 226),
    ],
}


def prepare(name, original, parent):
    a = bytearray(original)
    if name in BUFFS:
        # Copy the active stimulant effect and duration from the game's own save.
        saved = (parent / "SAVE/UJ01.SAV").read_bytes()
        enemies = TEAM + a[186] * UNIT
        start, count = {
            "buff_leader": (FIRST, 1),
            "buff_allies": (FIRST, a[186]),
            "buff_enemies": (enemies + 4, a[enemies]),
        }[name]
        for i in range(count):
            unit = start + i * UNIT
            a[unit + 56] |= saved[FIRST + 56] & 1
            a[unit + 72 : unit + 74] = saved[FIRST + 72 : FIRST + 74]
        return a
    if name in ("easy", "easy_close"):
        a[113] = 1
        if name == "easy":
            return a
        name = "attack"
    if name in SPELLS or name in ("attack", "attack_exp", "facing", "palace_loss"):
        # The leader will take (7, 63). Move its original occupant two rows south.
        guard = TEAM + UNIT * a[186] + 4 + 3 * UNIT
        assert unpack_from("<II", a, guard + 35) == (7, 63)
        pack_into("<I", a, guard + 39, 65)
    if name in ITEMS:
        a[INVENTORY + 212 - 1] = 0
        a[INVENTORY + ITEMS[name][0] - 1] = 1
        pack_into("<HHH", a, FIRST + 273, LEECH_HP.get(name, 1), 1, 1)
    elif name in EQUIPMENT:
        town(a, 2, 3, 10000)
        for item in (
            1,
            2,
            3,
            4,
            5,
            6,
            7,
            8,
            70,
            71,
            72,
            74,
            75,
            76,
            77,
            78,
            79,
            80,
            81,
            82,
        ):
            a[TOWN_GOLD + 14 + item - 1] = 1
    elif name in DEPLOY:
        town(a, 1, 2, 0)
    elif name == "tavern":
        town(a, 2, 3, 10000)
    elif name in SWORDS:
        # Bring the enemy into sword range after the second unit's move.
        pack_into("<II", a, TEAM + UNIT * a[186] + 4 + 35, 14, 17)
        unit = FIRST + UNIT
        pack_into("<H", a, unit + 226, 480)
        pack_into("<H", a, unit + 250, 1 << (SWORDS[name] - 1))
        for field in (168, 277):
            pack_into("<H", a, unit + field, 120)
    elif name in ROUTES:
        town(a, 1, ROUTES[name][0], 0)
    elif name in TOWN:
        town(a, 2, 3, TOWN[name][0])
        if name.startswith("revive"):
            down(a, FIRST + UNIT)
        elif name == "sell":
            a[TOWN_GOLD + 14 + 143] = 4
        elif name in ("level9", "short_exp", "caster", "fighter"):
            for u in (FIRST, FIRST + UNIT):
                pack_into("<H", a, u + 162, 9 if name == "level9" else 10)
                threshold = unpack_from("<H", a, u + 254)[0]
                pack_into("<H", a, u + 256, threshold - (name == "short_exp"))
    elif name in SPELLS:
        # Use the class and stats from the caster's actual inn save.
        # Preserve map placement flags and the palace unit's identity.
        caster = (parent / "SAVE/UJ01.SAV").read_bytes()
        a[FIRST + 4] = caster[FIRST + 4]
        a[FIRST + 162 : FIRST + UNIT] = caster[FIRST + 162 : FIRST + UNIT]
        pack_into("<II", a, FIRST + 35, 7, 63)
        pack_into("<H", a, FIRST + 273, 30)
        school, mask, *_ = SPELLS[name]
        a[FIRST + 208 : FIRST + 254] = bytes(46)
        pack_into(
            "<H", a, FIRST + 208 + 2 * (school - 1), 240 if name in EFFECTS else 100
        )
        pack_into("<H", a, FIRST + 232 + 2 * (school - 1), mask)
        for field in (166, 275):
            pack_into("<H", a, FIRST + field, 180)
    elif (
        name in ROSTER
        or name in INSPECT
        or name in DIRECTIONS
        or name in HOTKEYS
        or name in ("ctrlwalk", "scroll", "overview", "prologue")
    ):
        return a
    elif name == "visibility":
        a[FIRST + 60] |= 0x80
    elif name == "wounded":
        for item in (73, 74, 80, 111, 129, 144, 145):
            a[INVENTORY + item - 1] = 5
        pack_into("<H", a, FIRST + 273, 4)
    elif name == "defeat":
        down(a, FIRST)
    elif name in ("attack", "attack_exp", "facing"):
        pack_into("<II", a, FIRST + 35, 7, 63)
        if name != "attack":
            pack_into("<H", a, FIRST + 256, 44)
            pack_into("<H", a, TEAM + 20 * UNIT + 4 + 273, 1)
    else:
        if parent:
            a = bytearray((parent / "SAVE/UJ10.SAV").read_bytes())
        enemies = TEAM + UNIT * a[186]
        if name.endswith("_victory") or name.startswith("take_"):
            for i in range(a[enemies]):
                down(a, enemies + 4 + i * UNIT)
        elif name in ("palace_loss", "north_attack", "immortal_loss", "duel_loss"):
            for i in range(a[enemies]):
                pack_into("<H", a, enemies + 4 + i * UNIT + 273, 1)
            pack_into("<II", a, FIRST + 35, a[enemies + 39] + 1, a[enemies + 43])
            pack_into("<H", a, FIRST + 256, 44)
        elif name not in ("farm_auto", "north_auto"):
            raise ValueError(name)
    return a


def inputs(name):
    battle = BATTLE
    if name in ITEMS:
        return USE_ITEM
    if name in EQUIPMENT:
        return (
            battle + clicks(5500, (505, 100), (95, 310), *EQUIPMENT[name]) + key(10400)
        )
    if name in ROSTER or name in INSPECT:
        roster = SYSTEM + click(6200, 320, 215) + click(6600, 315, 218)
        if name in ROSTER:
            return roster + "".join(
                key(7110 + 240 * i, scan) for i, scan in enumerate(ROSTER[name])
            )
        return roster + clicks(7050, *INSPECT[name])
    if name in TOWN:
        actions = battle + clicks(5500, *TOWN[name][1])
        if name in ("caster", "fighter"):
            return (
                actions
                + key(8400)
                + key(8850)
                + clicks(9600, (500, 86), (250, 275), (320, 108))
            )
        if name in ("level9", "short_exp", "sell"):
            return actions + key(8960)
        if name in ("donate", "unequip"):
            return actions + key(8800)
        if name in ("innkeeper", "party_list"):
            return actions + key(8900)
        if name == "map":
            return actions
        return actions + key(8750) + key(9190)
    if name in SWORDS:
        return (
            SWORD
            + clicks(8100, (350, 111), (348, 319), (350, 111))
            + key(9800, 28)
            + key(10400, 28)
        )
    if name == "tavern":
        return (
            battle
            + click(5500, 505, 100)
            + click(6200, 221, 150)
            + click(6840, 222, 330)
            + click(7330, 320, 233)
        )
    if name in ROUTES or name in DEPLOY:
        route = battle + "".join(key(t) for t in (5360, 5700, 6100, 6500))
        if name in DEPLOY:
            return route + clicks(7190, *DEPLOY[name]) + key(9920) + key(10500)
        route += click(7250, 430, 455) + click(7780, 320, 455)
        choice = ROUTES[name][1]
        if choice is None:
            return (
                route
                + advance(8150, 12500)
                + click(12900, 255, 340)
                + advance(13400, 21000)
            )
        return (
            route
            + advance(8150, 12300)
            + key(12600, choice)
            + key(12800, 28)
            + key(13100, 28)
            + key(13400, 28)
            + advance(13800, 22600)
        )
    if name in SPELLS:
        _, _, idx, x, y = SPELLS[name]
        return (
            battle
            + clicks(
                5420,
                (255, 300),
                (338, 303),
                (40 + 34 * idx, 410),
                (x, y),
                (348, 319),
                (379, 230),
            )
            + key(8480, 28)
            + key(9110, 28)
        )
    if name.endswith("_victory"):
        return battle + key(5280) + key(5590) + advance(5900, 18000, 210)
    if name.startswith("take_"):
        return (
            battle
            + key(5280)
            + key(5590)
            + key(6500, 72 if name == "take_weapons" else 80)
            + key(6800, 28)
            + key(7150, 28)
            + advance(7550, 17800, 200)
        )
    if name in ("attack", "attack_exp", "facing"):
        moves = {
            "attack": [(255, 300), (320, 300), (317, 215), (380, 225)],
            "attack_exp": [(255, 300), (320, 300), (320, 188), (383, 213)],
            "facing": [(396, 300), (320, 300), (320, 188), (383, 213)],
        }
        return (
            battle
            + clicks(5420, *moves[name])
            + key(8060, 28)
            + key(8670, 28)
            + key(9350, 28)
        )
    if name == "defeat":
        return battle + auto_turn(0) + advance(9800, 14600, 280)
    if name == "prologue":
        return (
            BOOT
            + click(3000, 312, 298)
            + click(3400, 328, 279)
            + click(3600, 337, 420)
            + advance(4200, 34100, 180)
        )
    if name in DIRECTIONS or name in HOTKEYS or name in ("overview", "ctrlwalk"):
        free = battle + key(5350) + click(5550, 360, 220, 2)
        if name in DIRECTIONS:
            return (
                free
                + "".join(
                    key(5800 + i * 105, sc) for i, sc in enumerate(DIRECTIONS[name])
                )
                + key(10300, 28)
                + key(11000)
            )
        if name == "ctrlwalk":
            return (
                free
                + "5800 k 29 1\n"
                + "".join(key(5900 + i * 170, sc) for i, sc in enumerate(ARROWS))
                + "7400 k 29 0\n"
            )
        if name == "overview":
            return (
                free
                + key(5900)
                + click(6200, 320, 184)
                + click(6800, 429, 263)
                + click(7260, 287, 235, 2)
                + key(7800)
            )
        return (
            free
            + key(5850, HOTKEYS[name])
            + click(6400, 321, 262)
            + key(6900)
            + key(7400)
        )
    if name == "scroll":
        return (
            battle
            + key(5350)
            + "5700 m 5 6 0\n6150 m 633 470 0\n6550 m 311 211 0\n"
            + key(7050, 15)
            + click(7560, 312, 214)
            + key(8100)
        )
    if name == "visibility":
        return battle + auto_turn(0)
    if name == "wounded":
        return (
            battle
            + clicks(
                5400,
                (305, 190),
                (300, 190),
                (29, 431),
                (177, 291),
                (316, 49),
                (358, 316),
            )
            + key(8450)
        )
    if name.endswith("_auto"):
        events = battle + auto_turn(0) + auto_turn(6650) + auto_turn(14650)
        if name == "north_auto":
            events += key(29500) + click(29700, 360, 220, 2)
        return events
    if name in BUFFS or name in (
        "easy",
        "easy_close",
        "palace_loss",
        "north_attack",
        "immortal_loss",
        "duel_loss",
    ):
        return battle + auto_turn(0) + auto_turn(7000)
    raise ValueError(name)


def check_save(name, run):
    if name in ITEMS:
        item, fields = ITEMS[name]
        if fields is None:
            # Rejected target or immediate mission failure.
            if (run / "SAVE/UJ01.SAV").exists():
                raise AssertionError(f"{name}: unexpected save")
            return
        data = (run / "SAVE/UJ01.SAV").read_bytes()
        if len(data) != 11755 or data[INVENTORY + item - 1]:
            raise AssertionError(f"{name}: expected the last item to be consumed")
        for offset, expected in fields:
            fmt = "<B" if offset < 162 else "<h"
            actual = unpack_from(fmt, data, FIRST + offset)[0]
            if actual != expected:
                raise AssertionError(
                    f"{name}: unit +{offset} was {actual}, expected {expected}"
                )
    if name in ("caster", "fighter"):
        data = (run / "SAVE/UJ01.SAV").read_bytes()
        if (len(data), data[89], data[FIRST + 4], data[FIRST + 162]) != (
            1410,
            1,
            88 if name == "caster" else 93,
            1,
        ):
            raise AssertionError(f"{name}: wrong class or level in inn save")
    if name in ("place", "solo"):
        data = (run / "SAVE/UJ10.SAV").read_bytes()
        xy = unpack_from("<II", data, FIRST + UNIT + 35)
        if data[93] != 2 or xy != ((11, 55) if name == "place" else (15, 17)):
            raise AssertionError(f"{name}: unexpected deployment {xy}")
    if name in ENEMIES:
        data = (run / "SAVE/UJ10.SAV").read_bytes()
        n = TEAM + UNIT * data[186]
        if (data[89], data[93], data[n]) != (0, ROUTES[name][0], ENEMIES[name]):
            raise AssertionError(f"{name}: wrong battle or enemy count")
        offset = n + 317 + data[n] * UNIT
        if len(data) != offset + 2 + 2 * unpack_from("<H", data, offset)[0]:
            raise AssertionError(f"{name}: truncated event list")


def suite():
    """Read the reviewed frame sequences in dependency order."""
    for line in (
        Path(__file__)
        .with_name("campaign.txt")
        .read_text(encoding="ascii")
        .splitlines()
    ):
        if not line or line.startswith("#"):
            continue
        name, track, stop, ticks, digest = line.split()
        yield name, int(track), int(stop), tuple(map(int, ticks.split(","))), digest


def run_case(case, exe, run, original):
    name, track, stop, ticks, expected = case
    parent = run.parent / PARENTS[name] if name in PARENTS else None
    data = prepare(name, original, parent)
    (run / "SAVE/UJ10.SAV").write_bytes(data)
    if parent and name not in SPELLS and name not in BUFFS:
        (run / "SAVE/FILE.IND").write_bytes((parent / "SAVE/FILE.IND").read_bytes())
    lines = inputs(name).splitlines() + [f"{t} f" for t in ticks]
    lines.sort(key=lambda s: int(s.split()[0]))
    log = runs.replay(exe, run, "\n".join(lines) + f"\n{stop} q\n", timeout=420)
    # The ending rolls credits and exits before the synthetic quit.
    if (
        f"exit 0 tick {ENDING.get(name, stop)}\n" not in log
        or f"first={track}\n" not in log
        or "midi=0 " in log
    ):
        raise AssertionError(f"{name}: {log[-300:]}")
    frame(run, 2400, TITLE)
    digest = hashlib.sha256()
    for tick in ticks:
        digest.update((run / f"frame{tick}.bmp").read_bytes())
    if digest.hexdigest() != expected:
        raise AssertionError(f"{name}: unexpected frames {ticks} in {run}")
    check_save(name, run)
    print(f"Verified SUPER2 {name}", flush=True)
