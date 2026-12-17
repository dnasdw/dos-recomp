"""Translate the SAN486 shell, resident drivers and three DOS children."""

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
from blocks16 import bx_switch_targets, discover, near_table, stack_interrupt
from step16 import static_bx_jump

from common.dos import checked_file, dos_file
from common.translate import generate_images

# The initial 4Ah resize preserves ZF from INC BX (0089h).
# EXEC of either resident driver returns with carry clear.
# File errors go directly to the caller, never to the INT 24h handler.
DEAD_BLOCKS = {
    f"0 0200:{ip}"
    for ip in (
        "065D 0660 06A6 06A9 06B0 06B3 06B6 07C5 07C7 07CD 07D1 07D4 "
        "07DB 07DE 07DF 07EA 07EB 0804 0809 080D 0811 081A"
    ).split()
}

TARGET = "San4pkNative"
VERIFY_TARGETS = ("san4pk_rules",)
HASHES = {
    "SAN486.COM": "8bb3d79630b02b8c64406a5fd85d3d4d53242a51f19e424f99b61e6a3e323d8d",
    "FMDRV.COM": "803becf535bcf025447f60418573628dc4cdf69094ceaea5c16d377b27c7ddf0",
    "GRP600C.EXE": "1f33eef9ddfd8d5437ceed8dd6bda1cf396c3ebdf7b95f590c9558f3acdf591d",
    "OPEN.EXE": "735d6d21cff289067f683c7d462a3b1ee1814eace1d94e08ac10ee9ed5be8935",
    "MAIN.EXE": "082a1854eb25b1765e80631928413dba6a2d3149c283345e04a9209d6a439cc0",
    "END.EXE": "ce587478ef9f611ca07da68c72641b29b39add6755d2e5442bd1195fa2b5c96f",
}
BASE = (0x200, 0x300, 0x480, 0xB00, 0xB00, 0xB00)
ENTRY = (0x100, 0x100, 0, 0x1050, 0x377C, 0x122E)
OVERLAY = 0x6200


