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
POSITIONS = (0x3D836, 0x3D808, 0x3D7EE, 0x3D7EE, 0x3D7DE)


def validate(path):
    data = path.read_bytes()
    if checksum(data) != struct.unpack_from("<I", data, len(data)-4)[0]:
        raise AssertionError(f"Bad SHK3 save checksum in {path}")
    return data


def prepare(path, slot, position, fields):
    data = bytearray(validate(path))
    if position:
        struct.pack_into("<iii", data, POSITIONS[slot], *position)
    for offset, value in fields:
        # The money and experience counters are dwords. Combat stats are words.
        fmt = "<I" if offset in (0x370, 15) else "<H"
        struct.pack_into(fmt, data, len(data) - 0x3F4 + offset, value)
    struct.pack_into("<I", data, len(data) - 4, checksum(data))
    path.write_bytes(data)


def place_at_herbs(path):
    """The school map saved by the master replay has a different NPC list."""
    data = bytearray(validate(path))
    if struct.unpack_from("<iii", data, 0x3D7FE) != (36, 109, 1):
        raise AssertionError("Unexpected starting point after assembly")
    struct.pack_into("<iii", data, 0x3D7FE, 33, 21, 2)
    path.write_bytes(data)
