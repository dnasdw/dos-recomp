"""Exercise field controls, item effects and summoning from the campaign save."""

import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from common import replay
from common.dos import dos_file, word

from ..generate import BASE, DATA
from . import reference
from .checkpoints import HERO, checkpoint
from .smoke import play, prepare

LOAD = (800, 211, 214)
FIELD = (2350, 12, 16)
BAG = (531, 10)
SETTINGS = (558, 10)
MEDICINE = 0x8B


@dataclass
class Case:
    name: str
    slot: bytes
    actions: list
    hits: int
    maps: tuple = (5,)
    conditional: bool = False
    keys: tuple = ()
    until: int | None = None
    saved: bytes | None = None
    dialogue: tuple | None = None
    trade: tuple | None = None
    position: tuple | None = None


def enter(start, end, step=350):
    return [(t, 28) for t in range(start, end, step)]


def click(t, x, y, button=1):
    return [(t - 80, x, y, 0), (t, x, y, button), (t + 160, x, y, 0)]


def field_actions():
    return [LOAD, FIELD] + enter(3700, 11350)


def commands(*choices):
    actions = field_actions()
    for i, choice in enumerate(choices):
        t = 11800 + 1300 * i
        if isinstance(choice, int):
            actions.append((t, choice))
        else:
            actions.extend(click(t, *choice))
    return actions + [(21000, 1)]


def entrances(source):
    # Each pair differs only in the bit read by E5 02 at the map entrance.
    # The two counts are damage results with the bit clear and set.
    pairs = (
        (258, 48, 48, 0x1F, 0x40, 0, 0),
        (282, 20, 80, 0x0D, 0x02, 57, 54),
        (437, 34, 47, 0x07, 0x02, 10, 15),
        (445, 48, 48, 0x07, 0x08, 0, 3),
        (513, 64, 80, 0x7F, 0x80, 0, 36),
        (579, 60, 48, 0x1F, 0x20, 0, 0),
        (605, 32, 32, 0x7D, 0x02, 0, 0),
        (683, 44, 48, 0x0B, 0x80, 34, 0),
        (702, 60, 88, 0x09, 0x01, 0, 0),
        (771, 64, 80, 0x1D, 0x01, 45, 45),
    )
    actions = [LOAD, FIELD] + enter(3700, 13900)
    for area, x, y, flag, bit, off, on in pairs:
        base = bytearray(source)
        base[0x280 + flag] &= ~bit
        for active, count in enumerate((off, on)):
            slot = checkpoint(base, area, x, y, flag=flag, mask=bit * active, party=True)
            maps = (258, 80) if area == 258 else (area,)
            if area == 445 and active:
                maps = (445, 446)
            yield Case(f"field-{area}-{active}", slot, actions, count, maps, conditional=True)

    for maps, x, y, count in (
        ((284, 285), 40, 112, 0), ((291,), 40, 84, 43), ((329,), 40, 56, 43),
        ((351,), 24, 120, 34), ((353,), 24, 120, 20), ((421,), 32, 32, 0),
        ((423, 66), 48, 48, 13), ((444, 552), 20, 48, 0),
        ((453, 454), 64, 72, 18), ((638,), 64, 16, 34),
    ):
        slot = checkpoint(source, maps[0], x, y, party=True)
        yield Case(f"field-{maps[0]}-0", slot, actions, count, maps)


def controls(source):
    # Hold Space, F1, F3, F6, keypad Up or a dedicated cursor key.
    # MAIN's INT 15h handler distinguishes E0-prefixed make and break codes.
    slot = checkpoint(source, 11, 48, 48, party=True)
    for scan, extended, count in (
        (57, False, 49), (59, False, 14), (61, False, 53), (64, False, 0),
        (72, False, 41), (72, True, 0), (77, True, 0), (80, True, 0),
    ):
        keys = ((11800, scan), (12850, scan | 0x80))
        if extended:
            keys += ((11799, 0xE0), (12849, 0xE0))
        name = f"key-{scan}-{'extended' if extended else 'plain'}"
        yield Case(name, slot, field_actions(), count, (11,), keys=keys, until=20700)

    for area, x, y, count in (
        (3, 506, 343, 11), (17, 506, 343, 79), (18, 320, 240, 0), (18, 80, 64, 0),
    ):
        slot = checkpoint(source, area, 48, 96 if area == 17 else 48, party=True)
        hold = [(11770, x, y, 0), (11800, x, y, 1), (12900, x, y, 0)]
        yield Case(f"hold-{area}-{x}", slot, field_actions() + hold, count, (area,), until=20700)

    slot = checkpoint(source, 5, 48, 48, party=True)
    for x, y, button, count in (
        (82, 414, 1, 91), (139, 419, 1, 91), (179, 414, 1, 38),
        (350, 414, 2, 87), (520, 414, 1, 91), (520, 414, 2, 91),
        (45, 10, 1, 90), (78, 10, 1, 66), (110, 10, 1, 91),
        (111, 449, 1, 91), (7, 7, 1, 89),
    ):
        actions = field_actions() + click(11800, x, y, button)
        actions += [(14200, 284, 246), (15300, 350, 250), (16550, 173, 193), (17800, 28), (19200, 1)]
        yield Case(f"button-{x}-{button}", slot, actions, count)

    for x, y, count in ((8, 390, 86), (182, 10, 81), (630, 370, 80)):
        moves = [
            (11700, x, y, 0), (11800, x, y, 1), (12100, 204, 42, 1),
            (12400, 292, 66, 1), (12750, 292, 66, 0),
            (14500, 148, 40), (15700, 201, 43), (18900, 1),
        ]
        yield Case(f"drag-{x}", slot, field_actions() + moves, count)

    for portrait, arrow in ((15, 20), (15, 55), (335, 420), (335, 452)):
        actions = commands((portrait, 413), (arrow, 376), (314, 124), (334, 218), (200, 189))
        yield Case(f"panel-{arrow}", slot, actions, 38)

    for row, option in ((0, 1), (0, 2), (0, 3), (1, 5), (2, 4), (4, 2), (5, 1), (7, 1)):
        actions = commands(
            SETTINGS, (520, 71 + 16 * row), (359, 71 + 16 * option),
            (315, 162), (238, 200), 28, 1,
        )
        yield Case(f"options-{row}-{option}", slot, actions, 38)
    for y in (71, 87):
        actions = commands(SETTINGS, (486, y), (290, 175), (342, 177), (130, 180), (375, 210))
        yield Case(f"settings-{y}", slot, actions, 38)


