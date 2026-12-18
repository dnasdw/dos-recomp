"""Exercise the compiled DOS32 switch cases against the relocated x86 instructions."""

import ctypes as ct
import struct

from unicorn import (
    UC_ARCH_X86,
    UC_HOOK_INSN,
    UC_HOOK_INTR,
    UC_HOOK_MEM_WRITE,
    UC_MODE_32,
    UC_PROT_ALL,
    Uc,
    UcError,
)
from unicorn import x86_const as x

from ..generate import BASE, IDTR, analyze

NAMES = [
    "eax",
    "ebx",
    "ecx",
    "edx",
    "esi",
    "edi",
    "ebp",
    "esp",
    "eip",
    "eflags",
    "events",
]
REGS = [getattr(x, "UC_X86_REG_" + name.upper()) for name in NAMES[:-1]]
SIZE = 0x2000000
State = ct.c_uint32 * len(NAMES)


def mask(block):
    valid = 0xED5
    for i in block:
        m = i.mnemonic
        if m in ("cmp", "sub", "add", "adc", "sbb", "neg"):
            valid = 0xED5
        elif m in ("inc", "dec"):
            valid |= 0x8D4
        elif m in ("xor", "and", "or", "test"):
            valid = 0xEC5
        elif m in ("div", "idiv"):
            valid = 0x600
        elif m == "aam":
            valid = 0x6C4
        elif m == "imul":
            valid = 0xE01
        elif m in ("shl", "shr", "sar", "rol", "ror", "rcl", "rcr"):
            valid &= ~0x810
    return valid


