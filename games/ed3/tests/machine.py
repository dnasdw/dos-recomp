"""Compare special instruction sequences in the compiled images and DOS."""

import struct
import subprocess
import zlib

from unicorn import UC_ARCH_X86, UC_MODE_16, Uc, x86_const

from common.dos import checked_file

from ..generate import AUX_CS, AUX_ROUTINES, HASHES, MAP_CS, member, programs

REGS = "cs ip ax bx cx dx si di bp sp ds es ss flags".split()
IDS = [getattr(x86_const, "UC_X86_REG_" + name.upper()) for name in REGS]
RETURN = 0xFF00
# Compare CF, PF, AF, ZF, SF, IF, DF and OF, excluding undefined bits
# according to the last flag-writing instruction in each sequence.
FLAG_MASKS = {
    (7, 0x729): 0x6D5,   # DAA
    (7, 0xA00): 0xEC5,   # OR
    (6, 0x9391): 0x600,  # DIV leaves arithmetic flags undefined
    (6, 0x2D1): 0x6C4,   # AAD
    (6, 0x2AC8): 0xEC5,  # XOR
    (6, 0x1488): 0xE01,  # IMUL
    (6, 0xFB9): 0xEC5,   # OR
    (6, 0xFE6): 0xEC5,   # OR
    (6, 0x1AA): 0xEC5,   # XOR
}


def vectors():
    # TITLE converts DH:DL to hexadecimal with AAM 10h, DAA, ADC and STOSB.
    for value in (0x0000, 0x09AF, 0x7F80, 0xFF10, 0xFFFF):
        yield 7, 0x729, RETURN, dict(dx=value)
    # SS override and LES with DI as both the address and the destination.
    for di in (0x300, 0xFFFD, 0xFFFE, 0xFFFF):
        yield 7, 0xA00, 0xA0B, dict(di=di)
    # TITLE's stream writer restores SI, DI and BP and returns with RET 0Ah.
    yield 7, 0x223C, RETURN, dict(bp=0x7FFE)
    # The battle effect scans a shifted mask for the first carry or a zero.
    for offset in (0, 0x0101, 0xFF03):
        yield 6, 0x2456, RETURN, dict(dx=offset)
    # The expression evaluator stores the remainder, skipping DIV for zero.
    for segment in (0x2000, 0x3000):
        yield 6, 0x9391, RETURN, dict(ax=0xFFFF, bx=0x200, cx=0x1234, ds=segment)
    # Palette interpolation uses CBW, IMUL, CWD and signed IDIV.
    for factor in (0, 1, 31, 63):
        yield 7, 0x16C, 0x18C, dict(cs=0x669, di=factor)
    # The resident handler returns CF via LAHF and a saved interrupt frame.
    for carry in (0, 1):
        yield 3, 0x30, RETURN, dict(bp=0x8000, flags=2 | carry)
    yield 6, 0xD02, RETURN + 2, dict(dx=0x55AA)  # PUSH SP test, adjust saved IP, IRET
    # REPE comparison, REPNE word search and the sprite's variable-count SAR.
    for count in (0, 1, 6):
        yield 4, 0xF7B, 0xF81, dict(cx=count, si=0x1000, ds=0x5000, flags=0x42)
    yield 4, 0xF7B, 0xF86, dict(cx=6)
    yield 6, 0x5DC0, 0x5DB9, {}
    yield 6, 0x2AC8, 0x2B46, {}
    # The decimal parser's AAD and the save filename's base-ten AAM.
    for digit in range(10):
        yield 6, 0x2D1, 0x2C8, dict(ax=0x1930 + digit)
        yield 6, 0x8047, RETURN, dict(ax=0x6300 + digit)
    # Opening effects shift a carry across a row and copy backwards with DF set.
    for carry in (0, 1):
        yield 5, 0x100B, 0x1012, dict(cx=18, flags=2 | carry)
        yield 5, 0x2FCD, 0x2FD3, dict(cx=32, flags=2 | carry)
    yield 5, 0x467, 0x471, dict(dx=40, flags=0x402)
    # Map and battle code runs from a different CS than the game engine.
    yield 8, 0x940, RETURN, dict(script=0x1068)
    yield 9, 0x72B, RETURN, dict(script=0x7037)
    yield 6, 0x1488, RETURN, dict(script=0x2019)
    # Different map members reuse part of the same address range.
    yield 6, 0xFB9, RETURN, dict(script=0x203B)
    yield 6, 0xFE6, RETURN, dict(script=0x2040)
    yield 6, 0x1AA, RETURN, dict(script=0x8094)
    yield 6, 0x1A, RETURN, dict(script=0x810A)


def check(rules, game, run):
    images = {m: (cs, data) for m, cs, data, _, _ in programs(game)}
    ram = bytes((n ^ (n >> 9) ^ (n >> 16)) & 255 for n in range(0x30000, 0x90000))
    requests, expected = [], []
    for module, start, stop, overrides in vectors():
        cs, code = images[module]
        script = overrides.pop("script", None)
        if script is not None:
            chapter, index = divmod(script, 4096)
            code = member(checked_file(run, f"ED3_DT{chapter:02}.DAT", HASHES), index)
            cs = AUX_CS if script in AUX_ROUTINES else MAP_CS
        values = dict(cs=cs, ip=start, si=0x800, di=0x1000, bp=0x2000, sp=0x8000,
                      ds=0x3000, es=0x5000, ss=0x7000, flags=2)
        values.update(overrides)
        regs = [values.get(name, 0) for name in REGS]
        requests.append(" ".join(f"{v:x}" for v in [module, stop, *regs]))
        uc = Uc(UC_ARCH_X86, UC_MODE_16)
        uc.mem_map(0, 0x100000)
        uc.mem_write(cs * 16, code)
        uc.mem_write(0x30000, ram)
        stack = values["ss"] * 16 + values["sp"] + (20 if module == 3 else 0)
        uc.mem_write(stack, struct.pack("<HHH", RETURN, values["cs"], 0x202))
        for reg, value in zip(IDS, regs):
            uc.reg_write(reg, value)
        uc.emu_start(values["cs"] * 16 + start, values["cs"] * 16 + stop, count=10000)
        assert uc.reg_read(x86_const.UC_X86_REG_IP) == stop
        result = [uc.reg_read(r) for r in IDS] + [zlib.crc32(uc.mem_read(0x30000, len(ram)))]
        expected.append((result, FLAG_MASKS.get((module, start), 0xED5)))
    output = subprocess.check_output([rules, "--machine"], cwd=run, text=True,
                                     input="\n".join(requests) + "\n", timeout=30)
    rows = output.splitlines()
    assert len(rows) == len(expected)
    for case, row, (want, mask) in zip(requests, rows, expected):
        got = [int(v, 16) for v in row.split()]
        got[-2] &= mask
        want[-2] &= mask
        assert got == want, (case, got, want)
    print(f"Verified {len(rows)} DOS instruction sequences against compiled register, flag and RAM results")