def items(source):
    injured = checkpoint(source, 5, 48, 48, party=True, hp=100)
    leader = 0x650 + word(injured, 0x2E60)
    assert injured[0x380 + MEDICINE] == 1 and injured[leader + 0x15] == 0

    # MAIN 0746:7DD5 exchanges an item from DS:9129 with the active
    # character's byte at SS:[record+15h]. Start on either side of that exchange.
    def inventory(item, equipped=False):
        slot = bytearray(injured)
        slot[0x380 + MEDICINE] = 0
        if equipped:
            slot[leader + 0x15] = item
        else:
            slot[0x380 + item] = 1
        return bytes(slot)

    for item, count in (
        (0x7C, 98), (0x7D, 113), (0x81, 81), (0x82, 94), (0x83, 88), (0x87, 86),
        (0x89, 91), (0x8B, 94), (0x8C, 94), (0x8D, 94), (0x8E, 83), (0x8F, 83),
        (0x91, 87), (0x92, 88), (0x93, 83), (0x94, 83), (0x95, 83), (0x96, 83),
        (0x98, 54),
    ):
        actions = commands((136, 390), (175, 199), (318, 190), (318, 110), (175, 199), 28, 1)
        yield Case(f"equipped-{item}", inventory(item, True), actions, count)

    assign = [BAG, (50, 55), (400, 39), (387, 229, 2), (136, 390)]
    for item, count in (
        (0x74, 67), (0x75, 63), (0x76, 62), (0x77, 66), (0x78, 90), (0x79, 79),
        (0x7F, 70), (0x88, 71), (0x97, 69), (0xA1, 65), (0xA2, 69),
    ):
        actions = commands(*assign, (320, 194), (322, 160))
        yield Case(f"target-{item}", inventory(item), actions, count)
    for item, count in ((0x80, 67), (0x84, 61), (0x86, 64), (MEDICINE, 67), (0x90, 65)):
        actions = commands(*assign, (175, 199), (318, 190))
        yield Case(f"confirm-{item}", inventory(item), actions, count)
    yield Case("cancel", injured, commands(*assign, (175, 215), (318, 190)), 56)

    for name, first, second in (
        ("portrait", (50, 55), (15, 417)), ("empty", (490, 39), (50, 55)),
    ):
        yield Case(name, injured, commands(BAG, first, second, (311, 251), (318, 191)), 38)
    full = bytearray(checkpoint(source, 5, 48, 48, party=True))
    for item in range(0x74, 0x7F):
        full[0x380 + item] = 2
    actions = commands(
        BAG, (362, 136), (362, 136), (17, 136), (218, 55), (407, 39), (300, 156, 2),
    )
    yield Case("scroll", bytes(full), actions, 48)


