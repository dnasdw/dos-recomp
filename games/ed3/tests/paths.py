"""Run bounded paths through the compiled ED3 images and the original DOS bytes."""

import ctypes as ct
import struct
from collections import Counter
from dataclasses import dataclass

from blocks16 import RETURNS, TRANSFERS, conditional
from decode16 import OpType
from unicorn import UC_ARCH_X86, UC_HOOK_INSN, UC_HOOK_INTR, UC_MODE_16, UC_PROT_ALL, Uc, x86_const as x

from common.dos import checked_file

from ..generate import AUX_CS, HASHES, MAP_CS, SHELL, analyze_images, programs

SIZE = 0x110000
NAMES = "ax bx cx dx si di bp sp cs ds es ss fs gs ip eflags".split()
REGS = tuple(getattr(x, "UC_X86_REG_" + name.upper()) for name in NAMES)
STATE = ct.c_uint16 * len(REGS)
AX, BX, CX, DX, SI, DI, BP, SP, CS, DS, ES, SS, FS, GS, IP, EFLAGS = range(len(REGS))
FLAGS = 0xED5  # OF DF IF SF ZF AF PF CF
SCRIPT_CALL = (6, SHELL, 0x8BEF)
SCRIPT_RETURN = (6, SHELL, 0x8C14)


def defined_flags(ops):
    """Mask the undefined results of ED3's arithmetic instructions."""
    mask = FLAGS
    for op in ops:
        name = op.mnemonic
        if name in ("add", "sub", "cmp", "adc", "sbb", "neg", "popf", "iret"):
            mask = FLAGS
        elif name in ("xor", "test", "and", "or"):
            mask = FLAGS & ~0x10
        elif name in ("div", "idiv"):
            mask = 0x600
        elif name in ("mul", "imul"):
            mask = 0xE01
        elif name in ("aam", "aad"):
            mask = 0x6C4
        elif name == "daa":
            mask = FLAGS & ~0x800
        elif name in ("inc", "dec"):
            mask |= 0x8D4
        elif name in ("stc", "clc"):
            mask |= 1
        elif name in ("shl", "shr", "sar", "rol", "ror", "rcl", "rcr"):
            # With a CL count, OF can be undefined. Large shifts may also
            # leave CF undefined. A zero count preserves the previous flags.
            variable = op.op2.type == OpType.REG8
            if name in ("shl", "shr", "sar"):
                mask &= ~0x10
                if name != "sar" and (variable or op.op2.disp >= 8 * op.op1.size):
                    mask &= ~1
            if variable or op.op2.disp != 1:
                mask &= ~0x800
    return mask


@dataclass
class Block:
    image: tuple
    ops: list
    raw: bytes
    mask: int
    repeat: bool
    script: bool


def inventory(game):
    scripts = {i: checked_file(game, f"ED3_DT{i:02}.DAT", HASHES) for i in range(9)}
    blocks = {}
    for module, base, data, _, _ in programs(game):
        parts, code, heads = analyze_images(module, base, data, scripts)
        for cs, start in sorted(heads):
            ip = start
            ops = []
            while True:
                op = code[cs, ip]
                assert not op.op32 and not op.addr32, (module, cs, ip)
                ops.append(op)
                ip += op.length
                name = op.mnemonic
                if ((cs, ip) in heads or name in RETURNS + TRANSFERS
                        or name in ("int", "patch") or conditional(name)):
                    break
            part = parts[ops[0].image_part]
            raw = b"".join(o.raw for o in ops)
            offset = (cs - part[0]) * 16 + start
            assert raw == part[1][offset:offset + len(raw)]
            script = cs in (MAP_CS, AUX_CS) and (cs, start) in part[2]
            blocks[module, cs, start] = Block(part, ops, raw, defined_flags(ops), any(o.prefix for o in ops), script)
    return blocks


def address(key):
    module, cs, ip = key
    return f"{module}:{cs:04X}:{ip:04X}"


