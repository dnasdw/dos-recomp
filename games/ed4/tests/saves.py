"""Prepare ED4 suspend records using the game's map headers and save format."""

from functools import reduce
from operator import xor

from common.dos import checked_file, word

from ..generate import HASHES, member, unpack


# Additional archives used only by the prepared checkpoints.
MAP_HASHES = {
    **HASHES,
    "DATA_B.DAT": "8de422979648bbb85a8d9ad1e3ccc945fd8f2e58c13b416bb6fcf9ef7acf1129",
    "DATA_C.DAT": "344f6c72a5196da1888dd60344218c048cb5f4004baad067cffefa12e05da168",
    "DATA_F.DAT": "05df0437689b2112773d59bb4c337ad8dd40c623a44ca1fdd7f1ea126d178832",
}


def transform(data, sign):
    # C323/C347 add or subtract bits 6..13 of the same 16-bit sequence.
    assert len(data) == 0xB00
    result = bytearray(data)
    seed = 57
    for i in range(len(data)):
        seed = (19 * seed + 29) & 0xFFFF
        result[i] = (data[i] + sign * (seed >> 6)) & 255
    return result


def encode(record):
    data = record.copy()
    assert data[0xAF8:0xAFE] == b"ED4-98"
    data[-2:] = bytes((sum(data[:-2]) & 255, reduce(xor, data[:-2])))
    return transform(data, 1)


def decode(save):
    record = transform(save, -1)
    assert encode(record) == save
    return record


def checkpoint(game, record, number, stage=0, entrance=0):
    """Rebuild the selected entrance and actor list as in 1E6A:C36A."""
    loader = member(checked_file(game, "DATA10.DAT", HASHES), 0)
    chapter, index = divmod(number, 4096)
    data = checked_file(game, f"DATA_{'ABCDEFG'[chapter]}.DAT", MAP_HASHES)
    script = unpack(loader, member(data, index))
    assert word(script, 2) == 0  # Ordinary 14-byte entrance descriptor.
    s = record.copy()
    start = 0x24 + 14 * entrance
    assert start + 14 <= word(script, 20)
    s[:6] = script[start + 4:start + 10]
    s[8:18] = script[:10]
    s[0x12:0x14] = number.to_bytes(2, "little")
    s[0x19] = entrance
    s[0x20:0x430] = bytes(0x410)
    s[0x20:0x23] = script[start:start + 3]
    s[0x23] = script[start + 3] & 14
    s[0x24] = script[start + 3]
    s[0x26] = s[0x27] = s[0x22]
    s[0x2C] = 1
    count = word(script, 22)
    assert 1 <= count <= 64
    s[0x420:0x422] = script[22:24]
    for i in range(count - 1):
        src = word(script, 20) + 6 * i
        dst = 0x30 + 16 * i
        s[dst:dst + 3] = script[src:src + 3]
        s[dst + 3] = script[src + 3] & 6
        s[dst + 4:dst + 6] = script[src + 3:src + 5]
        s[dst + 6] = s[dst + 7] = s[dst + 2]
        s[dst + 12] = script[src + 5]
    s[0x430:0x435] = bytes(5)
    s[0x435] = stage
    return s


def position(s, x, y, height, facing=2):
    """Place the player in absolute coordinates and keep the camera in range."""
    # 1E6A:8030 adds the previous exit's offsets when either high bit is set.
    s[2] &= 0x7F
    s[4] &= 0x7F
    s[0] = max(s[2], min(x - 16, s[3]))
    s[1] = max(s[4], min(y - 12, s[5]))
    s[32:37] = bytes((x, y, height, facing, facing))
    s[38] = s[39] = height
    return s


def beside(game, record, number, npc, distance=2):
    s = checkpoint(game, record, number)
    assert 0 <= npc < word(s, 0x420) - 1
    p = 0x30 + 16 * npc
    return position(s, s[p], s[p + 1] + distance, s[p + 2])


def stock(s, items, count=2):
    """Keep the starting quest item in the first of 32 slots."""
    assert len(items) < 32
    for i, item in enumerate(items, 1):
        s[0x610 + i] = item
        s[0x630 + i] = count
    return s
