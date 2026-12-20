"""Menu replays, paired save fixtures and campaign transitions."""

from dataclasses import dataclass
from struct import unpack_from

from .smoke import BOOT, click, key

PLAYER = 0x4E19
UNIT = 396
BAG = 313
ENEMY = PLAYER + UNIT + BAG + 4
HP, MP, ST = 322, 324, 326
LOAD = BOOT + click(410, 320, 339)
FIRST = LOAD + click(600, 224, 376)
SECOND = LOAD + click(600, 224, 403)
READY = SECOND + key(1240) + click(1430, 320, 290)
NEW = BOOT + click(410, 320, 303)
WEST = NEW + click(630, 117, 415) + click(870, 480, 439)
EAST = NEW + click(630, 510, 415) + click(870, 211, 439)
VS = (BOOT + click(410, 320, 368) + click(640, 320, 229) + click(840, 221, 404)
      + click(1440, 320, 287) + click(1680, 220, 430) + click(2350, 225, 435))


@dataclass(frozen=True)
class Case:
    name: str
    inputs: str
    frames: tuple[int, ...]
    save: bytes | None = None
    exit_tick: int | None = None

    def events(self):
        lines = self.inputs.splitlines()
        lines.extend(f"{t} f" for t in self.frames)
        stop = self.exit_tick or self.frames[-1] + 5
        lines.append(f"{stop + 1 if self.exit_tick else stop} q")
        lines.sort(key=lambda line: int(line.split()[0]))
        return "\n".join(lines) + "\n"


def clicks(start, *points, step=155):
    return "".join(click(start + step * i, *p) for i, p in enumerate(points))


def skip(start, end):
    return "".join(click(t, 320, 211, 2) for t in range(start, end, 50))


def icon(i, *points):
    return READY + click(1700, 255 + 33 * i, 304) + clicks(1850, *points)


def menu(i, *points):
    return (READY + click(1700, 320, 230, 2) + click(1830, 400, 285)
            + click(2000, 320, 190 + i * 31) + clicks(2150, *points))


def edit(src, *fields):
    data = bytearray(src)
    for offset, value, *width in fields:
        size = width[0] if width else 2
        if not 0 <= offset <= len(data) - size:
            raise ValueError(offset)
        data[offset:offset + size] = value.to_bytes(size, "little")
    return bytes(data)


def prepared(script):
    return script.replace(SECOND, FIRST)


def adjacent(src, health=1):
    return edit(src, (ENEMY + 35, 17, 4), (ENEMY + 39, 48, 4), (ENEMY + HP, health))


def destination(stage):
    # LOAKUP.013 has 150 map records. The larger scenario list also
    # contains script-only IDs whose offsets are outside that map.
    if not 1 <= stage <= 150:
        raise ValueError(f"Invalid intermission destination {stage}")
    return 0x4D30, stage, 4


def dispatch(src, stage, town=1, money=1500):
    # Between battles the file ends after the empty opposing team's bag.
    if unpack_from("<I", src, ENEMY - 4)[0] != 5:
        raise ValueError("Expected first battle roster")
    data = edit(src, (0x4D24, 1, 4), (0x4D28, 3, 4), destination(stage),
                (0x4D38, town), (PLAYER + UNIT, money, 4), (ENEMY - 4, 0, 4))
    return data[:ENEMY] + data[ENEMY + 5 * UNIT:ENEMY + 5 * UNIT + BAG]


AUTO = menu(3, (394, 312))
MELEE = prepared(icon(0, (301, 303), (288, 238)))
MAGIC = prepared(icon(0, (336, 304), (45, 410), (288, 245))) + click(2420, 348, 319)
RELOAD = Case("reload", LOAD + click(600, 224, 58) + click(1310, 320, 240), (1210, 1580))


