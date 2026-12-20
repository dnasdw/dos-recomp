"""GIN4EX entry states and hardware contracts for the DOS comparisons."""

from common.tests.paths import (
    BP,
    BX,
    CX,
    DI,
    DS,
    DX,
    EFLAGS,
    ES,
    IP,
    REGS,
    SI,
    SP,
    SS,
    put,
)
from common.tests.paths import Runner as PathRunner

from ..generate import EMU87_RETF
from ..generate import MATH as LIBRARIES

COUNTS = dict(enumerate((
    1302, 1373, 3326, 1888, 7824, 36111, 25144, 2946, 2845, 3410, 701, 854, 1365,
)))
MATH = {m: (cs, d + 0xCBC, d + 0xC45) for m, (cs, d) in LIBRARIES.items()}
PROBES = {(m, cs, d + 0xF0) for m, (cs, d) in LIBRARIES.items()}
SERVICES = {(10, 0xB000, 0x3C8B): 0}  # MPU-401 detection
EXTRA = {"no-x87": sorted(PROBES)}
WAIT = {4: (0x600, 0x5CF7), 5: (0x198D, 0x3353), 6: (0x67A, 0x3561), 9: (0x7DC, 0x1B71)}
MUTABLE = {(m, cs, ip): (0, 2) for m, (cs, ip) in WAIT.items()}
# Far-return stubs and SYNPLAY's far shift helper for synthetic dispatch tables.
CALLBACKS = {
    2: (0x1EE, 0x69C), 4: (0x1460, 0x600), 5: (0x3E5, 0x7DD),
    6: (0x35, 0x677), 11: (0x2043, 0xC000),
}


def images(port, game):
    for (m, base, *_), data, roots in port.programs(game):
        yield m, base, data, *port.analyze(m, base, data, roots)


class Runner(PathRunner):
    def math_operand(self, op, cs, ss, sp):
        if op.mnemonic != "patch":
            return super().math_operand(op, cs, ss, sp)
        # Overlay code is statically dispatched outside guest RAM. The
        # emulator must consume the operand before the resident RETF.
        seg, ret = EMU87_RETF
        slot = ret - op.length
        assert op.raw[:2] == bytes((0xCD, op.emu87_int))
        assert self.dos[16 * seg + ret] == b"\xcb"
        self.dos[16 * seg + slot:16 * seg + ret] = op.raw
        sp = (sp - 4) & 0xFFFF
        put(self.dos, ss, sp, op.address + op.length, cs)
        return seg, slot + 2, sp

    def service(self, op, event):
        assert op.address == 0x3C8B and op.op1.disp == 0x361A
        super().service(op, event)
        # The absent MPU-401 returns carry clear.
        self.uc.reg_write(REGS[EFLAGS], self.uc.reg_read(REGS[EFLAGS]) & ~1)

    def reference(self, key, block):
        m, cs, ip = key
        if key not in PROBES and not (m == 10 and ip in (0x3530, 0x3540, 0x3A51)):
            return super().reference(key, block)

        uc = self.uc
        at = cs * 16 + ip
        end = at + len(block.raw)
        uc.ctl_remove_cache(at, end)
        self.pushed = []
        if key in PROBES:
            # FNINIT and FNSTCW have no effect without a coprocessor. Run
            # both delay loops and the original comparison and branch.
            assert block.raw[:2] == b"\xdb\xe3" and block.raw[14:18] == b"\xd9\x3e\x58\x00"
            uc.emu_start(at + 2, 0, count=25)
            assert uc.reg_read(REGS[IP]) == ip + 14
            uc.emu_start(at + 18, 0, count=27)
        elif ip == 0x3A51:
            # SYNUPS tests whether AC is writable. Match the port's 386.
            for op in block.ops:
                assert uc.reg_read(REGS[IP]) == op.address
                uc.emu_start(cs * 16 + op.address, 0, count=1)
                if op.mnemonic == "popfd":
                    uc.reg_write(REGS[EFLAGS], uc.reg_read(REGS[EFLAGS]) & ~(1 << 18))
            assert uc.reg_read(REGS[IP]) == 0x3A77
            return True
        else:
            # The host skips these two OPL waits. DOS runs JMP/LOOP to CX=0.
            assert block.raw.endswith(b"\xeb\x00\xe2\xfc")
            uc.emu_start(at, 0, count=len(block.ops) - 1)
            cycles = (uc.reg_read(REGS[CX]) & 0xFFFF) or 65536
            uc.emu_start(end - 4, 0, count=2 * cycles)
        assert uc.reg_read(REGS[IP]) == ip + len(block.raw)
        return True


