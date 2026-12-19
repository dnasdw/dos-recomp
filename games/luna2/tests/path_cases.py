"""DOS reference states for LINK overlays, audio services and MSEM87."""

import struct

from common.tests.paths import AX, BP, BX, CS, DI, DX, IP, REGS, SP, SS, Runner as PathRunner, put

from ..generate import CRT, DGROUP, EMU87_RETF, MATH as LIB

COUNTS = {0: 30032}
MATH = {0: (CRT, 0x98A0, 0x9829)}
PROBE = (0, CRT, LIB + 0xF0)
MUTABLE = {(0, CRT, 0x7586): (0, 2)}
EXTRA = {"no-x87": [PROBE]}
SERVICES = {(0, CRT, ip): 0x100F1 for ip in (0x4780, 0x47D8, 0x4888, 0x48AD)}


def images(port, game):
    (_, base, *_), data, roots, segments = port.prepare(game)
    Runner.segments = [0] + [seg for seg, _ in segments]
    yield 0, base, data, *port.analyze(data, roots, segments)


class Runner(PathRunner):
    def math_operand(self, op, cs, ss, sp):
        if op.mnemonic != "patch":
            return super().math_operand(op, cs, ss, sp)
        seg, ret = EMU87_RETF
        slot = ret - op.length
        assert op.raw[:2] == bytes((0xCD, op.emu87_int))
        self.dos[16 * seg + slot:16 * seg + ret] = op.raw
        sp = (sp - 4) & 0xFFFF
        put(self.dos, ss, sp, op.address + op.length, cs)
        return seg, slot + 2, sp

    def reference(self, key, block):
        _, cs, ip = key
        uc = self.uc
        if key == PROBE:
            # Execute the two delay loops and failed comparison. FNINIT
            # and FNSTCW have no effect on a PC without a coprocessor.
            at = cs * 16 + ip
            uc.ctl_remove_cache(at, at + len(block.raw))
            self.pushed = []
            assert block.raw[:2] == b"\xdb\xe3" and block.raw[14:18] == b"\xd9\x3e\x58\x00"
            uc.emu_start(at + 2, 0, count=25)
            assert uc.reg_read(REGS[IP]) == ip + 14
            uc.emu_start(at + 18, 0, count=27)
            assert uc.reg_read(REGS[IP]) == ip + len(block.raw)
            return True
        if not super().reference(key, block):
            return False
        op = block.ops[-1]
        if op.overlay_num >= 0:
            # Unicorn ran the original INT. Model LINK's selector lookup
            # and the far return frame for the statically placed overlay.
            assert self.log.pop() == 0x1003F
            saved = uc.reg_read(REGS[IP])
            assert saved == op.address + 2
            index, entry = struct.unpack_from("<BH", self.dos, cs * 16 + saved)
            number = self.dos[DGROUP * 16 + 0xA97E + index][0]
            sp = (uc.reg_read(REGS[SP]) - 4) & 0xFFFF
            put(self.dos, uc.reg_read(REGS[SS]), sp, saved + 3, cs)
            uc.reg_write_batch(((REGS[SP], sp), (REGS[CS], self.segments[number]), (REGS[IP], entry)))
        return True


def setup(key, block, variant, state, ram):
    if key == (0, 0x6040, 0x8B0B):
        state[AX] = state[DI] = 0
    if key == (0, 0x5DA3, 0x230A):
        state[AX] = state[BX] = 0
    if block.raw.endswith(b"\x03\xd8\xff\x66\xfa"):
        put(ram, state[SS], state[BP] - 6, 0x7B92)
    if key[1] == CRT and key[2] in (0x5091, 0x5205):
        # Partial read/write of whole records, with a nonzero element size.
        state[AX] = 8
        put(ram, state[SS], state[BP] - 4, 32, state[DX])
        put(ram, state[SS], state[BP] + 10, 4)
    if key == (0, 0x7CF2, 0x54D4):
        # Distinct bounds for random placement.
        put(ram, state[SS], state[BP] + 6, 1)
        put(ram, state[SS], state[BP] + 10, 5)
    if key == (0, CRT, 0x980C):
        put(ram, state[SS], state[SP], 0x7588, CRT, 0x202)
