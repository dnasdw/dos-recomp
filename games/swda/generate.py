"""Build SWDA's resident launcher and its child DOS programs."""

from analyze import load_mz
from blocks16 import discover, near_table

from common.dos import checked_file
from common.translate import generate_images

TARGET = "SwdaNative"
VERIFY_TARGETS = ("swda_rules",)
# The fixed arena always fits the launcher's 1000h paragraphs. INT 2Fh
# reports no XMS manager, so 4399h stays clear and the cache-length table
# at 2D0Ah remains zero. INT 61h falls through to the disk reader.
DEAD_BLOCKS = {
    f"0 0200:{ip}"
    for ip in (
        "0019 015E 0163 0176 0182 018C 0191 019C 019D 01BB "
        "0201 0207 0212 0217 021A 022B 0231 0242 0251 028C "
        "0291 02CF 02D2 02DD 02DE 02E5 02FF 033D"
    ).split()
}
HASHES = {
    "SWDA.EXE": "b075987a5e8f44221ff52c451651f1f5538babf132bdad6fcdc2d49692a2155e",
    "MEO.EXE": "d3453e90c86d21beba28cc0b9389c05558c77b6b35ffffe1f482a786603e030b",
    "RPG.EXE": "0246f9af1385389d21fe79f2dee811c9b79312d3ce5a87137aff6c3a743fd553",
    "FIG.EXE": "d168556d48adc1f11005a6936e6899da64a028186e7c2a5bbed724dfc2211349",
}


def images(game):
    for module, name in enumerate(HASHES):
        base = 0x200 if module == 0 else 0x700
        data, ss, sp, cs, ip = load_mz(checked_file(game, name, HASHES), base)
        assert (cs, ip) == (base, 0)
        yield module, base, data, ss, sp


def analyze(module, base, data):
    roots = [(base, 0)]
    if module == 0:
        roots.append((base, 0x434))
        roots.extend(near_table(data, base, 0x4BD, 8))
    else:
        timer, keyboard = {1: (0x33A, 0x175C), 2: (0x6CE4, 0x7E07), 3: (0x5D12, 0x6E35)}[module]
        roots.extend([(base, timer), (base, keyboard)])
    # The RIX timer chains to the game timer. DSP probe and sample completion
    # handlers are installed through direct interrupt vector writes.
    if module in (2, 3):
        rix, dsp, shift = (0x91F, 0xA83, 0) if module == 2 else (0x822, 0x986, 2)
        roots.append((base + rix, 0x14F7 - shift))
        roots.extend((base + dsp, ip - shift) for ip in (0x6B2, 0x6CF))
    # Near pointer tables (segment relative to load base, file image offset, count).
    # Graphics blitters, RIX dispatch, menus, script commands and audio callbacks.
    tables = {
        1: [(0, 0x863, 29)],
        2: [
            (0, 0x74D1, 7),
            (0x91F, 0x91F0 + 0xB1F, 34),
            (0, 0xF290 + 0x2F0F, 26),
            (0, 0xF290 + 0x2F47, 7),
            (0, 0xF290 + 0x6449, 82),
            (0xA83, 0xF290 + 0x7901, 8),
        ],
        3: [
            (0, 0x64FF, 7),
            (0x822, 0x8220 + 0xB1D, 34),
            (0, 0xE2C0 + 0x1DBD, 27),
            (0, 0xE2C0 + 0x2EC7, 48),
            (0x986, 0xE2C0 + 0x4A71, 8),
        ],
    }
    for segment, offset, count in tables.get(module, ()):
        roots.extend(near_table(data, base + segment, offset, count))
    return discover(module, base, data, roots)


def generate(game, out):
    generate_images(out, images(game), analyze)
