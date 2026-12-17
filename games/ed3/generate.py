"""Translate the ED3 launcher, resident services and AFLB program members."""

import shutil

from analyze import load_com, load_mz
from blocks16 import discover_parts, near_tables

from common.dos import checked_file, dos_file, word
from common.translate import generate_images

TARGET = "Ed3Native"
VERIFY_TARGETS = ("ed3_rules", "ed3_paths")
HASHES = {
    "TITLE.EXE": "c8b5d9f0578c4adcdde00bd73cf644aaac879972cefa80bcd2c228eca9a2f087",
    "NONE.COM": "fd4f78100eaf55d4bb2e005ab88ea65d505901f848ab6215e3bd512b7ea07e73",
    "CDDRV.COM": "8fbcc075cb10bb2f1bed19106c4552ded7aff4dc5f902990ea3614f29e30f715",
    "ED3.EXE": "317336e0db1538303a83b865b2bf390f7b6f0827041103cafa188dabac3d4175",
    "ED3_DT00.DAT": "eb26cb6b0c6eb2870a363b6c7f5574c26bbf9c85789f00194e8c741e75c9dd49",
    "ED3_DT01.DAT": "fb942138c79305e89fb16e2609194f5aa868473958604d628963eb4861dc028b",
    "ED3_DT02.DAT": "6e1274916171548cee2331af20f0ee522d3797bb5586bf6c2709b18044db3667",
    "ED3_DT03.DAT": "cb894d3ab28d079f4e69e03883ea63fabe68b4d2dfd54ec3ee1e93e2440f62aa",
    "ED3_DT04.DAT": "68f732e8a041a407e82a612ad0bb85e388a46c692196ba8c6d851e9bef094372",
    "ED3_DT05.DAT": "29a72bf9f23eadd0e9f573239d488d47854a1ba5e67e8b885a9b9219702f780d",
    "ED3_DT06.DAT": "bab149a9c49fbf4d0f678b209a4304877e587eb710dd84a5038e98d25d707f2f",
    "ED3_DT07.DAT": "0e1be7b3681f904de83702990e6800afb0baec83797d82bf973cac5037340448",
    "ED3_DT08.DAT": "c10d7cab30d7082ae46866efa12f86a0ac41d2574b139875174b3c57ff38d415",
    "ED3_DT10.DAT": "35b8edbaca0dec51e1913689a72f4a7fe6e436a203c9000af9e0df2e2bd7e146",
    "ED3_DT11.DAT": "08a05859445c9348de21960d78b5f6b8f1f25922e6ea4e736fcf4c08c66264ba",
    "ED3_DT13.DAT": "2b1b183a8003ac5215d6e0346b2d2df6a99cee6ef90b2209304793f9adfc5b00",
    "ED3_DT14.DAT": "6f435bd9723257d039afb4465b13e862b5364c7ce63a6bfa7ba9f834a3d29c16",
    "TRACK01.ISO": "f15ef3d276bd2ec8d8c1dfafe21f326cc70bc5d6f046599e279797a2bb087e49",
}

