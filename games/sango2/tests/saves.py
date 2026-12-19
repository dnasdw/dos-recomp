"""Build slot-two variations from a book written by the game itself."""

import struct

from common.dos import word

from ..generate import ENTRY, images

SLOT = 36 + 1500
PARTY = (1, 2, 3, 7, 8, 12, 15)


def tables(game):
    # The first far call enters System.Init, which loads DGROUP into DX.
    _, base, image, _, _ = next(row for row in images(game) if row[0] == 6)
    system = word(image, ENTRY[6] + 3)
    segment = word(image, (system - base) * 16 + 1)
    return image[(segment - base) * 16:]


def funds(book, gold):
    data = bytearray(book)
    struct.pack_into("<I", data, SLOT + 856, gold)
    return bytes(data)


def prepare(book, ds, event, *, level=55, points=150, items=(76, 77, 80, 82),
            difficulty=1, strategist=12, extra=(), equipped=True, party=PARTY):
    """Use the guest's tables for experience, equipment and troop counts."""
    data = bytearray(book)
    slot = memoryview(data)[SLOT:SLOT + 1500]
    # 25E7:663B selects the index chapter. 25E7:6C75 scans the event
    # bytes backwards to find the active recovery point.
    milestones = (57, 92, 136, 203, 265)
    for flag in (event, *extra, *(n for n in (13, *milestones, 329) if n < event)):
        slot[499 + flag] = 1
    chapter = 1 + sum(slot[499 + n] for n in milestones)
    struct.pack_into("<3H", data, 6, level, difficulty, chapter)
    struct.pack_into("<HH", slot, 296, strategist, points if strategist else 0)
    struct.pack_into("<H", slot, 850, level)
    struct.pack_into("<I", slot, 856, 45000)
    at = 0x6AE0 + level * 4
    slot[860:864] = ds[at:at + 4]
    slot[864] = difficulty

    slot[:294] = bytes(294)
    for index, general in enumerate(party):
        # 2D39:01E8 adds a level-dependent increment for every ten levels.
        stats = struct.unpack_from("<14H", ds, 0x720A + 28 * general)
        troops = stats[7] + sum(stats[8 + i // 10] for i in range(level - 1))
        record = slot[index * 42:(index + 1) * 42]
        struct.pack_into("<H", record, 0, general)
        for i, item in enumerate(items):
            struct.pack_into("<HH", record, 2 + i * 4, item, 1)
        # 25E7:523E checks weapon class. 5281 caps the attack and defence
        # sums at 255 and caches them in the last two words of the record.
        gear = (stats[3] * 9, 54, 63, 72) if equipped else (0, 0, 0, 0)
        attack, *armor = [word(ds, 0x6C36 + 4 * item) if item else 0 for item in gear]
        struct.pack_into("<8H", record, 26, *gear, troops, troops, attack, min(255, sum(armor)))
    return bytes(data)
