"""Normal keyboard routes from an unmodified launcher or a prepared slot."""

from .saves import bag, location, skill
from .smoke import LOAD, NEW, TITLE

UP, DOWN, LEFT, RIGHT, ENTER, ESC = 72, 80, 75, 77, 28, 1


def keys(start, *codes):
    return [(start + i * 500, code) for i, code in enumerate(codes)]


def confirm(start, count):
    return keys(start, *([ENTER] * count))


def menu(*codes):
    return LOAD + keys(18000, ENTER, *codes)


def book(*codes):
    return menu(ENTER, *codes)


def walk(count):
    return [(18000 + 1600 * i, RIGHT if i % 2 else LEFT, 1500) for i in range(count)]


# The original 1FA8 tests the F10 key during a step, before it checks the
# random encounter counter. Also walk to an encounter without this shortcut.
FIGHT = LOAD + [(17700, 68, 800), (17800, LEFT, 450)]
SAVE_TWO = book(DOWN, DOWN, DOWN, ENTER, RIGHT, ENTER, ENTER)


def field(archive):
    yield "walk", LOAD + walk(8) + confirm(33000, 28), 48000, {}
    yield "book-up", book(UP, ENTER, LEFT, ENTER), 24000, {}
    yield "exit", book(*([DOWN] * 6), ENTER, LEFT, ENTER), 25500, {}
    yield "settings", book(
        ENTER, DOWN, ENTER, DOWN, DOWN, DOWN, ENTER, RIGHT, RIGHT, ENTER,
        DOWN, ENTER, RIGHT, ENTER, DOWN, ENTER, RIGHT, ENTER, ESC,
    ), 28500, {}
    yield "status", menu(DOWN, ENTER, ENTER, *([DOWN] * 7), RIGHT, ENTER, DOWN, ENTER, ESC, ESC), 26000, bag(
        285, 148, 269, 295, 272, 300, 303, 305
    )
    for hp in (1, 2):
        yield f"poison-{hp}", LOAD + walk(4) + confirm(24500, 8), 29000, {0x10E: 0x200, 0x133: hp}
    for entry in (46, 54, 58, 110, 720, 828):
        moves = [(17800, UP, 3200), (21400, LEFT, 1900), (23500, DOWN, 2700), (26400, RIGHT, 2100)]
        yield f"walk-{entry}", LOAD + moves + confirm(29000, 14), 35800, location(archive, entry)
    for entry, tile in ((8, 0x25AE), (8, 0x4748), (8, 0x45E2), (10, 0x782A),
                        (12, 0x50D2), (14, 0x59CE), (46, 0x12C4), (8, 0x1F50),
                        (216, 0x5336), (720, 0x585C), (828, 0x2E18)):
        moves = [(21000, LEFT, 1500), (22600, RIGHT, 1500)]
        yield f"door-{entry}-{tile}", LOAD + keys(19600, ENTER, ESC) + moves, 24500, location(
            archive, entry, tile=tile
        )
    # MAP0 bit 14 routes tile events to the finite set of actions at 0F19.
    # Let dialogue finish and continue into any ensuing encounter.
    for entry, tile in (
        (8, 0x45E2), (288, 0x350), (288, 0x34E), (128, 0xBB6A), (128, 0x70BC),
        (188, 0xDA0), (284, None), (510, 0xF00), (668, 0x2884), (132, 0x7C96),
        (736, 0xDFB8), (650, 0x3B52), (800, 0x54E0), (872, 0x2338), (908, 0x9CEE),
    ):
        yield f"trigger-{entry}-{tile or 0}", LOAD + confirm(17400, 33), 34600, location(
            archive, entry, tile=tile
        )
    for entry in (10, 12, 54, 58, 828):
        yield f"actor-{entry}", LOAD + confirm(17500, 45), 40000, (
            location(archive, entry, actor=1) | {0x104: 3000}
        )
    for entry, actor in (
        (8, 4), (58, 4), (58, 5), (58, 6), (120, 3), (132, 2), (136, 7),
        (216, 2), (220, 1), (268, 3), (288, 1), (288, 2), (336, 10), (360, 1),
        (466, 1), (592, 1), (650, 1), (664, 1), (668, 1), (696, 5), (872, 1),
    ):
        yield f"scene-{entry}-{actor}", LOAD + confirm(18000, 53), 44000, location(
            archive, entry, actor=actor
        )
    for money in (24, 25):
        yield f"shop-{money}", LOAD + confirm(18500, 4), 20200, (
            location(archive, 46, actor=1) | {0x104: money}
        )
    yield "shop-confirm", LOAD + keys(
        18000, ENTER, ENTER, RIGHT, ENTER, ENTER, ENTER, ENTER, ENTER, ESC, ESC, ESC
    ) + confirm(25000, 15), 32000, location(archive, 46, actor=1) | bag(285, 286, 287) | {0x104: 500}
    # The original actor displays a trial message and exits via 5BFC.
    # Capture the message before the last confirmations return to DOS.
    yield "trial-message", LOAD + confirm(18000, 53), 21000, location(archive, 8, actor=5)


