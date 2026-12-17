"""Translate G4X and its CD-ROM children, including Microsoft LINK overlays."""

import shutil
import struct

from analyze import (
    Analyzer,
    link_overlay_stubs,
    load_com,
    load_mz,
    load_mz_overlays,
    relocated_far_immediates,
    relocated_far_pointers,
    relocated_far_tables,
)
from blocks16 import (
    bx_switch_targets,
    discover,
    near_table,
    near_tables,
    stack_interrupt,
)
from step16 import staged_emu87, static_bx_jump

from common.dos import checked_file, dos_file, word
from common.iso9660 import iso_file
from common.translate import generate_images

# MSEM87 hardware-only entries end in the x87 trap below. The startup
# replacement selects software arithmetic in all four linked copies.
MATH = {
    4: (0x1543, 0x5090),
    5: (0x2A66, 0),
    6: (0x1E02, 0),
    9: (0xC5F, 0),
}
DEAD_BLOCKS = {
    f"{module} {cs:04X}:{delta + offset:04X}"
    for module, (cs, delta) in MATH.items()
    for offset in (
        0x1BF, 0x1D6, 0x1E6, 0x25F, 0x268, 0x6FB, 0x713, 0x733,
        0x738, 0x74A, 0x74D, 0x778, 0x77D, 0x78F, 0x794,
    )
}

TARGET = "Gin4exNative"
VERIFY_TARGETS = ("gin4ex_rules",)
HASHES = {
    "SYNUPS.COM": "b57d8a6979303126bdc3ca6a0c080c68c629f160738874ed04a4eb3b1420673f",
    "SYNPLAY.EXE": "9466d82309254ca41dee82896d7578763499d9c482319b88f39cd65590100464",
    "G4X.EXE": "b575fca98a51736099b6674d94325f9cddcbe84009aeb016eeca658e3d225c5d",
    "G4X.ISO": "c2182b243a2a0758e9aa85dcd71d7788428eb3d264844b87676946990803737e",
}
NAMES = ("", "INIT", "SELSD", "OPEN", "START", "STR", "TAC", "GOVER", "CMPL", "END")
ENTRY = [
    (0x200, 0x318),
    (0x636, 0x1A),
    (0x69C, 0x1A),
    (0x78B, 0x16),
    (0x600, 0x2B96),
    (0x198D, 0x12),
    (0x67A, 0x16),
    (0x74B, 0x10),
    (0x746, 0x1A),
    (0x7DC, 0x16),
]
# INT 3Fh stub offset and count, then DGROUP offsets of the entry bias and
# overlay number tables in the two Microsoft LINK executables.
OVL = {5: (0x26D66, 569, 0x7694, 0x77E4), 6: (0x1A726, 458, 0x80C4, 0x8228)}
OVERLAY_CS = 0x4800
EMU87_RETF = (0xD000, 8)


def package_assets(game, out):
    out.mkdir(parents=True, exist_ok=True)
    for name in ("G4X.ISO", "STARTG4X.BAT", *(f"G4XFDAT{i}.DAT" for i in range(4))):
        shutil.copyfile(dos_file(game, name), out / name)