def stones(source, image):
    # DS:F540 is MAIN's table of eight summons for each eligible leader.
    # The first two bytes identify the leader. The rest are unit numbers.
    table = (DATA - BASE) * 16 + 0xF540
    leader = word(source, 0x2E60)
    assert word(image, table) == leader // 32
    base = bytearray(checkpoint(source, 5, 48, 48, party=True, hp=100))
    base[0x381:0x390] = bytes([1]) * 15
    actions = [
        LOAD, (2400, 16, 48), (3500, 39, 182), (4600, 39, 182), (5700, 39, 119),
        (6800, 65, 119), (7900, 67, 295), (9000, 482, 390), (11300, 1),
    ]
    yield Case("weapons", bytes(base), actions, 0, maps=())

    for index in range(8):
        slot = bytearray(base)
        slot[0x47D] = 1 << index
        equip = [
            LOAD, (2400, 16, 48), (3500, 107 + 32 * index, 81), (4600, 313, 41),
            (5900, 390, 215, 2), (6050, 390, 215, 0),
        ]
        save = [(7000, 16, 176), (8000, 81, 231), (9000, 128, 248), (10000, 266, 232)]
        # MAIN 172C:0A10 transfers the stone and copies the leader's
        # attribute at +18h to the selected unit.
        expected = bytearray(slot)
        unit = image[table + 2 + index]
        expected[0x47D] = 0
        expected[0x650 + leader + 0x20] = unit
        expected[0x650 + leader + 0x22] = index + 1
        expected[0x650 + unit * 32 + 0x18] = slot[0x650 + leader + 0x18]
        yield Case(
            f"save-stone-{index}", bytes(slot), equip + save, 0, maps=(),
            until=11300, saved=bytes(expected),
        )

        for stone, command, count in (
            (0, "recall", 93), (0, "cancel", 73), (2, "recall", 83),
            (5, "fight", 133), (6, "recall", 74), (6, "fight", 138),
        ):
            if index != stone:
                continue
            actions = equip + [(7000, 12, 16)] + enter(8350, 15500)
            actions += [
                (16500, 81, 414), (17800, 110, 376 if command == "cancel" else 360),
                (19100, 318, 146), (20400, 325, 214), (21700, 81, 414), (23000, 110, 360),
            ]
            actions += enter(23100, 40000, 700) if command == "fight" else [(24700, 1)]
            maps = (5, 471) if (index, command) == (5, "fight") else (5,)
            yield Case(f"{command}-{index}", bytes(slot), actions, count, maps)


