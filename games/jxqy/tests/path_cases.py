"""Real-mode DOS fixtures for both programs."""

from common.tests.paths import BP, BX, DS, DX, IP, REGS, SP, SS, Runner as DosRunner, put
from ..generate import EMU87_RETF, MATH as SEGMENTS

COUNTS = {0: 4113, 1: 14983}
MATH = {m: (cs, 0xCB0, 0xC39) for m, cs in enumerate(SEGMENTS)}
PROBES = {(m, cs, 0xF0) for m, cs in enumerate(SEGMENTS)}
MUTABLE = {(0, 0x1100, 0x25B0): (0, 2), (1, 0x3027, 0x6A60): (0, 2)}
EXTRA = {"no-x87": sorted(PROBES)}


def images(port, game):
    for (m, base, *_), data, roots in port.programs(game):
        yield m, base, data, *port.analyze(m, base, data, roots)


class Runner(DosRunner):
    def math_operand(self, op, cs, ss, sp):
        if op.mnemonic != "patch":
            return super().math_operand(op, cs, ss, sp)
        seg, ret = EMU87_RETF
        slot = ret - op.length
        assert op.raw[:2] == bytes((0xCD, op.emu87_int))
        assert self.dos[16 * seg + ret] == b"\xcb"
        self.dos[16 * seg + slot:16 * seg + ret] = op.raw
        sp = (sp - 4) & 0xFFFF
        put(self.dos, ss, sp, op.address + op.length, cs)
        return seg, slot + 2, sp

    def reference(self, key, block):
        if key not in PROBES:
            return super().reference(key, block)
        # A PC without the coprocessor ignores FNINIT and FNSTCW. Run the
        # two delay loops and the actual comparison and branch in Unicorn.
        _, cs, ip = key
        at = cs * 16 + ip
        self.uc.ctl_remove_cache(at, at + len(block.raw))
        self.pushed = []
        assert block.raw[:2] == b"\xdb\xe3" and block.raw[14:18] == b"\xd9\x3e\x58\x00"
        self.uc.emu_start(at + 2, 0, count=25)
        assert self.uc.reg_read(REGS[IP]) == ip + 14
        self.uc.emu_start(at + 18, 0, count=27)
        assert self.uc.reg_read(REGS[IP]) == ip + len(block.raw)
        return True


def setup(key, block, variant, state, ram):
    m, cs, ip = key
    if block.raw.endswith(b"\x03\xd8\xff\x66\xfa"):
        put(ram, state[SS], state[BP] - 6, (0x2BBC, 0x3C52)[m])
    if cs == SEGMENTS[m] and ip == 0xC1C:
        # MSEM87 rewrites a WAIT in the caller and resumes at that slot.
        addr = ((0x1100, 0x25B0), (0x3027, 0x6A60))[m]
        put(ram, state[SS], state[SP], addr[1] + 2, addr[0], 0x202)
    if block.raw.endswith(b"\xf7\x76\x0a\xeb\x03"):
        # The dividend remaining after subtraction must fit the quotient.
        state[DX] = 0
        put(ram, state[SS], state[BP] + 10, 0x1000)
    if key == (1, 0x1931, 0x5024):
        # VGA character width, scan line stride and bank granularity.
        state[BX] = 0x800
        put(ram, state[DS], 0x2D04, 320)
        put(ram, state[DS], 0x2CF8, 64)
    if key == (1, 0x3027, 0x893C):
        # A combatant in slot zero with a far return callback.
        put(ram, state[SS], state[BP] - 0x10, 0)
        put(ram, state[DS], 0x887C + 0x52, 0x1EA, 0x1100)
    if key == (1, 0x2029, 0x7B8F):
        put(ram, state[SS], state[BP] - 10, 0)
        put(ram, state[DS], 0x887C + 0x4E, 0x1EA, 0x1100)
