"""Prepared saves loaded through the Progress menu, never injected into RAM."""

import struct

from common.dos import dos_file, word


def unpack(data):
    """Decode the eight word-aligned streams read by RUN at 2C9E:0108."""
    assert data[0] == 0xFD and word(data, 5) == len(data) - 7
    sections = []
    for i in range(8):
        p = 7 + word(data, 7 + i * 2) * 2
        count = word(data, p)
        p += 2
        out = bytearray()
        for _ in range(count):
            control = data[p]
            size = (control & 127) + 1
            p += 1
            if control & 128:
                out.extend(data[p:p + size])
                p += size
            else:
                out.extend(bytes([data[p]]) * size)
                p += 1
        sections.append(out)
    assert list(map(len, sections)) == [1440, 800, 360, 11320, 2592, 2592, 220, 900]
    return sections


def encode(data):
    """Match the repeat threshold and 128-byte limit at 2C9E:000C."""
    packed = bytearray(2)
    count = pos = 0
    while pos < len(data):
        end = pos + 1
        limit = min(pos + 128, len(data))
        while end < limit and data[end] == data[pos]:
            end += 1
        if end - pos >= 3:
            packed.extend((end - pos - 1, data[pos]))
        else:
            while end < limit and data[end:end + 3] != bytes([data[end]]) * 3:
                end += 1
            packed.append(127 + end - pos)
            packed.extend(data[pos:end])
        count += 1
        pos = end
    struct.pack_into("<H", packed, 0, count)
    if len(packed) % 2:
        packed.append(0)
    return packed


def pack(saved, sections):
    result = bytearray(saved[:39])
    for index, section in enumerate(sections):
        struct.pack_into("<H", result, 7 + 2 * index, (len(result) - 7) // 2)
        result.extend(encode(section))
    struct.pack_into("<H", result, 5, len(result) - 7)
    assert unpack(result) == sections
    return result


def finalists(game, saved, board, day, loser):
    """Single-player, two remaining contenders, one with a dollar and no bank balance."""
    template = dos_file(game, f"SAVE_{7 + board}.DSK").read_bytes()
    sections = unpack(template)
    money, _, players, _, occupancy, _, calendar, _ = sections
    assert word(calendar, 200) == board
    struct.pack_into("<H", calendar, 202, day)
    for i in range(6):
        if i == loser or i >= 2:
            struct.pack_into("<I", money, i * 4, int(i == loser))
            struct.pack_into("<I", money, 24 + i * 4, 0)
        if i >= 2:
            struct.pack_into("<h", players, 120 + i * 2, -99)
    for pos in range(0, len(occupancy), 2):
        if 103 <= word(occupancy, pos) <= 106:
            struct.pack_into("<H", occupancy, pos, 0)
    return pack(saved, sections)


def road(saved, node, direction):
    """Move the first player, maintaining coordinates, road index and occupancy."""
    sections = unpack(saved)
    players, roads, occupancy = sections[2:5]
    x, y = word(roads, 2 * node), word(roads, 2 * (node + 283))
    old = word(players, 0) + word(players, 12) * 36
    new = x + y * 36
    assert word(occupancy, 2 * old) == 101 and not word(occupancy, 2 * new)
    for row, value in ((0, x), (1, y), (2, direction), (29, node)):
        struct.pack_into("<H", players, 12 * row, value)
    struct.pack_into("<H", occupancy, 2 * old, 0)
    struct.pack_into("<H", occupancy, 2 * new, 101)
    return pack(saved, sections)

def hand(saved, number):
    # RUN 0500:146A reads nine adjacent rows, one word per player.
    sections = unpack(saved)
    first = 1 + (number - 1) // 9 * 9
    for index in range(9):
        struct.pack_into("<H", sections[2], 12 * (20 + index), first + index)
    return pack(saved, sections)
