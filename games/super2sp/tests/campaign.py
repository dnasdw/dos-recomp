"""Menu navigation and save fixtures for the two campaigns."""

from dataclasses import dataclass
from struct import unpack_from

from .smoke import BOOT, click, key

# A team is a count, 362 bytes per unit, then the purse and inventory.
PLAYER = 0x28A
UNIT = 362
BAG = 353
PARTY = PLAYER + 4 * UNIT
ALLIES = PLAYER + 14 * UNIT
ENEMY = ALLIES + BAG + 4
HP, MP, ST = 292, 294, 296
LOAD = BOOT + click(815, 320, 323)
OPENING = LOAD + click(990, 310, 384)
READY = LOAD + click(990, 310, 414) + key(1720)
SELECT = READY + click(1960, 352, 226)
MENU = SELECT + click(2170, 476, 162, 2) + click(2360, 450, 280)


@dataclass(frozen=True)
class Case:
    name: str
    events: str
    frames: tuple[int, ...]
    save: bytes | None = None
    exit_tick: int | None = None

    def replay(self):
        lines = self.events.splitlines(keepends=True)
        lines.extend(f"{t} f\n" for t in self.frames)
        lines.sort(key=lambda line: int(line.split()[0]))
        stop = self.exit_tick + 1 if self.exit_tick else self.frames[-1] + 5
        return "".join(lines) + f"{stop} q\n"


def skip(start, end):
    return "".join(click(t, 320, 235, 2) + key(t + 40) for t in range(start, end, 96))


def clicks(t, *points, step=135):
    return "".join(click(t + i * step, *point) for i, point in enumerate(points))


def icon(i):
    return SELECT + click(2180, 254 + 33 * i, 255)


def command(i):
    return MENU + click(2600, 320, 188 + 31 * i)


def prepared(events):
    # The game rotates slots 52/53 on turn changes. Load fixtures from 51.
    return events.replace(READY, OPENING + key(1720))


AUTO = command(3) + click(2850, 392, 313)
DEPLOY = OPENING + click(1800, 180, 457) + skip(2580, 3370)
ENTER = DEPLOY + click(3600, 64, 225) + skip(3920, 8800)
CAST = prepared(icon(0)) + click(2390, 320, 251)
TAKE = prepared(icon(2)) + clicks(2400, (303, 256), (104, 295), (355, 234), (324, 211), (352, 306), step=240)
RELOAD = Case("reload", LOAD + click(990, 320, 64) + key(1730) + click(1980, 352, 226), (1590, 2220))


def edit(src, *fields):
    data = bytearray(src)
    for offset, value, size in fields:
        if offset < 0 or offset + size > len(data):
            raise ValueError(offset)
        data[offset:offset + size] = value.to_bytes(size, "little")
    return bytes(data)


def wounded(src, start, count, dead=False):
    fields = []
    for pos in range(start, start + count * UNIT, UNIT):
        fields.append((pos + HP, 0 if dead else 1, 2))
        if dead:
            fields.append((pos + 51, 0xA0, 1))
    return edit(src, *fields)


def town(src, stage=71, money=0):
    # Preserve the four protagonists. Town saves have no NPCs, enemies or
    # trailing battle events. Each side still has a complete inventory.
    if unpack_from("<I", src, PLAYER - 4)[0] != 14:
        raise ValueError("Expected the opening battle roster")
    data = src[:PARTY] + src[ALLIES:ALLIES + BAG] + bytes(4) + src[-20 - BAG:-20]
    return edit(data, (0x1AD, 1, 4), (0x1B1, stage, 4), (0x1B9, stage + 1, 4),
                (PLAYER - 4, 4, 4), (PARTY, money, 4))


def turns(end):
    events = prepared(AUTO)
    for t in range(6100, end, 4400):
        events += clicks(t, (491, 225, 2), (476, 268), (322, 277), (393, 312), step=185)
    return events


