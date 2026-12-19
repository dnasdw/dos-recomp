"""Compare short paths in the actual compiled dispatcher with 16-bit DOS code."""

import ctypes as ct
import struct
from collections import Counter
from dataclasses import dataclass

from blocks16 import RETURNS, TRANSFERS, conditional
from decode16 import Decoder, OpType
from unicorn import UC_ARCH_X86, UC_HOOK_INSN, UC_HOOK_INTR, UC_MODE_16, UC_PROT_ALL, Uc, x86_const as x

SIZE = 0x110000
NAMES = "eax ebx ecx edx esi edi ebp esp cs ds es ss fs gs ip eflags".split()
REGS = tuple(getattr(x, "UC_X86_REG_" + name.upper()) for name in NAMES)
STATE = ct.c_uint32 * len(REGS)
AX, BX, CX, DX, SI, DI, BP, SP, CS, DS, ES, SS, FS, GS, IP, EFLAGS = range(len(REGS))
FLAGS = 0xED5  # OF DF IF SF ZF AF PF CF
XMS = 0x60000


def defined_flags(ops):
    """Track the architecturally defined bits, including partial flag writes."""
    mask = FLAGS
    saved = []
    for op in ops:
        name = op.mnemonic
        if name == "pushf":
            saved.append(mask)
        elif name == "popf" and saved:
            mask = saved.pop()
        elif name in ("add", "sub", "cmp", "adc", "sbb", "neg", "popf", "iret", "cmpsb",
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
    single_step: bool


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
        if name == "patch" and (op.body.startswith("switch (") or raw.endswith(b"\x90" * op.length)):
            # A mutable opcode slot may contain more than one instruction.
            ops.pop()
            decoder = Decoder(raw[-op.length:])
            while decoder.pos < op.length:
                item = decoder.decode_one()
                item.address += op.address
                ops.append(item)
        single = any(o.prefix or o.mnemonic == "pushf" or
                     (o.mnemonic == "mov" and (o.op1.seg == "cs" or str(o.op1) == "ds"))
                     for o in ops)
        key = module, cs, start
        yield key, Block(index[address(key)], ops, raw, defined_flags(ops), single)


def stack_slot(ops, state):
    """Return address above registers and local variables in a synthetic caller."""
    sp = state[SP]
    bp = state[BP]
    for op in ops:
        delta = 4 if op.op32 else 2
        if op.mnemonic == "enter" and not op.op2.disp:
            bp = sp - delta
            sp = bp - op.op1.disp
        elif op.mnemonic == "leave":
            sp = bp + delta
        elif op.mnemonic == "mov" and str(op.op1) == "sp" and str(op.op2) == "bp":
            sp = bp
        elif op.mnemonic == "mov" and str(op.op1) == "bp" and str(op.op2) == "sp":
            bp = sp
        elif op.mnemonic == "add" and str(op.op1) == "sp":
            sp += op.op2.disp
        else:
            sp += delta * {"pop": 1, "popf": 1, "popa": 8, "popad": 8, "push": -1,
                           "pushf": -1, "pusha": -8, "pushad": -8}.get(op.mnemonic, 0)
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
    if result and "far" not in result:
        cs = next(iter(result))
        result["far"] = (*result[cs], cs)
    return result


def callback_targets(blocks):
    """Pick actual return stubs for indirect calls in synthetic callers."""
    targets = {}
    for (_, cs, ip), block in blocks.items():
        if len(block.ops) == 1 and block.ops[0].mnemonic in ("ret", "retf") and not block.ops[0].op1:
            targets.setdefault(cs if block.ops[0].mnemonic == "ret" else "far", (ip, cs))
    return targets


def callback(op, state, ram, targets):
    target = targets.get("far" if op.mnemonic == "call far" else state[CS])
    if not target:
        return
    operand = op.op1
    regs = {"ax": AX, "bx": BX, "cx": CX, "dx": DX, "bp": BP, "si": SI, "di": DI}
    if operand.type == OpType.REG16:
        state[regs[str(operand)]] = target[0]
    elif operand.type == OpType.MEM and operand.seg in ("ds", "ss", "cs"):
        offset = operand.disp
        for reg in (operand.base, operand.index):
            if reg and reg != "bx":
                offset += state[regs[reg]]
        segment = {"ds": DS, "ss": SS, "cs": CS}[operand.seg]
        words = target if op.mnemonic == "call far" else target[:1]
        put(ram, state[segment], offset & 0xFFFF, *words)


class Runner:
    def __init__(self, library):
        lib = ct.CDLL(str(library))
        self.step = lib.dos_step
        self.step.argtypes = [ct.c_uint, ct.c_uint, ct.POINTER(ct.c_uint32),
                              ct.c_void_p, ct.POINTER(ct.c_uint), ct.c_int]
        self.compare = lib.dos_compare
        self.compare.argtypes = [ct.c_void_p, ct.c_void_p]
        self.events = (ct.c_uint * 2049)()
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
        if n == 0x3D and self.math:
            # The software emulator's WAIT has no outstanding hardware work.
            assert any(op.emu87_int == n and op.address + op.length == uc.reg_read(REGS[IP])
                       for op in self.ops)
            return
        self.log.append(0x10000 | n)
        if not n and not self.in_stub:
            uc.emu_stop()

    def read(self, uc, port, size, _):
        self.log.append(((1 + size) << 16) | port)
        return 0x5A if size == 1 else 0x5A5A

    def write(self, uc, port, size, value, _):
        self.log.extend([((3 + size) << 16) | port, value])

    def start(self, key, block, variant):
        module, cs, ip = key
        ct.memset(self.dos, 0, SIZE)
        start = self.base * 16
        # Statically assigned overlay segments can extend beyond VGA memory.
        # Keep the synthetic data, destination and stack clear of all code.
        ds = max(0x7000, (start + len(self.data) + 15) // 16)
        es, ss = ds + 0x1000, ds + 0x2000
        assert ss <= 0xffff
        if variant != "empty":
            for seg in (ds, es, ss):
                # Keep TF clear in stack words consumed by POPF and IRET.
                ct.memset(ct.addressof(self.dos) + seg * 16, 2 if seg == ss else 1, 65536)
        ct.memmove(ct.addressof(self.dos) + start, self.data, len(self.data))
        ax, bx, cx, dx = (0x55, 2, 3, 0) if variant != "empty" else (0, 0, 2, 0x40)
        state = STATE(ax, bx, cx, dx, 0x600, 0x900, 0x8000, 0x7000, cs,
                      ds, es, ss, 0, 0, ip, 0x247 if variant != "empty" else 2)
        if variant == "frame":
            op = block.ops[-1]
            end = op.mnemonic
            if end == "loop" and op.op1.disp == ip:
                state[CX] = 1
            if end in RETURNS:
                resume = self.returns.get(cs if end == "ret" else "far")
                if resume:
                    put(self.dos, state[SS], stack_slot(block.ops, state), *resume, 0x202)
            elif end.startswith("call"):
                ct.memset(ct.addressof(self.dos) + state[SS] * 16, 0, 65536)
                state[BX] = 0
                callback(op, state, self.dos, self.targets)
        if variant == "edge":
            # Retry the direct predecessor of a missing target, e.g. the
            # CRT's alternate stub for INT 25h/26h (CMP AL,26h / JE).
            state[AX] = 0
            if len(block.ops) == 2:
                op = block.ops[0]
                if (op.mnemonic == "cmp" and str(op.op1) in ("al", "ax")
                        and op.op2.type in (OpType.IMM8, OpType.IMM16)):
                    state[AX] = op.op2.disp & 0xFFFF
        if self.setup:
            self.setup(key, block, variant, state, self.dos)
        if self.math:
            segment, normal, override = self.math
            for n in range(0x34, 0x3D):
                put(self.dos, 0, 4 * n, override if n == 0x3C else normal, segment)
        self.state = state
        ct.memmove(self.native, self.dos, SIZE)
        self.uc.context_restore(self.initial)
        self.uc.reg_write_batch(tuple(zip(REGS, state)))

    def stack_interrupt(self, op):
        # The CRT writes INT n / RETF to SS and far-calls it. The compiler
        # folds this to a single service request. Check the actual DOS stub.
        uc = self.uc
        cs, ip, ss, bp, sp = (uc.reg_read(REGS[r]) for r in (CS, IP, SS, BP, SP))
        assert ip == op.address
        slot = Decoder(op.raw).decode_one().op1.disp
        dest, seg = struct.unpack_from("<HH", self.dos, ss * 16 + ((bp + slot) & 0xffff))
        at = seg * 16 + dest
        vector = self.dos[ss * 16 + ((bp + op.op1.disp) & 0xffff)][0]
        stub = bytes((0xCD, vector, 0xCB))
        # Borland's spelling also saves BP inside the stub.
        save_bp = self.dos[at:at+5] == b"\x55" + stub[:2] + b"\x5D\xCB"
        if seg != ss or (not save_bp and self.dos[at:at+3] != stub):
            return False
        frame = struct.pack("<HH", ip + op.length, cs)
        if save_bp:
            frame = struct.pack("<H", bp) + frame
        end = ss * 16 + sp
        scratch = end - len(frame)
        previous = self.dos[scratch:end]
        uc.ctl_remove_cache(at, at + 5)
        uc.emu_start(cs * 16 + ip, 0, count=1)
        assert uc.reg_read(REGS[CS]) == ss and uc.reg_read(REGS[IP]) == dest
        self.in_stub = True
        uc.emu_start(at, 0, count=4 if save_bp else 2)
        assert uc.reg_read(REGS[SP]) == sp
        assert self.dos[scratch:end] == frame
        # The folded call has no discarded stack frame below SP.
        self.dos[scratch:end] = previous
        return True

    def service(self, op, event):
        """Execute the DOS call and model a synchronous external service return."""
        uc = self.uc
        cs, ip, ss, sp = (uc.reg_read(REGS[r]) for r in (CS, IP, SS, SP))
        assert ip == op.address
        call = Decoder(op.raw).decode_one()
        assert call.mnemonic in ("call", "call far")
        words = (ip + op.length, cs) if call.mnemonic == "call far" else (ip + op.length,)
        size = len(words) * 2
        slot = ss * 16 + sp - size
        previous = self.dos[slot:slot+size]
        uc.emu_start(cs * 16 + ip, 0, count=1)
        assert uc.reg_read(REGS[SP]) == sp - size
        assert struct.unpack_from("<" + "H" * len(words), self.dos, slot) == words
        if event:
            self.log.append(event)
        # The external service preserves registers and returns to the caller.
        # The native host doesn't materialize the consumed CALL frame.
        uc.reg_write(REGS[SP], sp)
        uc.reg_write(REGS[CS], cs)
        uc.reg_write(REGS[IP], words[0])
        self.dos[slot:slot+size] = previous

    def math_operand(self, op, cs, ss, sp):
        return cs, op.emu87_operand_ip, sp

    def reference(self, key, block):
        uc = self.uc
        self.ops = block.ops
        _, cs, ip = key
        start = cs * 16 + ip
        uc.ctl_remove_cache(start, start + len(block.raw))
        self.pushed = []
        last = block.ops[-1]
        # Only SS:[BP+disp] represents a folded call to a stack-built stub.
        # INT with a writable vector in CS remains an actual DOS instruction.
        stub = last.mnemonic == "int" and last.op1.type == OpType.MEM and last.op1.seg == "ss"
        service = self.services.get((key[0], cs, last.address))
        ops = block.ops[:-1] if stub or service is not None else block.ops
        if block.single_step:
            # Unicorn counts REP iterations separately. Stop at the address
            # following the instruction even if a comparison broke early.
            for i, op in enumerate(ops):
                at = cs * 16 + op.address
                assert uc.reg_read(x.UC_X86_REG_IP) == op.address, key
                if op.mnemonic == "pushf":
                    slot = uc.reg_read(REGS[SS]) * 16 + ((uc.reg_read(REGS[SP]) - 2) & 0xffff)
                    self.pushed.append((slot, FLAGS & ~defined_flags(ops[:i])))
                if op.prefix:
                    count = uc.reg_read(x.UC_X86_REG_ECX if op.addr32 else x.UC_X86_REG_CX)
                    if count > 65535:
                        return False
                    uc.emu_start(at, at + op.length, count=count + 1)
                    assert uc.reg_read(x.UC_X86_REG_IP) == op.address + op.length, key
                elif op.mnemonic == "mov" and op.op1.type in (OpType.MEM, OpType.MOFFS):
                    # A write to the current translation page can restart the instruction.
                    uc.emu_start(at, 0, count=1)
                    if uc.reg_read(REGS[IP]) == op.address:
                        uc.ctl_remove_cache(at, at + op.length + 1)
                        uc.emu_start(at, at + op.length, count=2)
                    assert uc.reg_read(REGS[IP]) == op.address + op.length, key
                else:
                    uc.emu_start(at, 0, count=1)
                if self.log and self.log[-1] == 0x10000:
                    break
        elif ops:
            uc.emu_start(start, 0, count=len(ops))
        if stub:
            return self.stack_interrupt(last)
        if service is not None:
            self.service(last, service)
        if self.math and last.emu87_operand_ip is not None:
            # Unicorn stops after CD nn. Dispatch through the installed
            # vector with a real-mode frame pointing at the inline operand.
            n = last.emu87_int
            assert self.log[-1] == 0x10000 | n
            assert uc.reg_read(REGS[IP]) == last.emu87_operand_ip
            ss, sp, flags = (uc.reg_read(REGS[r]) for r in (SS, SP, EFLAGS))
            cs, operand, sp = self.math_operand(last, cs, ss, sp)
            sp = (sp - 6) & 0xFFFF
            put(self.dos, ss, sp, operand, cs, flags & 0xFFFF)
            target, seg = struct.unpack_from("<HH", self.dos, 4 * n)
            uc.reg_write_batch(((REGS[SP], sp), (REGS[EFLAGS], flags & ~0x300),
                                (REGS[CS], seg), (REGS[IP], target)))
        return True

    def execute(self, key, block):
        self.log.clear()
        self.in_stub = False
        if not self.reference(key, block):
            return False
        actual = self.state
        fault = self.step(key[0], block.index, actual, self.native, self.events, bool(self.math))
        if fault == 1 and self.log and self.log[-1] == 0x10000:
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
        # PUSHF can expose undefined arithmetic flags inside the same block.
        for slot, undefined in self.pushed:
            if undefined:
                a = struct.unpack_from("<H", self.native, slot)[0]
                b = struct.unpack_from("<H", self.dos, slot)[0]
                struct.pack_into("<H", self.dos, slot, b ^ ((a ^ b) & undefined))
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
            current = self.dos[at:at + len(block.raw)]
            if current != block.raw:
                # Allow only a known writable operand, never an arbitrary
                # instruction change. Unicorn reads the updated guest bytes.
                field = self.mutable.get(key)
                if not field:
                    break
                lo, hi = field
                if current[:lo] != block.raw[:lo] or current[hi:] != block.raw[hi:]:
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
    runner = getattr(spec, "Runner", Runner)(library)
    runner.setup = getattr(spec, "setup", None)
    runner.services = getattr(spec, "SERVICES", {})
    runner.mutable = getattr(spec, "MUTABLE", {})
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
            runner.math = getattr(spec, "MATH", {}).get(m)
            blocks = dict(inventory(m, base, data, code, heads, index))
            assert len(blocks) == spec.COUNTS[m]
            blocks = {k: v for k, v in blocks.items() if address(k) not in dead}
            runner.returns = continuations(blocks)
            runner.targets = callback_targets(blocks)
            extra = getattr(spec, "EXTRA", {})
            for variant in ("empty", "pattern", "frame", "edge", *extra):
                keys = blocks if variant not in extra else [k for k in extra[variant] if k[0] == m]
                for key in keys:
                    block = blocks[key]
                    if variant == "edge":
                        op = block.ops[-1]
                        if not conditional(op.mnemonic) or hits[m, key[1], op.op1.disp]:
                            continue
                    elif hits[key] and variant not in extra:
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
