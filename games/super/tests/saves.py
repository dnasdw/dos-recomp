"""Construct UJ saves from the game's own slot-two battle record."""

import struct

# 0044d517 reads five header fields and two variable-size army records.
# 0040a1b3 reads count, units, treasury, per-item counts and the 39-byte tail.
HEADER = 20 + 22 + 4 + 15
UNIT = 0x1AC
ITEMS = 225
HERO = HEADER + 4


def armies(save):
    pos = HEADER
    result = []
    for _ in range(2):
        count = struct.unpack_from("<I", save, pos)[0]
        start = pos + 4
        end = start + UNIT * count
        if end > len(save):
            raise ValueError("Truncated army")
        result.append(range(start, end, UNIT))
        pos = end + 4 + ITEMS + 39
    if pos != len(save):
        raise ValueError(f"Invalid UJ record length {len(save)}")
    return result


def slot_directory(save):
    armies(save)
    stage, turn = struct.unpack_from("<II", save, 24)
    if not 1 <= stage <= 52 or not 1 <= turn <= 99:
        raise ValueError(f"Invalid chapter or turn {stage}/{turn}")
    index = bytearray(10 * 15)
    index[:6] = f"C{stage:02}T{turn:02}".encode("ascii")
    return index


def stat(save, unit, field, value):
    struct.pack_into("<H", save, unit + field, value)


def intermission(base, chapter=2, gold=25000):
    save = bytearray(base)
    allies, _ = armies(save)
    struct.pack_into("<I", save, 20, 1)  # world map
    struct.pack_into("<I", save, 32, chapter)
    struct.pack_into("<I", save, allies.stop, gold)
    return save


def skirmish(base, count=1):
    """Retain the last enemies, moving them to distinct tiles near the party."""
    _, enemies = armies(base)
    if not 1 <= count <= len(enemies):
        raise ValueError("Invalid enemy count")
    save = bytearray(base[: enemies.start] + base[enemies[-count] :])
    struct.pack_into("<I", save, enemies.start - 4, count)
    for i, unit in enumerate(armies(save)[1]):
        struct.pack_into("<ii", save, unit + 29, 14 + i, 26 - i)
    return save


def decisive_battle(base, stages=None, count=1):
    save = skirmish(base, count)
    allies, enemies = armies(save)
    enemy = enemies[0]
    if stages is not None:
        # Last combat chapter. Copy the boss identity and successor from
        # the actual stage data, keeping the short save's unit numbering.
        header = 2 + 34 * 24
        offset, size, count, _, music, next_chapter, alternate = struct.unpack_from(
            "<II5H", stages, header
        )
        if size != count * 85 or count != 14 or next_chapter != 52:
            raise ValueError("Unexpected final stage table")
        boss = stages[offset + size - 85 : offset + size]
        struct.pack_into("<I", save, 16, music)
        struct.pack_into("<4I", save, 24, 35, 1, next_chapter, alternate)
        save[enemy + 2 : enemy + 4] = boss[:2]
        save[enemy + 10 : enemy + 21] = boss[2:13]
        role, level = divmod(struct.unpack_from("<H", boss, 14)[0], 10)
        stat(save, enemy, 4, role)
        stat(save, enemy, 74, level)
    for unit in enemies:
        for field in (76, 306, 90, 318):  # max/current HP and base/current defense
            stat(save, unit, field, 1)
    for unit in allies:
        for field in (88, 316):
            stat(save, unit, field, 170)
        for field in (86, 314):
            stat(save, unit, field, 18)
    return save


def wounded(save):
    stat(save, HERO, 306, 10)
    return save


def caster(save, schools=range(7), role=26):
    # Personal record setup at 00401389 and 00401577. Each school uses a
    # separate mask of learned spells and a skill in tenths of a point.
    for field, value in (
        (4, role),
        (74, 9),
        (78, 240),
        (308, 240),
        (82, 75),
        (310, 75),
    ):
        stat(save, HERO, field, value)
    for school in schools:
        stat(save, HERO, 268 + 2 * school, 0x7F)
        stat(save, HERO, 120 + 2 * school, 550)
    return save


def last_turn(base):
    save = bytearray(base)
    struct.pack_into("<I", save, 28, 99)
    return save


def casualty(base, gold):
    save = intermission(base, gold=gold)
    second = armies(save)[0][1]
    save[second + 45] |= 0x20
    stat(save, second, 306, 0)
    return save


def inventory(base):
    save = bytearray(base)
    start = armies(save)[0].stop + 4
    for item in (
        1,
        2,
        3,
        6,
        35,
        44,
        92,
        93,
        98,
        135,
        149,
        168,
        179,
        184,
        189,
        206,
        207,
        212,
        218,
        219,
        220,
        221,
        223,
        225,
    ):
        save[start + item - 1] = 3
    return save


def veteran(base, role):
    save = decisive_battle(base, count=2)
    stat(save, HERO, 4, role)
    stat(save, HERO, 74, 10)
    stat(save, HERO, 288, 29)
    return save


def archer(base, role, weapon):
    save = skirmish(base)
    stat(save, HERO, 4, role)
    stat(save, HERO, 96, weapon)
    enemy = armies(save)[1][0]
    struct.pack_into("<i", save, enemy + 33, 24)
    return save


def found_cave(base, stages, destination):
    """Use the short chapter-three victory to exercise each cave transition."""
    save = decisive_battle(base)
    music, successor, alternate = struct.unpack_from("<3H", stages, 2 + 2 * 24 + 12)
    if (successor, alternate) != (48, 36) or not 36 <= destination <= 46:
        raise ValueError("Unexpected cave route")
    struct.pack_into("<I", save, 16, music)
    struct.pack_into("<4I", save, 24, 3, 1, successor, destination)
    save[40] = 1  # 00415f64 sets the discovery flag. 0044f67f offers entry.
    return save


def potion(base, item):
    save = wounded(bytearray(base))
    start = armies(save)[0].stop + 4
    save[start : start + ITEMS] = bytes(ITEMS)
    save[start + item - 1] = 3
    return save
