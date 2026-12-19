"""Run each original EXEPACK loader through its transfer to QuickBASIC."""

from analyze import load_mz
from unicorn import UC_ARCH_X86, UC_MODE_16, Uc, x86_const as x

from common.dos import checked_file
from ..generate import BASE, HASHES, START, unpack


def check(game):
    for module, name in enumerate(HASHES):
        packed, stack, top, cs, ip = load_mz(checked_file(game, name, HASHES), BASE)
        (data, ss, sp), _ = unpack(game, module)
        uc = Uc(UC_ARCH_X86, UC_MODE_16)
        uc.mem_map(0, 0x100000)
        uc.mem_write(BASE * 16, packed)
        uc.reg_write(x.UC_X86_REG_CS, cs)
        uc.reg_write(x.UC_X86_REG_SS, stack)
        uc.reg_write(x.UC_X86_REG_SP, top)
        uc.reg_write(x.UC_X86_REG_DS, BASE - 16)
        uc.reg_write(x.UC_X86_REG_ES, BASE - 16)
        entry = START[module]
        uc.emu_start(cs * 16 + ip, entry * 16 + 0x42C, count=2_000_000)
        assert (uc.reg_read(x.UC_X86_REG_CS), uc.reg_read(x.UC_X86_REG_IP)) == (entry, 0x42C)
        assert (uc.reg_read(x.UC_X86_REG_SS), uc.reg_read(x.UC_X86_REG_SP)) == (ss, sp)
        assert uc.mem_read(BASE * 16, len(data)) == data
        print(f"Verified {name} entry, stack and {len(data)} relocated bytes")
