"""Campaign replays. Every route enters slot one from the title screen."""

import struct
from dataclasses import dataclass

from . import saves
from .verify import automatic, click, enter, load, select


@dataclass(frozen=True)
class Scene:
    name: str
    save: bytes
    events: str
    end: int
    stage: int = 1
    turn: int = 1
    volume: int = 40


def taps(t, x, y, interval=88, count=1):
    return "".join(click(t + i * interval, x, y) for i in range(count))


def frames(*ticks):
    return "".join(f"{t} f\n" for t in ticks)


def controls(t, *actions):
    """Capture the result of each click or Esc. A third coordinate gives the delay."""
    events = ""
    for action in actions:
        if action == "esc":
            events += f"{t} k 1 1\n{t + 8} k 1 0\n"
            t += 88
        else:
            x, y, *delay = action
            events += click(t, x, y)
            t += delay[0] if delay else 88
        events += frames(t)
    return events, t + 22


def keyboard(base):
    # Use the same arrows in three different contexts. On the battlefield
    # they scroll the map, in the menus they change the highlighted command.
    cycle = (77, 77, 75, 75, 57, 1, 1)
    back = (75, 75, 75, 57, 1, 1)
    navigation = (71, 72, 73, 75, 77, 79, 80, 81, 82, 83)
    move = enter(1) + click(2030, 133, 136)
    for name, start, keys in (
        ("map-cycle", move, cycle),
        ("map-keys", move, navigation),
        ("map-enter", move, (28, 80, 28, 1, 1)),
        ("map-cancel", move, (1, 1, 72, 72, 57, 1)),
        ("map-left", move, back),
        ("unit-cycle", enter(1), cycle),
        ("command-scroll", load(1), (72, 80, 72, 57, 1, 1)),
        ("command-left", load(1), back),
        ("unit-keys", enter(1), navigation),
    ):
        events = start
        t = 2280
        for key in keys:
            events += f"{t} k {key} 1\n{t + 45} k {key} 0\n" + frames(t + 110)
            t += 149
        yield Scene(name, base, events, t + 90)