def battles(src):
    yield Case("opening", "", (200, 400, 1400))
    yield Case("dialogue", FIRST + skip(1220, 1900), (1250, 1560, 2000))
    yield Case("objectives", menu(0), (1320, 1580, 2020, 2220))
    yield Case("save", menu(2, (320, 252), (224, 58)), (2270, 2350, 2740))
    yield Case("end-turn", menu(4, (392, 345)), (2220, 2350, 2850, 3450))
    yield Case("auto", AUTO, (2450, 3050, 4250))
    yield Case("wait", icon(4, (376, 323)), (1810, 2150, 2890))
    yield Case("move", icon(1, (260, 240)), (1870, 2040, 2260))
    yield Case("range", icon(0, (300, 303), (45, 410)), (1950, 2250))
    yield Case("attack", MELEE + skip(2700, 3800), (1950, 2080, 2310, 4110), adjacent(src))
    yield Case("counter", MELEE, (2110, 2460, 2910), adjacent(src, 146))
    for mp in (26, 27):
        yield Case(f"magic-{mp}", MAGIC + skip(3050, 4340), (2250, 2450, 2690, 4500),
                   edit(adjacent(src), (PLAYER + MP, mp)))
    for st in (24, 25):
        yield Case(f"strike-{st}", prepared(icon(0, (320, 303), (45, 410), (288, 245))),
                   (1950, 2100, 2350), edit(adjacent(src), (PLAYER + ST, st)))
    for name, events in (
        ("roster", menu(1, (320, 220), (320, 140))),
        ("map", menu(1, (320, 252), (180, 159))),
        ("settings", menu(2, (320, 281), (485, 317), (197, 258))),
        ("inspect", icon(3, (455, 168), (492, 168))),
        ("equipment", icon(2, (336, 303), (125, 302), (324, 296))),
        ("items", icon(2, (300, 303), (121, 300), (320, 246))),
        ("leave", menu(2, (320, 310), (424, 316))),
    ):
        yield Case(name, events, (1910, 2240, 2420, 2800))
    heal = prepared(icon(2, (300, 303), (121, 300), (320, 259), (347, 321)))
    yield Case("heal", heal + click(2720, 379, 323), (2110, 2250, 2600, 2940, 3420),
               edit(src, (PLAYER + HP, 20)))
    yield Case("exit", BOOT + click(410, 320, 428) + click(690, 390, 434), (380, 630), exit_tick=706)
    yield Case("west", WEST + click(1100, 320, 380) + skip(1400, 4100),
               (600, 850, 995, 1230, 2500, 3300, 4110))
    # Let the movie finish and reach the first dialogue without skipping.
    yield Case("west-intro", WEST + click(1100, 320, 380), (1230, 2300, 3200, 4500))
    yield Case("east", EAST + click(1100, 320, 380) + skip(1400, 9900),
               (850, 1400, 3300, 4300, 5400, 6900, 9950))
    yield Case("versus", VS + click(3270, 320, 225) + click(3800, 320, 230)
               + click(4030, 320, 240, 2) + click(4200, 390, 227)
               + clicks(4720, (320, 230, 2), (400, 285), (320, 283), (394, 312), step=150),
               (1600, 2100, 3020, 3650, 4500, 5500, 7480))
    last = edit(adjacent(src), (ENEMY - 4, 1, 4))
    yield Case("victory", prepared(AUTO) + skip(2530, 6500), (2710, 3110, 3870, 6590),
               last[:ENEMY + UNIT] + last[ENEMY + 5 * UNIT:])


def city(*points):
    return FIRST + clicks(1450, (320, 220), *points, step=340)


def towns(src):
    shop, church, store = (30, 169), (623, 27), (389, 33)
    for name, sign, point in (
        ("sell", shop, (216, 280)), ("revival", church, (225, 255)),
        ("promote", church, (225, 285)), ("inn", store, (201, 365)),
        ("outfit", store, (200, 330)), ("party", store, (200, 230)),
        ("bag", store, (201, 265)), ("auto-equip", store, (201, 298)),
    ):
        yield Case(name, city(sign, point), (1600, 1990, 2590), dispatch(src, 4, 3))
    for gold in (49, 50):
        yield Case(f"buy-{gold}", city(shop, (216, 245), (220, 91), (335, 43)),
                   (2350, 2700, 3100), dispatch(src, 4, 3, gold))
    for gold in (99, 100):
        yield Case(f"donate-{gold}", city(church, (225, 225), (381, 301), (381, 300)),
                   (2440, 2690, 3220), dispatch(src, 4, 3, gold))
    for n in (5, 7, 8):
        yield Case(f"town-{n}", city((639, 220), (320, 479)), (1300, 1690, 2130, 2460),
                   dispatch(src, n + 1, n))
    for n in (2, 3, 9, 20, 25, 40, 61, 109, 122, 131, 135):
        yield Case(f"stage-{n}", FIRST + skip(1260, 3380), (1510, 2420, 3550), dispatch(src, n))