# The two drivers remain resident below the EXE. ED3 relocates itself up
# by 7000h paragraphs, then loads DT10:0 over the original EXE segment.
BASE = 0x400
SHELL = BASE + 0xDF0
ROOTS = {
    0: [0x100, 0x117, 0x15A, 0x17C],
    1: [0x100, 0x10B],
    2: [0],
    3: [0, 4, 0x42, 0x45, 0x3D5, 0xB84],
    4: [0, 0xD7, 0xF1, 0xF7, 0xDA7, 0xDF0, 0x868, 0xFBF, 0x1176, 0x1217, 0x1688, 0xD27, 0xD77],
    5: [0, 0x4556, 0x4B40, 0x1849, 0x477A, 0x1B23, 0x3A79, 0x4F25],
    6: [
        0, 0xDC, 0xD02, 0x9B2, 0x5410, 0x605D,  # Entry, exit and interrupt vectors
        0x18D, 0x1A7, 0x1AD, 0x4F80, 0x5012, 0x6EB1,  # Stack-built returns and formatting
        0x2AC8, 0x2D0C, 0x5ECE, 0x5F0E, 0x59A9, 0x5986,  # Drawing callbacks
        0x33D8,  # Battle route completion, also used by the length guard below
        0x6F69, 0x6F6F, 0x6F7B, 0x6F8F, 0x6FA0,  # Dialogue glyph sizes
    ],
    # TITLE passes its stream writer at 2041h to the formatter at 1E64h.
    # A missing or empty TANDON.TTN reaches the indirect call at 0788h.
    7: [0, 0x265A, 0x261D, 0x657, 0x2FF, 0x2041],
}
TABLES = {
    3: [(0x1630, 27)],
    4: [(0x1DE4, 30)],
    5: [(0xFAE, 36, 6), (0x108C, 7, 8)],
    6: [
        # Sprite, battle, menu, script and expression dispatch tables in DGROUP.
        (0x7A8, 2),  # Return addresses pushed by the battle command menu
        (0x808, 112), (0x96E, 28), (0x9DA, 30), (0xAEE, 49),
        (0xB6E, 3), (0xC52, 15), (0x10CA, 12), (0x1120, 4), (0x129E, 168),
        (0x13EE, 27), (0x147E, 30),
        # Draw and input callbacks in the menu descriptors.
        (0x17E2, 1), (0x186C, 1), (0x1AD2, 2), (0x1B41, 2), (0x1CC8, 2),
        (0x1CE4, 1), (0x1D48, 2), (0x1D68, 1), (0x1D74, 2), (0x1D80, 2), (0x1D8C, 1),
        (0x1DE1, 2), (0x1E0A, 2), (0x1E55, 2),
    ],
    7: [(0xBD4, 24)],
}


# Opcode 50h calls a far routine at the current script base. Map code
# lives at DS:B900. Battle code lives at DS:D500. Several maps reuse IPs
# in other chapters, so give those chapters separate dispatch tables.
MAP_CS = SHELL + 0xA2D + 0xB90
MAP_ROUTINES = {
    0x0000: [0x12F6], 0x0047: [0x108E], 0x005C: [0xB08, 0xB34],
    0x1040: [0x18BE], 0x1068: [0x940, 0x96C],
    0x2018: [0x16A4], 0x2019: [0x1488], 0x201A: [0x1804],
    0x201B: [0x120E], 0x201D: [0x1876],
    0x203B: [
        0xE32, 0xE42, 0xE6C, 0xE74, 0xE8C, 0xEA9, 0xF05, 0xFB9,
        0x1014, 0x102D, 0x1047, 0x1061, 0x1070, 0x107F,
    ],
    0x2040: [0xFE6], 0x2068: [0xD98, 0xDC4],
    0x3034: [0x150C], 0x3063: [0xDB6, 0xDE2],
    0x4076: [0x1248, 0x1274],
    0x504B: [0x13E], 0x5070: [0xD2E, 0xD5A],
    0x6024: [0x6FC], 0x6028: [0x105C], 0x602A: [0x51C],
    0x602B: [0x436], 0x6065: [0x10B4, 0x10E0],
    0x7024: [0x13CA], 0x7029: [0x108A], 0x7037: [0x694, 0x69A, 0x6F0, 0x72B],
    0x8018: [0x740], 0x804F: [0xC1E], 0x806A: [0x118C],
    0x8081: [0x45C, 0x5A7, 0x5C1],  # Animate the hilltop, load graphics and start the ending
}
# Opcode 5Fh can load an additional script in the same buffer as battles.
# Map 8002h loads member 810Ah and calls 296D:001A before playing music.
AUX_CS = SHELL + 0xA2D + 0xD50
AUX_ROUTINES = {0x8093: [0x166], 0x8094: [0x1AA], 0x810A: [0x1A]}
MAP_CHAPTERS = {6: (0, 2, 4, 5, 8), 8: (1, 3, 6), 9: (7,)}


def script_parts(scripts, routines, chapters, segment):
    for script, ips in routines.items():
        chapter, index = divmod(script, 4096)
        if chapter in chapters:
            data = member(scripts[chapter], index)
            for ip in ips:
                if b"\x50" + ip.to_bytes(2, "little") not in data:
                    raise ValueError(f"No script call to {script:04x}:{ip:04x}")
            yield segment, data, [(segment, ip) for ip in ips]


