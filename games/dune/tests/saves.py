"""Construct saves for the menu loader using DUNEPRG's BB19..BC46 format."""

from itertools import groupby
from struct import pack_into

from common.dos import word

# BB55 packs four map cells per byte. BB67 then copies CS:A9, DS:D07B
# and DS:0 into the same buffer. Only the last region is edited here.
STATE = 0xC5FC // 4 + 0xA2 + 0x11A8
SIZE = STATE + 0x1270
FREMEN = 0x8C5  # Second troop, from the sietch in slot four.
FORT = 0x138


def decode(raw):
    if len(raw) < 6 or word(raw, 4) != len(raw) - 2:
        raise ValueError("Bad Dune save length")
    result = bytearray()
    stream = iter(raw[6:])
    for value in stream:
        if value == raw[2]:
            count = next(stream)
            value = next(stream)
            result.extend([value] * count)
        else:
            result.append(value)
    if len(result) != SIZE or result[STATE + 2:STATE + 4] != raw[:2]:
        raise ValueError("Unexpected Dune state or timestamp")
    return result


def encode(raw, data):
    result = bytearray(raw[:6])
    result[:2] = data[STATE + 2:STATE + 4]
    for value, run in groupby(data):
        remaining = sum(1 for _ in run)
        while remaining:
            n = min(remaining, 255)
            if n >= 3 or value == raw[2]:
                result.extend((raw[2], n, value))
            else:
                result.extend([value] * n)
            remaining -= n
    pack_into("<H", result, 4, len(result) - 2)
    return bytes(result)


def prepare(raw, edit, *args):
    data = decode(raw)
    assert encode(raw, data) == raw
    edit(memoryview(data)[STATE:], *args)
    saved = encode(raw, data)
    assert decode(saved) == data
    return saved


def clock(ds, tick):
    # Current time and last observed time, read together at 1F52.
    for offset in (2, 0x1174):
        pack_into("<H", ds, offset, tick)


def arrive(ds, site):
    # Mirror the room 1 entry at 438B..43CE and the 4415 site index.
    at = 0xE4 + 28 * site
    kind = ds[at + 8]
    ds[4:10] = bytes([1, kind, 0x80, site, kind, site])
    ds[11:14] = bytes([1, 0, 0])
    for offset in (0x114E, 0x1150, 0x11DD):
        pack_into("<H", ds, offset, at)
    ds[at + 10] |= 0x10


def palace(ds):
    arrive(ds, 2)
    ds[0x2A] = 0x60
    assert word(ds, 4) == 0x3001


def battle(ds, defenders, site=3):
    """Relocate one equipped troop to an occupied fort just before a combat tick."""
    arrive(ds, site)
    dest = 0xE4 + 28 * site
    troop = FREMEN
    source = word(ds, troop + 4)
    assert source == 0x26C and ds[source + 9] == 2 and ds[troop + 1] == 0
    # 74E3 walks a linked list of one-based troop numbers per site.
    ds[source + 9] = 0
    ds[troop + 1], ds[dest + 9] = ds[dest + 9], 2
    ds[troop + 3] = 6  # Order 6 dispatches to 8247 via the 7B06 table.
    pack_into("<H", ds, troop + 4, dest)
    ds[troop + 6:troop + 10] = ds[dest + 2:dest + 6]
    ds[troop + 10:troop + 12] = ds[2:4]
    ds[troop + 23] = 90
    ds[troop + 25:troop + 27] = bytes([0x3C, 80])  # Equipment and strength.
    ds[0x2A:0x2C] = bytes([0x50, 1])  # Progress and active battle.
    ds[0x60] = 1
    ds[dest + 10] |= 2
    n = ds[troop + 1]
    while n:
        enemy = 0x8AA + 27 * (n - 1)
        assert word(ds, enemy + 4) == dest and ds[enemy + 16] & 0x80
        ds[enemy + 26] = defenders
        n = ds[enemy + 1]

def economy(ds, tick=0x102):
    """Day 17. Schedule the first demand and give eight local troops different jobs."""
    clock(ds, tick)
    ds[0x2A] = 0x40
    ds[0xBF] |= 0x80
    pack_into("<H", ds, 0x118D, 16)
    # 7B06 dispatches spice, training, prospecting, planting and water work.
    for i, job in enumerate((0, 4, 1, 8, 9, 4, 0, 0)):
        troop = 0x8AA + 27 * i
        site = word(ds, troop + 4)
        assert ds[site + 9] == i + 1
        ds[troop + 3] = job
        ds[site + 10] |= 0x10
        pack_into("<H", ds, troop + 10, 0xF2)
        if job == 0:
            ds[troop + 25] |= 0x80
            ds[site + 10] |= 0x40
        elif job == 8:
            ds[site + 10] |= 0x20
            ds[troop + 25] |= 2
        elif job == 9:
            ds[site + 27] = 0xFF


def message(ds, due):
    # 24D8..2534 issues the demand, 2AD7 inserts it in the message queue.
    economy(ds)
    ds[0xBF] |= 0x10
    ds[0xC3] = ds[0xC8] = ds[0xC9] = 1
    pack_into("<H", ds, 0xBC, 87)
    pack_into("<H", ds, 0x1179, 0x020B)
    pack_into("<H", ds, 0x118D, due)
    ds[0x11C4] = 2


def communications(ds):
    message(ds, 16)
    arrive(ds, 1)
    ds[4] = ds[11] = 8
    pack_into("<H", ds, 0xFFA, 0x180)  # Duncan at the Atreides palace.


def queued_vision(ds):
    message(ds, 16)
    # 2B2B queues 0201 at 1190 when the message arrives after visions unlock.
    ds[0xA] |= 1
    ds[0x1190] = 1
    pack_into("<H", ds, 0x1191, 0x201)


def first_vision(ds):
    # 2F91 requires story step 14h, open desert and no modal interaction.
    # Use the local site's coordinates instead of the interior room number.
    ds[0x2A] = 0x14
    ds[8:10] = b"\xff\xff"
    ds[4:8] = ds[0x26E:0x272]
    ds[7] = 0
    for offset in (0x114E, 0x1150, 0x11DD):
        pack_into("<H", ds, offset, 0)
