"""Translate the resident font driver and Dark Seraphim's packed main program."""

import unexepack
from analyze import load_dos
from blocks16 import discover, near_tables, writable_far
from step16 import host_far_call
from unicorn import UC_ARCH_X86, UC_MODE_16, Uc
from unicorn.x86_const import (
    UC_X86_REG_CS,
    UC_X86_REG_CX,
    UC_X86_REG_DS,
    UC_X86_REG_ES,
    UC_X86_REG_SP,
    UC_X86_REG_SS,
)

from common.dos import checked_file, dos_file
from . import micro
from common.translate import generate_images

TARGET = "DarkagNative"
VERIFY_TARGETS = ()
HASHES = {
    "OPEN.ASV": "041356f924dcce16abbfaca5d8557110215d81c254074309986b92d23e6345e5",
    "END.ASV": "fa45a8aa168c12aebe0ff4c33d092f605ea9dff65b5bb845bb715e3e645db536",
    "MAIN.EXE": "c900cd783c89ee5eca163ee448a07cef9f4719d21da28655c92db593607ec0b9",
    "FONT.COM": "c08fa52f5d5fdfcf3e26c6c4aafc8857a54e28b1aae0e50aecb1a23a49b67841",
}
FONT = 0x200
BASE = 0x300
MAIN = 0x746
AUX = 0x172C
DATA = 0x1DFC
TABLES = 0x2D57
OVERLAY = 0x3381


def unpack(raw):
    return load_dos(unexepack.unpack(raw), BASE, entry=(MAIN, 0))


def overlay(data, raw):
    # MAIN expands ASV files into EMS, then copies them to 3381:0100.
    uc = Uc(UC_ARCH_X86, UC_MODE_16)
    uc.mem_map(0, 0x100000)
    uc.mem_write(BASE * 16, data)
    uc.mem_write(OVERLAY * 16, raw)
    for reg, value in (
        (UC_X86_REG_CS, AUX),
        (UC_X86_REG_SS, BASE),
        (UC_X86_REG_SP, 0x4000),
        (UC_X86_REG_DS, OVERLAY),
        (UC_X86_REG_ES, 0xD000),
    ):
        uc.reg_write(reg, value)
    # Far return to 0000:0000. The decoder leaves the output length in CX.
    uc.mem_write(BASE * 16 + 0x4000, bytes(4))
    uc.emu_start(AUX * 16 + 0x2012, 0, count=1000000)
    size = uc.reg_read(UC_X86_REG_CX)
    if uc.reg_read(UC_X86_REG_CS) or not 0 < size <= 0xA410:
        raise ValueError("Invalid ASV data")
    return bytes(0x100) + bytes(uc.mem_read(0xD0000, size))


def images(game):
    yield micro.image(4, dos_file(game, "LOGO.EXE").read_bytes())
    font = checked_file(game, "FONT.COM", HASHES)
    yield 0, FONT, *load_dos(font, FONT, entry=(FONT, 0x100), com=True)
    data, ss, sp = unpack(checked_file(game, "MAIN.EXE", HASHES))
    yield 1, BASE, data, ss, sp
    for module, name in enumerate(("OPEN.ASV", "END.ASV"), 2):
        yield module, OVERLAY, overlay(data, checked_file(game, name, HASHES)), ss, sp


def analyze(module, base, data):
    if module == 4:
        return micro.analyze(module, base, data)
    if module == 0:
        # COM entry, INT 15h and 10h handlers, and the two returned font readers.
        roots = [(FONT, ip) for ip in (0x100, 0x136, 0x158, 0x19D, 0x1A5)]
    elif module == 1:
        # Entry, keyboard intercept, mouse callback and IRQ0.
        roots = [(MAIN, 0), (MAIN, 0xADC), (MAIN, 0xF9B4), (AUX, 0x3ABA)]
        # Window drawing thunks and the scripted effect callback.
        roots.extend((MAIN, 0x6C16 + 6 * i) for i in range(8))
        roots.append((MAIN, 0xF0AC))
        # Variable-width drawing and eight four-byte conditional branches.
        roots.extend((MAIN, 0x9DC7 + i * 5) for i in range(41))
        roots.extend((MAIN, 0xF36F + 4 * i) for i in range(8))
        # Menu records have irregularly spaced action pointers.
        actions = (
            0x2269,
            0x22FE,
            0x2441,
            0x24D0,
            0x256D,
            0x25BE,
            0x2726,
            0x2765,
            0x27A8,
            0x27D9,
            0x281C,
            0x2858,
            0x2A25,
            0x2CF8,
        )
        tables = [
            *((MAIN, TABLES, slot) for slot in actions),
            (MAIN, DATA, 0x84CA, 18),
            (MAIN, MAIN, 0x4B2C, 16),
            (MAIN, DATA, 0x4C1A, 8),
            (MAIN, TABLES, 0xCE2, 13),
            (MAIN, TABLES, 0x1783, 26, 4),
            (MAIN, MAIN, 0xDD76, 16),
            (MAIN, DATA, 0x9259, 36),
            (AUX, TABLES, 0x3B68, 31),
            # FM driver commands (-1 through 13) and score events.
            (AUX, AUX, 0x3BD0, 15),
            (AUX, AUX, 0x446B, 19),
        ]
        roots.extend(near_tables(data, base, tables))
    else:
        roots = [(OVERLAY, 0x100)]

    # MAIN, OPEN and END each poll VGA status in a two-phase retrace wait.
    polls = ((), (0x5A74, 0x5A80), (0xC75, 0xC81), (0xAF6, 0xB02))

    def replace(segment, inst):
        if segment in (MAIN, OVERLAY) and inst.address in polls[module]:
            return (
                inst.length,
                f"cpu->al=retrace(); cpu->ip={inst.address + inst.length};",
            )

        if module == 0 and inst.address in (0x1E3, 0x4C9, 0x53B):
            return host_far_call(inst, "xms")
        # Each handler patches its chain to the preceding vector on installation.
        if (segment, inst.address) in ((FONT, 0x13D), (FONT, 0x15F), (MAIN, 0xAE3)):
            writable_far(inst)

    return discover(module, base, data, roots, replace=replace)


def generate(game, out):
    generate_images(out, images(game), analyze)
