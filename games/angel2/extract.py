"""Recover the relocated images at build time. Unicorn is never shipped."""

import hashlib
import struct

from unicorn import UC_ARCH_X86, UC_MODE_16, Uc
from unicorn.x86_const import (
    UC_X86_REG_CS,
    UC_X86_REG_DS,
    UC_X86_REG_ES,
    UC_X86_REG_IP,
    UC_X86_REG_SP,
    UC_X86_REG_SS,
)

PLAY, GO, BASE = 0x100, 0x200, 0x960
MODULES = (21, 23, 25, 27, 29, 33, 35, 37, 44, 46)
HASHES = {
    "PLAY.COM": "6e423049483424be4d9f8ba36f9f794c5d533a47da9c0ae95fe16df16dbdd03d",
    "GO.EXE": "dfb566b84f56832f7d923925d20abeb8313cca488f4f1a14636d47456e96ce16",
    "UN.SWF": "c3f747f0d0db40c073ec2906dfff4171902376f788f56447ab88b91b3bba85cc",
}


def run(image, cs, ip, ds, es, stop, source=b""):
    u = Uc(UC_ARCH_X86, UC_MODE_16)
    u.mem_map(0, 0x100000)
    u.mem_write(BASE * 16, image)
    if source:
        u.mem_write(ds * 16, source)
    for reg, value in [
        (UC_X86_REG_CS, cs),
        (UC_X86_REG_DS, ds),
        (UC_X86_REG_ES, es),
        (UC_X86_REG_SP, 0x8000),
    ]:
        u.reg_write(reg, value)
    u.emu_start(cs * 16 + ip, stop, count=20000000)
    if u.reg_read(UC_X86_REG_CS) * 16 + u.reg_read(UC_X86_REG_IP) != stop:
        raise ValueError("unpacker did not reach expected exit")
    return u


def dos_file(game, name):
    path = game / name
    if path.exists():
        return path
    return next((p for p in game.iterdir() if p.name.upper() == name), path)


def images(game):
    def read(name):
        data = dos_file(game, name).read_bytes()
        if hashlib.sha256(data).hexdigest() != HASHES[name]:
            raise ValueError(f"Unsupported game version: {name}")
        return data

    play = read("PLAY.COM")
    exe = read("GO.EXE")
    archive = read("UN.SWF")
    go = bytearray(exe[512:21440])
    for off, seg in struct.iter_unpack("<HH", exe[62 : 62 + 36 * 4]):
        at = seg * 16 + off
        (value,) = struct.unpack_from("<H", go, at)
        struct.pack_into("<H", go, at, value + GO)
    yield 0, PLAY, bytes(256) + play, PLAY, 0xFFFE
    yield 1, GO, bytes(go), GO + 0x4FC, 0x400

    def record(index):
        offset, size = struct.unpack_from("<IH", archive, 6 * index)
        return archive[offset : offset + size]

    for module in MODULES:
        reloc, count, ip, cs = struct.unpack("<4H", record(module))
        assert reloc == 0
        # GO unpacks up to three 32 KiB chunks. The second unpacker
        # relocates itself, expands the payload and fixes up its far pointers.
        packed = bytearray()
        for i in range(count):
            block = record(module + 1 + i)
            u = run(exe[512:21440], BASE + 0xB8, 0x347F, 0x4000, 0x6000, BASE * 16 + 0x4012, block)
            (size,) = struct.unpack_from("<H", block)
            packed += u.mem_read(0x60000, size)
        u = run(bytes(packed), BASE + cs, ip, BASE - 16, BASE - 16, BASE * 16)
        ss, sp = u.reg_read(UC_X86_REG_SS), u.reg_read(UC_X86_REG_SP)
        yield module, BASE, bytes(u.mem_read(BASE * 16, (ss - BASE) * 16)), ss, sp