class Compare:
    def __init__(self, library, image, *, cpu=None):
        self.probe = ct.CDLL(str(library)).probe
        self.probe.argtypes = [ct.c_void_p, ct.POINTER(ct.c_uint32)]
        self.probe.restype = ct.c_uint
        self.native = ct.create_string_buffer(SIZE)
        self.ram = ct.create_string_buffer(SIZE)
        self.guest = u = Uc(UC_ARCH_X86, UC_MODE_32)
        if cpu is not None:
            u.ctl_set_cpu_model(cpu)
        u.mem_map_ptr(0, SIZE, UC_PROT_ALL, ct.addressof(self.ram))
        self.put(BASE, bytes(image))
        self.put(0x80000, struct.pack("<QQQ", 0, 0xCF9B000000FFFF, 0xCF93000000FFFF))
        self.put(0x80060, struct.pack("<Q", 0xCF93000000FFFF))
        u.reg_write(x.UC_X86_REG_GDTR, (0, 0x80000, 103, 0))
        for reg in (x.UC_X86_REG_DS, x.UC_X86_REG_ES, x.UC_X86_REG_SS):
            u.reg_write(reg, 16)
        u.reg_write(x.UC_X86_REG_CS, 8)
        u.reg_write(x.UC_X86_REG_FPCW, 0x37F)
        for n in range(8):
            u.reg_write(x.UC_X86_REG_FP0 + n, (1 << 63, 0x3FFF))
        # DOS/4GW also makes the PSP available as a local selector.
        self.put(0x81020, struct.pack("<Q", 0xCF93000000FFFF))
        u.reg_write(x.UC_X86_REG_LDTR, (0x18, 0x81000, 0x100, 0x8200))
        u.reg_write(x.UC_X86_REG_IDTR, (0, *IDTR, 0))
        self.context = u.context_save()
        u.hook_add(UC_HOOK_MEM_WRITE, self.write)
        u.hook_add(UC_HOOK_INTR, self.interrupt)
        u.hook_add(UC_HOOK_INSN, self.port_in, None, 1, 0, x.UC_X86_INS_IN)
        u.hook_add(UC_HOOK_INSN, self.port_out, None, 1, 0, x.UC_X86_INS_OUT)

    def put(self, a, data):
        self.ram[a : a + len(data)] = self.native[a : a + len(data)] = data

    def seed(self, addr, data):
        self.write(None, 0, addr, len(data), 0, None)
        self.put(addr, data)

    def write(self, uc, access, addr, size, value, _):
        if len(self.dirty) >= 80000:
            raise ValueError("invalid write")
        self.dirty.append((addr, self.ram[addr : addr + size]))

    def event(self, n):
        self.events = (31 * self.events + n) & 0xFFFFFFFF

    def interrupt(self, uc, n, _):
        if uc.reg_read(x.UC_X86_REG_EIP) not in self.software:
            raise ValueError(f"fault {n}")
        self.event(0x10000 + n)

    def port_in(self, uc, port, size, _):
        self.event(0x20000 + port)
        return 0x55

    def port_out(self, uc, port, size, value, _):
        self.event((size + 2) * 65536 + port)
        self.event(value)

    def run(self, index, block, variant):
        a = block[0].address
        u = self.guest
        u.context_restore(self.context)
        self.dirty = []
        self.events = 0
        self.software = {i.end_address for i in block if i.mnemonic.startswith("int")}
        s = State(4, 8, 2, 0, 0x18000, 0x1A000, 0x30000, 0x38000, a, 0x202, 0)

        def words(at, *values):
            self.seed(at, struct.pack(f"<{len(values)}I", *values))

        sp = s[7]
        irq = [BASE, 8, 0x202]
        saved = [0, 0, 16, 16] + [0] * 8
        # Combat rating divisors, unit/class and inventory references.
        if a in (0x415536, 0x4155D8, 0x415645, 0x4157BB):
            words(0x5687F0, 0x12000)
            self.seed(0x121AC, struct.pack("<10H", *range(1, 11)))
            words(s[6] - 0x28, 0x14000)
            words(0x14004, 1)
        if a in (0x41779E, 0x459EF5, 0x45CC74):
            words(0x568874, 0x16000, 0x17000)
            words(0x16011, 1)
            words(0x5688A0, 0x18000)
            words(4, 1)
            words(6, 1)
            words(0xB7, 100)
        if a == 0x439C3D:
            words(s[0] + 0x14, 0xFFFFFFFF)
            words(0x5688A0, 0x18000)
        # Use small in-range indices for library jump tables.
        if a in (0x486A35, 0x49F0EC, 0x4A6803, 0x4A701D, 0x4C1A30, 0x4E01E4, 0x500F3A) or (
            0x4D7EA7 <= a <= 0x4D891D and block[0].mnemonic == "jmp"
        ):
            s[0] = s[1] = s[4] = 1
        if a == 0x48DC3F:
            s[1] = 0x101
        if a == 0x49A1B5:
            s[4], s[3] = s[5] + 16, 0x12000
        if a == 0x49D4F9:
            words(sp, 0, s[6], 16)
            words(s[6] + 16, 0x14000, 0x15000)
        if a in (0x49EB71, 0x49EB87, 0x49EB9A):
            s[0], s[2], s[3] = 0, 10, 52
        if a in (0x4D8FE6, 0x510295):
            s[5] = 1
        # Banked spans require SI <= CX before REP STOSB.
        if a in (0x4E36B4, 0x4E38AF, 0x4E3FF5):
            s[4] = 1
        # MGL switches to a private stack on interrupt entry.
        if 0x49D7B0 <= a <= 0x49DBB7:
            words(0x52D1AC, 16)
            words(0x5302DE, 16)
            for stack in (0x52E6B4, 0x52FAC4, 0x52FECC, 0x5302D4, 0x52EABC):
                words(stack, 0x39000, 16)
            for dest in (0x5303F4, 0x5303FC, 0x530404):
                words(dest, BASE, 8)
            words(sp, 0x202)
            if a in (0x49D7FF, 0x49D849, 0x49D8E9):
                words(sp if a == 0x49D8E9 else 0x39000, *([0] * 8), 16, 16, *irq)
            if a == 0x49D985:
                words(sp, 16, 16, *irq)
            if a in (0x49D9CA, 0x49DA40, 0x49DAB4, 0x49DABC):
                words(sp + (40 if a == 0x49DAB4 else 0), 0, 16, 16, *irq)
            if a == 0x49DBB7:
                words(0x39000, *saved[1:], *irq)
        # Miles, Watcom and Smacker protected-mode callback frames.
        if a in (0x4BE712, 0x4BE7AA, 0x4BE8AD):
            words(0x536C48, BASE, 8)
        if a in (0x4BE990, 0x4BE9D0):
            words(0x53767C, 16, sp)
            words(0x536C4E, BASE, 8)
            words(s[6], 0, 0, 16, *([0] * 8), 16, *irq)
        if a == 0x4BE9EC:
            words(sp, 16, *irq)
        if a == 0x4D50B0:
            words(0x56F136, BASE, 8)
        if a == 0x4D63A7:
            s[1], s[2] = sp, 16
            words(sp, *saved, *irq)
        if a in (0x4D72D9, 0x4D7348, 0x50F520):
            extra = {0x4D72D9: 0, 0x4D7348: 3, 0x50F520: 2}[a]
            words(sp, 16, 16, *([0] * (8 + extra)), *irq)
        if a == 0x4FC1A2:
            words(0x2A, 16)
            words(0x1C, 0x39000)
        if a == 0x5022BA:
            s[0], s[3] = BASE, 8
            words(s[6], *saved)
        if a == 0x50F18D:
            self.seed(0x5399DA, struct.pack("<HI", 16, sp))
        if a == 0x50F1A9:
            words(sp + 28, 16, 16, *([0] * 7), *irq)
        if a in (0x50F528, 0x50F530):
            words(0x53AA65, BASE, 8)
        if a == 0x50F860:
            words(sp + 4, 0x12000, BASE, 8)
        if variant:
            s[:6] = [16, 8, 1, 16, 8, 16]
        # Alternate valid selectors, divisors and pointers for blocks that
        # fault before reaching their terminator with the default state.
        if 2 <= variant < 4:
            for at in (0, 0x2FC00, 0x37C00):
                data = b"".join(
                    struct.pack("<I", (i % 19 + 1) if variant == 2 else 1)
                    for i in range(512)
                )
                self.seed(at, data)
        if variant >= 4:
            s[:6] = [16, 16, 16, 0, 8, 16]
            pattern = (b"\1\0\0\0", b"\1", b"\0\1\0\0")[variant - 4]
            for at, n in (
                (0, 0x6000),
                (0x2FC00, 0x800),
                (0x37C00, 0x800),
                (0x520000, 0x60000),
            ):
                self.seed(at, pattern * (n // len(pattern)))
        u.reg_write_batch(list(zip(REGS, s)))
        try:
            last = block[-1]
            # Unicorn raises UC_ERR_INSN_INVALID for a software INT 6.
            trap = next((i for i in block if i.bytes == b"\xcd\x06"), None)
            if trap:
                if a != trap.address:
                    u.emu_start(a, trap.address, count=len(block))
                if u.reg_read(x.UC_X86_REG_EIP) != trap.address:
                    raise ValueError("INT 6 entry")
                self.event(0x10006)
                u.reg_write(x.UC_X86_REG_EIP, trap.end_address)
                if last != trap:
                    u.emu_start(trap.end_address, last.end_address, count=1)
            elif any(
                i.mnemonic.startswith("rep") or i.bytes[0] in (242, 243) for i in block
            ):
                u.ctl_remove_cache(a, last.end_address + 1)
                if a != last.address:
                    u.emu_start(a, last.address, count=80000)
                    if u.reg_read(x.UC_X86_REG_EIP) != last.address:
                        raise ValueError("rep bound")
                u.emu_start(
                    last.address,
                    last.end_address,
                    count=80000 if not last.is_terminator and not last.is_call else 1,
                )
            else:
                u.emu_start(a, last.end_address, count=len(block))
            if (
                last.mnemonic.startswith("rep")
                and u.reg_read(x.UC_X86_REG_EIP) != last.end_address
            ):
                raise ValueError("unfinished string operation")
            expected = list(u.reg_read_batch(REGS)) + [self.events]
            actual = self.probe(self.native, s)
            if actual != index:
                raise AssertionError(f"hit {actual} != {index}")
            for k, (left, right) in enumerate(zip(expected, s)):
                if (left ^ right) & (mask(block) if k == 9 else 0xFFFFFFFF):
                    raise AssertionError(f"{NAMES[k]} {left:x} != {right:x}")
            for addr, old in self.dirty:
                end = addr + len(old)
                if self.native[addr:end] != self.ram[addr:end]:
                    raise AssertionError(
                        f"memory {addr:x} {self.ram[addr:end].hex()} != {self.native[addr:end].hex()}"
                    )
        finally:
            for addr, old in reversed(self.dirty):
                self.put(addr, old)
        return s[8]


def check_thresholds(image, keys, root):
    """Compare the two price decisions with the branches taken by real menu input."""
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(BASE, (len(image) + 4095) & ~4095)
    cpu.mem_write(BASE, bytes(image))
    bp = 0x18000
    cpu.mem_map(bp - 4096, 4096)
    cpu.reg_write(x.UC_X86_REG_EBP, bp)
    index = {int(key.split()[1], 16): i for i, key in enumerate(keys)}

    def price(name, start, instructions, fields, success, refused):
        for offset, value in fields.items():
            cpu.mem_write(bp - offset, struct.pack("<I", value))
        cpu.emu_start(start, 0, count=instructions)
        target = cpu.reg_read(x.UC_X86_REG_EIP)
        played = (root / name / "blocks.bin").read_bytes()
        if (target not in (success, refused) or not played[index[start]]
                or bool(played[index[success]]) != (target == success)):
            raise AssertionError(f"{name} diverged from DOS price decision at {start:08x}")

    # Increase quantity from one to two at 150 each, then test the revival fee.
    for gold in (299, 300):
        price(f"potions-{gold}", 0x47A66E, 5, {0x20: 1, 0x14: 150, 0x18: gold}, 0x47A67B, 0x47A693)
    for gold in (41, 42):
        price(f"revive-{gold}", 0x47CE0B, 3, {0x14: 42, 0x4C: gold}, 0x47CE56, 0x47CE13)


def check(exe, game, report, root):
    image, _, _, blocks = analyze(game)
    keys = (report / "blocks.txt").read_text(encoding="ascii").splitlines()
    if keys != [f"loak {a:08x}" for a in blocks]:
        raise AssertionError("Generated block map changed")
    check_thresholds(image, keys, root)
    library = exe.with_name("loak_probe").with_suffix(".dll" if exe.suffix else ".so")
    runner = Compare(library, image)
    cpu486 = Compare(library, image, cpu=x.UC_CPU_X86_486)
    reached = set()
    with (report / "probes.tsv").open("w", encoding="ascii") as out:
        print("address\tfixture\tinstructions\tnext", file=out)
        for index, (a, block) in enumerate(blocks.items()):
            machine = cpu486 if any(i.mnemonic == "cpuid" for i in block) else runner
            for variant in range(7):
                try:
                    target = machine.run(index, block, variant)
                except (UcError, ValueError) as e:
                    # Only retry faults in the reference, never a discrepancy.
                    failure = str(e)
                    continue
                except AssertionError as e:
                    raise AssertionError(
                        f"LOAK.EXE {a:08x} fixture {variant}: {e}"
                    ) from e
                print(f"{a:08x}\t{variant}\t{len(block)}\t{target:08x}", file=out)
                reached.add(keys[index])
                break
            else:
                raise AssertionError(f"No reference state at {a:08x}: {failure}")
    # Reference writes and fixture seeds have all been rolled back. Detect
    # any remaining native-only write outside those comparison ranges.
    if any(m.native.raw != m.ram.raw for m in (runner, cpu486)):
        raise AssertionError("Guest memory did not return to its initial state")
    print(f"Matched {len(reached)} compiled blocks with x86 reference states")
    return reached