def inventory():
    yield "category", menu(RIGHT, ENTER, RIGHT, ENTER, DOWN, ENTER, ENTER, ENTER, ENTER), 23000, (
        bag(285, 286, 280, 68, 69, 70, 71, 72) | {0x3F1: b"\1"}
    )
    yield "field-unavailable", menu(LEFT, *([ENTER] * 5)), 23000, {0x173: bytes((5, 10, 20, 24, 40, 60))}
    yield "field-low", menu(LEFT, *([ENTER] * 6)) + confirm(22200, 4), 24500, {0x173: b"\x68", 0x133: 10}
    for item in (94, 148, 272, 278, 285, 292, 300):
        yield f"equip-{item}", menu(RIGHT, *([ENTER] * 7), ESC, ESC, ESC), 24500, (
            bag(item, 285, 295, 300) | {0x133: 10}
        )
    for item in (76, 78, 80, 83, 84, 243, 244, 277, 282, 283, 284, 287, 288, 289, 290, 294):
        yield f"medicine-{item}", menu(RIGHT, *([ENTER] * 8)), 24000, (
            bag(item, 68, 69, 70, 71, 72) | {0x133: 11, 0x13B: 20}
        )
    for item in (238, 241, 242, 256, 257, 264, 265, 266, 268):
        yield f"elixir-{item}", menu(RIGHT, *([ENTER] * 8)), 24000, (
            bag(item, 285) | {0x133: 11, 0x13B: 20}
        )
    for item in (117, 285, 316):
        # The story unlocks the pot by clearing 03F1h.
        yield f"pot-{item}", menu(RIGHT, ENTER, ENTER, DOWN, *([ENTER] * 4), DOWN,
                                  *([ENTER] * 8)), 27000, (
            bag(item, 286, 68, 69) | {0x3F1: b"\0"}
        )
    for first, second in ((285, 286), (117, 117), (316, 351), (68, 69)):
        choose = menu(RIGHT, ENTER, ENTER, ENTER, ENTER, DOWN, ENTER, DOWN, ENTER, ENTER, ENTER)
        yield f"combine-{first}", choose + keys(23500, DOWN, ENTER) + confirm(24500, 30), 39700, (
            bag(first, second, 68, 69) | {0x3F1: b"\0"}
        )
    for action in (UP, RIGHT):
        yield f"inspect-{action}", menu(RIGHT, ENTER, ENTER, ENTER, ENTER, action, ENTER, LEFT,
                                        ENTER, ENTER, ENTER, ENTER), 24300, bag(117, 20, 285)
    for number in (9, 45, 46, 50, 63, 98, 99, 104):
        yield f"field-skill-{number}", menu(LEFT, *([ENTER] * 6)) + confirm(22200, 4), 24500, (
            skill(number) | {0x133: 10}
        )


