"""Translate the TENSHOU shell, resident drivers and three DOS children."""

import shutil
import struct

from analyze import (
    Analyzer,
    link_mz_overlays,
    load_dos,
    relocated_far_immediates,
    relocated_far_pointers,
    relocated_far_tables,
)
from blocks16 import bx_switch_targets, discover, near_table, stack_interrupt
from step16 import static_bx_jump

from common.dos import checked_file, dos_file
from common.translate import generate_images

TARGET = "Nobu6Native"
VERIFY_TARGETS = ("nobu6_rules",)
HASHES = {
    "TENSHOU.COM": "32522fe6105952407792ad35cdd696759f71d427b5425ca2906b0cf41c803404",
    "SBOPL2.COM": "302887bf1067ab985f742ae5f403a44dbc57234d4eb61d43d4cf128294f29daf",
    "GRPDRV.EXE": "bf9d3c82dcf347aaa1bac6dbb62143002f55b74a04fed46cc01a0fb6ed59064c",
    "OPEN.EXE": "606493b52a05ccd6a95e1ad15334185f24ff61f3445ff0aa6d58fb26fa860a90",
    "MAIN.EXE": "2d2ac5e8f445f709fad5a40b1685fa2e24959e2752dc831c74befcb1576f5941",
    "END.EXE": "c4029089804c76dc5681de374c842bf25ef2a39b510bd89bf393f2c8cf937b2a",
}
BASE = (0x200, 0x300, 0x480, 0xB00, 0xB00, 0xB00)
ENTRY = (0x100, 0x100, 0, 0x2DBA, 0xE44, 0x4EC)
OVERLAY = 0x6200


def prepare(module, raw):
    base = BASE[module]
    entry = (0x153F, 0xBE5) if module == 4 else (base, ENTRY[module])
    data, ss, sp = load_dos(raw, base, entry=entry, com=module < 2)
    image = module, base, data, ss, sp
    roots = [(base, ENTRY[module])]
    # Shell vectors, SBOPL2 services and IRQ0, GRPDRV blitters,
    # CRT divide handlers, mouse and timer callbacks.
    extra = (
        (0x7C1, 0x7FD),
        (0x108, 0x10A, 0x10C, 0x10E, 0x220),
        (
            0x18, 0x2163, 0x2186, 0x3F7F, 0x3FE7, 0x3E9B, 0x3BCF, 0x3C0D,
            0x4528, 0x46AF, 0x4266, 0x424C, 0x49EC, 0x26B0, 0x4061, 0x4072,
        ),
        (0x2E87, 0x8F89, 0x91B0),
        (0xF11,),
        (0x5B9, 0x7E09, 0x8040, 0x8088),
    )
    roots.extend((base, off) for off in extra[module])
    tables = (
        ((0x648, 3),),
        ((0x295, 16), (0xC6F, 21), (0xEC4, 5)),
        ((0x3D, 38), (0x4047, 12)),
    )
    if module < 3:
        for start, count in tables[module]:
            roots.extend(near_table(data, base, start, count))
        return image, data, roots

    ds, end, limit = {
        3: (0xE480, 0xFCD6, 0xB01),
        4: (0x456E0, 0x4C55C, 0x3C06),
        5: (0xD5A0, 0xF39A, 0xB01),
    }[module]
    # The graphics library dispatches on BP through five CS-relative words.
    dispatch = {3: 0x2C73, 4: 0xCFD, 5: 0x3A5}
    roots.extend(near_table(data, base, dispatch[module], 5))
    sites = tuple(Analyzer(raw).relocation_sites())
    for _, targets in relocated_far_tables(data, sites, 0, ds, min_count=6):
        roots.extend(targets)
    roots.extend(t for _, t in relocated_far_pointers(data, sites, ds, end) if t[0] < limit)

    def callbacks(part, relocs):
        roots.extend(t for _, _, t in relocated_far_immediates(part, relocs) if t[0] < limit)

    callbacks(data, sites)
    if module == 4:
        roots.extend((0xE4C, ip) for ip in (0xF9, 0x387, 0x3CF))
        # LINK's INT 3Fh handler at 153f:07ca maps stub indices to offsets
        # and overlay numbers. Keep the analysis segments out of guest RAM.
        # The MZ overlay numbers skip 41, so file order alone cannot resolve them.
        body, stubs = link_mz_overlays(
            raw, base, data, OVERLAY, 0x8BF6, 904,
            bias_table=ds + 0x6FB4, number_table=ds + 0x70BE,
            on_overlay=callbacks, header_numbers=True,
        )
        roots.extend(stubs)
        # Start at the CRT and omit the skipped overlay manager's cleanup.
        resident = bytearray(data)
        struct.pack_into("<I", resident, ds + 0x6FA0, 0)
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
    stubs = {3: (0x36B9, 0x3743), 4: (0x1C85, 0x1D0F), 5: (0x101D, 0x10A7)}

    def replace(cs, inst):
        if cs == base and inst.address in stubs.get(module, ()):
            stack_interrupt(inst, 6)

    exits = {3: 0x2EBE, 4: 0xF48, 5: 0x5F0}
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
    assets = """
        BFILE.NB6 EMUSIC.NB6 END.PLD END0.NB6 END1.NB6 END2.NB6 END3.NB6
        END4.NB6 END5.NB6 END6.NB6 ENDWIN.NB6 GAIJI.NB6 GAMEN.NB6 GRAPH.NB6
        HEXGRP.NB6 HEXMAP.NB6 KAMON.NB6 KAODATA.NB6 LOGO.NB6 MAINMAP.NB6
        MESSAGE.NB6 MONDATA.NB6 MUSIC.NB6 OHIROME.NB6 OMUSIC.NB6 OPEN.PLD
        OPEN1.NB6 OPEN2.NB6 OPEN3.NB6 OPEN4.NB6 OPENWIN.NB6 PACKGRP.NB6
        REKISHI1.NB6 REKISHI2.NB6 SNDATA.NB6 TAIKI.NB6 ZIKU.16P
    """
    out.mkdir(exist_ok=True)
    for name in assets.split():
        shutil.copyfile(dos_file(game, name), out / name)