def prepare(module, raw):
    base = BASE[module]
    load = load_com if module < 2 else load_mz
    data, ss, sp, cs, ip = load(raw, base)
    assert (cs, ip) == ((0x1ADD, 0xBE5) if module == 4 else (base, ENTRY[module]))
    image = module, base, data, ss, sp
    roots = [(base, ENTRY[module])]
    # Shell interrupt vectors, FM services and IRQ0, GRP600C blitters
    # and mouse handlers, then the three CRT divide-error handlers.
    extra = (
        (0x7EB, 0x827),
        (0x108, 0x10A, 0x10C, 0x10E, 0x1DE),
        (
            0x18, 0x234C, 0x28D7, 0x41D4, 0x41E5, 0x40F2, 0x415A, 0x3D83,
            0x3DC1, 0x4683, 0x480A, 0x43C1, 0x43A7, 0x4B46, 0x55D3, 0x574C,
        ),
        (0x111D,),
        (0x3849,),
        (0x12FB,),
    )
    roots.extend((base, off) for off in extra[module])
    tables = (
        ((0x64C, 3),),
        ((0x253, 18), (0xC92, 21), (0x1024, 21), (0x11A4, 5)),
        ((0x3D, 38), (0x41BA, 12)),
        ((0x418, 5), (0x46E, 5)),
        ((0xA8C, 5),),
        ((0x55E, 5), (0x5B4, 5)),
    )
    for start, count in tables[module]:
        roots.extend(near_table(data, base, start, count))
    if module < 3:
        return image, data, roots

    # The CRT and game share DGROUP. Ignore segment relocations for
    # ordinary data beyond the last code segment in each program.
    timer, ds, end, limit = {
        3: (0xC91, 0xAC70, 0xBAB6, 0x1554),
        4: (0x19F5, 0x46860, 0x511B8, 0x4257),
        5: (0xCAF, 0xD290, 0xE428, 0x17C9),
    }[module]
    handlers = (0x4A, 0x4B, 0xDA) if module == 3 else (0x56, 0x57, 0xE6)
    roots.extend((timer, pos) for pos in handlers)
    sites = tuple(Analyzer(raw).relocation_sites())
    for _, targets in relocated_far_tables(data, sites, 0, ds, min_count=6):
        roots.extend(targets)
    roots.extend(t for _, t in relocated_far_pointers(data, sites, ds, end) if t[0] < limit)

    def callbacks(part, relocs):
        roots.extend(t for _, _, t in relocated_far_immediates(part, relocs) if t[0] < limit)

    callbacks(data, sites)
    if module == 4:
        roots.extend(near_table(data, 0xF91, 0x4910 + 0x1CAE, 11))
        # Enter at the CRT after the overlay loader. Only the resident portion
        # occupies guest RAM. Give each overlay a unique CS for dispatch.
        body = bytearray(data)
        body.extend(bytes((OVERLAY - base) * 16 - len(body)))
        segments = [0]
        for part, relocs in load_mz_overlays(raw, base):
            callbacks(part, relocs)
            segments.append(base + len(body) // 16)
            body.extend(part)
            body.extend(bytes(-len(body) % 16))
        # INT 3Fh handler at 1add:07ca reads these two DGROUP tables.
        for at, number, off in link_overlay_stubs(
            data, 0xF0B6, 507, bias_table=ds + 0xA984, number_table=ds + 0xAA64
        ):
            struct.pack_into("<BHH", body, at, 0xEA, off, segments[number])
            roots.append((0x1A0B, at - 0xF0B0))
        # The CRT walks this termination list at 0b00:39a0. Omit the
        # overlay manager's vector and EMS cleanup along with its startup.
        resident = bytearray(data)
        struct.pack_into("<I", resident, ds + 0xA976, 0)
        image = module, base, resident, ss, sp
        data = bytes(body)
    return image, data, roots


def analyze(module, base, data, roots):
    def indirect(cs, inst, add):
        targets = bx_switch_targets(data, base, cs, inst)
        for target in targets:
            add(*target)
        if targets and cs >= OVERLAY:
            static_bx_jump(inst, targets, invalid="missing")

    # int86 and int86x issue a variable INT followed by RETF on the stack.
    stubs = {3: (0x1885,), 4: (0x408F, 0x4119), 5: (0x1A71,)}

    def replace(cs, inst):
        # GRP600C uses DIV r/m8 to wrap Y by the brush height. At row
        # 528 with a two-row brush the quotient overflows. The following
        # XCHG / XOR discard the quotient, so retain only the remainder.
        if module == 2 and inst.address == 0x387B:
            return inst.length, (
                "uint8_t h=mem_read8(cpu,cpu->cs,0xa6);"
                "if(!h) missing(cpu); cpu->ah=cpu->ax%h; cpu->ip=0x3880;"
            )
        if cs == base and inst.address in stubs.get(module, ()):
            stack_interrupt(inst, 6)

    exits = {3: 0x1154, 4: 0x3880, 5: 0x1332}
    noreturn = {(base, exits[module])} if module in exits else ()
    return discover(
        module, base, data, roots, indirect=indirect, replace=replace, noreturn_calls=noreturn
    )


def programs(game):
    return [prepare(i, checked_file(game, name, HASHES)) for i, name in enumerate(HASHES)]


def generate(game, out):
    prepared = programs(game)

    def translate(module, base, data):
        return analyze(module, base, *prepared[module][1:])

    generate_images(out, (p[0] for p in prepared), translate)


def package_assets(game, out):
    """Stage read-only resources. Keep officers, campaigns and scratch space separate."""
    assets = """
        EDMUSIC.S4 ENDDAT.S4 ENDSTAFF.S4 FONT.S4 GRAPH.S4 HEGRP.S4 HEXGRP.S4
        HEXMAP.S4 HIBACK.S4 HIGRP.S4 HKGRP.S4 HKMAP.S4 HUNIT.S4 HWGRP.S4
        KAODATA.S4 KAODATA2.S4 KAODATAP.S4 KNNWGT.S4 LOGO.S4 MAIN.16P MAINCG.S4
        MAINMAP.S4 MESSAGE.S4 MONDATA.S4 MONKAOP.S4 MUSIC.S4 NAME.16P NEWGRP.S4
        OPED.16P OPENDAT.S4 OPMUSIC.S4 PACKGRP.S4 PACKGRP2.S4 PACKGRP3.S4
        PCM.S4 PREGRP.S4 PREMSG.S4 REVGRP.S4 SNDATA.S4 TAIKI.S4 TNNWGT.S4
        TOSHICG.S4 TOSHIMAP.S4 ZIKU.16P
    """
    out.mkdir(exist_ok=True)
    for name in assets.split():
        shutil.copyfile(dos_file(game, name), out / name)