# Return addresses following calls in the menu, game and title dispatchers.
# The test supplies an outstanding callback frame when starting at an epilogue.
NEAR = {1: 0x8B6, 3: 0x30, 4: 0x156, 5: 0x459B, 6: 0x20C, 7: 0x22D}
TITLE_NEAR = {
    0x6D2: {0xE4: 0x3E, 0x18D: 0x80, 0x1D9: 0x49, 0x248: 0x75},
    0x6FA: {0x11F: 0x46, 0x213: 0x88, 0x25F: 0x51, 0x2CE: 0x7D, 0x34A: 0x67},
}
TITLE_FAR = {
    (0x400, 0x1EB): (0x332, 0x400), (0x400, 0x3AA): (0x114E, 0x400),
    (0x669, 0x122): (0x1D, 0x669), (0x669, 0x1B1): (0x10E, 0x669),
    (0x669, 0x231): (0xAF, 0x669), (0x6CC, 0x20): (0x106, 0x669),
    (0x6CE, 0x2B): (0x51, 0x669),
}


def stack_slot(ops):
    # Locate the return address above the registers and locals restored here.
    sp = 0x7000
    for op in ops:
        if op.mnemonic == "leave":
            sp = 0x8002
        elif op.mnemonic == "mov" and str(op.op1) == "sp":
            sp = 0x8000
        elif op.mnemonic == "add" and str(op.op1) == "sp":
            sp += op.op2.disp
        else:
            sp += {"pop": 2, "popf": 2, "popa": 16, "push": -2, "pushf": -2, "pusha": -16}.get(op.mnemonic, 0)
    return sp


def context(key, block, state, ram):
    """Prepare guest memory before either CPU runs. Never edit a live edge."""
    m, cs, ip = key

    def put(segment, offset, *values):
        struct.pack_into("<" + "H" * len(values), ram, segment * 16 + offset, *values)

    if m == 0 and ip == 0x13E:
        ram[cs * 16 + 0x111] = 1
    elif m == 1 and ip == 0x8B3:
        state[CX] = 1
    elif m == 3 and ip == 0x719:
        # The resident loader builds its IRET frame from DI, CX and FLAGS.
        state[DI], state[CX] = 0x64D, cs
    elif m == 4 and ip == 0xBE9:
        put(0x7000, 0x7000, 0xBB3)
    elif m == 6 and cs == SHELL and ip == 0xC3:
        put(0x7000, 0x7000, 0xDC, cs, 0xE4)
    elif m == 7 and cs == 0x400 and ip in (0x222, 0x263, 0x341, 0x345):
        # TITLE's no-op far callback.
        put(state[ES], state[BX] + 2, 0x2FF, cs)
        for off in (0xDA, 0xDE):
            put(state[DS], off, 0x2FF, cs)
    elif block.ops[-1].mnemonic in RETURNS:
        slot = stack_slot(block.ops)
        match block.ops[-1].mnemonic:
            case "iret":
                resume = {0: 0x133, 3: 0xB81 if ip == 0x42 else 0x18D, 4: 0xBCB}
                put(0x7000, slot, resume[m], cs, 0x202)
            case "retf":
                if cs in (MAP_CS, AUX_CS):
                    put(0x7000, slot, 0x8C14, SHELL)
                else:
                    put(0x7000, slot, *TITLE_FAR.get((cs, ip), (0x267, 0x400)))
            case "ret":
                put(0x7000, slot, TITLE_NEAR[cs][ip] if cs in TITLE_NEAR else NEAR[m])
    elif m == 4 and ip == 0x152:
        state[DS], state[BX] = cs, 0
    elif m == 6 and cs == SHELL:
        state[AX] = state[BX] = 0
        state[DS] = SHELL + 0xA2D
        put(state[DS], 0x7656, 0xE4)