def supply(data, *items):
    # 18 bytes of bag metadata, then a count for each one-based item ID.
    return edit(data, *((PLAYER + UNIT + 17 + item, 2, 1) for item in items))


def services(src):
    options = BOOT + clicks(410, (319, 400), (257, 153), (489, 316), (541, 349), (320, 240, 2), step=240)
    yield Case("title-settings", options + click(1860, 320, 335) + click(2070, 224, 402) + key(2800),
               (1050, 1350, 1680, 3070))
    yield Case("stage-41", FIRST + skip(1260, 6800), (1500, 2360, 3980, 6840), dispatch(src, 41))
    yield Case("slot-53", LOAD + click(600, 224, 430) + skip(1200, 2200), (1220, 1860, 2350))
    yield Case("arena-loss", FIRST + click(1450, 320, 220) + "1580 m 0 0 0\n1760 m 307 240 0\n"
               + clicks(1980, (231, 101), (526, 144), (514, 453), step=330) + click(3480, 56, 230),
               (2470, 3110, 3390, 3720, 4040), dispatch(src, 8, 7))
    yield Case("epilogue", FIRST + skip(1260, 6800), (1500, 2360, 3980, 6840), dispatch(src, 42))
    yield Case("crossroads", FIRST + skip(1260, 6800), (1500, 2360, 3980, 6840), dispatch(src, 136))
    yield Case("reinforcements", FIRST + skip(1260, 6800), (1500, 2360, 3980, 6840), dispatch(src, 145))
    weapons, guild, temple = (30, 169), (389, 33), (623, 27)
    town = dispatch(src, 4, 3)
    yield Case("skills", icon(3, (469, 169), (502, 170), (550, 168), (595, 170), (280, 300)),
               (2030, 2220, 2420, 2600))
    yield Case("armor", city((387, 47), (220, 240), (220, 90), (341, 45), (393, 280)),
               (1980, 2260, 2680, 3060, 3320), dispatch(src, 20, 19))
    for gold in (299, 300):
        yield Case(f"potions-{gold}", city((564, 260), (220, 240), (220, 90), (469, 183), (532, 185)),
                   (2260, 2680, 3020, 3320), dispatch(src, 20, 19, gold))
    tavern = ((639, 220), (320, 479), (556, 164))
    for name, row, point in (
        ("town-save", 0, (224, 58)), ("town-load", 1, (224, 402)),
        ("town-exit", 2, (381, 277)), ("village", 3, (309, 410)), ("grotto", 3, (309, 445)),
        ("town-options", 4, (216, 283)), ("depart", 5, (310, 260)),
    ):
        script = city(*tavern, (446, 227 + 32 * row), point)
        if name in ("village", "grotto"):
            yield Case(name, script + click(3500, 501, 295) + skip(3900, 8100),
                       (2670, 3020, 3410, 3900, 5400, 8260), town)
        else:
            yield Case(name, script + skip(3580, 5100), (2670, 3020, 3410, 4100, 5180), town)
    goods = supply(town, 1, 2, 3, 65)
    yield Case("sell-two", city(weapons, (216, 280), (224, 91), (405, 180), (458, 180)),
               (2330, 2700, 2960, 3390), goods)
    yield Case("fit", city(guild, (200, 330), (393, 293), (393, 293), (286, 48)),
               (2330, 2700, 2960, 3390), goods)
    yield Case("equip-confirm", city(guild, (201, 298), (382, 219), (382, 219)),
               (2330, 2700, 2960), goods)
    for level in (16, 17, 18):
        yield Case(f"rank-{level}", city(temple, (225, 285), (281, 29), (98, 135), (558, 425), (381, 282)),
                   (2330, 2700, 3050, 3350, 4880), edit(town, (PLAYER + 181, level), (PLAYER + UNIT, 12000, 4)))
    for gold in (41, 42):
        fallen = edit(town, (PLAYER + 51, 0xA0, 1), (PLAYER + HP, 0), (PLAYER + UNIT, gold, 4))
        yield Case(f"revive-{gold}", city(temple, (225, 255), (281, 29), (399, 63), (399, 63), (320, 249, 2)),
                   (2330, 2650, 3080, 3340, 3720), fallen)
    yield Case("menu-switches", menu(2, (320, 281), (261, 164), (233, 257),
               (233, 290), (233, 320), (233, 355), (475, 258), (475, 289), (475, 317),
               (512, 357), (320, 330, 2)), (2240, 2750, 3440, 4220))


