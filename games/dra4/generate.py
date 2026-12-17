"""Translate the PLAY.BAT launcher and the Taiwanese Dragon Knight 4 executable."""

import struct

import unexepack
from analyze import load_com, load_mz
from blocks16 import bx_switch_targets, discover, near_tables, writable_far
from step16 import host_far_call
from unicorn import UC_ARCH_X86, UC_MODE_16, Uc, x86_const as x

from common.dos import checked_file
from common.translate import generate_images

TARGET = "Dra4Native"
VERIFY_TARGETS = ()
HASHES = {
    "DRA4.COM": "beba2061eaaa0934712f911d2ebc1565009e3ba2691f9c3811424298de0004db",
    "DRA4.EXE": "882f50aa773a21a9faeb4d9496b60cb4fac106823783200011faf101bb32737a",
}
SHELL = 0x200
BASE = 0x300
MAIN = 0x8AC4
SOUND = 0x95A3
XMS_CALLS = (0x1A46, 0x1AB9, 0x1B4E, 0x1C2B)


def images(game):
    data, ss, sp, _, _ = load_com(checked_file(game, "DRA4.COM", HASHES), SHELL)
    yield 0, SHELL, data, ss, sp
    exe = unexepack.unpack(checked_file(game, "DRA4.EXE", HASHES))
    data, ss, sp, cs, ip = load_mz(exe, BASE)
    if (cs, ip) != (MAIN, 0):
        raise ValueError("Unexpected DRA4.EXE entry")
    yield 1, BASE, data, ss, sp


def loaded_image(shell, data):
    """Recover the code seen after the launcher's first INT 21h/351Ch hook."""
    uc = Uc(UC_ARCH_X86, UC_MODE_16)
    uc.mem_map(0, 0x100000)
    uc.mem_write(SHELL * 16, shell)
    uc.mem_write(BASE * 16, data)
    uc.reg_write(x.UC_X86_REG_CS, SHELL)
    uc.reg_write(x.UC_X86_REG_SS, BASE)
    uc.reg_write(x.UC_X86_REG_SP, 0x700)
    uc.reg_write(x.UC_X86_REG_AX, 0x351C)
    uc.mem_write(BASE * 16 + 0x702, struct.pack("<H", MAIN))
    uc.emu_start(SHELL * 16 + 0x1C6, SHELL * 16 + 0x103, count=100)
    if uc.reg_read(x.UC_X86_REG_IP) != 0x103 or uc.mem_read(SHELL * 16 + 0x120, 1) != b"\1":
        raise ValueError("Unexpected DRA4.COM hook")
    # Discard the synthetic interrupt frame on the stack.
    start = (MAIN - BASE) * 16
    return data[:start] + bytes(uc.mem_read(MAIN * 16, len(data) - start))


def analyze(module, base, data):
    if module == 0:
        def chain(cs, inst):
            if inst.address == 0x103:
                writable_far(inst)

        return discover(module, base, data, [(SHELL, 0x100), (SHELL, 0x1C6)], replace=chain)

    # INT 10h font provider, INT 1Ch animation, keyboard IRQ and TCSND1 timer.
    roots = [(MAIN, ip) for ip in (0, 0x1B6A, 0x710B, 0x714E)] + [(SOUND, 0x228)]
    tables = [
        (MAIN, 0x380, 0xF12E, 17),  # MES commands
        (MAIN, 0x380, 0xF150, 24),  # extended commands
        (MAIN, 0x380, 0xF322, 16),  # expression operators
        (MAIN, 0x1A0D, 0xBF84, 33),  # map and unit operations
        (MAIN, MAIN, 0x7F2C, 11),  # movement types, entry 12 is null
        (MAIN, MAIN, 0x7F44),
        (SOUND, SOUND, 0x760, 8),  # PC speaker events
        (SOUND, SOUND, 0x8C0, 8),  # FM events
    ]
    roots.extend(near_tables(data, base, tables))

    def indirect(cs, inst, add):
        if (cs, inst.address) == (MAIN, 0xA194):
            targets = bx_switch_targets(data, base, cs, inst)
            if not targets:
                raise ValueError(f"Unresolved direction table at {cs:04X}:{inst.address:04X}")
            for target in targets:
                add(*target)

    def replace(cs, inst):
        if cs == MAIN and inst.address in XMS_CALLS:
            return host_far_call(inst, "xms")

    return discover(module, base, data, roots, indirect=indirect, replace=replace)


def generate(game, out):
    shell, main = images(game)
    # Keep the original image in guest RAM. The compiled launcher updates it
    # at runtime, so discovery and the DOS path checks use the resulting bytes.
    def translate(module, base, data):
        return analyze(module, base, loaded_image(shell[2], data) if module else data)

    generate_images(out, (shell, main), translate)
