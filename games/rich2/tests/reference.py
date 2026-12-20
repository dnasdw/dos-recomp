"""Compare both complete DOS loader chains with generation."""

from analyze import load_mz
from unicorn import UC_ARCH_X86, UC_MODE_16, Uc, x86_const as x

from common.dos import checked_file, word
from ..generate import BASE, ENTRY, HASHES, unpack


def check(game):
    for module, name in enumerate(HASHES):
        raw = checked_file(game, name, HASHES)
        _, stack, top, cs, ip = load_mz(raw, BASE)
        (data, ss, sp), _ = unpack(game, module)
        u = Uc(UC_ARCH_X86, UC_MODE_16)
        u.mem_map(0, 0x100000)
        u.mem_write(BASE * 16, raw[word(raw, 8) * 16:])
        u.mem_write(BASE * 16 - 254, b"\x00\xa0")
        regs = (x.UC_X86_REG_CS, x.UC_X86_REG_SS, x.UC_X86_REG_SP, x.UC_X86_REG_DS, x.UC_X86_REG_ES)
        u.reg_write_batch(zip(regs, (cs, stack, top, BASE - 16, BASE - 16)))
        start, offset = ENTRY[module]
        u.emu_start(cs * 16 + ip, start * 16 + offset, count=8000000)
        assert u.reg_read_batch((*regs, x.UC_X86_REG_IP)) == (
            start, ss, sp, BASE - 16, BASE - 16, offset
        )
        assert u.mem_read(BASE * 16, len(data)) == data
        print(f"Verified {name} entry, stack and {len(data)} relocated bytes")