def menus(base):
    def visit(name, save, x, *actions):
        start = select(1) + click(1630, 159, 130) + click(1755, x, 149)
        events, end = controls(2205, *actions)
        return Scene(name, save, start + events, end)

    town = saves.intermission(base)
    stock = saves.inventory(town)
    yield visit(
        "trade",
        town,
        135,
        (39, 133),
        (132, 112),
        (198, 83),
        "esc",
        (39, 154),
        (130, 110),
        (198, 82),
        (210, 90),
        (130, 113),
        (196, 84),
        "esc",
        "esc",
    )
    yield visit(
        "donation",
        town,
        159,
        (39, 143),
        (221, 125, 268),
        (180, 108, 208),
        "esc",
        (39, 127, 168),
        "esc",
        (39, 166),
    )
    for gold in (0, 25000):
        yield visit(
            f"revive-{gold}",
            saves.casualty(base, gold),
            159,
            (39, 125, 160),
            (123, 91),
            (207, 87, 268),
            (157, 159),
        )
    yield visit(
        "gear",
        stock,
        111,
        (174, 29),
        (90, 91),
        (90, 89),
        (75, 109),
        (85, 69),
        "esc",
        (127, 84),
        (146, 87),
    )
    yield visit(
        "transfer",
        stock,
        207,
        (160, 25),
        (145, 53),
        (154, 67),
        (175, 77),
        (140, 142),
        "esc",
        (46, 65),
    )
    yield visit(
        "pack", town, 207, (163, 31), (142, 65), (145, 33), (166, 55), "esc", "esc"
    )
    yield visit(
        "inspect", town, 111, (53, 66, 178), (53, 66, 168), (173, 48, 168), (147, 104)
    )
    yield visit("roster", town, 183, (60, 28, 168), (74, 145, 188), "esc", "esc")

    def command(name, *actions):
        events, end = controls(2270, *actions)
        return Scene(
            name, base, load(1) + events, end, volume=37 if name == "settings" else 40
        )

    yield command(
        "party",
        (155, 59),
        (156, 73),
        (51, 38),
        (51, 38),
        (55, 32),
        (248, 42),
        (307, 190),
        "esc",
        (145, 138),
        (158, 77),
    )
    yield command(
        "map", (155, 57), (158, 95), (108, 79), (141, 137), "esc", (82, 56), "esc"
    )
    yield command(
        "options", (155, 100), (160, 130, 208), (158, 60, 188), (155, 89, 188), "esc"
    )
    yield command(
        "settings",
        (155, 102),
        (155, 86),
        (155, 106),
        (155, 129),
        (184, 66),
        (144, 75),
        (151, 111),
        (168, 128),
        (156, 151),
        "esc",
        (161, 150),
        (142, 125),
    )
    yield command(
        "system",
        (159, 102, 168),
        "esc",
        (158, 57, 188),
        (157, 73, 208),
        (157, 76, 218),
        "esc",
    )

    def battle(name, save, *actions):
        events, end = controls(2030, *actions)
        return Scene(name, save, enter(1) + events, end)

    mage = saves.caster(saves.skirmish(base))
    yield battle(
        "status",
        mage,
        (177, 136),
        (254, 150),
        (156, 138),
        "esc",
        (232, 150),
        (161, 111),
        "esc",
        (210, 153),
    )
    yield battle(
        "spellbook",
        mage,
        (131, 135),
        (169, 135),
        (224, 74),
        (219, 129),
        (217, 113),
        "esc",
        (206, 73),
        (196, 91),
    )
    yield battle(
        "manual",
        saves.skirmish(base),
        (146, 135),
        (160, 134),
        (135, 102),
        (141, 110),
        (160, 135, 400),
    )
    yield battle(
        "herb",
        saves.wounded(bytearray(base)),
        (155, 138),
        (154, 133),
        (145, 56),
        (159, 112),
        (160, 112),
        (171, 113),
        "esc",
    )
    yield battle(
        "move",
        base,
        (132, 136),
        (130, 106),
        (158, 133),
        (117, 92),
        (162, 110),
        (165, 147),
    )
    yield battle(
        "unit", base, (185, 139, 188), (157, 136, 188), (75, 73, 168), (136, 157)
    )
    yield battle(
        "cancel",
        base,
        (136, 136, 188),
        (160, 108, 188),
        (112, 135, 178),
        (145, 131, 168),
        "esc",
        "esc",
    )
    details = enter(1)
    t = 2030
    for x, y in (
        (161, 110),
        (160, 110),
        (191, 121),
        (160, 111),
        (160, 112),
        (162, 109),
    ):
        details += click(t, x, y, 1 if y == 111 else 2) + frames(t + 88)
        t += 88
    yield Scene("details", base, details, t + 22)


def battles(base, stages):
    auto = load(1) + click(2270, 155, 126) + click(2400, 199, 147)
    first = saves.decisive_battle(base)
    travel = (
        auto
        + taps(2900, 150, 158, 40, 35)
        + frames(4300, 4550, 4900)
        + taps(5350, 145, 156, 40, 35)
    )
    yield Scene(
        "next-chapter",
        first,
        travel
        + click(6810, 264, 18)
        + taps(6990, 140, 163, 40, 89)
        + frames(10550, 10750, 11090),
        11112,
        2,
    )
    preview, end = controls(
        6800, (222, 17, 238), (109, 65, 238), (263, 15, 238), (183, 17, 488)
    )
    yield Scene("preview", first, travel + preview + frames(end + 258), end + 280, 2)
    yield Scene(
        "turn-limit",
        saves.last_turn(base),
        auto
        + frames(2940)
        + taps(3370, 157, 166, 100, 5)
        + frames(3870, 4110, 4460, 4860),
        4882,
        1,
        100,
    )
    for role in (97, 1, 3):
        promote = (
            auto
            + taps(3050, 150, 158, 135, 2)
            + frames(3320)
            + taps(3440, 71, 80, 125, 2)
            + frames(3690)
            + click(3900, 274, 125)
            + frames(3988, 4168)
            + taps(4168, 154, 152, 105, 12)
            + frames(5428, 5928)
        )
        yield Scene(
            f"promotion-{role}", saves.veteran(base, role), promote, 5950, turn=2
        )
    shot = (
        enter(1)
        + click(2030, 130, 136)
        + frames(2118)
        + click(2118, 161, 135)
        + "2206 m 111 88 0\n"
        + frames(2294)
        + click(2294, 112, 86)
        + frames(2382, 2562, 2862)
    )
    for role, weapon in ((9, 47), (10, 60)):
        yield Scene(f"shoot-{weapon}", saves.archer(base, role, weapon), shot, 2884)
    mage = saves.caster(saves.skirmish(base, 3), [1])
    yield Scene(
        "auto-magic",
        mage,
        auto
        + frames(2540, 2690, 2840, 3020, 3200)
        + taps(3440, 150, 165, 50, 24)
        + frames(4640, 5140),
        5162,
        turn=2,
    )
    final = saves.decisive_battle(base, stages)
    for x in (173, 188):
        ending = (
            auto
            + taps(2980, 150, 157, 38, 45)
            + frames(4690, 4890, 5190, 5540)
            + taps(5540, 150, 157, 42, 45)
            + frames(7430)
            + click(8000, x, 173)
            + frames(8140)
            + taps(8300, 152, 145, 40, 42)
            + frames(9980, 10380, 10880, 11580)
            + taps(11580, 153, 165, 70, 15)
            + frames(12630)
        )
        yield Scene(f"ending-{x}", final, ending, 12652, 52)