def abilities(src):
    # Learned skills are 16-bit masks per school. Equip one school and
    # select its first visible entry. Retain the ordinary melee action.
    for school, numbers in (
        (6, (1, 2, 4)), (7, (2,)), (8, (2, 3, 4, 5, 6)), (10, (1, 2, 5, 6, 7)),
        (11, (2, 3, 4, 6, 7, 8)), (12, (1, 2, 4, 5, 6, 8, 9)),
        (13, (1, 2, 3, 4, 5, 6, 8, 9)), (14, (2, 3, 4, 5, 6)),
    ):
        for number in numbers:
            mask = 1 << (number - 1)
            fields = [(PLAYER + 267 + 2 * (i - 1), mask if i == school else 0) for i in (8, 14, school)]
            data = edit(adjacent(src, 146), *fields, (PLAYER + HP, 135),
                        (PLAYER + 185, 200), (PLAYER + 187, 200), (PLAYER + MP, 200), (PLAYER + ST, 200))
            friendly = number in {6: (), 7: (2,), 8: (3,), 10: (2, 5, 7), 11: (2, 3, 4), 12: (1, 2, 4, 5, 9),
                                  13: (4, 5), 14: (4,)}[school]
            point = (320, 259) if friendly else (288, 294)
            script = prepared(icon(0, (336, 304), (45, 410), point)) + click(2420, 348, 319)
            yield Case(f"skill-{school}-{number}", script, (2010, 2300, 2650, 3380), data)


def consumables(src):
    for item in (192, 195, 207, 209, 212, 217, 220, 223, 225, 230, 231, 232, 233, 251):
        data = edit(adjacent(src, 146), (PLAYER + HP, 35), (PLAYER + MP, 2), (PLAYER + ST, 3),
                    (PLAYER + UNIT + 206, 0, 1))
        target = (288, 294) if item in (231, 251) else (320, 259)
        script = prepared(icon(2, (300, 303), (121, 300), target, (347, 321))) + click(2720, 379, 323)
        yield Case(f"item-{item}", script, (2000, 2250, 2600, 3200), supply(data, item))


def arena(east):
    town = edit(staging(east, 8), (0x4D38, 7))
    allies, = unpack_from("<I", town, PLAYER - 4)
    purse = PLAYER + allies * UNIT
    scroll = FIRST + click(1450, 320, 220) + "1580 m 0 0 0\n1760 m 307 240 0\n"
    for tier in range(3):
        fee = 100 * (tier + 1)
        for gold in (fee - 1, fee):
            challenge = clicks(1980, (231, 101), (526, 114 + 30 * tier), (514, 453), step=330)
            orders = scroll + challenge
            frames = (2230, 2470, 2940)
            if gold == fee:
                orders += clicks(3600, (59, 229), (381, 275), (284, 228), (381, 275), step=330)
                orders += skip(5400, 7300)
                frames += (3450, 4050, 4900, 7480)
            yield Case(f"arena-{gold}", orders, frames, edit(town, (purse, gold, 4)))


