"""Variable-length maps precede a fixed 1012-byte party and inventory tail."""

import struct


def checksum(data):
    """SHK3_.EXE 00423D9F. Include inactive character records as DOS does."""
    tail = memoryview(data)[-0x3F4:]
    total, = struct.unpack_from("<I", tail, 0x370)
    for i in range(6):
        total += sum(struct.unpack_from("<B5h2HI2x4H", tail, 29 * i))
    for i in range(31):
        total += struct.unpack_from("<h", tail, 0xAE + 8 * i)[0]
    # At 00423E8F EDX is still 6. EAX is the loop counter but never indexes
    # the equipment array. DOS sums the same quantity 33 times.
    total += struct.unpack_from("<h", tail, 0x1A6 + 6 * 8)[0] * 33
    total += tail[0x36B] + tail[0x36F]
    total += sum(struct.unpack_from("<75h", tail, 0x2AE))
    return total & 0xFFFFFFFF


# The recorded coordinates refer to this specific set of starting maps.
FIXTURES = {
    "SAVEHEAD.DAT": "56cf6eb20566dbf503e5beff7fbdf932aa19e669f273f0abf864b566c4c122f0",
    "SHK3-0.SAV": "a86913df688425c993450db85edf740f8cdb09bd5b1eaa87a9c206d7ce0ad4eb",
    "SHK3-1.SAV": "7a195e46f8c2235e05b7e3d9c06e527c83194d269069467eef5f8171aa4fcfa1",
    "SHK3-2.SAV": "243c7653646ee63853e30a3136bac22335107d67522c9f4ebbb1b53d1e30987a",
    "SHK3-3.SAV": "a1a6cbd52ed8185b09ddb22f11b3b2c6690ce15c2caa8fc7c3c00f9549871dcc",
    "SHK3-4.SAV": "ad0de548f53b54bbc81d7f29b4fe2c391adce239a2690d1291374d4e0001e49f",
}

# The position follows the event offsets and NPC states. Eight bytes per
# tile follow the three position dwords, then the party and inventory.
# Map: position offset, total tiles (including the indoor map, if present).
SAVED_MAPS = {
    2: (0x3D7C8, 320 * 125),
    3: (0x3D695, 200 * 125),
    7: (0x3D7E6, 120 * 100 + 80 * 100),
    8: (0x3D819, 120 * 100 + 120 * 125),
    9: (0x3D808, 160 * 100 + 160 * 75),
    10: (0x3D7EE, 120 * 75 + 120 * 75),
    11: (0x3D836, 160 * 125 + 120 * 75),
    12: (0x3D7FE, 160 * 150 + 80 * 50),
    14: (0x3D7E5, 120 * 125 + 80 * 75),
    16: (0x3D7FE, 30000),
    22: (0x3D7CE, 40 * 50),
    24: (0x3D7D8, 160 * 125),
    28: (0x3D7C9, 160 * 75),
    29: (0x3D7DE, 80 * 75 + 120 * 100),
    104: (0x3D7CE, 320 * 200),
    126: (0x3D7FD, 160 * 100),
    129: (0x3D694, 80 * 75),
    229: (0x3D7CD, 80 * 75 + 40 * 25),
}


def map_number(data):
    return struct.unpack_from("<I", data, 0x3D690)[0]


def validate(path, saved_map=None):
    data = path.read_bytes()
    number = map_number(data)
    if saved_map is not None and number != saved_map:
        raise AssertionError(f"Expected map {saved_map} in {path}, got {number}")
    # DOS overwrites without truncating. Checking the physical last four
    # bytes can validate an older, longer save instead of the new one.
    offset, tiles = SAVED_MAPS[number]
    size = offset + 12 + 8 * tiles + 0x3F4
    if len(data) < size:
        raise AssertionError(f"Short checkpoint in {path}")
    data = data[:size]
    if checksum(data) != struct.unpack_from("<I", data, len(data)-4)[0]:
        raise AssertionError(f"Bad SHK3 save checksum in {path}")
    return data


def prepare(path, case, *, party=None):
    data = bytearray(validate(path))
    number = map_number(data)
    if case.position:
        struct.pack_into("<iii", data, SAVED_MAPS[number][0], *case.position)
    if case.disc is not None:
        data[0] = case.disc
    if case.step_scroll:
        data[1] = 1
    if case.free_travel:
        # The early party normally has a limited list of destinations.
        # 0040F2A7 checks this flag before reading the list.
        data[0x63BC] = 0
    if case.event is not None:
        # Each map has ten bytes of one-shot trigger bits, starting at event
        # 75. Leave the saved script offsets and the tile records untouched.
        byte, bit = divmod(case.event - 75, 8)
        if not 0 <= byte < 10:
            raise ValueError(f"Invalid event {case.event}")
        data[32 + 10 * number + byte] |= 1 << bit
    if party is not None:
        data[-0x3F4:] = party[-0x3F4:]
    for offset, value in case.fields:
        # The money and experience counters are dwords. Combat stats are words.
        fmt = "<I" if offset in (0x370, 15) else "<H"
        struct.pack_into(fmt, data, len(data) - 0x3F4 + offset, value)
    struct.pack_into("<I", data, len(data) - 4, checksum(data))
    path.write_bytes(data)


def place_at_herbs(path):
    """The school map saved by the master replay has a different NPC list."""
    data = bytearray(validate(path, 16))
    pos = SAVED_MAPS[16][0]
    if struct.unpack_from("<iii", data, pos) != (36, 109, 1):
        raise AssertionError("Unexpected starting point after assembly")
    struct.pack_into("<iii", data, pos, 33, 21, 2)
    path.write_bytes(data)