def spells(base):
    # Six rows of seven spells. The last row has only four summons and
    # goes straight to confirmation. The others need a tile.
    for number in range(1, 47):
        school, slot = divmod(number - 1, 7)
        save = saves.caster(saves.wounded(saves.skirmish(base, 3)), [school])
        cast = (
            enter(1)
            + click(2030, 130, 136)
            + click(2118, 168, 136)
            + click(2206, 91 + 17 * slot, 90)
        )
        t = 2291
        if school != 6:
            friendly = number in (2, 9, 16, 19, 20, 23, 26) or school == 5
            x, y = (160, 112) if friendly else (143, 118)
            cast += f"{t} m {x} {y} 0\n" + click(t + 38, x, y)
            t += 126
        cast += (
            frames(t)
            + click(t, 176, 157)
            + frames(t + 90, t + 240, t + 460, t + 740, t + 990)
        )
        yield Scene(f"spell-{number:02}", save, cast, t + 1012)


CHAPTERS = (3, 4, 5, 6, 7, 8, *range(11, 34))


def enter_formation():
    return (
        select(1)
        + click(1630, 159, 130)
        + click(1755, 87, 149)
        + taps(2120, 150, 147, 42, 42)
    )


def deploy(base, chapter, target=None):
    start = enter_formation()
    if chapter == 2:
        events, end = controls(
            3884, (226, 21), (165, 146), (160, 122), "esc", (102, 60), (181, 22)
        )
        return Scene("formation", saves.intermission(base), start + events, end, 2)
    events = (
        start
        + frames(3884)
        + click(3884, 265, 18)
        + frames(4004)
        + taps(4004, 150, 155, 35, 64)
        + frames(6244, 6494)
    )
    return Scene(
        f"deploy-{chapter:02}",
        saves.intermission(base, chapter),
        events,
        6516,
        target or chapter,
    )


def auto_start():
    return (
        select(1)
        + click(2020, 150, 151)
        + "2118 k 1 1\n2126 k 1 0\n2236 k 1 1\n2244 k 1 0\n"
        + frames(2356)
        + click(2356, 155, 126)
        + click(2486, 199, 147)
        + frames(2631, 3011, 3421)
    )


def extended(save, chapter):
    # Reopen the actual deployment slot. Check level-up, defeat and
    # returning to the command menu at the same intervals on each map.
    events = auto_start()
    for t in range(3871, 35600, 5800):
        events += taps(t, 155, 162, 47, 78) + automatic(t + 4050) + frames(t + 5160)
    turn = {13: 4, 21: 2, 24: 4, 46: 2}[chapter]
    return Scene(f"extended-{chapter}", save, events + frames(39100), 39122, chapter, turn)


def fight(save, chapter):
    # Outcomes vary with the initial armies. A defeat returns to the slot
    # picker with the original turn number. Frame checks cover both outcomes.
    advanced = {3, 5, 6, 7, 8, 11, 12, 13, 20, 21, 22, 24, 27, 37, 41, 42, 44, 46}
    turn = 2 if chapter in advanced else 1
    events = auto_start() + taps(3871, 155, 162, 47, 40) + frames(5751, 6351)
    if chapter in (6, 13, 16, 18, 22, 23, 24, 26, 28, 33):
        events += taps(6390, 155, 162, 47, 110) + frames(11560, 12160)
        return Scene(f"fight-{chapter:02}", save, events, 12182, chapter, turn)
    return Scene(f"fight-{chapter:02}", save, events, 6373, chapter, turn)


CAVES = range(36, 47)
EXTRA_CHAPTERS = (9, 10, 34, *CAVES)


