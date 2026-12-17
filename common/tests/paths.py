"""Compare short paths in the actual compiled dispatcher with 16-bit DOS code."""

import ctypes as ct
import struct
from collections import Counter
from dataclasses import dataclass

from blocks16 import RETURNS, TRANSFERS, conditional
from decode16 import OpType
from unicorn import UC_ARCH_X86, UC_HOOK_INSN, UC_HOOK_INTR, UC_MODE_16, UC_PROT_ALL, Uc, x86_const as x

SIZE = 0x110000
NAMES = "eax ebx ecx edx esi edi ebp esp cs ds es ss fs gs ip eflags".split()
REGS = tuple(getattr(x, "UC_X86_REG_" + name.upper()) for name in NAMES)
STATE = ct.c_uint32 * len(REGS)
AX, BX, CX, DX, SI, DI, BP, SP, CS, DS, ES, SS, FS, GS, IP, EFLAGS = range(len(REGS))
FLAGS = 0xED5  # OF DF IF SF ZF AF PF CF


def defined_flags(ops):
    """Track the architecturally defined bits, including partial flag writes."""
    mask = FLAGS
    for op in ops:
        name = op.mnemonic
        if name in ("add", "sub", "cmp", "adc", "sbb", "neg", "popf", "iret", "cmpsb",
                    "cmpsw", "cmpsd", "scasb", "scasw", "scasd") and not op.prefix:
            mask = FLAGS
        elif name in ("xor", "test", "and", "or"):
            mask = FLAGS & ~0x10
        elif name in ("div", "idiv"):
            mask = 0x600
        elif name in ("mul", "imul"):
            mask = 0xE01
        elif name in ("aam", "aad"):
            mask = 0x6C4
        elif name in ("daa", "das"):
            mask = FLAGS & ~0x800
        elif name in ("aaa", "aas"):
            mask = 0x611
        elif name in ("inc", "dec"):
            mask |= 0x8D4
        elif name in ("stc", "clc"):
            mask |= 1
        elif name in ("shl", "shr", "sar", "rol", "ror", "rcl", "rcr", "shld", "shrd"):
            count = op.op3 or op.op2
            variable = count.type == OpType.REG8
            if name in ("shl", "shr", "sar", "shld", "shrd"):
                mask &= ~0x10
                if name != "sar" and (variable or count.disp >= 8 * op.op1.size):
                    mask &= ~1
            if variable or count.disp != 1:
                mask &= ~0x800
    return mask


@dataclass
class Block:
    index: int
    ops: list
    raw: bytes
    mask: int
    repeat: bool


def address(key):
    module, cs, ip = key
    return f"{module} {cs:04X}:{ip:04X}"


def inventory(module, base, data, code, heads, index):
    """Walk the decoded instructions to the same boundaries as the emitter."""
    for cs, start in sorted(heads):
        ip = start
        ops = []
        while True:
            op = code[cs, ip]
            ops.append(op)
            ip = (ip + op.length) & 0xFFFF
            name = op.mnemonic
            if ((cs, ip) in heads or name in RETURNS + TRANSFERS or conditional(name)
                    or name in ("int", "patch") or op.emu87_operand_ip is not None):
                break
        offset = (cs - base) * 16 + start
        raw = bytes(data[offset:offset + sum(o.length for o in ops)])
        key = module, cs, start
        yield key, Block(index[address(key)], ops, raw, defined_flags(ops), any(o.prefix for o in ops))


def stack_slot(ops, state):
    """Return address above registers and local variables in a synthetic caller."""
    sp = state[SP]
    for op in ops:
        delta = 4 if op.op32 else 2
        if op.mnemonic == "leave":
            sp = state[BP] + delta
        elif op.mnemonic == "mov" and str(op.op1) == "sp" and str(op.op2) == "bp":
            sp = state[BP]
        elif op.mnemonic == "add" and str(op.op1) == "sp":
            sp += op.op2.disp
        else:
            sp += delta * {"pop": 1, "popf": 1, "popa": 8, "push": -1,
                           "pushf": -1, "pusha": -8}.get(op.mnemonic, 0)
    return sp & 0xFFFF