def battle_cases(src):
    yield Case("options", BOOT + click(815, 320, 386), (990,))
    yield Case("versus", BOOT + click(815, 320, 355), (1460,))
    yield Case("previous", LOAD + click(990, 310, 444) + key(1660), (1830,))
    intro = BOOT + clicks(815, (320, 296), (300, 275), (328, 419), step=220) + skip(1500, 5200)
    hero = intro + clicks(5400, (318, 214), (330, 260), step=240)
    yield Case("hero", hero + skip(6000, 20000), (5550, 7100, 12800, 20100))
    heroine = intro + click(5400, 318, 240) + click(5680, 330, 283)
    yield Case("heroine", heroine + skip(6000, 14500), (5920, 8000, 11600, 14600))
    for i in range(5):
        yield Case(f"icon{i}", icon(i) + click(2450, 478, 145, 2) + click(2730, 520, 220, 2),
                   (2350, 2600, 2910))
    yield Case("wait", icon(4) + click(2350, 380, 285) + click(2560, 491, 247, 2), (2500, 2720))
    walk = clicks(2400, (352, 129), (320, 160), (320, 160), (320, 160), step=320)
    yield Case("move", icon(1) + walk, (2600, 3270, 3600))
    for i, name in enumerate(("objectives", "minimap", "save")):
        yield Case(name, command(i) + click(2860, 320, 245) + click(3120, 320, 64), (2740, 3020, 3310))
    yield Case("roster", command(1) + click(2820, 320, 215) + click(3090, 315, 125), (2950, 3210))
    yield Case("settings", command(2) + click(2800, 320, 277), (2960,))
    yield Case("auto", AUTO, (3250, 5050, 7900))
    yield Case("end-turn", command(4) + click(2850, 392, 346), (3100, 6300))
    yield Case("weak", prepared(AUTO) + skip(3100, 9100), (3600, 5700, 9400), wounded(src, PLAYER, 4))
    yield Case("nine-turns", turns(64800), (10900, 23100, 32300, 48100, 65700), src)
    yield Case("six-turns", turns(23400), (6170, 9070, 12900, 18360, 23700), wounded(src, ENEMY, 8))
    adjacent = edit(src, (ENEMY + 35, 15, 4), (ENEMY + 39, 25, 4))
    for name, data in (("duel", adjacent), ("injured", wounded(adjacent, PLAYER, 1)),
                       ("kill", wounded(adjacent, ENEMY, 1))):
        yield Case(name, prepared(AUTO) + skip(3020, 7150), (3220, 3760, 4420, 5210, 7200), data)
    for name, pos, n in (("victory", ENEMY, 8), ("defeat", PLAYER + UNIT, 1)):
        yield Case(name, prepared(AUTO) + skip(3010, 3800), (2350, 3850), wounded(src, pos, n, True))
    for name, save, x in (("melee", adjacent, 287), ("finisher", wounded(adjacent, ENEMY, 1), 287),
                          ("alternate", adjacent, 352)):
        attack = clicks(2390, (x, 255), (350, 205), (352, 306), (385, 256), step=250)
        yield Case(name, prepared(icon(0)) + attack + skip(3550, 7400), (2530, 2780, 3460, 7480), save)
    move = clicks(2180, (287, 254), (352, 208), (351, 306), (385, 254), step=250)
    yield Case("move-confirm", prepared(SELECT) + move + skip(3400, 5200), (2310, 3160, 5260), adjacent)
    sound = command(2) + click(2800, 320, 277) + click(3040, 467, 338) + click(3370, 500, 244, 2)
    sound += click(3800, 427, 278) + click(4070, 320, 285) + click(4300, 385, 310)
    yield Case("battle-music", sound + skip(4830, 10300), (3210, 4850, 10400))
    yield from skills(adjacent)
    yield from more_cases(src)
    preview = prepared(icon(2)) + clicks(2400, (303, 256), (326, 55), (340, 405), (365, 245), step=225)
    yield Case("preview", preview, (2580, 2800, 3020, 3250), edit(src, (PLAYER + HP, 5, 2), (ALLIES + 264, 1, 1)))
    for item in (247, 249, 251, 253, 255, 258, 273, 283):
        data = edit(src, (PLAYER + HP, 5, 2), (ALLIES + 18 + item - 1, 1, 1))
        yield Case(f"item{item}", TAKE, (3260 if item in (247, 273, 283) else 3200, 3800), data)
    for hp in (48, 49, 148):
        data = edit(src, (PLAYER + HP, hp, 2), (ALLIES + 18 + 246, 1, 1))
        inspect = click(3700, 385, 273) + click(4110, 435, 237, 2) + clicks(4450, (450, 280), (320, 246), step=225)
        yield Case(f"heal{hp}", TAKE + inspect, (3200, 3680, 4720), data)


