"""Translate the two DOS programs in PLAY.BAT."""

import struct

from analyze import (
    Analyzer, link_mz_overlays, load_dos, relocated_far_immediates,
    relocated_far_pointers, relocated_far_tables,
)
from blocks16 import bx_switch_targets, discover, near_tables
from step16 import msem87_probe, staged_emu87, static_bx_jump

from common.dos import checked_file, word
from common.translate import generate_images
from .extract import BASE, extract

TARGET = "JxqyNative"
VERIFY_TARGETS = ()
HASHES = {
    "TITLE.EXE": "57d03143786c9efb28bbce38d78c82a2007402f74e3cea7873cb2747935d2649",
    "MAIN.EXE": "8e8bd812cc6abdad0b2a60e570daa3e1f616c37884b2319022a39619f19e4141",
}
MATH = (BASE + 0xB3D, BASE + 0x562)
OVERLAY = 0x6000
EMU87_RETF = (0xD000, 8)

# The FNINIT probe selects the software implementation. These blocks
# contain hardware-only x87 instructions on the other branch.
DEAD_BLOCKS = {
    f"{m} {cs:04X}:{ip:04X}"
    for m, cs in enumerate(MATH)
    for ip in (
        0x1BF, 0x1D6, 0x1E6, 0x25F, 0x268, 0x6EC, 0x6F2, 0x707,
        0x727, 0x72C, 0x73E, 0x741, 0x76C, 0x771, 0x783, 0x788,
    )
}


def prepare(module, raw):
    ds = (0xDC30, 0x29B20)[module]
    roots = [(BASE, (0x38C, 0x10)[module]), (BASE, (0x461, 0xE5)[module])]
    # Second-pass far-heap search selected by MOV DI / CALL DI.
    roots.append((BASE, (0x1AD8, 0x22F4)[module]))
    # The CRT scales powers of ten through a BP-relative near callback.
    roots.extend((BASE, p) for p in ((0x3C52, 0x3C5C) if module else (0x2BBC, 0x2BC6)))
    if module:
        data, sites = extract(raw)
        ss, sp = BASE + 0x36F9, 0x1800
    else:
        data, ss, sp = load_dos(raw, BASE, entry=roots[0])
        sites = tuple(Analyzer(raw).relocation_sites())

    def callbacks(part, relocs):
        for _, _, t in relocated_far_immediates(part, relocs):
            if BASE <= t[0] < BASE + ds // 16 - 0x26:
                roots.append(t)

        # Menu callbacks are installed into DGROUP with two direct MOVs.
        for at in relocs:
            if (at >= 10 and part[at - 10:at - 8] == part[at - 4:at - 2] == b"\xc7\x06"
                    and word(part, at - 8) + 2 == word(part, at - 2)
                    and word(part, at) in (0x2029, 0x3027)):
                roots.append((word(part, at), word(part, at - 6)))

    callbacks(data, sites)
    for _, targets in relocated_far_tables(data, sites, 0, ds, min_count=6):
        roots.extend(targets)
    # CRT startup/exit lists, game event handlers and the script command table.
    for at, target in relocated_far_pointers(data, sites, ds, ds + (0x18F8 if module else 0xB70)):
        if BASE <= target[0] < BASE + ds // 16 - 0x26 and at != ds + 0x18F0:
            roots.append(target)
    if not module:
        return (module, BASE, data, ss, sp), data, roots

    # LINK at 1931:07CA adds the DGROUP bias and reads the sparse MZ number.
    # The last page is followed by a non-MZ trailer.
    body, stubs = link_mz_overlays(
        raw[:0x3F000], BASE, data, OVERLAY, 0x7D16, 86,
        bias_table=ds + 0x1904, number_table=ds + 0x1AF6,
        header_numbers=True, on_overlay=callbacks,
    )
    roots.extend(stubs)
    # The graphics library uses the BIOS mode number as an index at 1931:3074.
    # LOADFIX leaves the adapter in text mode 3. The game selects VGA mode 13h.
    video = BASE + 0x831
    roots.extend(near_tables(body, BASE, [
        (video, BASE + ds // 16, 0x1802 + 3 * 2),
        (video, BASE + ds // 16, 0x1802 + 0x13 * 2),
        (video, video, 0x3932 + 28, 6),
        (video, video, 0x4512 + 28, 6),
        (video, video, 0x4512 + 55, 23),
    ]))
    roots.extend([(video, 0x37E7), (video, 0x309D)])
    # A single resident RETF with space for inline MSEM87 operands from overlays.
    seg, ip = EMU87_RETF
    body.extend(bytes((seg - BASE) * 16 + ip - len(body)))
    body.append(0xCB)
    roots.append(EMU87_RETF)
    # Static dispatch does not install the INT 3Fh handler. Omit its destructor.
    resident = bytearray(data)
    struct.pack_into("<I", resident, ds + 0x18F0, 0)
    return (module, BASE, resident, ss, sp), bytes(body), roots


def analyze(module, base, data, roots):
    math = MATH[module]
    tables = [(0x20, 13), (0x874, 164), (0xC14, 4), (0xC31, 4)]
    roots = roots + list(near_tables(data, base, [(math, math, p, n) for p, n in tables]))
    roots.extend((math, ip) for ip in (0x3A, 0xCB0, 0xC39, 0xC1C, 0xE68, 0xE8C))

    def indirect(cs, inst, add):
        if cs == math:
            return
        # Unguarded Microsoft CRT switch and two game dispatch tables.
        counts = {
            (BASE, 0x125D): 8, (BASE, 0x1A09): 8,
            (0x2029, 0xDA57): 6, (0x60F4, 0x48B): 7,
        }
        targets = bx_switch_targets(data, base, cs, inst,
                                    default_count=counts.get((cs, inst.address)))
        for target in targets:
            add(*target)
        if targets and cs >= OVERLAY:
            static_bx_jump(inst, targets, invalid="missing")

    def replace(cs, inst):
        if cs >= OVERLAY and inst.emu87_operand_ip is not None:
            return staged_emu87(inst, *EMU87_RETF, interrupt="interrupt")
        if cs == math:
            if inst.address == 0xF0:
                return msem87_probe(data, base, inst)
            if inst.fpu and not inst.emu87_int:
                return inst.length, "missing(cpu);"

    return discover(module, base, data, roots, replace=replace, indirect=indirect,
                    emu87_ints=True, noreturn_calls={(base, (0x45D, 0xE1)[module])})


def programs(game):
    return [prepare(i, checked_file(game, name, HASHES)) for i, name in enumerate(HASHES)]


def generate(game, out):
    prepared = programs(game)
    generate_images(out, (p[0] for p in prepared),
                    lambda m, b, _: analyze(m, b, *prepared[m][1:]))