def put(ram, segment, offset, *values):
    struct.pack_into("<" + "H" * len(values), ram, segment * 16 + offset, *values)


def continuations(blocks):
    """Use real post-CALL addresses as resumption points for isolated returns."""
    result = {}
    for (module, cs, _), block in blocks.items():
        op = block.ops[-1]
        if op.mnemonic.startswith("call"):
            ip = (op.address + op.length) & 0xFFFF
            if (module, cs, ip) not in blocks:
                continue
            if op.mnemonic == "call far" or op.op1.type == OpType.FAR:
                result.setdefault("far", (ip, cs))
            else:
                result.setdefault(cs, (ip,))
    return result


class Runner:
    def __init__(self, library):
        lib = ct.CDLL(str(library))
        self.step = lib.dos_step
        self.step.argtypes = [ct.c_uint, ct.c_uint, ct.POINTER(ct.c_uint32),
                              ct.c_void_p, ct.POINTER(ct.c_uint)]
        self.compare = lib.dos_compare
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

    def start(self, key, block, variant):
        module, cs, ip = key
        ct.memset(self.dos, 0, SIZE)
        if variant != "empty":
            for seg in (0x7000, 0x8000, 0x9000):
                ct.memset(ct.addressof(self.dos) + seg * 16, 1, 65536)
        start = self.base * 16
        self.dos[start:start + len(self.data)] = self.data
        ax, bx, cx, dx = (0x55, 2, 3, 0) if variant != "empty" else (0, 0, 2, 0x40)
        state = STATE(ax, bx, cx, dx, 0x600, 0x900, 0x8000, 0x7000, cs,
                      0x7000, 0x8000, 0x9000, 0, 0, ip, 0x247 if variant != "empty" else 2)
        if variant == "frame":
            end = block.ops[-1].mnemonic
            if end in RETURNS:
                resume = self.returns.get(cs if end == "ret" else "far")
                if resume:
                    put(self.dos, state[SS], stack_slot(block.ops, state), *resume, 0x202)
        if self.setup:
            self.setup(key, block, variant, state, self.dos)
        self.state = state
        ct.memmove(self.native, self.dos, SIZE)
        self.uc.context_restore(self.initial)
        self.uc.reg_write_batch(tuple(zip(REGS, state)))

    def reference(self, key, block):
        uc = self.uc
        _, cs, ip = key
        start = cs * 16 + ip
        uc.ctl_remove_cache(start, start + len(block.raw))
        if block.repeat:
            # Unicorn counts REP iterations separately. Stop at the address
            # following the instruction even if a comparison broke early.
            for op in block.ops:
                at = cs * 16 + op.address
                assert uc.reg_read(x.UC_X86_REG_IP) == op.address, key
                if op.prefix:
                    count = uc.reg_read(x.UC_X86_REG_ECX if op.addr32 else x.UC_X86_REG_CX)
                    if count > 65535:
                        return False
                    uc.emu_start(at, at + op.length, count=count + 1)
                    assert uc.reg_read(x.UC_X86_REG_IP) == op.address + op.length, key
                else:
                    uc.emu_start(at, 0, count=1)
                if self.log == [0x10000]:
                    break
        else:
            uc.emu_start(start, 0, count=len(block.ops))
        return True

    def execute(self, key, block):
        self.log.clear()
        if not self.reference(key, block):
            return False
        actual = self.state
        fault = self.step(key[0], block.index, actual, self.native, self.events)
        if fault == 1 and self.log == [0x10000]:
            return False
        assert not fault, (address(key), fault, self.log)
        expected = self.uc.reg_read_batch(REGS)
        changes = [(name, hex(a), hex(b)) for name, a, b in zip(NAMES[:-1], actual, expected)
                   if a != b]
        assert not changes, (address(key), changes)
        diff = actual[EFLAGS] ^ expected[EFLAGS]
        assert not diff & block.mask, (address(key), hex(actual[EFLAGS]), hex(expected[EFLAGS]), hex(block.mask))
        if diff & FLAGS:
            # Undefined bits can be read by subsequent instructions (PUSHF).
            self.uc.reg_write(x.UC_X86_REG_EFLAGS, expected[EFLAGS] ^ (diff & FLAGS))
        assert self.log == self.events[1:1 + self.events[0]], (address(key), self.log, self.events[:8])
        if self.compare(self.dos, self.native):
            pos = next(i for i, (a, b) in enumerate(zip(self.dos, self.native)) if a != b)
            raise AssertionError((address(key), hex(pos), self.dos[pos:pos+8], self.native[pos:pos+8]))
        return True

    def path(self, blocks, first, variant):
        self.start(first, blocks[first], variant)
        key = first
        path = []
        for _ in range(12):
            block = blocks.get(key)
            if block is None or key in path:
                break
            at = key[1] * 16 + key[2]
            if self.dos[at:at + len(block.raw)] != block.raw:
                break
            try:
                if not self.execute(key, block):
                    break
            except Exception as exc:
                raise RuntimeError((address(first), variant, address(key), block.ops)) from exc
            path.append(key)
            key = first[0], self.state[CS], self.state[IP]
        return path