def skills(src):
    ice = CAST + click(2590, 41, 409)
    enough = edit(src, (PLAYER + MP, 8, 2))
    yield Case("low-mp", ice, (2740,), edit(src, (PLAYER + MP, 7, 2)))
    yield Case("ice", ice + clicks(2820, (350, 205), (351, 306), step=225), (2940, 3200, 3400), enough)
    yield Case("range", ice + click(2820, 350, 192), (2970,), src)
    # Clear the original school. Each proficiency has a corresponding
    # learned-spell bit mask. Target allies for healing, the tree for attacks.
    for school, column in ((1, 0), (2, 0), (4, 0), (5, 0), (6, 0), (7, 0), (8, 0), (9, 0),
                           (1, 2), (2, 1), (3, 1), (3, 4), (4, 2), (5, 2), (5, 3), (6, 1), (9, 4)):
        data = edit(src, (PLAYER + 231, 0, 2), (PLAYER + 255, 0, 2),
                    (PLAYER + 225 + 2 * school, 900, 2), (PLAYER + 249 + 2 * school, 31, 2),
                    (PLAYER + HP, 40, 2), (PLAYER + 187, 60, 2), (PLAYER + ST, 60, 2))
        if column:
            data = edit(data, (PLAYER + 185, 120, 2), (PLAYER + MP, 120, 2))
        target = (320, 222) if school == 1 or (school == 6 and not column) else (350, 205)
        events = CAST + click(2590, 41 + 34 * column, 409) + clicks(2820, target, (351, 306), step=225)
        frames = (2740, 3160, 3460) if column else (2760, 3250, 3700)
        if (school, column) == (5, 3):
            events += skip(3300, 5980)
            frames = (3100, 3940, 4700, 6060)
        yield Case(f"spell{school}{column}", events, frames, data)


def town_cases(src):
    inn, church, shop = (300, 252), (510, 340), (145, 327)

    def visit(*pts):
        return OPENING + clicks(1800, *pts, step=650)

    for name, site, action in (("talk", inn, (348, 176)), ("map", inn, (518, 108)),
                               ("gift", church, (119, 358)), ("class", church, (567, 270)),
                               ("revive", church, (320, 365))):
        yield Case(name, visit(site, action), (2195, 3150), town(src))
    # Stop at slot selection. The town and its music must load without input.
    second = edit(town(src, 72), (0x27A, 1, 4))
    yield Case("disc2", OPENING, (1040, 1250, 1850, 2340), second)
    yield Case("disc2-inn", OPENING + click(1960, 326, 237), (1850, 2340), second)
    for amount in (186, 187):
        data = wounded(town(src, money=amount), PLAYER + UNIT, 1, True)
        events = visit(church, (325, 364), (61, 350), (390, 257), (405, 236), (369, 247))
        yield Case(f"raise{amount}", events, (3495, 4145, 4795, 5445), data)
    for level, exp in ((9, 70), (10, 69), (10, 70)):
        data = edit(town(src, money=1500), (PLAYER + 181, level, 2), (PLAYER + 275, exp, 2))
        events = visit(church, (565, 268), (72, 84), (320, 257), (101, 150), (110, 433), (355, 247))
        yield Case(f"rank{level}-{exp}", events, (3495, 4145, 4795, 5445, 6095), data)
    for amount in (29, 30):
        events = visit(shop, (322, 240), (219, 327), (537, 430), (355, 238), (325, 80), (280, 220, 2))
        yield Case(f"buy{amount}", events, (2845, 3495, 4145, 6095), town(src, money=amount))
    yield Case("sell", visit(shop, (445, 237), (218, 329), (533, 425)), (2845, 3495, 4145),
               edit(town(src, money=30), (PARTY + 18 + 246, 2, 1)))
    yield Case("armor", visit(shop, (544, 156), (220, 334), (532, 428), (350, 239)),
               (2845, 4145, 4795), town(src, money=500))
    yield Case("weapon", visit(shop, (210, 347), (310, 240), (240, 333)), (2845, 4145), town(src, money=1000))
    for x in (171, 515):
        events = DEPLOY + clicks(3600, (x, 225), (390, 260), (325, 285), step=260)
        yield Case(f"deploy{x}", events, (3800, 5210), town(src, money=1200))
    for n in (2, 9, 25, 61, 72, 78, 128, 129, 131):
        yield Case(f"stage{n}", ENTER, (3720, 4730, 7550, 8900), town(src, n - 1, 1200))