def merchants(source):
    # Face the NPC one tile north of the saved position. A normal click
    # starts the conversation through MAIN 0746:3CFF.
    approach = [LOAD, FIELD, (4200, 320, 152, 1), (5230, 320, 152, 0)]
    for area, x, y, hits, lines in (
        (650, 31, 138, 0, (1559, 1572)), (332, 19, 10, 12, (1311, 1312)),
        (92, 12, 88, 0, ()), (699, 31, 151, 12, (1530,)), (684, 30, 13, 11, (1531,)),
        (534, 55, 82, 0, (943,)), (269, 49, 138, 10, ()), (341, 24, 200, 14, ()),
        (523, 67, 63, 0, ()), (8, 41, 22, 31, (1570, 1573)),
    ):
        slot = checkpoint(source, area, x, y + 1)
        actions = approach + [
            (6150, 350, 376 if area == 8 else 360), (7500, 164, 87),
            (8900, 185, 199), (10500, 353, 290, 2), (12100, 319, 314),
            (13700, 28), (14800, 1),
        ]
        yield Case(f"npc-{area}", slot, actions, hits, (area,), dialogue=lines)

    # Gold is stored in tens. Compare one step below and at the price,
    # then one step below and at the first quantity that would exceed 99.
    for name, gold, stock, quantity, item, purchased in (
        ("short", 90, 1, 1, MEDICINE, False), ("exact", 100, 1, 1, MEDICINE, True),
        ("limit", 1000, 89, 10, MEDICINE, True), ("over", 1000, 90, 10, MEDICINE, False),
        ("weapon", 4000, 1, 1, 2, True),
    ):
        slot = bytearray(checkpoint(source, 8, 41, 23))
        slot[0x380 + MEDICINE] = stock
        slot[0x47E:0x480] = (gold // 10).to_bytes(2, "little")
        if item == 2:
            slot[0x280 + 0x0C] |= 2  # Alternate stock in the merchant's E5 branch.
        actions = approach + [
            (6100, 350, 360), (7500, 174, 87), (8750, 190, 199 if quantity == 1 else 215),
            (10000, 353, 290, 2), (11250, 319, 314), (12500, 314, 314),
            (13750, 319, 315, 2), (16900, 1),
        ]
        yield Case(
            f"buy-{name}", bytes(slot), actions, 22 if purchased else 6, (8,),
            dialogue=(1570, 1572) if purchased else (1570,), trade=(item, quantity),
        )

    # Asking to sell ten when only nine remain sells the entire stack.
    for stock, quantity in ((9, 10), (10, 10), (11, 10), (11, 1)):
        slot = bytearray(checkpoint(source, 650, 31, 139))
        slot[0x380 + MEDICINE] = stock
        actions = approach + [
            (6150, 350, 360), (7500, 170, 182), (8800, 192, 199 if quantity == 1 else 215),
            (10100, 363, 315, 2), (11400, 318, 312), (12700, 319, 312), (15400, 1),
        ]
        yield Case(
            f"sell-{stock}-{quantity}", bytes(slot), actions, 0, (650,),
            dialogue=(1559, 1572), trade=(MEDICINE, -quantity),
        )
    slot = bytearray(checkpoint(source, 650, 31, 139))
    slot[0x381:0x390] = bytes([1]) * 15
    actions = approach + [
        (6150, 350, 360), (7500, 134, 248), (8800, 137, 185), (10100, 175, 183),
        (11400, 185, 199), (12700, 333, 311, 2), (15400, 1),
    ]
    yield Case("sell-list", bytes(slot), actions, 0, (650,), dialogue=(1559,))


def rosters(source):
    # Four rows fit on screen. The fifth enables scrolling. Eight is the
    # capacity of the active list and the last row of the battle controls.
    def party(size):
        slot = bytearray(checkpoint(source, 5, 48, 48, party=True, hp=100))
        slot[0x381:0x390] = bytes([1]) * 15
        slot[0x2E51] = size
        for start in (0x2E60, 0x2E70):
            for member in range(4, size):
                offset = start + 2 * member
                slot[offset:offset + 2] = (member * 0x80).to_bytes(2, "little")
        return bytes(slot)

    menu = [LOAD, (2400, 16, 48)]
    save = [
        (7900, 380, 132, 2), (8100, 380, 132, 0), (9100, 16, 176),
        (10100, 81, 231), (11000, 128, 248), (12100, 266, 232),
    ]
    scroll = [(3100, 14, 450, 1), (5400, 14, 450, 0), (5800, 14, 420, 1), (7400, 14, 420, 0)]
    for size in (4, 5, 8):
        slot = party(size)
        yield Case(f"roster-{size}", slot, menu + scroll + save, 0, maps=(), saved=slot)
    slot = party(4)
    empty = [(3500, 110, 80), (4600, 320, 245), (5700, 320, 251), (6800, 91, 390)]
    yield Case("no-stone", slot, menu + empty + save, 0, maps=(), saved=slot)

    for size, x, y, button, hits in (
        (4, 140, 435, 1, 74), (5, 140, 435, 1, 80), (8, 490, 462, 1, 52),
        (4, 79, 456, 2, 74), (4, 320, 456, 1, 74),
    ):
        actions = field_actions() + click(11800, x, y, button)
        actions += [(13800, 325, 140), (15400, 322, 176), (16900, 1)]
        yield Case(f"row-{size}-{x}", party(size), actions, hits, dialogue=(170,))

    # Let unit 85h's timer at MAIN 0746:3D34 roll over after the transition.
    slot = checkpoint(source, 456, 40, 16)
    actions = [LOAD, FIELD] + enter(3700, 75000, 700)
    yield Case("timer", slot, actions, 0, (456, 91), dialogue=tuple(range(1100, 1112)))


def travel(source):
    # Walk out along MAIN's field exits at DS:AB33. Two attempts stop
    # at the boundary. Four others reach the world map (0100h).
    def leave(scan):
        return [LOAD, FIELD] + [(t, scan) for t in range(3950, 6400, 170)] + [(7630, 28), (8900, 28)]

    for area, y, hits in ((10, 53, 18), (11, 54, 0)):
        slot = checkpoint(source, area, 4, y)
        actions = leave(75) + [(10000, 28), (11200, 1)]
        yield Case(f"edge-{area}", slot, actions, hits, (area,), position=(0, y))

    finish = [(17100, 28), (19100, 28), (21400, 28), (23000, 1)]
    for area, x, y, exit_key, direction, destination, tile, hits in (
        (28, 4, 126, 75, 75, 345, (88, 216), 7),
        (13, 40, 5, 72, 72, 12, (47, 91), 0),
    ):
        slot = checkpoint(source, area, x, y)
        actions = leave(exit_key) + [(t, direction) for t in range(9500, 16700, 180)] + finish
        yield Case(
            f"travel-{area}", slot, actions, hits, (area, 256, destination), position=tile,
        )

    for x, y in ((590, 9), (555, 11), (531, 11), (322, 241)):
        if x == 531:
            area, scan, tile = 7, 77, (50, 75)
            slot = checkpoint(source, area, 90, 48)
        else:
            area, scan, tile = 16, 80, (75, 35)
            slot = checkpoint(source, area, 47, 91)
        actions = leave(scan) + [(9500, x, y, 1), (14100, x, y, 0)] + finish
        yield Case(f"world-{x}", slot, actions, 0, (area, 256), position=tile)


# Pin the visible selections, prompts and outcomes alongside the DOS checks.
FRAMES = {
    "edge-10": {
        6600: "58041bf9e1d72a035cbea8bb7ed9202bcf211c70451ecbcfa135f2622e9920fc",
        8500: "9c1723b894edc0f646caff338420f168a3cd90f1f356b31a8d8e19105db988dd",
        10900: "8fbfe771194ff7ef0965ab6a95451310e8c01d2023ed5d1fa595951b6c365b00",
    },
    "edge-11": {
        6600: "945b99e0f651e57cd8feefd04ac2bf14e7b00feb5db0235afee7e60b6fcb5402",
        8500: "76f34f4aeae1e65ce1ec7780dd001e8bf4409a49dd7ee4158c57afd6e8a53105",
        10900: "c201fb388dbfc66130a9e04ba732f611538e5c6e2fce5a1048c356717e13fdd4",
    },
    "world-590": {
        10700: "f61bd1ce478ec5005afa4a94556e246d8919ec2ed3da7bbb2b4d672d80aa89da",
        16800: "a361ec90e8aa10e1119eaaf64643e609f2bfc0a67c5d33ea5a00b4b6a1769be7",
        22000: "f8f2da596de7ecf8b10232d63d6969257e5377a70e54233cf55cd3dc636ead7a",
    },
    "travel-28": {
        10700: "a1a76226ebf16333cac6f9ded6d779385a36487e681d657c517453135bbd7a77",
        16800: "2a034334b17089664676999f7cfb3c141867a848c5d8d73d4797d93da88844b9",
        22000: "62a0629470bc2aa15b53b08c542769b7d3dcaaf9e69b761c8bcd088a8d001055",
    },
    "travel-13": {
        10700: "11e6b4a26041d35f01496b90573532505482a12b9129192f47afc0ffaebaddfc",
        16800: "ef2d77cc4f58d1bc82877f35e77c95ffe6f09fca6b44d345511b1de32b37835b",
        22000: "1c4c99d4a936ba2c3420a9fbb71785c3ddcaac9e5360d9796d47464cc97b6404",
    },
    "world-531": {
        10700: "6ec12a8ad9679827d2b238f87479aa85bfc43f8d8d67929875c54880cab80244",
        16800: "6ec12a8ad9679827d2b238f87479aa85bfc43f8d8d67929875c54880cab80244",
        22000: "d853f81adce5a7459b4e63fc2acec1175248ba642626a417cd2c2d5e53f6e5bc",
    },
    "world-322": {
        10700: "7d290b9ea57453cd2c23c80062519fd65facbdca125722f28ea6bfdc320ea52b",
        16800: "1f3daa060388309a3a80fa04edc2ace84e134e3490ea0690e07b95662c7eb9f1",
        22000: "1f3daa060388309a3a80fa04edc2ace84e134e3490ea0690e07b95662c7eb9f1",
    },
    "world-555": {
        10700: "88cb9cafe0d6279d839a936607cd07e889386e30d703c8bcdb92f99b54481a55",
        16800: "abb8a474128580fc9a2d4dca8582cb15b8af87438a76cf53d068c53bdc4830ae",
        22000: "abb8a474128580fc9a2d4dca8582cb15b8af87438a76cf53d068c53bdc4830ae",
    },
    "roster-4": {
        5140: "6ed8d0add33940198d6d3ddbe2ebe7df53fd4f7946e0354e5d5ddc786a7859a5",
        7600: "ab2e5cb2000198fd7b7b9c15a7f32681a849cf3c0804af0e67f2c1101be8b522",
        13500: "a86ca840887acd1ea60daf02f90df724005aa50db696a1e2e5216a3f050c2546",
    },
    "roster-5": {
        5140: "8b9ec852be918c0bdf5aa12d483c4dd627992e3c2e870859272bd76b2558888b",
        7600: "2d8e56320ae367a787224eef7205aa26ae613e7b12563212839b73a7d1a4c20b",
        13500: "24ee9fbde44e5b051dcee51cfdebb0bd20ab62935a55a20e53099a9053ddcc96",
    },
    "roster-8": {
        5140: "e0926cc871e7e4a6ba9b0acf5d2adecd9b5cf846a5332da728993f2defefd7ed",
        7600: "16d6c2e1f955f80eecb189316f778308065dba8fd37bf769f76847aabacb0a0a",
        13500: "7c788ee21be386867e0f389b5e11d27afed4bc62a7e832db4613a7648d11eebe",
    },
    "no-stone": {
        5140: "5472c2136bb69272f6dff698cda9e80ce4c39a85df95688bff7e46933fcbcca0",
        7600: "82f088562342fcb60ee64a9d994a77912f028bbc06c2d1151ea684b0fef0c391",
        13500: "a86ca840887acd1ea60daf02f90df724005aa50db696a1e2e5216a3f050c2546",
    },
    "row-4-140": {
        12200: "817d041e78fa70e01d786ed76bde980f842b3c25fe6f108ce6a2cae834a855d6",
        17500: "f4fb881776caefbe57f0cc641b6c085ed2e7d198840319602e760927fa284cdb",
    },
    "row-5-140": {
        12200: "44f26651b25ab1c08af4a5ef0913d294a3312bfcca64f2992c48791ec5045e53",
        17500: "89f867aed44a91e358502de5374553793bb742f5cb2c168e03a40b6e5024bc84",
    },
    "row-8-490": {
        12200: "792f1c5ba646d542cde0aab38914c7b75efdeb3ef2e3480bebb19d5ad01d635d",
        17500: "c88e9dcf377cb43c5710f766c50ab5ce60a0cbf0cbfb326dcc601ac07cc3ba82",
    },
    "row-4-79": {
        12200: "a1a040aea028fbcc45e8e20f09a0497fefeae2eb24a15e9e18efcb15e506ad47",
        17500: "f4fb881776caefbe57f0cc641b6c085ed2e7d198840319602e760927fa284cdb",
    },
    "row-4-320": {
        12200: "892bcb74654ba21bc7a98bd00030cb983eeaf94a90b5e94c976c8504c77cf13c",
        17500: "f4fb881776caefbe57f0cc641b6c085ed2e7d198840319602e760927fa284cdb",
    },
    "timer": {
        35000: "3b9b437a3c6177f9a09f8b43f1d7160c0a2979ad0140856e5a9e8501dda42d48",
        74500: "74468a3730e9eca122a0945ca7c26d4567314c4b97618623e028a2c6b5a3d353",
    },
    "buy-exact": {9850: "eef78fa31affc73364f5150e022a33654ea4516ba4cc1434c31a93071776fd22"},
    "buy-limit": {9850: "daa58bc15ca8687e5124888e9fc0b486d8825167ad8408c1467a71870f01d7cf"},
    "buy-over": {9850: "e6620af9552b84c3dfe1c129d6b0f72827aff7756149803833f083b749faeb1e"},
    "buy-short": {9850: "05aa973cfc89ea6d090172d99839bc3ddd802b46a3fb3714265ca978ee351a58"},
    "buy-weapon": {9850: "b07ab56b8909bb105cc254e6168752ee760a9e2174c7a47688e4f5c575d9dcc2"},
    "npc-269": {9800: "6948dc9077e668e2df74b4835c4629076474b0657582afe1107974725f014b2d"},
    "npc-332": {9800: "5b6e283d6206afa3ca17f010d00ffbe0f2b637996dbf72ed45076de8b8fadce1"},
    "npc-341": {9800: "6f617d212ca253a77f1d011f5734735446e55b115b83f64068fe69ef237b282a"},
    "npc-523": {9800: "00fb6dc58bd80275a961841664d8b6d63fc323237f3771b13659870f21c9168a"},
    "npc-534": {9800: "a9cd29284f10d1a9a7fac5bbec6868ee4f1405748aad79d02936830c7de16e83"},
    "npc-650": {9800: "d838be76ce1cf0e7ded474f2a6d8974ab94bade8dd5dd170fa5cae082c2f2759"},
    "npc-684": {9800: "c147f67d0ae01aca3d8bf876a59f02d9b6514e46356f4e17c035ed25b658c33a"},
    "npc-699": {9800: "794fd758642302c6a8fe188db410d41b8acc4ad4cfb8f42c417b9383fe779a44"},
    "npc-8": {9800: "11dcb2c1113d18160eb69527291ce5df7f6e48ab5b64a22030512f46b9d31063"},
    "npc-92": {9800: "c25b0d1668856beb8b2402eea4b0cca8ea98dd6d1045c9a3d3408a49f9497ba0"},
    "sell-10-10": {9660: "63b44687a362bacfa26b981facfea0e052de9e02928ee6f4a7dfc1f7349f5edd"},
    "sell-11-1": {9660: "cb6ff8280d7e96b9ddbd214b0891880ca521ec629d25d1d6e7d24ec355884040"},
    "sell-11-10": {9660: "9f322585e16e9b539df5dc5496c6c3e9d193800bd2f5c8e3b50c8f3f322bd306"},
    "sell-9-10": {9660: "9a3f023d55eecf69fce99a7f87a6fd415b756c4e21fe737360a131b03f3bd5af"},
    "sell-list": {10900: "9e17b00cc0d9489ebca86c3152da27af2da6ce0c0ff8c7cad973fd0635289d5b"},
    "button-110-1": {13350: "041d753f86d81f5cb035730ddb8e1f96c6353646a65fc9d4fb6d03a6c479c9a5"},
    "button-111-1": {13350: "2d1060c9c2c533f9c3c6e005a79de4188e9d2074f25cb37a6ddb7385aa3d5dee"},
    "button-139-1": {13350: "7c18158ff31dfcf5df4dd8053c52aa13a3898bb48c6a22f10ea9525a91b8bfc7"},
    "button-179-1": {13350: "13229d153e73e173b5e418a7cf246a79937418571b6f5b8cf7e09f31749b9335"},
    "button-350-2": {13350: "76691aae5f0fe8fa372a9cdf0dc26a19f3e3ba4f67106b3fd288df2973021572"},
    "button-45-1": {13350: "1b91ee1a6573d03ea500424cff4a70864a9667aeeb846de3561dcb2125ca1bca"},
    "button-520-1": {13350: "38f608aa4e7f01367b54085ddfd0acbfcd4d4c590049a749bb90bf5309bdf7db"},
    "button-520-2": {13350: "642537b05366c21015a5b86bf70778c591a671ddcdea992136fc8971a0eeb4a0"},
    "button-7-1": {13350: "657af43e093af1dc1075be793181feac6ce2a1b27a7b60a56ba88dbfb9b6aad0"},
    "button-78-1": {13350: "a124cf2c193620a1d6e852b925153356485d8ce079610b350c352e70a4e24dd9"},
    "button-82-1": {13350: "eb93c81e7bb4eefce486130b6e0fa54bbb49a1c2e3795b74d82f09e455816d55"},
    "cancel": {
        18100: "fa9bb2a8b26418940fead73089c677f9c90fe67c28bfce1733935be0c00eb5e0",
        20900: "af1397e19268b26c1c199c7150064dae4454930afc0cf798f3fb9bdc95e553c9",
    },
    "cancel-0": {18850: "9bb8cff7effdd0e88a6173377feadc97e70a6a0423ee0144af1ac7065d53e82f"},
    "confirm-139": {
        18100: "fa9bb2a8b26418940fead73089c677f9c90fe67c28bfce1733935be0c00eb5e0",
        20900: "f2ce811180a1e967714df3220c66ee548a7155481edd7019e141d983d3c22984",
    },
    "drag-182": {12900: "f1c3756fb7328c70a5337041225d8d602e6cebbf1b3aed3575e9a95b855fc0de"},
    "drag-630": {12900: "7925f0f82bdf279a97ccb5b0f6a2b1382d3c51e74f25b7a4b927cd0428bd9da3"},
    "drag-8": {12900: "0798440ac09a4a2c2774c9fda85a1afadebed0333c59f011c98743011edaa312"},
    "empty": {15500: "73e35dd74afd1f851f3d4de89fba54ca4fcc761c6567a1f6d1d22199a6aa2464"},
    "equipped-139": {19400: "c0d1cd58d19fb044832a6056be6c20f77e3605495b05ad477b847fe7c271e47a"},
    "equipped-148": {19400: "ced9eae46642f071ef242c0652f5416a8a1083a2d50d324912ab748cb5f93230"},
    "field-284-0": {13850: "ac3ea7788066018859df8bf32fd1a9ecc408387ec2ace0afc9200f8fa9e5e585"},
    "field-445-0": {13850: "f9d906bfcea6aadfa918e3d2132f3fbfb5ba6be5fbd4552038a0d70d30e5e3f8"},
    "field-445-1": {13850: "ecf84051a731d6fe41c91ff9589a0b9d40d12b423ccb720d1bb2c92195e2e81c"},
    "fight-5": {18850: "e801627a219ebb2cc8848da1f703e44dd9fc0caf67478c624857a944910c68e8"},
    "fight-6": {18850: "6e1f1ea348cf408563619da08220b12ba9fb7364c9d6266b9fc459c6f44d0fe9"},
    "hold-17-506": {13700: "80749ba0c76851296902b2b1bfdefb515f1618b11660161732ebcd5a052d616c"},
    "hold-18-320": {13700: "bd5c8fc470fe4c69da86ff029f8e16c7cb1fa6f574e1de53740e3cc41392d716"},
    "hold-18-80": {13700: "238484a5492df2a8438a351f91383d2a9d6ba1556f0f945e1c01cc7f6d922ae6"},
    "hold-3-506": {13700: "e2e7c5eb9afe963f900b8a305b616add3b77d580640b1be053d53e5607304a0c"},
    "key-57-plain": {13700: "adba8ad665d023ef682b0319aaec9a725353bf7fc3792e0918258acff1a9fa4f"},
    "key-59-plain": {13700: "b0491cf95df7f31f61bcd67890555272b89104fa7d34ab5672f5e420cda0570e"},
    "key-61-plain": {13700: "79e3a8d4814565f41bad1c66f5815a18dbcaf912cf09c811ea7eaa01cde66022"},
    "key-64-plain": {13700: "dc5f16d6b23e0550f2f690065c62a2d452d223d5acaef080cce6ea20dcaba87b"},
    "key-72-extended": {13700: "d4bea6232e4d8bff113906999e20eb4ddcc616fd16465589dcfb6f82067e59b3"},
    "key-72-plain": {13700: "463289b6361118fa2da070eb6d504541e16bf9a14fa6d89050cd6d1c0a8bef9f"},
    "key-77-extended": {13700: "0586b1eb10acc611d3880d08ad3dfcaa86ec525c649e417511ea721ad8e9aab9"},
    "key-80-extended": {13700: "d4bea6232e4d8bff113906999e20eb4ddcc616fd16465589dcfb6f82067e59b3"},
    "options-0-1": {15500: "d870c37dc5faa37b8a1c3e6cec01a429788ec2353017c9c084a70c07eb74fcd3"},
    "options-0-2": {15500: "f3908d4ffd7b3df684685c874690e80101714a732fb64f639cd8c7910b3b0d29"},
    "options-0-3": {15500: "60b510b66d3071528a8638f20e25085260960c3c4a140bad58c78bfbe9eb45b9"},
    "options-1-5": {15500: "e5352cc05269d763f023b483e209a3eeb6ff95f87826d9e0e30bcd2f302cd590"},
    "options-2-4": {15500: "9cf10b04ed93d11acdee3d90b38d873c218fd7860838f0ff259e01453c606b62"},
    "options-4-2": {15500: "402dabc3a616df8783388ce47e0132b029707ab7f930698d274a9560cf76320e"},
    "options-5-1": {15500: "8d526a156f286f3c6bb997cee8965f16191afc508ac12ec734ef4fad9d7bd3f1"},
    "options-7-1": {15500: "7c0735b3d71e5d0861027c7465d17f0af66b69dafe6f24ccb82ff9e7a98d0a2b"},
    "panel-20": {14200: "bc799cb9cc492c1fa01365d3a4b3e8d0fe5cf25c42b0ed856b8c015259c24ec4"},
    "panel-420": {14200: "58bf88a85b1d0ef34c54593873dbb7dd4ae6996f1ef4383130940de2f2278b5a"},
    "panel-452": {14200: "674e75a2f4f1a30eb20f69d7c40e1f8ffc7e670914ab4fdda2e35075a3602630"},
    "panel-55": {14200: "6156885a394aa6fde6bb7872a1372c53a030c07e6b6c5ab69b2df81b9559f3e9"},
    "portrait": {15500: "791fd1bbbc331aa0394320f27079bfec899f7924e20feb9c1ffb5c55ec996ec0"},
    "recall-0": {
        5480: "9d1108aaf9d6abcbe0adb11ff5ad90ba7d98e06b5699b75444a03413e2a8008f",
        17500: "86054e9a2f6068843f5d769bc050a4b413e3c01a40e71dc03fc61fea8424a444",
        18850: "a5e7fc77a69611cf2f0bb755d5a40148dcf72d3bfa7ff43bfee9fc732bc0be35",
        22400: "8eaee3cfdbf4d774111b73e5620f206d0bb1cf8a790cf9a8505ab599980be1ae",
        24000: "9c3120f6aef4eda4261b211ac956dbd01d819dbaf105c41b8fab90c4b41521bd",
    },
    "recall-2": {18850: "9346713b78efe6295379f9bd12cb344f24a7362b601dde9a382e8de50006dc9e"},
    "recall-6": {18850: "6e1f1ea348cf408563619da08220b12ba9fb7364c9d6266b9fc459c6f44d0fe9"},
    "scroll": {15500: "3f6fe3d4b1dfbe9be3aa54fc7df2a9fc76487b8f568ee9049f43b339c045b2db"},
    "settings-71": {14200: "56d2408003fb4166563c80493f04880a8dee35ce4f9b7a4f30df497a4d1e6a8f"},
    "settings-87": {14200: "f4cdf8289ef7c25111e3657035603d639c3a4f9bcbfe6e72de9243d3660881c5"},
    "target-162": {19400: "c410f14d7dde607413cadc83e9f42153140d527876662b0732d6f1ee9ad64b5b"},
    "weapons": {9200: "8bdfb6d6562f6653678544322cb7cf1f05098e1dcb49d3b0d5c6800af04e9af2"},
}


def run_case(exe, game, root, case):
    # Stage an independent copy for each launch. Keep the evidence without
    # retaining another copy of every game resource for each field command.
    evidence = root / case.name
    evidence.mkdir()
    frames = FRAMES.get(case.name, {})
    with TemporaryDirectory(dir=root) as folder:
        run = prepare(game, Path(folder), name=case.name)
        first = run / "DKGD.0"
        first.write_bytes(case.slot)
        try:
            trace = play(exe, run, case.actions, frames, case.until, keys=case.keys)
            assert first.read_bytes() == case.slot
            if case.saved is not None:
                saved = (run / "DKGD.1").read_bytes()
                assert saved[0x100:] == case.saved[0x100:], case.name
            return trace
        finally:
            for name in ("trace.txt", "replay.txt", "blocks.bin", "DKGD.0", "DKGD.1",
                         *(f"frame{t}.raw" for t in frames)):
                path = run / name
                if path.is_file():
                    path.rename(evidence / name)


def check_medicine(image, traces):
    # Confirm and Cancel differ only by one menu row. The next attack
    # supplies an independent observation of the HP after the choice.
    before = []
    after = []
    for name in (f"confirm-{MEDICINE}", "cancel"):
        attacks = re.findall(
            rf"^damage (\d+) melee (\w+) {HERO:04x} (\d+) (\d+)$", traces[name], re.MULTILINE,
        )
        earlier = [a for a in attacks if int(a[0]) < 18300]
        before.append(earlier)
        after.append(attacks[len(earlier)])
    assert before[0] == before[1]
    _, _, hp, damage = before[0][-1]
    remaining = int(hp) - int(damage)
    assert remaining == 75
    assert after[0][:2] == after[1][:2] == ("19119", "151a")
    assert int(after[1][2]) == remaining
    assert int(after[0][2]) == reference.medicine_hp(image, HERO, remaining, 100) == 100


def check(exe, game, work, image, source):
    root = replay.directory(work, "darkag-encounters-")
    bank = dos_file(game, "DKIBANK").read_bytes()
    cases = [
        *entrances(source), *controls(source), *items(source), *stones(source, image),
        *merchants(source), *rosters(source), *travel(source),
    ]
    if replay.coverage_dir is None:
        sample = {
            "field-284-0", "field-445-0", "field-445-1", "key-72-extended",
            "key-72-plain", "options-0-3", "confirm-139", "cancel", "recall-0",
            "cancel-0", "save-stone-6", "weapons", "buy-exact", "buy-over", "sell-9-10",
            "roster-5", "row-8-490", "timer", "travel-28", "edge-10",
        }
        cases = [c for c in cases if c.name in sample]
        assert len(cases) == len(sample)

    medicine = {}
    count = melee = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        runs = pool.map(lambda case: run_case(exe, game, root, case), cases)
        for case, trace in zip(cases, runs, strict=True):
            maps = tuple(int(x, 16) for x in re.findall(r"^map (\w+)$", trace, re.MULTILINE))
            assert maps == case.maps, (case.name, maps)
            if case.position:
                tiles = re.findall(r"^position \d+ (\d+) (\d+)$", trace, re.MULTILINE)
                assert tiles and tuple(map(int, tiles[-1])) == case.position, case.name
            if case.dialogue is not None:
                lines = re.findall(r"^dialogue (\d+)$", trace, re.MULTILINE)
                assert tuple(map(int, lines)) == case.dialogue, (case.name, lines)
            if case.trade:
                reference.check_trade(image, case.slot, *case.trade, trace)
            uc = reference.machine(image)
            if maps:
                reference.check_event(uc, bank, case.slot, trace, conditional=case.conditional)
            hits = reference.check_damage(uc, trace)
            assert len(hits) == case.hits, (case.name, len(hits))
            count += len(hits)
            melee += sum(hit.kind == "melee" for hit in hits)
            if case.name in (f"confirm-{MEDICINE}", "cancel"):
                medicine[case.name] = trace
    check_medicine(image, medicine)
    print(f"Verified {len(cases)} extra replays, {melee} DOS melee rolls and {count} HP results")