def routes(base, stages):
    # Chapters nine and ten start combat directly. Chapter 34 has a narrower
    # town menu. The intervening story scenes lead to formation selection.
    for chapter, target in (
        (9, 9),
        (10, 10),
        (47, 7),
        (48, 4),
        (49, 8),
        (50, 8),
        (51, 23),
    ):
        events = (
            select(1)
            + frames(1630)
            + click(1630, 158, 155)
            + frames(1765)
            + taps(1765, 150, 147, 45, 54)
            + frames(4195)
            + taps(4195, 150, 158, 40, 44)
            + frames(5955)
        )
        if chapter == 47:
            yield deploy(base, chapter, target)
            continue
        yield Scene(
            f"deploy-{chapter:02}",
            saves.intermission(base, chapter),
            events,
            5977,
            target,
        )
    events = (
        select(1)
        + click(1630, 159, 130)
        + frames(1755)
        + click(2000, 98, 149)
        + taps(2365, 150, 147, 42, 52)
        + frames(4549)
        + click(4549, 265, 18)
        + frames(4669)
        + taps(4669, 150, 155, 35, 64)
        + frames(6909, 7159)
    )
    yield Scene("deploy-34", saves.intermission(base, 34), events, 7181, 34)
    # Win, accept the cave prompt, read the new objective and enter battle.
    cave = (
        load(1)
        + click(2270, 155, 126)
        + click(2400, 199, 147)
        + taps(2900, 150, 158, 40, 28)
        + frames(4020, 4270, 4620, 5070)
        + taps(5070, 150, 158, 40, 23)
        + frames(5990)
        + click(6120, 173, 54)
        + frames(6360)
        + taps(6360, 150, 147, 42, 45)
        + frames(8250)
        + click(8250, 264, 17)
        + frames(8370)
        + taps(8370, 151, 160, 40, 38)
        + frames(9890)
    )
    for chapter in CAVES:
        yield Scene(
            f"deploy-{chapter:02}",
            saves.found_cave(base, stages, chapter),
            cave,
            9912,
            chapter,
        )


def items(base):
    # Aim at the wounded hero, wait for the cursor, confirm and inspect the result.
    use = (
        enter(1)
        + click(2030, 155, 138)
        + click(2118, 154, 133)
        + click(2206, 145, 56)
        + "2294 m 160 112 0\n"
        + frames(2346)
        + click(2346, 160, 112)
        + frames(2434)
        + click(2434, 176, 157)
        + frames(2522, 2672, 2922)
        + click(2922, 124, 97)
        + frames(3010)
        + click(3010, 156, 134)
        + frames(3098)
    )
    for item in (
        203,
        204,
        205,
        206,
        207,
        208,
        211,
        212,
        213,
        217,
        218,
        219,
        220,
        221,
        222,
        223,
        224,
        225,
    ):
        yield Scene(f"item-{item}", saves.potion(base, item), use, 3120)


def follow_turn(save, chapter, turn):
    name = f"round-{chapter}-{turn}"
    if turn == 3 and chapter != 13:
        events = auto_start() + taps(3871, 155, 162, 47, 70) + frames(7161, 7401)
        return Scene(name, save, events, 7423, chapter, 3 if chapter in (41, 46) else 4)
    if turn >= 5:
        events = (
            load(1)
            + click(2270, 155, 126)
            + click(2400, 199, 147)
            + taps(2800, 155, 162, 47, 110)
            + frames(7970, 8570)
            + taps(8570, 155, 162, 47, 110)
            + frames(13740)
        )
        return Scene(name, save, events, 13762, chapter, 6)
    events = (
        auto_start()
        + taps(3871, 155, 162, 47, 110)
        + frames(9041, 9641)
        + taps(9641, 155, 162, 47, 110)
        + frames(14811)
    )
    result = turn if chapter in (8, 21, 22) else turn + 1
    return Scene(name, save, events, 14833, chapter, result)