def prepare(module, raw):
    if module >= 10:
        base = 0xB000 if module == 10 else 0xC000
        data, ss, sp, cs, ip = (load_com if module == 10 else load_mz)(raw, base)
        roots = [(cs, ip)]
        if module == 10:
            roots.extend((cs, ip) for ip in (0x253A, 0x26A0, 0x293E))
            roots.extend(near_table(data, cs, 0x1260, 24))
        else:
            roots.extend((cs, ip) for ip in (0x1C99, 0x20E9, 0x1EF4, 0x1C48))
        return (module, base, data, ss, sp), data, roots
    base = 0x600 if module else 0x200
    data, ss, sp, cs, ip = load_mz(raw, base)
    roots = [ENTRY[module]]
    crt, entry = ENTRY[module]
    at = (crt - base) * 16 + entry
    dgroup = word(data, at + 14)
    ds = (dgroup - base) * 16
    init = ds + word(data, at + (0x97 if module else 0x95))

    def callbacks(part, sites):
        # Exclude data pointers in the segments preceding DGROUP.
        for _, form, (seg, ip) in relocated_far_immediates(part, sites):
            if seg >= dgroup - (0x40 if form == "ax_dx" else 0x26):
                continue
            if form == "push" and ip in (0, dgroup):
                continue
            roots.append((seg, ip))

    sites = tuple(Analyzer(raw).relocation_sites())
    if module in (2, 4, 5, 6, 7, 8):
        callbacks(data, sites)
    # Far dispatch tables and the Microsoft C runtime's initialization list.
    for _, targets in relocated_far_tables(data, sites, 0, ds, min_count=6):
        roots.extend(targets)
    roots.append((crt, word(data, init + 4)))
    if module == 0:
        # The small-model launcher walks a near-pointer termination table
        # at DS:0508 after the credits or a normal quit from the load menu.
        roots.append((crt, word(data, ds + 0x508)))
    for at, target in relocated_far_pointers(data, sites, ds, init + 36):
        if target[0] == crt or (module == 6 and init - 68 <= at < init - 2):
            roots.append(target)
    if module == 6:
        roots.extend(
            (word(data, k), word(data, k - 2))
            for k in range(ds + 0x321A, ds + 0x3226, 4)
        )
    if module:
        heap = data.index(bytes.fromhex("1e5657ffd7")) + 3
        roots.extend((crt, word(data, k)) for k in (heap - 13, heap + 45))
    body = bytearray(data)
    if module in OVL:
        # Assign each overlay a distinct code segment for static dispatch.
        # Only the resident MZ is copied to guest RAM, leaving the heap free.
        start, count, bias, number = OVL[module]
        segments = [0]
        body.extend(bytes((OVERLAY_CS - base) * 16 - len(data)))
        for part, relocations in load_mz_overlays(raw, base):
            callbacks(part, relocations)
            segments.append(base + len(body) // 16)
            body.extend(part)
            body.extend(bytes(-len(body) % 16))
        for at, overlay, off in link_overlay_stubs(
            data, start, count, bias_table=ds + bias, number_table=ds + number
        ):
            struct.pack_into("<BHH", body, at, 0xEA, off, segments[overlay])
            roots.append((base + start // 16, at - start + start % 16))
        data = bytearray(data)
        data[init + 36 : init + 40] = bytes(4)  # Skip the overlay manager initializer.
        seg, off = EMU87_RETF
        body.extend(bytes((seg - base) * 16 + off - len(body)))
        body.append(0xCB)
        roots.append(EMU87_RETF)
    return (module, base, data, ss, sp), bytes(body), roots


# Timer, mouse and other indirect entries absent from the direct call graph.
EXTRA = {
    2: [(0xA31, 0xF6), (0x9D1, 0x2FF)],
    3: [(0x9A8, 0x66)],
    4: [(0x600, 0xCA76), (0x600, 0xC621)],
    5: [(0x216C, 0xF2), (0x2106, 0x2FD)],
    6: [(0x1A49, 0xF2), (0x19E3, 0x2FD)],
    # Both result programs pass a far pointer to an identity function to
    # their runtime array constructor when loading the constant tables.
    7: [(0xB49, 0xF8), (0xAE3, 0x303), (0xFC7, 0)],
    8: [(0xB53, 0xEC), (0xAED, 0x2F7), (0xFE5, 0)],
    9: [(0xB56, 0x66)],
}


def analyze(module, base, data, roots):
    roots.extend(EXTRA.get(module, ()))
    if module >= 10:

        def driver(cs, inst):
            # Shorten SYNUPS hardware delays and report no MPU-401.
            if module == 10 and inst.address in (0x353C, 0x3548):
                return 4, f"cpu->cx=0;cpu->ip={inst.address + 4};"
            if module == 10 and inst.address == 0x3C8B:
                return 3, "cpu->flags &= ~FLAG_CF;cpu->ip=0x3c8e;"

        return discover(module, base, data, roots, replace=driver)
    math_cs, delta = MATH.get(module, (0, 0))
    if math_cs:
        tables = [(0x20, 13), (0x880, 164), (0xC20, 4), (0xC3D, 4)]
        roots.extend(
            near_tables(
                data,
                base,
                [(math_cs, math_cs, delta + pos, count) for pos, count in tables],
            )
        )
        roots.extend(
            (math_cs, delta + ip) for ip in (0x3A, 0xCBC, 0xC45, 0xC28, 0xE74, 0xE98)
        )

    def indirect(cs, inst, add):
        if cs == math_cs and delta <= inst.address < delta + 0x2700:
            return
        # The unguarded runtime dispatch has eight entries.
        targets = bx_switch_targets(data, base, cs, inst, default_count=8)
        for target in targets:
            add(*target)
        if targets and cs >= OVERLAY_CS:
            static_bx_jump(inst, targets, invalid="missing")

    def replace(cs, inst):
        if cs == math_cs and delta <= inst.address < delta + 0x2700:
            if inst.address == delta + 0xF0:
                # With no x87, FNSTCW leaves the cleared probe word intact.
                # Both waits save CX. The failed comparison leaves AX zero
                # and falls through to XOR AX,AX via the second branch.
                return 0x3B, (
                    "push16(cpu,cpu->cx);cpu->cx=pop16(cpu);"
                    "mem_write16(cpu,cpu->ds,0x58,0);"
                    "cpu->ax=0;flags_cmp16(cpu,0,0x33f);"
                    f"cpu->ip={delta + 0x12B};"
                )
            if inst.fpu and not inst.emu87_int:
                return inst.length, "missing(cpu);"
        if cs >= OVERLAY_CS and inst.emu87_operand_ip is not None:
            return staged_emu87(inst, *EMU87_RETF, interrupt="interrupt")
        if (
            inst.raw == b"\xff\x5e\xf2"
            and data[inst.offset - 16 * base - 2 : inst.offset - 16 * base]
            == b"\x55\xf8"
        ):
            stack_interrupt(inst, -9)

    cs, ip = ENTRY[module]
    return discover(
        module,
        base,
        data,
        roots,
        indirect=indirect,
        replace=replace,
        noreturn_calls={(cs, ip + (0x106 if module else 0xF0))},
        emu87_ints=True,
    )


def programs(game):
    iso = checked_file(game, "G4X.ISO", HASHES)
    programs = []
    for i, n in enumerate(NAMES):
        raw = (
            iso_file(iso, "G4X" + n + ".EXE")
            if i
            else checked_file(game, "G4X.EXE", HASHES)
        )
        programs.append(prepare(i, raw))
    for i, n in enumerate(("SYNUPS.COM", "SYNPLAY.EXE"), 10):
        programs.append(prepare(i, checked_file(game, n, HASHES)))
    return programs


def generate(game, out):
    prepared = programs(game)

    def translate(module, base, data):
        return analyze(module, base, *prepared[module][1:])

    generate_images(out, (p[0] for p in prepared), translate)
    with (out / "images.c").open("a", encoding="ascii", newline="\n") as f:
        f.write("const uint16_t gin4ex_entry[][2]={\n")
        for cs, ip in ENTRY:
            f.write(f"{{{cs},{ip}}},\n")
        f.write("};\n")
