"""Micro publisher program, also present on the GIN4EX CD."""

from hashlib import sha256

from analyze import load_dos
from blocks16 import discover, near_table, stack_interrupt


def image(module, raw):
    if sha256(raw).hexdigest() != "435cadf05c0ea23e69cb2f947f2fbe7583bec101b1b33fd762f03f5f2bd72f16":
        raise ValueError("Unexpected LOGO.EXE")
    return module, 0x200, *load_dos(raw, 0x200, entry=(0x200, 0))


def analyze(module, base, data):
    # Borland startup calls the two near callbacks at DS:093A.
    roots = [(base, ip) for ip in (0, 0xC53, 0x147A, 0x2C2, 0x226B)]
    roots.append((0x46A, 2))  # Sound Blaster IRQ7.
    for cs, offset, count in (
        (0x42A, 0x16C, 4), (0x46F, 0x143, 8),
        (0x499, 0x28E, 8), (0x499, 0x4D0, 9), (0x578, 0x972, 6),
    ):
        roots.extend(near_table(data, cs, (cs - base) * 16 + offset, count))

    def replace(cs, inst):
        if (cs, inst.address) == (base, 0x1387):
            stack_interrupt(inst, -12)

    return discover(module, base, data, roots, replace=replace)
