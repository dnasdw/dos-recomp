"""Static ED4 translation for the PLAY.BAT launch sequence."""

import shutil

from analyze import load_com, load_mz
from blocks16 import discover_parts, near_tables
from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, x86_const as x

from common.dos import checked_file, dos_file, word
from common.translate import generate_images

TARGET = "Ed4Native"
VERIFY_TARGETS = ()
BASE = 0x400
SHELL = BASE + 0x1A6A
HASHES = {
    "DATA_A.DAT": "82b4adaf9aaf45dc5e357bfca891491977081dcd1dafd0259247ae2422e5b12c",
    "DATA_D.DAT": "8932c6d98627926f83b8cec61e497a73d66c9df3a132118712b55ad8c987d4aa",
    "DATA_E.DAT": "00afc88b93f96fd038aec8a73af8d8759fde05925d7b3ab92044b25682dbe513",
    "DATA_G.DAT": "b5dcc4578d247963bf3d78d37ed56b29c022cfedcf00ac2df40b788dd16e6720",
    "NONE.COM": "2554e61f033685be1b9f0bd8778414feeba024f76897ab0d4101e9ba798a387e",
    "CDDRV.COM": "8fbcc075cb10bb2f1bed19106c4552ded7aff4dc5f902990ea3614f29e30f715",
    "TITLE.EXE": "c8b5d9f0578c4adcdde00bd73cf644aaac879972cefa80bcd2c228eca9a2f087",
    "ED4.EXE": "92f3f178a5d542df11d6f59d55a178e7e9b925efbe91335f563db00286af0bdf",
    "DATA10.DAT": "01932453a6d1f90b4bf6f4622b5a731115e97778585d879b8328c95b83ff94f6",
    "DATA11.DAT": "259c9f7dafb90255b45e8c31e1e3a166a467ad877f12afbcd4de556dfeefa5fa",
    "DATA_H.DAT": "50119c3c54ec4663a0735580e875086aa27080175f79a440508d2a20c02b2242",
    "DATA_I.DAT": "930c63a6b3458fcf4802c8e39f72121609ac38dafa1e4f785e2d585c1820ffbf",
    "TRACK01.ISO": "f15ef3d276bd2ec8d8c1dfafe21f326cc70bc5d6f046599e279797a2bb087e49",
}

# Installed vectors, stack returns and indirect callbacks, by loaded image.
ROOTS = {
    0: [0x100, 0x117, 0x177, 0x1BF],
    1: [0x100, 0x10B],
    2: [0],
    3: [0, 4, 0x1EC, 0x22A, 0x9DF, 0x71B],
    4: [0, 0xD5, 0x37E, 0x1764, 0xF92, 0x12D6],
    5: [0, 0x13D, 0xAD36, 0xAD5C, 0xC14, 0x3E6, 0x7B4A, 0x993E, 0x8246, 0x8215, 0x98B1, 0x8AF5, 0x8B5E],
    6: [0, 0x781, 0x226, 0xF74],
    7: [0, 0x162, 0x7BE, 0x1B17],
    8: [0, 0x265A, 0x261D, 0x657, 0x2FF, 0x2041],
}
TABLES = {
    3: [(0x1418, 20), (0x144A, 2)],
    4: [(0x24B0, 30), (0x27A4, 1), (0x2880, 1), (0x2951, 1), (0x2A08, 1), (0x2AD8, 1)],
    5: [
        (0x16a0, 2), (0x16f9, 1), (0x1733, 1), (0x1737, 1), (0x1782, 2),
        (0x17b2, 1), (0x17b6, 1), (0x17c5, 1), (0x1865, 2), (0x187f, 2),
        (0x18a4, 1), (0x18d6, 1), (0x18e9, 1), (0x1dcc, 1), (0x1dde, 2),
        (0x1e03, 2), (0x1e58, 1), (0x1e5c, 1), (0x1f00, 2), (0x1f57, 1),
        (0x1f96, 1), (0x1fb7, 2), (0x2007, 2), (0x20ab, 2), (0x267c, 20),
        (0x26e1, 6), (0x26f3, 38), (0x2743, 20), (0x2788, 8), (0x27ec, 17),
        (0x28b2, 6), (0x2902, 4), (0x2960, 8), (0x2a2e, 10), (0x2a59, 5),
        (0x2a78, 3), (0x2ad0, 16), (0x2c68, 45), (0x2ff8, 12), (0x301a, 1),
        (0x301e, 1), (0x3388, 91), (0x3444, 49), (0x36f4, 4), (0x3817, 4),
        (0x39ec, 28), (0x3d44, 30),
    ],
    6: [(0x18, 30), (0x368, 1)],
    7: [(0x2C, 1)],
    8: [(0xBD4, 24)],
}


def member(data, index):
    at = 16 + index * 2
    return data[word(data, at) * 32 : word(data, at + 2) * 32]


