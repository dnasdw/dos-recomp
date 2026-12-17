"""Run the original EXEPACK stub and the DOS interpreter's attack seed commands."""

import struct

from analyze import load_mz
from unicorn import UC_ARCH_X86, UC_HOOK_INTR, UC_MODE_16, Uc, x86_const as x

from common.dos import checked_file, word
from ..generate import BASE, HASHES, MAIN, images


def check_unpacker(game):
    _, (_, _, data, ss, sp) = images(game)
    packed, stack, top, cs, ip = load_mz(checked_file(game, "DRA4.EXE", HASHES), BASE)
    uc = Uc(UC_ARCH_X86, UC_MODE_16)
    uc.mem_map(0, 0x100000)
    uc.mem_write(BASE * 16, packed)
    uc.reg_write(x.UC_X86_REG_CS, cs)
    uc.reg_write(x.UC_X86_REG_SS, stack)
    uc.reg_write(x.UC_X86_REG_SP, top)
    uc.reg_write(x.UC_X86_REG_DS, BASE - 16)
    uc.reg_write(x.UC_X86_REG_ES, BASE - 16)
    uc.emu_start(cs * 16 + ip, MAIN * 16, count=2_000_000)
    assert (uc.reg_read(x.UC_X86_REG_CS), uc.reg_read(x.UC_X86_REG_IP)) == (MAIN, 0)
    assert (uc.reg_read(x.UC_X86_REG_SS), uc.reg_read(x.UC_X86_REG_SP)) == (ss, sp)
    assert uc.mem_read(BASE * 16, len(data)) == data
    print(f"Verified EXEPACK entry, stack and {len(data)} relocated bytes")
    return data


def seeds(image, script, flags, units):
    """Apply the two seeds, format the result and check the next text clear."""
    ds = 0x380
    data = ds * 16
    uc = Uc(UC_ARCH_X86, UC_MODE_16)
    uc.mem_map(0, 0x100000)
    uc.mem_write(BASE * 16, image)
    uc.mem_write(data + 0xE000, flags)
    uc.reg_write(x.UC_X86_REG_CS, MAIN)
    uc.reg_write(x.UC_X86_REG_SS, BASE)
    uc.reg_write(x.UC_X86_REG_SP, 0x740)
    uc.reg_write(x.UC_X86_REG_DS, ds)
    uc.reg_write(x.UC_X86_REG_ES, ds)

    def run(start, stop):
        uc.emu_start(MAIN * 16 + start, MAIN * 16 + stop, count=100000)
        assert uc.reg_read(x.UC_X86_REG_IP) == stop

    def interrupt(machine, n, _):
        if n == 0x33:
            machine.reg_write(x.UC_X86_REG_BX, 0)
        elif n == 0x16:
            machine.reg_write(x.UC_X86_REG_EFLAGS, machine.reg_read(x.UC_X86_REG_EFLAGS) | 64)
        else:
            assert n == 0x10  # Font output has no effect on the script variables.

    uc.hook_add(UC_HOOK_INTR, interrupt)
    run(0x2CA, 0x352)  # Rebuild segment pointers as on load.
    run(0xAD2, 0xB2E)  # Seed the rectangle from the preceding text clear.
    uc.reg_write(x.UC_X86_REG_SP, 0x740)
    unit = 0x130D0 + word(flags, 0x440)
    uc.mem_write(unit, units)
    uc.mem_write(data, script)
    for offset, value in ((0xE446, 2), (0xE44A, 0), (0xE51C, 0), (0xE466, 0), (0xE464, 0)):
        uc.mem_write(data + offset, struct.pack("<H", value))

    # YURI.MES applies the cap, subtracts the seeds and calls the portrait
    # routine. Resume at the command that prints the updated unit byte.
    uc.reg_write(x.UC_X86_REG_SI, 0xD57)
    run(0x3D0, 0x6CB)
    uc.reg_write(x.UC_X86_REG_SI, 0xDD7)
    run(0x3D0, 0x68B)
    assert uc.reg_read(x.UC_X86_REG_ES) == 0x130D
    run(0x68E, 0xB2E)  # After the wait, ES still points at the unit buffer.
    clear = (uc.reg_read(x.UC_X86_REG_CX), uc.reg_read(x.UC_X86_REG_DX))
    return bytes(uc.mem_read(unit, len(units))), bytes(uc.mem_read(data + 0xE424, 2)), clear