def package_assets(game, out):
    """Keep the original disc layout and start with an empty save directory."""
    out.mkdir(parents=True, exist_ok=True)
    (out / "SAVE").mkdir(exist_ok=True)
    for name in (
        "TTN.SCR", "TANDON.TTN", "ED3.EXE", "GAME.INI", "ED3_98.CFG",
        "ASCII16.FON", "CHFONT.BIN", "ED3GAIJI.FON",
        *(f"ED3_DT{i:02}.DAT" for i in range(15) if i != 9),
    ):
        shutil.copyfile(dos_file(game, name), out / name)
    for folder, names in (
        ("EFFECT", (f"{i:03}.EFC" for i in range(30))),
        ("CD", ("ED3.CUE", "TRACK01.ISO", *(f"TRACK{i:02}.OGG" for i in range(2, 68)))),
    ):
        source = dos_file(game, folder)
        (out / folder).mkdir(exist_ok=True)
        for name in names:
            shutil.copyfile(dos_file(source, name), out / folder / name)


def member(data, index):
    at = 16 + index * 2
    return data[word(data, at) * 32 : word(data, at + 2) * 32]


def analyze_images(module, base, data, scripts):
    """Keep each block tied to its source image, including overlaid scripts."""
    def replace(cs, inst):
        if module == 6 and cs == SHELL and inst.address == 0x33B6:
            # The route walker packs two bits per step backwards into 32 bytes.
            # A cycle in battle 2087h wraps CH and overwrites other actors' routes,
            # then the animation count. Leave a full 127-step route intact when
            # AL is zero. Otherwise discard the overflow using the idle cursor.
            return inst.length, (
                "cpu->ip = cpu->al && cpu->ch ? 0x33b8 : 0x33d8;\n"
                "if (cpu->al && !cpu->ch) cpu->ch = 0x7f;"
            )

    roots = [(base, ip) for ip in ROOTS.get(module, ())]
    ds = base + {5: 0x52D, 6: 0xA2D}.get(module, 0)
    roots.extend(near_tables(data, base, ((base, ds, *t) for t in TABLES.get(module, ()))))
    parts = [(base, data, roots)] if roots else []
    if module == 2:
        moved = base + 0x7000
        parts.append((moved, data, [(moved, 0x2A)]))
    if module in MAP_CHAPTERS:
        parts.extend(script_parts(scripts, MAP_ROUTINES, MAP_CHAPTERS[module], MAP_CS))
    if module == 6:
        if base + word(data, 0xAA14) != ds:
            raise ValueError("Unexpected DT11 data segment")
        parts.extend(script_parts(scripts, AUX_ROUTINES, (8,), AUX_CS))
    # TITLE's exit wrappers never return. The word following CALL 0366h
    # at 028Eh is the startup data segment, written at 0003h.
    exits = [(base, ip) for ip in (0x154, 0x28E, 0x34E)] if module == 7 else ()
    code, heads = discover_parts(module, parts, noreturn_calls=exits, replace=replace)
    return parts, code, heads


def analyze(module, base, data, scripts):
    _, code, heads = analyze_images(module, base, data, scripts)
    return code, heads


def programs(game):
    for i, (name, base) in enumerate((("NONE.COM", 0x200), ("CDDRV.COM", 0x240), ("ED3.EXE", BASE))):
        data, ss, sp, _, _ = (load_com if i < 2 else load_mz)(checked_file(game, name, HASHES), base)
        yield i, base, data, ss, sp
    files = {n: checked_file(game, f"ED3_DT{n}.DAT", HASHES) for n in (10, 11, 13, 14)}
    if member(files[13], 0) != member(files[14], 0):
        raise ValueError("Opening and ending programs differ")
    overlays = ((10, 0, BASE), (10, 1, SHELL), (13, 0, SHELL + 0x100), (11, 0, SHELL))
    for i, (n, part, base) in enumerate(overlays, 3):
        yield i, base, member(files[n], part), 0, 0
    data, ss, sp, _, _ = load_mz(checked_file(game, "TITLE.EXE", HASHES), BASE)
    yield 7, BASE, data, ss, sp
    # Dispatch only. INT 65h reads the actual map bytes at runtime.
    for module in (8, 9):
        yield module, MAP_CS, b"\0", 0, 0


def generate(game, out):
    disc = dos_file(game, "CD")
    checked_file(disc, "TRACK01.ISO", HASHES)
    for name in ("ED3.CUE", *(f"TRACK{i:02}.OGG" for i in range(2, 68))):
        if not dos_file(disc, name).is_file():
            raise FileNotFoundError(disc / name)
    scripts = {i: checked_file(game, f"ED3_DT{i:02}.DAT", HASHES) for i in range(9)}
    generate_images(out, programs(game), lambda *args: analyze(*args, scripts))