def chapter_outcomes(deployed):
    # Keep the last enemy from each real deployment, one row above the
    # first ally. Preserve its identity for the chapter-specific dialogue.
    for chapter, target in ((6, 7), (10, 10), (15, 15), (19, 19), (26, 26),
                            (28, 29), (30, 31), (43, 24), (44, 30)):
        save = saves.decisive_battle(deployed(chapter))
        allies, enemies = saves.armies(save)
        x, y = struct.unpack_from("<ii", save, saves.HERO + 29)
        occupied = {struct.unpack_from("<ii", save, unit + 29) for unit in allies}
        if (x, y - 1) in occupied:
            raise ValueError(f"Blocked enemy position in chapter {chapter}")
        struct.pack_into("<ii", save, enemies[0] + 29, x, y - 1)
        start = (
            load(1)
            + click(2270, 155, 126)
            + click(2400, 199, 147)
            + taps(2900, 150, 158, 40, 35)
            + frames(4300, 4550, 4900)
            + taps(5350, 145, 156, 40, 35)
            + frames(6800, 7200)
        )
        name = f"outcome-{chapter}"
        if chapter in (10, 30, 43, 44):
            yield Scene(name, save, start, 7222, target, 2 if chapter == 10 else 1)
            continue
        for option in range(2 if chapter in (15, 19, 26) else 1):
            events = start
            if chapter in (15, 19):
                events += click(7300, 173 if option else 189, 173) + frames(7420, 7800)
            elif chapter == 26:
                events += taps(7300, 71 + 54 * option, 80, 125, 2)
                events += frames(7570) + click(7720, 274, 125) + frames(7880)
            else:
                events += frames(7550)
            events += taps(8000, 148, 158, 50, 65) + frames(11250, 11750)
            end = 11772
            if chapter == 28:
                events += taps(11850, 149, 159, 45, 110) + frames(16800, 17100)
                events += taps(17100, 149, 159, 45, 110) + frames(22050, 22500)
                end = 22522
            result = 20 if chapter == 19 and not option else target
            yield Scene(f"{name}-{option}", save, events, end, result, 2 if chapter == 15 else 1)

    for chapter, accept, target in ((36, False, 36), (36, True, 48), (38, True, 50)):
        events = (
            load(1)
            + "2250 m 155 146 0\n"
            + click(2360, 155, 146)
            + frames(2460)
            + click(2550, 199 if accept else 215, 168)
            + frames(2680, 2980)
            + taps(3180, 147, 157, 50, 55)
            + frames(5930, 6230)
        )
        yield Scene(f"retreat-{chapter}-{int(accept)}", deployed(chapter), events, 6252, target)


def advanced(base):
    # Teleport has two separate targets and moves confirmation to the top
    # of the screen. Pick the hero, a free destination and then confirm.
    events = (
        enter(1)
        + click(2030, 130, 136)
        + click(2118, 168, 136)
        + "2206 m 159 90 0\n"
        + frames(2251)
        + click(2251, 159, 90)
        + "2336 m 160 112 0\n"
        + click(2374, 160, 112)
        + frames(2462)
        + "2462 m 176 157 0\n"
        + click(2502, 176, 157)
        + frames(2592)
        + "2592 m 182 34 0\n"
        + click(2630, 182, 34)
        + frames(2720, 2870, 3090, 3370, 3620)
    )
    yield Scene(
        "teleport",
        saves.caster(saves.wounded(saves.skirmish(base, 3)), [0]),
        events,
        3642,
    )
    # A second automatic turn against the enemy commander at close range.
    events = (
        load(1)
        + click(2270, 155, 126)
        + click(2400, 199, 147)
        + taps(2980, 150, 157, 38, 38)
        + frames(4424)
        + automatic(4524)
        + frames(4924, 5324, 5824)
        + taps(6324, 154, 156, 38, 26)
        + frames(7312, 7612)
    )
    yield Scene("duel", saves.skirmish(base), events, 7634, turn=3)
    events, end = controls(
        2030,
        (130, 136),
        (160, 109),
        (143, 136),
        (159, 108),
        (170, 137),
        (160, 107),
        (157, 136),
    )
    yield Scene(
        "move-caster",
        saves.caster(saves.wounded(bytearray(base)), [0, 1], role=97),
        enter(1) + events,
        end,
    )
    events = (
        select(1)
        + frames(1630)
        + click(1630, 158, 155)
        + frames(1765)
        + taps(1765, 150, 147, 45, 54)
        + frames(4195)
        + taps(4195, 150, 158, 40, 44)
        + frames(5955)
    )
    yield Scene("last-battle", saves.intermission(base, 35), events, 5977, 35)