def battles(archive):
    yield "venom", FIGHT + confirm(22000, 37), 40500, {0x10E: 0x200}
    # Allow the enemy's three temporary effect counters at 0C11 to tick.
    for number in (4, 6, 32):
        yield f"duration-{number}", FIGHT + keys(22000, LEFT) + confirm(22500, 38), 42000, {
            0x137: 15, 0x13B: 180, 0x13D: 180, 0x173: bytes([number]),
        }
    # FIG 2105 compares the leader's level with the enemy's level plus seven.
    for level in (14, 15):
        yield f"level-{level}", FIGHT + keys(22000, LEFT) + confirm(22500, 36), 40700, {
            0x137: level, 0x173: bytes([58]),
        }
    yield "skill-low", FIGHT + keys(22000, LEFT) + confirm(22500, 27), 35600, {0x173: bytes([36])}
    # Select an ally for the first action, then defend with both companions.
    yield "guard", FIGHT + keys(22000, LEFT, ENTER, ENTER, ENTER, DOWN, ENTER, LEFT, ENTER,
                                DOWN, ENTER, LEFT, ENTER) + confirm(36200, 38), 55500, (
        skill(9) | {0x133: 21}
    )
    yield "escape", FIGHT + keys(22000, *([DOWN, ENTER, RIGHT, ENTER] * 3)) + confirm(28000, 35), 45000, {}
    yield "focus", FIGHT + keys(22000, ENTER, RIGHT, ENTER, DOWN, ENTER,
                                ENTER, ENTER, RIGHT, ENTER) + confirm(26500, 27), 39000, {}
    yield "four", FIGHT + confirm(22000, 38), 41000, {0x10: 4, 0x49C: 0x1014}
    # In 110 the defeat animation ends after the other encounters have returned.
    yield "encounter-110", FIGHT + confirm(22000, 145), 95000, location(archive, 110)
    for entry in (12, 14, 540, 828):
        yield f"encounter-{entry}", FIGHT + confirm(22000, 102), 74000, location(archive, entry)
    for entries, hp, cursor, turns, end in (
        ((110, 180, 216, 540, 720, 828), 360, 0x1020, 103, 74000),
        ((110, 800), 600, 0x1004, 132, 89000),
    ):
        party = {0x133 + 159 * k + j: hp for k in range(4) for j in (0, 2)}
        for entry in entries:
            yield f"party-{entry}-{hp}", FIGHT + confirm(22000, turns), end, (
                location(archive, entry) | {0x10: 4, 0x49C: cursor} | party
            )
    # Action -> pot. Hold everything but the saved random cursor constant
    # for a successful catch and a failed attempt against the same opponent.
    capture = FIGHT + keys(22000, DOWN, ENTER, UP)
    for cursor in (0x1002, 0x1016):
        yield f"capture-{cursor}", capture + confirm(23500, 56), 52000, {
            0x3F1: b"\0", 0x49C: cursor,
        }
    for entry in (268, 288, 510, 650, 908):
        yield f"capture-map-{entry}", capture + confirm(23500, 49), 48500, (
            location(archive, entry) | {0x3F1: b"\0"}
        )
    for item in (84, 110, 242, 256, 264, 265, 266, 268, 293, 316, 351):
        yield f"summon-{item}", FIGHT + keys(22000, RIGHT) + confirm(22500, 26), 35500, (
            bag(item, 285) | {0x133: 12, 0x13B: 520, 0x13D: 520, 0x15B: 520, 0x15D: 520}
        )
    for item in (55, 67, 197, 202, 285, 292):
        yield f"item-{item}", FIGHT + keys(22000, RIGHT) + confirm(22500, 26), 35500, (
            bag(item, 285) | {0x133: 12}
        )
    for item in (76, 78, 80, 83, 244, 283, 284, 286, 287, 289, 290, 294):
        yield f"cure-{item}", FIGHT + keys(22000, RIGHT) + confirm(22500, 27), 35000, (
            bag(item, 285) | {0x133: 10, 0x13B: 20, 0x10E: 0x200}
        )
    # Select the first ability, choose the target and play through its effect.
    # These are indices in FIG's 20-byte ability table, not handler numbers.
    for number in (
        4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23,
        24, 25, 26, 28, 29, 30, 32, 33, 35, 36, 38, 42, 45, 46, 47, 48, 50, 52, 53, 54, 55, 58,
        61, 63, 64, 70, 71, 74, 76, 77, 78, 79, 85, 89, 90, 92, 95, 96, 102, 104, 106,
    ):
        yield f"skill-{number}", FIGHT + keys(22000, LEFT) + confirm(22500, 27), 35600, (
            skill(number, herbs=number >= 40) | {0x133: 32}
        )
    yield "skill-no-herbs", FIGHT + keys(22000, LEFT) + confirm(22500, 27), 35600, (
        skill(48) | {0x133: 32}
    )
    for number in (44, 49, 57, 59, 60, 67, 73, 75, 83, 84, 86, 91, 94, 101, 103, 107):
        yield f"skill-{number}", FIGHT + keys(22000, LEFT) + confirm(22500, 40), 43000, (
            skill(number, herbs=True) | {0x133: 32}
        )


def cases(archive):
    yield "opening", NEW + confirm(18000, 420), 236000, {}
    yield "naming", TITLE + keys(10500, ENTER) + keys(
        14900, ENTER, RIGHT, RIGHT, RIGHT, RIGHT, RIGHT, DOWN, ENTER, DOWN, ENTER, ESC
    ), 23000, {}
    yield "colors", keys(500, UP, DOWN, ENTER, DOWN, ENTER, UP, ENTER) + keys(11000, ENTER), 12000, {}
    yield "cancel", LOAD[:6] + keys(12500, ESC) + keys(14000, UP, DOWN, ENTER, LEFT, ENTER, ENTER), 19000, {}
    yield "save", SAVE_TWO, 23500, {}
    yield "attack", FIGHT + confirm(22000, 25), 36500, {}
    yield from field(archive)
    yield from inventory()
    yield from battles(archive)
