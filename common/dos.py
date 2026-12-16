"""Read DOS filenames and load real-mode MZ executables."""

import hashlib
import struct


def word(data, pos):
    return struct.unpack_from("<H", data, pos)[0]


def dos_file(game, name):
    path = game / name
    if path.exists():
        return path
    return next((p for p in game.iterdir() if p.name.upper() == name), path)


def checked_file(game, name, hashes):
    data = dos_file(game, name).read_bytes()
    if hashlib.sha256(data).hexdigest() != hashes[name]:
        raise ValueError(f"Unsupported game version: {name}")
    return data


def load_mz(exe, base):
    """Relocate a DOS load module. Exclude trailing overlays from the image."""
    magic, last, pages, count, header, _, _, ss, sp, _, ip, cs, table = struct.unpack_from(
        "<13H", exe
    )
    end = pages * 512 - ((-last) % 512)
    if magic != 0x5A4D or not table + count * 4 <= header * 16 < end <= len(exe):
        raise ValueError("Invalid DOS MZ header")
    data = bytearray(exe[header * 16 : end])
    for off, seg in struct.iter_unpack("<HH", exe[table : table + 4 * count]):
        at = seg * 16 + off
        struct.pack_into("<H", data, at, (word(data, at) + base) & 0xFFFF)
    return bytes(data), base + ss, sp, base + cs, ip