def panels(base):
    gear = saves.caster(saves.inventory(base), [], 93)
    mage = saves.caster(saves.inventory(saves.skirmish(base, 3)))

    def inspect(name, save, *actions):
        events, end = controls(2030, *actions)
        return Scene(name, save, enter(1) + events, end)

    yield inspect(
        "shield",
        gear,
        (166, 137),
        (168, 140),
        (147, 131),
        (127, 91),
        (157, 109),
        (150, 72),
        (142, 95),
        "esc",
    )
    yield inspect(
        "sword",
        gear,
        (166, 137),
        (168, 140),
        (147, 59),
        (152, 78),
        (150, 93),
        "esc",
        "esc",
    )
    yield inspect(
        "spell-help",
        mage,
        (177, 136),
        (254, 150),
        (230, 157),
        (162, 116),
        (228, 152),
        "esc",
        "esc",
        "esc",
    )
    yield inspect(
        "skill",
        mage,
        (177, 136),
        (210, 151),
        (186, 126),
        (146, 63),
        (196, 74),
        "esc",
        (234, 154),
        (171, 87),
    )

    hover = enter(1) + "2030 k 1 1\n2038 k 1 0\n2118 f\n2118 m 142 118 0\n2206 f\n"
    events, end = controls(2294, (142, 118), (250, 145), "esc")
    yield Scene(
        "enemy-stats",
        mage,
        hover + click(2206, 142, 118, 2) + frames(2294) + events,
        end,
    )
    events, _ = controls(2206, (142, 118), (143, 118), (161, 136), (165, 114))
    yield Scene(
        "enemy-watch",
        mage,
        hover
        + events
        + click(2558, 139, 109, 2)
        + frames(2646)
        + "2646 k 1 1\n2654 k 1 0\n2734 f\n",
        2756,
    )

    overview = load(1) + click(2270, 155, 59) + click(2358, 156, 73) + frames(2446)
    events = (
        overview
        + click(2446, 22, 35)
        + frames(2534)
        + taps(2534, 301, 180, 56, 7)
        + frames(2926)
        + taps(2926, 304, 187, 65, 7)
        + frames(3381)
        + click(3381, 143, 83)
        + frames(3469)
        + click(3469, 119, 79, 2)
        + frames(3557)
        + "3557 k 1 1\n3565 k 1 0\n3645 f\n"
    )
    yield Scene("unit-list", base, events, 3667)
    events = (
        overview
        + taps(2446, 307, 187, 51, 7)
        + frames(2803)
        + taps(2803, 307, 187, 51, 7)
        + frames(3160)
        + taps(3160, 309, 8, 51, 4)
        + frames(3364)
        + click(3364, 85, 89)
        + frames(3452)
        + click(3452, 94, 90)
        + frames(3540)
        + click(3540, 104, 40, 2)
        + frames(3628)
        + "3628 k 1 1\n3636 k 1 0\n3716 f\n"
    )
    yield Scene("scroll", base, events, 3738)

    town = select(1) + click(1630, 159, 130)
    for name, save, x, actions in (
        (
            "poor",
            saves.intermission(base, gold=0),
            135,
            (
                (39, 133),
                (132, 112),
                (198, 83),
                "esc",
                (39, 154),
                (130, 110),
                (198, 82),
                (210, 90),
                (130, 113),
                (196, 84),
                "esc",
                "esc",
            ),
        ),
        (
            "sell-stock",
            saves.inventory(saves.intermission(base)),
            135,
            (
                (39, 154),
                (206, 83),
                (199, 107),
                (136, 114),
                (197, 84),
                (126, 109),
                (196, 86),
                (175, 84),
                (136, 110),
                (199, 82),
            ),
        ),
        (
            "revive-empty",
            saves.intermission(base),
            159,
            ((39, 126), (148, 73), (166, 103), "esc", (39, 145), (222, 124, 288)),
        ),
        (
            "revive-cancel",
            saves.casualty(base, 0),
            159,
            ((39, 128, 208), (142, 55), (152, 87), (170, 106), (139, 161)),
        ),
        (
            "town-armor",
            saves.inventory(saves.intermission(base)),
            111,
            (
                (174, 29),
                (90, 91),
                (103, 68),
                (137, 95),
                (125, 70),
                "esc",
                (110, 104),
                (147, 69),
                "esc",
            ),
        ),
        (
            "town-items",
            saves.inventory(saves.intermission(base)),
            207,
            (
                (160, 25),
                (168, 101),
                (192, 109),
                (166, 126),
                (142, 110),
                (174, 139),
                "esc",
                "esc",
            ),
        ),
    ):
        events, end = controls(2205, *actions)
        yield Scene(name, save, town + click(1755, x, 149) + events, end)