def unpack(loader, packed):
    """Run the resident INT 65h decompressor once at generation time."""
    u = Uc(UC_ARCH_X86, UC_MODE_16)
    u.mem_map(0, 0x50000)
    u.mem_write(0x10000, loader)
    u.mem_write(0x20000, packed)
    u.mem_write(0x1FF00, b"\xff\xff")
    for reg, value in ((x.UC_X86_REG_CS, 0x1000), (x.UC_X86_REG_SS, 0x1000),
                       (x.UC_X86_REG_SP, 0xFF00), (x.UC_X86_REG_DX, 0x2000),
                       (x.UC_X86_REG_BX, 0x3000)):
        u.reg_write(reg, value)
    u.emu_start(0x10004, 0x1FFFF, count=6_000_000)
    if u.reg_read(x.UC_X86_REG_IP) != 0xFFFF:
        raise ValueError("AFLB decompression failed")
    size = (u.reg_read(x.UC_X86_REG_BX) - 0x3000) * 16 + u.reg_read(x.UC_X86_REG_DI)
    if not 0 < size <= 0x20000:
        raise ValueError(f'Invalid unpacked size {size}')
    return bytes(u.mem_read(0x30000, size))


def programs(game):
    for i, (name, base) in enumerate((("NONE.COM", 0x200), ("CDDRV.COM", 0x240), ("ED4.EXE", BASE))):
        data, ss, sp, _, _ = (load_com if i < 2 else load_mz)(checked_file(game, name, HASHES), base)
        yield i, base, data, ss, sp
    archive = checked_file(game, "DATA10.DAT", HASHES)
    loader = member(archive, 0)
    yield 3, BASE, loader, 0, 0
    yield 4, SHELL, unpack(loader, member(archive, 1)), 0, 0
    for i, name in enumerate(("DATA11.DAT", "DATA_H.DAT", "DATA_I.DAT"), 5):
        packed = member(checked_file(game, name, HASHES), 0)
        yield i, SHELL, unpack(loader, packed), 0, 0
    data, ss, sp, _, _ = load_mz(checked_file(game, "TITLE.EXE", HASHES), BASE)
    yield 8, BASE, data, ss, sp
    yield 9, MAP_CS, b"\0", 0, 0  # Dispatch only


# Opcode 50h calls a routine in the current map at DS:B310. Two
# maps overlap other routines at the same CS:IP, so use a second dispatcher.
MAP_CS = SHELL + 0xF45 + 0xB31
MAPS = {
    5: {0x0004: 0xEAB, 0x0006: 0x1820, 0x3022: 0x17AD, 0x401E: 0x10E7,
        0x6042: 0xE03, 0x6046: 0xA8C, 0x6080: 0x20AA},
    9: {0x0000: 0x17CC, 0x4019: 0xE5D},
}


def scripts(game):
    loader = member(checked_file(game, "DATA10.DAT", HASHES), 0)
    archives = {i: checked_file(game, f"DATA_{c}.DAT", HASHES)
                for i, c in enumerate("ABCDEFG") if c in "ADEG"}
    parts = {}
    for module, entries in MAPS.items():
        parts[module] = []
        for number, ip in entries.items():
            chapter, index = divmod(number, 4096)
            data = unpack(loader, member(archives[chapter], index))
            if b"\x50" + ip.to_bytes(2, "little") not in data:
                raise ValueError(f"Missing map call {number:04X}:{ip:04X}")
            parts[module].append((MAP_CS, data, [(MAP_CS, ip)]))
    return parts


def analyze_images(module, base, data, maps):
    roots = [(base, ip) for ip in ROOTS.get(module, ())]
    ds = base + {5: 0xF45, 6: 0x28D, 7: 0x208}.get(module, 0)
    roots.extend(near_tables(data, base, ((base, ds, *t) for t in TABLES.get(module, ()))))
    parts = [(base, data, roots)] if roots else []
    parts.extend(maps.get(module, ()))
    if module == 2:
        moved = base + 0x8A00
        parts.append((moved, data, [(moved, 0x2A)]))
    exits = [(base, ip) for ip in (0x154, 0x28E, 0x34E)] if module == 8 else ()
    code, heads = discover_parts(module, parts, noreturn_calls=exits)
    return parts, code, heads


def generate(game, out):
    disc = dos_file(game, "CD")
    checked_file(disc, "TRACK01.ISO", HASHES)
    for name in ("ED4.CUE", *(f"TRACK{i:02}.OGG" for i in range(2, 59))):
        if not dos_file(disc, name).is_file():
            raise FileNotFoundError(disc / name)
    maps = scripts(game)
    generate_images(out, programs(game), lambda *args: analyze_images(*args, maps)[1:])


def package_assets(game, out):
    out.mkdir(parents=True, exist_ok=True)
    for name in ("ED4.EXE", "TTN.SCR", "TANDON.TTN", "GAME.INI", "ASCII16.FON",
                 "CHFONT.BIN", "ED4GAIJI.FON", *(f"DATA{i}.DAT" for i in range(10, 14)),
                 *(f"DATA_{c}.DAT" for c in "ABCDEFGHIJ")):
        shutil.copyfile(dos_file(game, name), out / name)
    for folder, names in (
        ("SAVE", ("ED4_98.CFG",)),
        ("EFFECT", sorted(p.name for p in dos_file(game, "EFFECT").iterdir()
                          if p.suffix.upper() == ".EFC" and p.stem.isdigit())),
        ("CD", ("ED4.CUE", "TRACK01.ISO", *(f"TRACK{i:02}.OGG" for i in range(2, 59)))),
    ):
        source = dos_file(game, folder)
        (out / folder).mkdir(exist_ok=True)
        for name in names:
            shutil.copyfile(dos_file(source, name), out / folder / name)