def continuations(read):
    # Load the second-disc battle, then select the first-disc slot from
    # the system menu. No input follows the second load.
    second = edit(read("stage72", 72), (0x27A, 1, 4))
    yield Case("disc-back", prepared(command(2)) + click(2860, 320, 215) + click(3120, 310, 414),
               (1570, 2700, 3300, 4050), second)
    yield Case("hero-reload", OPENING + skip(1500, 3500), (1780, 3650), read("hero", 1))
    yield Case("late-battle", turns(23400), (6170, 12900, 23700), read("stage129", 129))
    for n in (2, 9, 72, 61):
        yield Case(f"ai{n}", turns(23400), (6170, 9070, 12900, 23700), read(f"stage{n}", n))
    # Continue through later AI decisions and the chapter 128 dialogue.
    for n in (9, 128):
        yield Case(f"extended-{n}", turns(57000), (12000, 24500, 38000, 58200), read(f"stage{n}", n))
    # Compare a prolonged battle on disc one with the return to the
    # title on disc two. Preserve both rotating saves.
    for n in (2, 72):
        yield Case(f"patrol-{n}", turns(103000), (35700, 63500, 89000, 105000), read(f"stage{n}", n))
    for n in (61, 131):
        src = read(f"stage{n}", n)
        data = wounded(src, PARTY + BAG + 4, 12, True)
        yield Case(f"credits{n}", prepared(AUTO) + skip(3010, 5670), (5200, 5450, 5600), data, 5685)


def more_cases(src):
    # INT 21h/4Ch returns AL=20h after both title quit and campaign credits.
    yield Case("quit", BOOT + click(815, 320, 417) + click(1250, 384, 424), (1020,), exit_tick=1266)
    changes = clicks(1200, (408, 273), (400, 304), (400, 337), (400, 368), (538, 275),
                     (536, 304), (541, 333), (526, 365), (235, 234, 2), step=198)
    yield Case("preferences", BOOT + click(815, 320, 386) + changes, (1410, 2050, 2730, 3200))
    for y in (222, 245):
        events = ENTER + click(9000, 214, y) + click(9290, 320, 286) + skip(9700, 15300)
        yield Case(f"path{y}", events, (9180, 9800, 12200, 15400), town(src, 77, 1200))
    deploy = DEPLOY + clicks(3600, (515, 225), (69, 85), (286, 150), (480, 80),
                             (117, 430), step=260)
    yield Case("equip", deploy, (4060, 4580, 4840), town(src, money=1200))
    for school in (5, 6, 9):
        data = edit(src, (ENEMY + 35, 15, 4), (ENEMY + 39, 25, 4),
                    (PLAYER + 231, 0, 2), (PLAYER + 255, 0, 2),
                    (PLAYER + 225 + school * 2, 900, 2), (PLAYER + 249 + school * 2, 31, 2),
                    (PLAYER + 187, 100, 2), (PLAYER + ST, 100, 2),
                    (PLAYER + 185, 150, 2), (PLAYER + MP, 150, 2))
        yield Case(f"combo{school}", turns(16800), (5010, 9580, 16900), data)
    # Both armies are selected through the game's own save picker.
    versus = BOOT + click(815, 320, 355)
    armies = clicks(1850, (302, 221), (280, 385), (306, 289), (280, 413), (224, 434), step=450)
    for command_y, confirm in ((218, 244), (285, 310), (317, 343)):
        events = versus + armies + skip(4490, 6310)
        events += clicks(6500, (322, 244), (320, command_y), (391, confirm), step=348)
        yield Case(f"duel{command_y}", events + skip(8000, 13600), (7050, 7470, 8500, 10300, 13650))
    field = versus + click(1100, 305, 147) + click(1400, 422, 366)
    yield Case("versus10", field + armies + skip(4490, 14300), (4220, 5020, 8590, 14400))
