"""Translate the Taikou launcher, resident sound driver and three MZ children."""

from analyze import load_com, load_mz, mz_far_pointers
from blocks16 import ax_switch_count, discover, near_table, stack_interrupt
from step16 import opcode_variants

from common.dos import checked_file, dos_file
from common.translate import generate_images

# EXEC returns with carry clear and 4Dh returns the child's AL with AH clear.
# File errors go directly to the caller, never to the INT 24h handler.
DEAD_BLOCKS = {
    f"0 0200:{ip}"
    for ip in (
        "022A 0231 0238 023D 0258 0259 025F 0263 0266 026B "
        "0271 0298 02A3 02A4 02BD 02C2 02C6 02CA 02D3 037F"
    ).split()
}

TARGET = "TaikouNative"
VERIFY_TARGETS = ("taikou_rules",)
HASHES = {
    "KOEI.EXE": "0a962c62baf32e8beda9f00d0c949bf9b22b811d9028cbca22176d1fd740fc1e",
    "FMDRV.COM": "803becf535bcf025447f60418573628dc4cdf69094ceaea5c16d377b27c7ddf0",
    "OPEN.EXE": "44252b578bc587c3abf18e1eab6cb1e5797c05182fd5c050c1f4f31a8e7a8c50",
    "MAIN.EXE": "231caf865eeed48e8c6d28b8e7addc043c6e4db2a6f6f6eb553225f69a4a6804",
    "END.EXE": "d558ac9c08dd1d81419ab57c5bf7d1450a1f638131767d2eaafe085b4e3ea6a4",
}
ENTRY = (0x100, 0x100, 0x479C, 0x47FC, 0x1D48)


def images(inputs):
    for module, raw in enumerate(inputs):
        load = load_com if module == 1 else load_mz
        base = (0x200, 0x300, 0x500, 0x500, 0x500)[module]
        data, ss, sp, cs, ip = load(raw, base)
        assert (cs, ip) == (base, ENTRY[module])
        yield module, base, data, ss, sp


def analyze(module, base, data, raw):
    roots = [(base, ENTRY[module])]
    if module == 0:
        # DOS critical error and INT 65h resident services.
        roots.extend([(base, 0x2A4), (base, 0x2E0)])
        roots.extend(near_table(data, base, 0x20F, 3))
    elif module == 1:
        # Driver stubs, IRQ0 handler, service and music command tables.
        roots.extend((base, ip) for ip in (0x108, 0x10A, 0x10C, 0x10E, 0x1DE))
        for start, count in ((0x253, 18), (0xC92, 21), (0x1024, 21), (0x11A4, 5)):
            roots.extend(near_table(data, base, start, count))
    else:
        # Callback tables in DGROUP, break, critical error, timer, CRT,
        # formatted text, decompression and ending callbacks.
        regions = {2: (0xE880, 0xECE8), 3: (0x5D9C0, 0x60E90), 4: (0xEFB8, 0xF4AA)}
        roots.extend(mz_far_pointers(raw, data, *regions[module]))
        handlers = {
            2: (0x63A6, 0x6405, 0x647A, 0x485F, 0x4959, 0x5F15, 0x62BD),
            3: (0x4E7A, 0x4ED9, 0x4F4E, 0x48BF, 0x49B9, 0x60C1, 0x62E6, 0x6F33, 0x8510, 0x8548),
            4: (0x38E6, 0x3945, 0x39BA, 0x1E0B, 0x1F05, 0x3483, 0x382B, 0x5099, 0x5734),
        }
        roots.extend((base, ip) for ip in handlers[module])

    def indirect(cs, inst, add):
        op = inst.op1
        if inst.mnemonic != "jmp" or op.seg != "cs" or module < 2:
            return
        start = (cs - base) * 16 + (op.disp & 0xFFFF)
        if cs == base and start == inst.address - 38:
            # Planar graphics dispatches on modes 0..4.
            count = 5
        else:
            count = ax_switch_count(data, base, inst)
        if not count:
            raise ValueError(f"{module}: unknown switch at {cs:04x}:{inst.address:04x}")
        for target in near_table(data, cs, start, count):
            add(*target)

    # The three EXEs link the same VGA routines at different offsets.
    blit = (0, 0, 0x273A, 0x802, 0xD0)[module]
    glyph = (0, 0, 0x2B5A, 0xC92, 0x4F0)[module]
    sites = {2: (0x4AA4, 0x4B2E), 3: (0x4AC6, 0x4B50), 4: (0x2012, 0x209C)}

    def replace(cs, inst):
        ip = inst.address
        if cs != base or module < 2:
            return
        # The transparent blitter copies logical instructions from its mode table.
        if ip - blit in (0, 11, 22):
            table = blit + 26
            choices = [data[i : i + 2] for i in range(table, table + 16, 2)]
            return opcode_variants(ip, choices, invalid="missing")
        if module == 3:
            # The ES prefix stays fixed. The opaque blitter writes either
            # MOV ES:[BX],AL (glyph) or MOV ES:[BX],AH (zero).
            if ip - 0xB60 in (0, 12, 24, 56, 68, 80):
                assert inst.raw == b"\x26\x88\x07"
                return opcode_variants(ip, (inst.raw, b"\x26\x88\x27"), invalid="missing")
            # Flood fill selects NOT AL or two NOPs for each plane.
            if ip in (0x1397, 0x13A7, 0x13B7):
                return opcode_variants(ip, (b"\xf6\xd0", b"\x90\x90"), invalid="missing")
        # Two glyph loops rewrite the logical operation on each of three planes.
        if ip - glyph in (0, 16, 32, 72, 88, 104):
            assert inst.raw == b"\x0a\xc6"
            return opcode_variants(ip, (inst.raw, b"\x08\xf0", b"\x20\xd0"), invalid="missing")
        if ip in sites[module]:
            stack_interrupt(inst, 6)

    # The CRT indirect exit is followed by a relocated segment word.
    noreturn = {(base, ENTRY[module] + 0xF1)} if module >= 2 else set()
    return discover(
        module, base, data, roots, indirect=indirect, replace=replace, noreturn_calls=noreturn
    )


def generate(game, out):
    inputs = [checked_file(game, name, HASHES) for name in HASHES]

    def translate(module, base, data):
        return analyze(module, base, data, inputs[module])

    generate_images(out, images(inputs), translate)


def package_assets(game, out):
    """Copy the release's data and fonts without importing save slots."""
    names = [
        "1.PAT",
        "2.PAT",
        "ANIME.PUT",
        "END.DAT",
        "EV_PIC.DAT",
        "GRAPH.BRG",
        "GRAPH.DAT",
        "GRAPH.PUT",
        "HEX.PUT",
        "HIME.PUT",
        "INT_BAK.NPK",
        "KAO.PUT",
        "MAP.DAT",
        "MENU.DAT",
        "MESSAGE.DAT",
        "MONTA.PUT",
        "OPEN.DAT",
        "PTN.DAT",
        "SAIKORO.PUT",
        "SIRO_PNT.DAT",
        "TBS.DAT",
        "TITEM.DAT",
        "UNIT.PUT",
    ]
    out.mkdir(exist_ok=True)
    for entry in out.iterdir():
        if entry.name not in names or entry.is_symlink():
            raise ValueError(f"Unexpected file in asset directory: {entry}")
    for name in names:
        data = dos_file(game, name).read_bytes()
        dest = out / name
        if not dest.exists() or dest.read_bytes() != data:
            dest.write_bytes(data)
