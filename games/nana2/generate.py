"""Resident Sound Blaster driver and the NANA2 event engine."""

from shutil import copyfile

import blocks16
from analyze import load_dos
from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, x86_const as x

from common.dos import checked_file, dos_file, word
from common.translate import generate_images

TARGET = "Nana2Native"
VERIFY_TARGETS = ()
HASHES = {
    "SB220.COM": "c4da0fe6cd67715a4bb21c112a7359d87c9655587905c7f5cf164442fda1e2e7",
    "NANA2.EXE": "e96e392e2ab7deb620a5694470e7e92f49379e6b160f081d12a54f6afb3d583c",
}
RESOURCES = {
    "GAME.INI": "d22d29f8a3581a2f6c4294443aaf02895efd63beb4d432a1d45b2a8669e5fead",
    "A.DL1": "65dedde46e68192f4c083c9caef0eb89db2bd21a3505b83821a986d8fe1bbda4",
    "B.DL1": "7749b4d631d02e6a1dec17d9ae249db4ac50eff3cb06bc7f8e0aa5601ba9ca34",
    "C.DL1": "35979cb1d269487df348d50e59235780e9ba3f32245e8ece39c22283e56742db",
    "D.DL1": "467563e2b598d03f903c986392b6a799b1ae21854eb6a1a4a93882dd86cc091d",
}

# Segment, table segment, offset, count, optional record size.
TABLES = [
    (0x1017, 0x1017, 0x19EF, 13),       # unit AI
    (0x1306, 0x1306, 0x348, 48),        # AB event opcodes
    (0x1A42, 0x1A42, 0x1C6B, 51, 8),   # map initializers
    (0x1A42, 0x1A42, 0x2F3C, 46 * 6),  # six event callbacks per map
    (0x6097, 0x6097, 0x14, 11),         # graphics and sound services
    (0x6097, 0x6097, 0x794, 256),       # two-column DA1 commands
    (0x6097, 0x6097, 0x3EB0, 256),      # single-column DA1 commands
]


def images(game):
    for module, name in enumerate(HASHES):
        base = 0x1000 if module else 0x300
        raw = checked_file(game, name, HASHES)
        entry = base, 0 if module else 0x100
        yield module, base, *load_dos(raw, base, entry=entry, com=not module)


def expand(data, packed, dest):
    # Run the event engine's own decompressor with the registers set by
    # 1306:29EB. Stop before the far return to the video initialiser.
    uc = Uc(UC_ARCH_X86, UC_MODE_16)
    uc.mem_map(0, 0x100000)
    uc.mem_write(0x10000, data)
    uc.mem_write(0x1F470, packed)
    uc.reg_write(x.UC_X86_REG_CS, 0x1306)
    uc.reg_write(x.UC_X86_REG_DS, 0x1F47)
    uc.reg_write(x.UC_X86_REG_ES, dest)
    uc.reg_write(x.UC_X86_REG_SS, 0x9A27)
    uc.reg_write(x.UC_X86_REG_SP, 0x13FC)
    uc.emu_start(0x13060 + 0x49C0, 0x13060 + 0x49C3, count=1000000)
    if uc.reg_read(x.UC_X86_REG_IP) != 0x49C3:
        raise ValueError("NANA2 decompression did not finish")
    return bytes(uc.mem_read(dest * 16, word(packed, 4)))


def unpack(data):
    # Only analysis sees the expanded code. The compiled startup routine
    # still initializes the destination in guest memory.
    return data.ljust(0x50970, b"\0") + expand(data, data[0xF470:], 0x6097)


def analyze(module, base, data):
    if not module:
        # PSP entry, IRQ0, INT 60h/61h and MIDI channel messages.
        roots = [(base, ip) for ip in (0x100, 0x118, 0x184, 0x21F)]
        roots.extend(blocks16.near_table(data, base, 0x20F, 8))
    else:
        data = unpack(data)
        roots = [(base, 0), (0x1DF3, 0x2DA), (0x6097, 0x3B1)]
        roots.extend(blocks16.near_tables(data, base, TABLES))
        # The DA1 decoder enters the unrolled loops at end - count * stride.
        for end, stride, limit in (
            (0x153F, 3, 400), (0x193E, 4, 255), (0x1DBA, 9, 127),
            (0x22E8, 21, 63), (0x27E6, 5, 255), (0x30E4, 9, 255),
            (0x3DDC, 13, 255),
        ):
            roots.extend((0x6097, end - n * stride) for n in range(limit + 1))
    return blocks16.discover(module, base, data, roots)


def generate(game, out):
    for name in RESOURCES:
        checked_file(game, name, RESOURCES)
    generate_images(out, images(game), analyze, movable=(0,))


def package_assets(game, out):
    out.mkdir(parents=True, exist_ok=True)
    # The DOS startup requires this index even before the first save.
    # Seed a fresh package without importing the player's slots or clear flag.
    index = out / "N2TMR.DAT"
    if not index.exists():
        labels = b"\\N\0".join(["　－　未使用進度檔　－".encode("big5")] * 8)
        index.write_bytes(labels + b"\0\xff\xff\0\0")
    for name in (*RESOURCES, "GAME.FNT", "CHFONT.BIN", "JAN8.16"):
        copyfile(dos_file(game, name), out / name)
    effects = out / "EFFECT"
    effects.mkdir(exist_ok=True)
    for path in dos_file(game, "EFFECT").iterdir():
        if path.suffix.lower() == ".efc":
            copyfile(path, effects / path.name.upper())
