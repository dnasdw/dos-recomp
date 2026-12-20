"""Normal keyboard and mouse input, in virtual 70 Hz retraces."""


# Attack item IDs present in the slot 3 or slot 4 inventory.
ATTACK_ITEMS = {"pollen": 304, "fire": 187, "ice-ball": 311, "battery": 269, "extinguisher": 124}


def events(commands, frames, *, quit_tick=None):
    lines = [(t, "f") for t in frames]
    for command in commands:
        t, op, *args = command
        if op == "drag":
            x, y, to_x, to_y = args
            lines.extend([(t - 5, f"m {x} {y} 0"), (t, f"m {x} {y} 1"),
                          (t + 8, f"m {to_x} {to_y} 1"), (t + 16, f"m {to_x} {to_y} 0")])
        elif op == "m":
            x, y, *buttons = args
            b = buttons[0] if buttons else 1
            lines.extend([(t - 5, f"m {x} {y} 0"), (t, f"m {x} {y} {b}"),
                          (t + 6, f"m {x} {y} 0")])
        else:
            duration = args[0] if args else 4
            lines.extend([(t, f"k {op} 1"), (t + duration, f"k {op} 0")])
    lines.append((quit_tick or frames[-1] + 5, "q"))
    return "".join(f"{tick} {op}\n" for tick, op in sorted(lines))


def load(slot):
    moves = [(800 + 24 * i, 80) for i in range(slot - 1)]
    return [(700, 28), (750, 28), *moves, (900, 28), (935, 75), (965, 28)]


def advance(start, end, step=32):
    return [(t, 28) for t in range(start, end, step)]


def keys(start, *codes, step=145):
    return [(start + i * step, code) for i, code in enumerate(codes)]