def images(port, game):
    for module, base, data, _, _ in port.images(game):
        yield module, base, data, *port.analyze(module, base, data)


def mz_images(port, game):
    from common.dos import checked_file

    inputs = [checked_file(game, name, port.HASHES) for name in port.HASHES]
    for module, base, data, _, _ in port.images(inputs):
        yield module, base, data, *port.analyze(module, base, data, inputs[module])


def check(exe, game, run, port, spec):
    library = exe.with_name("dos_paths.dll" if exe.suffix else "dos_paths.so")
    runner = Runner(library)
    runner.setup = getattr(spec, "setup", None)
    rows = (run / "blocks.txt").read_text(encoding="ascii").splitlines()
    index = {key: i for i, key in enumerate(rows)}
    dead = set(getattr(port, "DEAD_BLOCKS", ()))
    assert dead <= index.keys() and len(index) == len(rows)
    assert Counter(int(k.split()[0]) for k in index) == spec.COUNTS
    hits = Counter()
    first_path = {}
    paths = 0
    with (run / "paths.tsv").open("w", encoding="ascii") as f:
        print("id\tstate\tblocks", file=f)
        for m, base, data, code, heads in getattr(spec, "images", images)(port, game):
            runner.base, runner.data = base, bytes(data)
            blocks = dict(inventory(m, base, data, code, heads, index))
            assert len(blocks) == spec.COUNTS[m]
            blocks = {k: v for k, v in blocks.items() if address(k) not in dead}
            runner.returns = continuations(blocks)
            for variant in ("empty", "pattern", "frame"):
                for key in blocks:
                    if hits[key]:
                        continue
                    path = runner.path(blocks, key, variant)
                    if len(path) < 2:
                        continue
                    paths += 1
                    hits.update(path)
                    for visited in path:
                        first_path.setdefault(visited, paths)
                    print(paths, variant, " ".join(address(k).replace(" ", ":") for k in path),
                          sep="\t", file=f)
            print(f"Module {m}: {sum(k in hits for k in blocks)}/{len(blocks)} blocks", flush=True)

    with (run / "blocks.tsv").open("w", encoding="ascii") as f:
        print("block\tvisits\tfirst_path", file=f)
        for key in rows:
            if key in dead:
                continue
            m, addr = key.split()
            k = (int(m), *[int(v, 16) for v in addr.split(":")])
            print(key, hits[k], first_path.get(k, ""), sep="\t", file=f)
    reached = set(map(address, hits))
    missing = index.keys() - dead - reached
    print(f"Verified {len(hits)}/{len(index)-len(dead)} basic blocks in {paths} DOS comparison "
          f"paths ({hits.total()} visits, {len(missing)} uncovered)")
    assert not missing, sorted(missing)[:20]
    return reached
