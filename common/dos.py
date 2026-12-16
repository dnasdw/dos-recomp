"""Locate and validate DOS game files."""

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