class Runner:
    def __init__(self, library):
        lib = ct.CDLL(str(library))
        self.step = lib.ed3_step
        self.step.argtypes = [ct.c_uint, ct.POINTER(ct.c_uint16), ct.c_void_p, ct.POINTER(ct.c_uint)]
        self.compare = lib.ed3_compare
        self.compare.argtypes = [ct.c_void_p, ct.c_void_p]
        self.events = (ct.c_uint * 513)()
        self.native = ct.create_string_buffer(SIZE)
        self.dos = ct.create_string_buffer(SIZE)
        self.log = []
        self.uc = Uc(UC_ARCH_X86, UC_MODE_16)
        self.uc.mem_map_ptr(0, SIZE, UC_PROT_ALL, ct.addressof(self.dos))
        self.uc.hook_add(UC_HOOK_INTR, self.interrupt)
        self.uc.hook_add(UC_HOOK_INSN, self.read, None, 1, 0, x.UC_X86_INS_IN)
        self.uc.hook_add(UC_HOOK_INSN, self.write, None, 1, 0, x.UC_X86_INS_OUT)
        self.initial = self.uc.context_save()

    def interrupt(self, uc, n, _):
        self.log.append(0x10000 | n)
        if not n:
            uc.emu_stop()

    def read(self, uc, port, size, _):
        self.log.append(((1 + size) << 16) | port)
        return 0x5A if size == 1 else 0x5A5A

    def write(self, uc, port, size, value, _):
        self.log.extend([((3 + size) << 16) | port, value])

    def start(self, blocks, key, variant):
        module, cs, ip = key
        base, data, _ = blocks[key].image
        ct.memset(self.dos, 0, SIZE)
        if variant == "pattern":
            self.dos[0x30000:0x40000] = (b"\x02" * 62 + b"\0\0") * 1024
        if cs in (MAP_CS, AUX_CS):
            shell = blocks[6, SHELL, 0].image[1]
            self.dos[SHELL * 16:SHELL * 16 + len(shell)] = shell
        self.dos[base * 16:base * 16 + len(data)] = data
        ax, bx, cx, dx = (0x55, 7, 3, 0) if variant != "empty" else (0, 0x100, 2, 0x40)
        if (module, cs, ip) == (6, SHELL, 0x1EC4):
            ax, bx = 0, 7
        if (module, cs, ip) == (6, SHELL, 0x33B2):
            cx = 0x7F06
        di = 0x900
        # Leave the active instructions intact during the two 64,000-byte fills.
        if cs == MAP_CS:
            di = 0x1A00
        self.state = STATE(ax, bx, cx, dx, 0x600, di, 0x8000, 0x7000, cs,
                           0x3000, 0x5000, 0x7000, 0, 0, ip, 0x247 if variant != "empty" else 2)
        if variant == "frame":
            context(key, blocks[key], self.state, self.dos)
        if variant == "script":
            # Dispatch opcode 50h with the actual far pointer operand inside
            # the loaded archive member. The game builds the return frame.
            ds = SHELL + 0xA2D
            offset = (cs - ds) * 16
            operand = data.index(b"\x50" + ip.to_bytes(2, "little")) + 1
            struct.pack_into("<H", self.dos, ds * 16 + 0x744, ds)
            struct.pack_into("<H", self.dos, ds * 16 + 0x775E, offset)
            self.state[SI] = offset + operand
            self.state[SP] = 0xF000
            self.state[CS] = SHELL
            self.state[DS] = self.state[SS] = ds
            self.state[IP] = SCRIPT_CALL[2]
        ct.memmove(self.native, self.dos, SIZE)
        self.uc.context_restore(self.initial)
        self.uc.reg_write_batch(tuple(zip(REGS, self.state)))

    def execute(self, key, block):
        module, cs, ip = key
        start = cs * 16 + ip
        self.log.clear()
        uc = self.uc
        uc.ctl_remove_cache(start, start + len(block.raw))
        if block.repeat:
            # Unicorn counts each REP iteration. Stop at the end of the
            # instruction instead of charging a single iteration.
            for op in block.ops:
                at = cs * 16 + op.address
                assert uc.reg_read(x.UC_X86_REG_IP) == op.address, key
                if op.prefix:
                    uc.ctl_remove_cache(at, at + op.length + 1)
                    uc.emu_start(at, at + op.length, count=uc.reg_read(x.UC_X86_REG_CX) + 1)
                    assert uc.reg_read(x.UC_X86_REG_IP) == op.address + op.length, (key, hex(op.address))
                else:
                    uc.emu_start(at, 0, count=1)
        else:
            uc.emu_start(start, 0, count=len(block.ops))
        actual = self.state
        fault = self.step(module, actual, self.native, self.events)
        if fault == 1 and self.log == [0x10000]:
            return False
        assert not fault, (key, fault, self.log)
        expected = uc.reg_read_batch(REGS)
        changes = [(name, hex(a), hex(b)) for name, a, b in zip(NAMES[:-1], actual, expected) if a != b]
        assert not changes, (key, changes)
        diff = actual[EFLAGS] ^ expected[EFLAGS]
        assert not diff & block.mask, (key, hex(actual[EFLAGS]), hex(expected[EFLAGS]), hex(block.mask))
        # An undefined bit can be read later by PUSHF. Use the compiled
        # choice for those bits only, after all defined flags have matched.
        if diff & FLAGS:
            uc.reg_write(x.UC_X86_REG_EFLAGS, expected[EFLAGS] ^ (diff & FLAGS))
        assert self.log == self.events[1:1 + self.events[0]], (key, self.log, self.events[:8])
        assert not self.compare(self.dos, self.native), (key, "memory")
        return True

    def path(self, blocks, first, variant):
        image = blocks[first].image
        self.start(blocks, first, variant)
        key = SCRIPT_CALL if variant == "script" else first
        path = []
        for _ in range(12):
            block = blocks.get(key)
            if block is None or key in path or (path and not key[2]):
                break
            if block.image is not image and first[0] != 2 and key not in (SCRIPT_CALL, SCRIPT_RETURN):
                break
            at = key[1] * 16 + key[2]
            if self.dos[at:at + len(block.raw)] != block.raw:
                break
            if key[1] == MAP_CS and key[2] in (0x110B, 0x1373) and self.state[DI] != 0x1A00:
                break
            # Overflow is an intentional divergence tested in rules.c.
            if key == (6, SHELL, 0x33B2) and self.state[CX] < 0x100:
                if self.dos[self.state[DS] * 16 + self.state[SI]] != b"\0":
                    break
            if not self.execute(key, block):
                break
            path.append(key)
            if key == SCRIPT_RETURN:
                break
            module = 6 if self.state[CS] == SHELL and first[1] in (MAP_CS, AUX_CS) else first[0]
            key = module, self.state[CS], self.state[IP]
        if variant == "script":
            assert path[:2] == [SCRIPT_CALL, first], (first, path)
        return path