def object_call(module, ops, state, ram):
    """Build a small object with a far method table in the scratch segment."""
    target = CALLBACKS[module]
    ss, bp, es = state[SS], state[BP], state[ES]
    if ops[0].mnemonic == "enter":
        bp = state[SP] - 2
    call = ops[-1].op1
    if call.seg == "ss":
        # The destructor copies its callback to a stack local first.
        for off in (state[SI], state[BX]):
            put(ram, es, off + 8, *target)
        return
    regs = {"bx": BX, "si": SI, "di": DI}
    for op in ops[:-1]:
        if op.mnemonic == "mov" and str(op.op1) == "es":
            if str(op.op2) == "di":
                state[DI] = es
            elif op.op2.seg == "ss":
                put(ram, ss, bp + op.op2.disp, es)
        elif op.mnemonic == "mov" and str(op.op1) == "ax" and op.op2.seg == "ss":
            put(ram, ss, bp + op.op2.disp, es)
        elif op.mnemonic == "les":
            # The object and vtable can share the same base. Link every
            # intermediate pointer to ES:0000 for these short calls.
            arg = op.op2
            if arg.seg == "ss":
                put(ram, ss, bp + arg.disp, 0, es)
            elif arg.seg == "es":
                for off in (0, state[regs[arg.base]]):
                    put(ram, es, off + arg.disp, 0, es)
    put(ram, es, state[regs[call.base]] + call.disp, *target)


def setup(key, block, variant, state, ram):
    if key[0] == 12:
        # Publisher CRT far init/exit callback and BLASTER option table.
        if key[1:] in ((0x200, 0x222), (0x200, 0x263)):
            state[BX] = 0x100
            put(ram, state[ES], 0x102, 0x16A, 0x200)
        if key[1:] == (0x46F, 0xAF):
            state[BX] = 0x133
        return
    ss, bp = state[SS], state[BP]
    op = block.ops[-1]
    if (variant == "frame" and key[0] in CALLBACKS and op.mnemonic == "call far"
            and (op.op1.seg == "es" or key in (
                (6, 0x15A0, 0x5D4), (6, 0x15A0, 0xDBE), (6, 0x496F, 0x2893)))):
        object_call(key[0], block.ops, state, ram)
    if key == (0, 0x200, 0x244C):
        state[CX] = 0x120C  # Launcher termination callback at DS:0508
    if key[0] == 10:
        put(ram, state[DS], 0x1E4, 3, 5)
    if key == (10, 0xB000, 0x2A85):
        state[CX] = 0x40
    if key == (5, 0x20A7, 0x139):
        put(ram, state[DS], 0x65F8, state[ES])
    if key == (8, 0xA8B, 0x13B):
        put(ram, state[DS], 0x3624, state[ES])
    if key == (5, 0x8AA9, 0xC9A):
        state[BX] = 3
    if key == (6, 0x4DEA, 0xE1):
        put(ram, ss, bp - 4, 0x0102)
    if key == (6, 0x67A, 0x515A):
        put(ram, state[DS], 0x80B6, 0x35, 0x677)
    if key[0] == 5 and key[1] in (0x683D, 0x6A3A) and key[2] in (0x11A9, 0x11C4, 0xF51, 0xF6C):
        put(ram, ss, bp + 8, state[ES])
        put(ram, state[ES], state[SI] + 8, 100, 25)
    if block.raw.endswith(b"\x03\xd8\xff\x66\xfa"):
        put(ram, ss, bp - 6, key[2] - 0x16)
    if key[0] in WAIT and key[1:] == (MATH[key[0]][0], MATH[key[0]][1] - 0x94):
        # INT 3D rewrites the two-byte WAIT as MOV AX,AX and resumes there.
        cs, ip = WAIT[key[0]]
        assert ram[cs * 16 + ip:cs * 16 + ip + 2] == b"\xcd\x3d"
        put(ram, ss, state[SP], ip + 2, cs, 0x202)
    if block.raw.endswith(b"\xf7\x76\x0a\xeb\x03"):
        # The high half of the remainder must be smaller than the divisor.
        state[DX] = 0
        put(ram, ss, bp + 0xA, 0x1000)
    if b"\xc5\x76\x06\xb9\xff\xff" in block.raw and b"\xf2\xae" in block.raw:
        # Far pointer to a writable terminated string for the CRT build-up.
        put(ram, ss, bp + 6, 0x1800, state[ES])
        put(ram, state[ES], 0x1800, 0x41)
        put(ram, ss, bp - 0x64, 0x42)
        put(ram, state[DS], 0x1E0, 0x43)