def continuations(read):
    # Use the autosaves produced by the preceding replays. Each load starts
    # a fresh process, with the saved encounter in the first rotating slot.
    yield Case("west-reload", FIRST, (670, 850, 1150, 1550, 2210), read("west"))
    # Start on disc two, then load the eastern battle from the system menu.
    yield Case("disc-back", menu(2, (320, 220), (224, 376)),
               (1880, 2280, 2490, 3100, 3550), read("east"))
    for name, origin, stop in (
        ("pursuit", "victory", 21400), ("forest", "stage-3", 25400),
        ("ambush", "stage-9", 16200), ("east-battle", "east", 11000),
        ("failure", "stage-40", 6450), ("siege", "stage-131", 13300),
        ("raid", "stage-20", 11000),
    ):
        orders = prepared(AUTO)
        for tick in range(4100, stop - 475, 2600):
            orders += clicks(tick, (320, 230, 2), (400, 285), (320, 283), (394, 312), step=150)
        frames = (1350, 2050, 3550, 5100, stop) if stop == 6450 else (1570, 3200, 5800, 8400, stop)
        yield Case(name, orders, frames, read(origin))

    east = read("east")
    yield from arena(east)
    for stage in (102, 115, 122, 132, 135):
        orders = clicks(3260, (59, 229), (381, 275), (284, 228), (381, 275), step=330)
        yield Case(f"deploy-{stage}", FIRST + skip(1260, 3000) + orders + skip(5310, 8300),
                   (3080, 3470, 4100, 5140, 8500), staging(east, stage))
    for name, points in (
        ("terrain", ((179, 230), (319, 236), (255, 303), (319, 326, 2))),
        ("armory", ((511, 230), (230, 339), (54, 316), (330, 220, 2))),
        ("reserve", ((182, 66), (270, 58), (403, 72), (284, 228), (381, 275))),
        ("kit", ((395, 232), (381, 275), (281, 230), (381, 275))),
    ):
        yield Case(name, FIRST + skip(1260, 3000) + clicks(3260, *points, step=330),
                   (3080, 3470, 4100, 5140), staging(east, 102))


def opposing_team(data):
    allies, = unpack_from("<I", data, PLAYER - 4)
    enemy = PLAYER + allies * UNIT + BAG + 4
    count, = unpack_from("<I", data, enemy - 4)
    if not count or enemy + count * UNIT + BAG > len(data):
        raise ValueError("Missing enemy roster")
    return enemy, count


def staging(data, stage):
    enemy, count = opposing_team(data)
    end = enemy + count * UNIT
    # The late campaign uses disc two for the scenario resources.
    data = edit(data, (0x4D24, 1, 4), destination(stage), (0x4D38, 1),
                (0x4DFD, int(stage >= 122), 4), (enemy - 4, 0, 4))
    return data[:enemy] + data[end:end + BAG]


def finish(read):
    # These checkpoints already contain the roster created by the game.
    # Stage 109 takes two routes through the confirmation prompt.
    for origin in ("stage-109", "deploy-102", "stage-9", "east", "stage-3", "stage-25"):
        steps = ((320, 230, 2), (400, 285), (320, 283), (394, 312))
        if origin == "stage-109":
            orders = prepared(AUTO)
            for tick in range(4100, 46000, 2600):
                orders += clicks(tick, *steps, step=150)
            yield Case("march-stage-109", orders, (15000, 24000, 36000, 46700), read(origin))
        orders = prepared(AUTO)
        for tick in range(4100, 49300, 2600):
            orders += clicks(tick, *steps, (378, 326), (378, 326), step=150)
        yield Case(f"push-{origin}", orders, (8700, 15000, 24000, 36000, 50000), read(origin))
        if origin == "deploy-102":
            # Follow turn ten back into town, retaining the battle autosave.
            for tick in range(50900, 103000, 2600):
                orders += clicks(tick, *steps, (378, 326), (378, 326), step=150)
            yield Case("town-102", orders, (35700, 63500, 89000, 105000), read(origin))

    for stage in (41, 102, 132, 135):
        data = read("stage-41" if stage == 41 else f"deploy-{stage}")
        enemy, count = opposing_team(data)
        x, y = unpack_from("<II", data, PLAYER + 35)
        last = edit(data, (enemy + 35, x, 4), (enemy + 39, y + 1, 4), (enemy + HP, 1),
                    *((enemy + i * UNIT + 51, 0xA0, 1) for i in range(1, count)),
                    *((enemy + i * UNIT + HP, 0) for i in range(1, count)))
        if stage == 41:
            yield Case("loss-41", prepared(AUTO), (2470, 2690, 3100, 4630), last)
            continue
        yield Case(f"last-{stage}", prepared(AUTO) + skip(2800, 7850), (1610, 2580, 3450, 5710, 7940), last)
        orders = prepared(AUTO)
        for tick in (4100, 6700, 9300):
            orders += clicks(tick, (320, 230, 2), (400, 285), (320, 283), (394, 312), step=150)
        yield Case(f"battle-{stage}", orders, (3200, 5800, 8400, 11000), data)
