"""Build three-part slots from the unmodified first slot and its map index."""

import struct

from common.dos import word


def bag(*items):
    if len(items) > 50:
        raise ValueError("Inventory holds at most 50 words")
    return {0x382: struct.pack("<50H", *items, *([0] * (50 - len(items))))}


def skill(number, *, herbs=False):
    # Party records begin at 0106h and occupy 159 bytes. The first member's
    # skill list starts at +6Dh. Supply current and maximum stamina and magic.
    fields = {0x173: bytes([number, 0]), 0x13B: 650, 0x13D: 650, 0x15B: 650, 0x15D: 650}
    if herbs:
        fields.update(bag(68, 69, 70, 71, 72))
        fields[0x3E6] = struct.pack("<5H", 4, 4, 4, 4, 4)
    return fields


def location(archive, entry, *, actor=0, tile=None):
    # RPG 10FD reads an entry, then eleven parallel arrays of actor words.
    # RPG 4C16 rereads the party after loading the map, so its cached map
    # fields and chapter filenames must agree with that entry.
    data = archive[512:]
    start = word(data, entry)
    origin, x, y, px, py, facing = struct.unpack_from("<6H", data, start)
    header = word(data, start + 26)
    count = word(data, header + 4)
    if not 0 <= actor <= count:
        raise ValueError(f"Bad actor {actor} for map {entry}")
    files = header + 6 + count * 22
    # Width and height in tiles for the selected RAP layers. Entry 540
    # starts on row zero, so the starting offset alone cannot give its width.
    width, height = {
        46: (64, 38), 54: (71, 40), 58: (61, 120), 120: (100, 100),
        136: (250, 110), 220: (130, 40), 288: (120, 75), 360: (65, 45),
        466: (180, 125), 510: (190, 170), 540: (100, 100), 592: (100, 120),
        664: (100, 320), 696: (65, 117), 800: (130, 230), 828: (130, 230),
        872: (130, 230), 908: (130, 230),
    }.get(entry, (180, 180))
    if origin != 8 + (x + y * width) * 2:
        raise ValueError(f"Unexpected map origin for entry {entry}")
    if tile is not None:
        # Invert 1EDF to stand on a real MAP0 transition. Keep the entire
        # 40 by 25 viewport inside the layer.
        row, col = divmod((tile - 8) // 2, width)
        x = min(width - 40, max(0, col - 20))
        y = min(height - 25, max(0, row - 12))
        px, py = 2 * (col - x - 1), 8 * (row - y - 2)
        origin = 8 + 2 * (x + y * width)
    fields = {
        0x12: struct.pack("<H", px) * 12,
        0x2A: struct.pack("<H", py) * 12,
        0xA2: struct.pack("<H", facing) * 12,
        0xBA: struct.pack("<H", facing) * 12,
        0x3F6: data[start + 12:start + 26],
        0x408: word(data, header), 0x40A: 0, 0x40C: b"\x01",
        0x40D: origin, 0x417: width, 0x419: height, 0x41B: x, 0x41D: y,
        0x424: entry, 0x427: files, 0x429: header + 6,
        # Command 48 saves the next actor as a one-based word offset.
        # After loading, 0129 clears this field and runs the original event.
        0x51C: 2 * actor,
    }
    for i, offset in enumerate((0x42D, 0x443, 0x459, 0x46F, 0x485)):
        path = data[word(data, files + 2 * i):].split(b"\0", 1)[0]
        if i < 2:
            path = path[:-3] + (b"RS4" if i == 0 else b"RRO")
        if len(path) > 19:
            raise ValueError(f"Unexpected map filename {path}")
        fields[offset] = (b"C:" + path).ljust(22, b"\0")
    return fields


def prepare_slot(run, source, fields):
    party = bytearray(source["SAVE.DA1"])
    for offset, value in fields.items():
        if isinstance(value, bytes):
            party[offset:offset + len(value)] = value
        else:
            struct.pack_into("<H", party, offset, value)
    if len(party) != 1350:
        raise ValueError("Invalid party size")
    (run / "SAVE.DA1").write_bytes(party)
    (run / "MAPZ.DA1").write_bytes(source["MAPZ.DA1"])
    (run / "NAME1.DSK").write_bytes(source["NAME1.DSK"])
    (run / "NAMEQ.DSK").write_bytes(source["NAME1.DSK"])
