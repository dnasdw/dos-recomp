"""Static translation of the YNVSHELL launch chain."""

from step16 import opcode_variants
from analyze import load_com, load_mz
from blocks16 import discover, near_table, writable_far

from common.dos import checked_file
from common.translate import generate_images

TARGET = "WdragonNative"
VERIFY_TARGETS = ()
HASHES = {
    "YNVSHELL.COM": "629d5c71c96b2502cd9d256b2fabd74e7275b7014f0a0743cd0dd07a8204a6b8",
    "YNFONT.EXE": "35b8c12be3b73983bbca6a2b856897e494230d99182e7380fb57fddddb633761",
    "STR.EXE": "6d7d709c173ae530faa86f2474f2b312c76597fb15623e82a3c93072fa6379fb",
    "YNSOUND.COM": "e2c6a6a8576c4f2a96b7e3f156d7f48c9570ae03539fe9367adb78aebb364fa1",
    "LOGO.EXE": "2d36530b998888da0f35cef843c38daebb957905c58a5102ca5bbe9bf1baaeef",
    "D7OPEN.EXE": "e96d8a7bbc1aeab2a039945c64c350f557d64890049f49b186b6f77d85eb80b6",
    "KI.EXE": "fffeba985231cda4d636e93d10f598470b1f691d00275e4aa38e285893d43868",
    "D7END.EXE": "73d97e19edf83538c7fb51d5ceda9cf498d8f5521b45a32d855b15603d313896",
    "D7OVER.EXE": "e99c8bb66782a3892ddd388f654b95225aa21f3245fe7024d98c69da0941e340",
}
BASES = (0x200, 0x300, 0x270, 0x1300, 0x1400, 0x1400, 0x1400, 0x1400, 0x1400)
ENTRY = (0x100, 0, 0x11E, 0x100, 0, 0, 0, 0, 0)


def images(game):
    for module, name in enumerate(HASHES):
        base = BASES[module]
        loader = load_com if name.endswith('.COM') else load_mz
        data, ss, sp, cs, ip = loader(checked_file(game, name, HASHES), base)
        assert (cs, ip) == (base, ENTRY[module])
        yield module, base, data, ss, sp


def analyze(module, base, data):
    roots = [(base, ENTRY[module])]
    if module == 0:
        roots.append((base, 0x14C))
        roots.extend(near_table(data, base, 0x1F1, 6))
    if module == 2:
        roots.extend((base, ip) for ip in (0x2C, 0x5D, 0xDF))
    if module == 6:
        roots.extend(near_table(data, base + 0x1000, 0x1000E, 16))
    if module == 3:
        roots.append((base, 0x103))
        roots.extend(near_table(data, base, 0x115, 13))
        roots.extend(near_table(data, base, 0x473, 8))

    # Resident timer, font, CRT, mouse, and list rendering callbacks.
    handlers = {
        4: (0xC31, 0x2DDB, 0x46B, 0x35D),
        1: (0x3FFD, 0x4227, 0x332F, 0x1E52, 0xF06, 0x1302, 0x1AC4, 0xC6F, 0x261F, 0x26C3, 0x2704, 0x274B),
        3: (0x6FA, 0x913, 0x97A),
        5: (0x765,),
        6: (0x356, 0x945A, 0x71A8, 0x743B, 0x745F, 0x763C, 0x76A0, 0x76DC, 0x78E5, 0x7944, 0x796C, 0x7217, 0x724D, 0x7B6F, 0x7B90),
        7: (0x4A3,), 8: (0x1AF,),
    }
    roots.extend((base, ip) for ip in handlers.get(module, ()))
    if module == 6:
        roots.append((base + 0x1000, 0x101))
    # Input dispatch, scripted commands, menus, strategy and battle tables.
    tables = {
        1: [(0xA91, 9), (0xC39, 9)],
        4: [(0x3237, 6)],
        6: [(0x8A4, 7), (0x31F2, 13), (0x4358, 12), (0x59D2, 52),
            (0x625B, 5), (0x6280, 4), (0x67C5, 4), (0xA59C, 5), (0x6056, 6), (0x6214, 8), (0x7D01, 6), (0xAD01, 4),
            (0x8459, 5), (0x8F97, 8), (0xA466, 19), (0xA7E7, 11),
            (0xA82D, 9), (0xC048, 62), (0xEA0D, 9)],
    }
    for offset, count in tables.get(module, ()):
        roots.extend(near_table(data, base, offset, count))

    # Dialogue skips, sorting direction and tactical branch overrides.
    branches = {0x2239: 0x9090, 0x85F1: 0x0573, 0xA06A: 0x10EB, 0xBE33: 0x03EB, 0xC604: 0x05EB}
    if module == 6:
        roots.extend((base, ip + 2 + data[ip + 1]) for ip in branches)

    # Both glyph calls are populated by STR's INT 15h service at startup.
    font_call = {5: 0xEF4, 6: 0xF789, 7: 0x168B, 8: 0x731}.get(module)

    def replace(cs, inst):
        ip = inst.address
        if module == 6 and cs == base:
            if ip in (0x85E8, 0x85EF, 0x85F3):
                return opcode_variants(ip, (data[ip:ip + 2], bytes([data[ip] ^ 1, 0])), invalid="missing")
            if ip in branches:
                choices = inst.raw, branches[ip].to_bytes(2, "little")
                return opcode_variants(ip, choices, invalid="missing", short_branches=True)
        if module == 3 and inst.address in (0x93D, 0x94C):
            writable_far(inst)
        if font_call and ip in (font_call, font_call + 7):
            writable_far(inst)

    return discover(module, base, data, roots, replace=replace)


def generate(game, out):
    generate_images(out, images(game), analyze)