def check(exe, game, run):
    library = exe.with_name("ed3_paths.dll" if exe.suffix else "ed3_paths.so")
    runner = Runner(library)
    blocks = inventory(game)
    # Pin the supported release's inventory so losing a discovery root
    # cannot silently raise coverage by shrinking the denominator.
    counts = Counter(key[0] for key in blocks)
    assert tuple(counts[i] for i in range(10)) == (58, 196, 17, 453, 823, 1992, 6119, 1405, 48, 17), counts
    hits = Counter()
    first_path = {}
    paths = 0
    # These callers also need a second entry state to take the other edge.
    callers = {(0, 0x200, 0x13E), (1, 0x240, 0x8B3), (4, SHELL, 0xBE9)}
    with (run / "paths.tsv").open("w", encoding="ascii") as f:
        print("id\tstate\tblocks", file=f)
        for variant in ("script", "empty", "pattern", "frame"):
            for key, block in blocks.items():
                if variant == "script" and not block.script:
                    continue
                if variant == "empty" and hits[key]:
                    continue
                if variant == "pattern" and hits[key] >= 2:
                    continue
                if variant == "frame" and hits[key] and key not in callers:
                    continue
                path = runner.path(blocks, key, variant)
                if len(path) < 2:
                    continue
                paths += 1
                hits.update(path)
                for visited in path:
                    first_path.setdefault(visited, paths)
                print(paths, variant, " ".join(map(address, path)), sep="\t", file=f)

    with (run / "blocks.tsv").open("w", encoding="ascii") as f:
        print("block\tvisits\tfirst_path", file=f)
        for key in blocks:
            print(address(key), hits[key], first_path.get(key, ""), sep="\t", file=f)
    missing = set(blocks) - hits.keys()
    print(f"Verified {len(hits)}/{len(blocks)} ED3 basic blocks in {paths} DOS comparison paths "
          f"({hits.total()} block visits, {len(missing)} uncovered)")
    assert not missing, sorted(map(address, missing))[:20]
    return {f"{module} {cs:04X}:{ip:04X}" for module, cs, ip in hits}
