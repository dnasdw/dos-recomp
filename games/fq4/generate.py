"""Translate the three programs run by FQ4.BAT."""

from analyze import load_mz
from blocks16 import discover, near_table, stack_interrupt, writable_far

from common.dos import checked_file
from common.translate import generate_images

TARGET = "Fq4Native"
VERIFY_TARGETS = ("fq4_rules",)
HASHES = {
    "SPIC.EXE": "4988c7042ac8b7cd4b009fa8380f4b0365133f405d49a6a9facbe572069182e5",
    "FQ4OPN.EXE": "8d63025c60aeffd97dead9194d61abb20ef417ee322112b42b054a79d93f83b5",
    "MAIN.EXE": "e6aa90bfba9af64ca0837ae0230bc4b83b92b31d33e611702935b32ef540c18e",
}
BASE = 0x200
ENTRY = (BASE, 0x45F, 0xA59)


def images(game):
    for module, name in enumerate(HASHES):
        data, ss, sp, cs, ip = load_mz(checked_file(game, name, HASHES), BASE)
        assert (cs, ip) == (ENTRY[module], 0)
        yield module, BASE, data, ss, sp


def analyze(module, base, data):
    cs = ENTRY[module]
    roots = [(cs, 0)]
    tables = []
    if module == 0:
        # Borland initializer records and default exit hook.
        tables = [(cs, 0x3C1, 0x3CA, 2, 6)]
        roots.extend((cs, ip) for ip in (0x5E3, 0x1BBB, 0x1BE1))
    elif module == 1:
        data = bytearray(data)
        # The font reader requests read/write but only reads HWAEI000.DAT.
        data[0x42F] = 0
        roots.append((cs, 0x952))
        # The two music drivers index their command table from AH = -1.
        tables = [(0x5FF, 0x5FF, 0x19, 15, 2), (0x5FF, 0x5FF, 0x849, 19, 2)]
    elif module == 2:
        # INT 15h keyboard intercept, mouse callback and timer.
        roots.extend([(cs, 0x1F4E), (cs, 0xEED4), (0x2274, 0x75)])
        data = bytearray(data)
        # Same reader for HWAEI000.DAT and FQ4P3.CHR.
        data[(cs - base) * 16 + 0xFA5C] = 0
        # Map animation callback and the script interpreter's conditional jumps.
        roots.append((0x1A58, 0x7A6))
        roots.extend((cs, 0xB5A7 + 4 * i) for i in range(8))
        # Variable-width unrolled LODSB / STOSW.
        roots.extend((cs, ip) for ip in range(0x3049, 0x309A, 2))
        # Combat, targeting, script commands, map menus and music playback.
        tables = [
            (cs, 0x24EC, 0x360E, 15, 2),
            (cs, 0x24EC, 0x6F48, 11, 2),
            (cs, 0x24EC, 0x7094, 18, 2),
            (cs, 0x24EC, 0x7FDA, 36, 2),
            (0x1A58, 0x1A58, 0xE55, 9, 2),
            (0x1A58, 0x1A58, 0x395D, 9, 2),
            (0x1A58, 0x1A58, 0x4CFB, 9, 2),
            (0x2274, 0x2274, 0x16B, 15, 2),
            (0x2274, 0x2274, 0x93A, 19, 2),
        ]
    # Each table points into target CS and resides at seg:offset.
    for target, seg, offset, count, stride in tables:
        roots.extend(near_table(data, target, (seg - base) * 16 + offset, count, stride))

    def replace(segment, inst):
        ip = inst.address
        if module == 0 and segment == cs and ip == 0xA6A:
            # Borland int86 builds PUSH BP / INT n / POP BP / RETF on the stack.
            stack_interrupt(inst, -12)
        if module == 2 and segment == cs and ip == 0x1F55:
            # The keyboard handler chains to the previous INT 15h vector.
            writable_far(inst)
        # Far calls through the XMS entry returned by the multiplex interrupt.
        if (module == 1 and segment == base and ip in (0x34E, 0x380, 0x3A6, 0x3DA)) or (
            module == 2
            and segment == cs
            and ip in (0xF974, 0xF99E, 0xF9BC, 0xF9DA, 0xF9F5, 0xFA04, 0xFA13)
        ):
            return inst.length, f"cpu->ip={ip + inst.length}; xms(cpu);"

    return discover(module, base, data, roots, replace=replace)


def generate(game, out):
    generate_images(out, images(game), analyze)
