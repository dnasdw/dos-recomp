"""Statically lift the resident SWD2 launcher and its four EXEC children."""

from analyze import load_dos
from blocks16 import discover, near_tables

from common.dos import checked_file
from common.translate import generate_images

TARGET = "Swd2Native"
VERIFY_TARGETS = ()
HASHES = {
    "SWD2.EXE": "01e5193b804e1e011c6b1e98f988a5d145903386612bf4ba30febd952db75b9a",
    "MEO.EXE": "ac7ce3378a46cf234a5825c14617dd883f056d9f2870f8c74921dc5f06996f1b",
    "RPG.EXE": "e717f1a90139bea6a39a02ff53242b60bdf2994262d946ea33b83c4b5007282f",
    "FIG.EXE": "d864f9b0d27bd2fb53f71b52a79c794e6a48d41904df1dc4127d5824a32f224f",
    "DEMO.EXE": "20bd1b15d6898654ee89f2e22d5c07276cdbf3c46f0465b7332ccbfee5e8c676",
}

# IRQ0 (including the short handler), keyboard, RIX, DAC and speaker timers.
HANDLERS = {
    1: [(0, 0x32D), (0, 0x1093)],
    2: [(0, 0x5DB4), (0, 0x5DF2), (0, 0x6EC0), (0x7E0, 0x151A), (0x946, 0x234), (0x946, 0x2D3)],
    3: [(0, 0x5E76), (0, 0x5EB4), (0, 0x6F82), (0x7EC, 0x151C), (0x952, 0x236), (0x952, 0x2D5)],
    4: [(0, 0x1BC3), (0, 0x1C2C), (0, 0x1883), (0x1C7, 0x1512)],
}

# Target segment, table segment (both relative to the image), offset and length.
# Pairs of blitters, RIX commands and device selectors, menus and script actions.
TABLES = {
    1: [(0, 0, 0x854, 7), (0, 0, 0x865, 7)],
    2: [
        (0, 0, 0x65A0, 5), (0, 0, 0x65AC, 5),
        (0x7E0, 0x7E0, 0xB44, 34),
        (0, 0xDF7, 0x376A, 25), (0, 0xDF7, 0x37A0, 42), (0, 0xDF7, 0x59D0, 62),
    ],
    3: [
        (0, 0, 0x6662, 5), (0, 0, 0x666E, 5),
        (0x7EC, 0x7EC, 0xB46, 34), (0, 0xE03, 0x2BBD, 108),
    ],
    4: [(0, 0, 0x1044, 7), (0, 0, 0x1055, 7), (0x1C7, 0x1C7, 0xB3C, 34)],
}


def images(game):
    for module, name in enumerate(HASHES):
        base = 0x700 if module else 0x200
        yield module, base, *load_dos(checked_file(game, name, HASHES), base, entry=(base, 0))


def analyze(module, base, data):
    roots = [(base, 0)]
    roots.extend((base + seg, ip) for seg, ip in HANDLERS.get(module, ()))
    tables = ((base + cs, base + seg, ip, n) for cs, seg, ip, n in TABLES.get(module, ()))
    roots.extend(near_tables(data, base, tables))
    return discover(module, base, data, roots)


def generate(game, out):
    generate_images(out, images(game), analyze)