def cases():
    yield "new-game", [(700, 28), (730, 72), (760, 28)] + advance(900, 3150), (1600, 3100)
    yield "cellar", load(1) + [(1100, 75, 600)], (1100, 1720)
    yield "museum", load(3), (1100, 1900)
    yield "bedroom", load(4) + [(1100, 75, 600)], (1100, 1720)
    yield "forest", load(2) + [(1100, 77, 600)], (1250, 1720)
    cow = load(2) + [(1100, 75, 600)]
    yield "encounter", cow + advance(1700, 3000), (1850, 3450, 4100, 6000)
    yield "pause", cow + advance(1700, 3000) + [(3500, 1), (3800, 1)], (3560, 3890)
    book = load(2) + [(1100, "m", 15, 10), (1400, "m", 218, 24)]
    save = book + [(1630, "m", 75, 150), (1900, 28), (2000, 75), (2060, 28),
                   (2260, "m", 127, 112)]
    yield "save", save, (1950, 2300)
    yield "reload", load(2), (1100, 1300)
    yield "prologue", [(700, 28), (730, 72), (760, 28)] + advance(900, 26000, 22), (
        3300, 9300, 15300, 21300, 24500, 26000)
    yield "movie", [], (1400, 2600, 6200, 8600, 12200)
    yield "conversation", load(3) + [(1900, "m", 200, 153), (2290, 28)], (2050, 2340)
    yield "clock", load(2) + keys(1100, 19, 20, 57), (1300, 1600)
    yield "scroll", keys(700, 28, 28) + keys(1020, *([80] * 12), 28, 29, 72, step=90), (
        1660, 2090, 2520)
    yield "switch-slot", book + keys(1580, 28, 80, 80, 28, 75, 28, step=155), (2090, 2680)
    yield "exit", book + keys(1580, 77, 77, 80, 28, 75, 28), (2090, 2300)
    yield "options", book + keys(
        1580, 80, 77, 28, 28, 80, 28, 80, 28, 80, 28, 80, 28, 80, 28, 80, 75, 80, 75, 29
    ), (2090, 3000, 4220)
    menu = load(2) + [(1100, "m", 15, 10)]

    def tab(x):
        return menu + [(1400, "m", x, 24)]

    for hp in (24, 25):
        yield f"heal-{hp}", menu + [(1400, 28), (1650, 28)], (1550, 1830)
    for level in (24, 25):
        yield f"combine-{level}", tab(142) + keys(1580, 28, 80, 28, 28, 28), (1900, 2090, 2390)
    research = load(2) + [(1150, "m", 308, 11)]
    for cash in (99, 100):
        yield f"umbrella-{cash}", research + keys(
            1430, 75, 28, 28, 28, 75, 28, 28, 28, step=128
        ), (1810, 1970, 2210, 2510)
    yield "ice", research + keys(1430, 75, 28, 80, 80, 28, 28, 75, 28, 28, step=128), (
        1800, 2110, 2490)
    yield "equipment", tab(90) + keys(1580, 28, 28, 28, 80, 28, 28, 1, 77, 28, 28, step=135), (
        1900, 2230, 2680, 3150)
    yield "skills", tab(66) + keys(1560, 77, 28, 28, 77, 28, 28, 77, 75, 80, 28, step=130), (
        1660, 2090, 2680, 3030)
    yield "map", tab(194) + keys(1580, 77, 77, 80, 75, 72, step=140), (1740, 2130)
    yield "objective", tab(166) + keys(1580, 80, 28, 77, 28, 75, 28, 1, 1, step=135), (1900, 2680)
    yield "mouse-irq", load(2) + [(1210, "m", 15, 10), (1530, "m", 140, 24)], (1350, 1720)
    battle = cow + advance(1700, 3000)
    yield "low-health", battle, (3600, 4900, 6400)
    yield "counter", cow + advance(1700, 8500), (3200, 5600, 7000, 8500)
    yield "items", battle + keys(3400, 28, 77, 28, 75, 75, 28, 28, 28, 28, 28, step=160), (
        3650, 3880, 4260, 7100)
    yield "guard", battle + keys(3400, 28, 80, 28, 80, 28, 28, 75, 28, 28, step=160), (
        3650, 3880, 4260, 7100)
    yield "skill-target", battle + keys(3400, 28, 75, 28, 28, 28, 28, 28, 75, 28, 28, 28, 28, 28,
                                        step=160), (3650, 4260, 4790, 7100)
    yield "victory", battle + keys(3160, *([15, 72, 28, 28] * 25), step=67), (
        6300, 7200, 8500, 9750)

    yield "silent", load(2) + [(1230, 75, 300)], (1160, 1700)
    yield "toggle-audio", book + keys(1580, 77, 28, 77, 28, 75, 28), (1820, 2280, 2700)
    yield "save-ten", book + keys(1580, 80, 28, *([80] * 8), 28, 75, 28), (1860, 3020, 3210, 3600)
    yield "reload-ten", keys(700, 28, 28, *([80] * 9), 28, 75, 28, step=90), (1600, 1750, 2100)
    other = load(4) + [(1100, "m", 15, 10)]
    yield "dog-skills", other + [(1400, "m", 66, 24)] + keys(
        1610, 77, 28, 28, 80, 28, 77, 28, 28, 80, 80, 28, 28, step=144
    ), (1750, 2100, 2500, 3400)
    yield "materials", other + [(1400, "m", 142, 24)] + keys(
        1610, *([80] * 8), step=90
    ) + keys(2360, 28, 28, 28, 28, step=140), (1700, 2250, 2550, 2900)
    yield "waldo", load(4) + [(1100, 75, 600)] + [
        (t, "m", 225, 145) for t in range(3850, 4700, 128)
    ], (4020, 4580, 4800)
    yield "ghost", load(1) + [(t, "m", 280, 163) for t in range(1150, 4700, 128)], (2200, 4510)

    # Release and press again after changing rooms. Holding a direction
    # through a transition leaves the party standing at the new entrance.
    def walk(start, count, direction=77):
        return [(start + i * 140, direction, 126) for i in range(count)]

    yield "gallery", load(1) + walk(1150, 8) + walk(2270, 19, 72), (1950, 2500, 3500, 5000)
    forest = load(2) + walk(1150, 7)
    yield "bridge", forest + [(2150, 75, 25)] + walk(2325, 14, 72) + walk(4310, 26), (
        2200, 2925, 4325, 4760, 5220, 7200)
    yield "cats", forest + [(2150, 75, 42)] + walk(2342, 14, 72) + advance(4400, 5900), (
        2382, 4342, 4700, 5600, 7500)
    village = load(3) + walk(1150, 23) + [(4520, "m", 272, 135)]
    village += [(t, 57) for t in range(4950, 6900, 100)] + [(t, 57) for t in range(6950, 11700, 90)]
    yield "village", village + walk(11800, 12) + advance(13550, 15400), (
        2200, 3200, 4840, 5500, 7000, 9000, 13500, 14500, 15500)
    yield "retreat", battle + keys(3400, *([22, 15] * 12), step=130), (3600, 4020, 4560, 5500, 6800)
    yield "reverse", battle + [(3300, 42, 1600)] + keys(
        3400, *([15, 28, 29] * 6), step=116
    ), (3680, 4800, 5500)
    clicks = [(20, 10), (150, 100), (150, 73), (150, 73), (150, 100, 2),
              (245, 11), (245, 11), (150, 100, 2)]
    yield "portraits", battle + [(3380 + t * 175, "m", *p) for t, p in enumerate(clicks)], (
        3450, 3620, 3820, 4060, 4480, 4800)
    yield "mouse-target", battle + [(3300 + t * 128, "m", 220, 136) for t in range(28)], (
        3550, 3950, 4600, 6400, 7100)

    yield "volumes", book + keys(1580, 80, 77, 28) + [
        (2100 + i * 122, "m", x, y) for i, (x, y) in enumerate(
            [(187, 148), (187, 148), (155, 148), (187, 165), (187, 165), (155, 165)]
        )
    ], (2050, 2270, 2520, 2780)
    yield "discard", menu + keys(1400, 83, 75, 28, 80, 83, 75, 28, step=140), (1500, 1760, 2100, 2450)
    yield "keep", menu + keys(1400, 83, 28, 80, 83, 28), (1500, 1760, 1920, 2220)
    yield "pan", tab(194) + [
        (1600, "drag", 45, 60, 285, 160), (1800, "drag", 45, 60, 285, 160),
        (2000, "drag", 265, 145, 0, 0), (2200, "drag", 265, 145, 0, 0),
    ], (1700, 1900, 2100, 2300)
    yield "points", tab(115) + keys(1600, 77, 77, 75, 77, 28, 75, 28, step=140), (1680, 2020, 2250, 2690)
    yield "point-clicks", tab(115) + [
        (1590 + i * 122, "m", x, 64) for i, x in enumerate((145, 145, 80, 145))
    ] + keys(2110, 28, 75, 28, step=144), (1680, 2020, 2250, 2690)
    for points in (18, 19):
        yield f"research-{points}", tab(115) + keys(1600, 77, 28, 75, 28, 28, 28, 28, step=155), (
            1680, 1860, 2150, 2690, 3200)
    yield "electricity", other + [(1400, "m", 115, 24)] + keys(
        1600, 80, *([77] * 10), 28, 75, 28, 28, 28, step=115
    ), (1720, 2600, 3050, 3500, 4000)
    throw = battle + keys(3400, 28, 77, 28, step=160) + [(4100, 28)]
    throw += [(t, "m", 75, 128) for t in range(4270, 5300, 158)]
    for item in ("empty-bag", *ATTACK_ITEMS):
        yield item, throw, (3970, 4160, 4340, 4610, 4970, 5390, 6200)
        if item in ("fire", "pollen"):
            # Repeat the throw and keep issuing commands in the next round.
            follow = keys(5568, *([15, 72, 28, 28] * 45), step=67)
            yield item + "-follow", throw + follow, (10568, 17568)
        if item in ("fire", "pollen", "ice-ball"):
            # Change direction in the later battle menus after throwing.
            follow = keys(5568, *([28, 80, 28, 28, 15, 77, 28] * 104), step=65)
            yield item + "-orders", throw + follow, (11500, 24000, 39000, 54200)
