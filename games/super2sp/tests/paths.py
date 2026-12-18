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
    def __init__(self, library, image):
        self.probe = ct.CDLL(str(library)).probe
        self.probe.argtypes = [ct.c_void_p, ct.POINTER(ct.c_uint32)]
        self.probe.restype = ct.c_uint
        self.native = ct.create_string_buffer(SIZE)
        self.ram = ct.create_string_buffer(SIZE)
        self.guest = u = Uc(UC_ARCH_X86, UC_MODE_32)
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
        # Screen copies use 76,800 dwords and non-overlapping frame buffers.
        if a in (0x40EA6D, 0x40EA99, 0x44C14C, 0x44C16A):
            words(s[6] - 0x14, 0x600000, 0x700000, 0x800000)
            s[0] = 0x700000
        if a in (0x414AF7, 0x414B90, 0x414BF7, 0x414D45):
            words(0x4FF5E4, 0x19000)
            self.seed(0x190D6, bytes([2]) * 10)
            words(0x4FF660, 0x1A000)
        if a == 0x437E54:
            words(0x18, 0xFFFFFFFF)
        if a == 0x454F9B:
            words(0x4FF660, 0x19000, 0x1A000)
        if a == 0x4801E3:
            s[1] = 0x101
        # Valid indices into the compiler's CS-relative dispatch tables.
        if a in (0x49731B, 0x4A0A6D, 0x4A4205, 0x4B64C4, 0x4BBD4E) or (
            0x4AE9C5 <= a <= 0x4AF409 and block[0].mnemonic == "jmp"
        ):
            s[0] = s[1] = 1
        if a == 0x4AF975:
            s[5] = 1
        # SI is the part of the span drawn before the bank switch.
        if a in (0x4B7A7C, 0x4B7C77, 0x4B83BC):
            s[4] = 1
        if a == 0x4B2471:
            words(s[6] - 16, 0x12000, 0x13000, 0x14000, 0x15000)
            self.seed(s[6] - 80, bytes([1, 0, 0, 0, 128]))
        if a == 0x4D0D4A:
            self.seed(sp, struct.pack("<dd", 2, 4))
        # DPMI saved selectors, stack switches and 32-bit interrupt frames.
        if a == 0x48EB81:
            words(sp, 0, s[6], 16)
            words(s[6] + 16, 0x14000, 0x15000)
        if 0x48EE04 <= a <= 0x48F220:
            words(0x4EAD38, 16)
            for stack in (0x4E9014, 0x4EA424, 0x4EA82C, 0x4EAC34, 0x4E941C):
                words(stack, 0x39000, 16)
            for dest in (0x4EAD58, 0x4EAD60, 0x4EAD68):
                words(dest, BASE, 8)
            words(sp, 0x202)
            if a in (0x48EE53, 0x48EE9D, 0x48EF3D):
                words(sp if a == 0x48EF3D else 0x39000, *([0] * 8), 16, 16, *irq)
            if a == 0x48EFD9:
                words(sp, 16, 16, *irq)
            if a in (0x48F01E, 0x48F094, 0x48F108, 0x48F110):
                words(sp + (40 if a == 0x48F108 else 0), 0, 16, 16, *irq)
            if a == 0x48F20B:
                words(0x39000, *saved[1:], *irq)
        if a in (0x4A139E, 0x4A149A):
            words(0x4EF448, BASE, 8)
        if a in (0x4A157D, 0x4A15BD):
            words(0x4EFE7C, 16, sp)
            words(0x4EF44E, BASE, 8)
            words(s[6], 0, 0, 16, *([0] * 8), 16, *irq)
        if a == 0x4A15D9:
            words(sp, 16, *irq)
        if a == 0x4AD2ED:
            s[1], s[2] = sp, 16
            words(sp, *saved, *irq)
        if a in (0x4ADE15, 0x4ADE84, 0x4CF654):
            extra = {0x4ADE15: 0, 0x4ADE84: 3, 0x4CF654: 2}[a]
            words(sp, 16, 16, *([0] * (8 + extra)), *irq)
        if a == 0x4C750E:
            words(0x2A, 16)
            words(0x1C, 0x39000)
        if a == 0x4C7766:
            s[0], s[3] = BASE, 8
            words(s[6], *saved)
        if a == 0x4CE7EB:
            words(0x4F0CCC, sp, 0x100010)
            words(sp, 16, 16, s[6])
        if a == 0x4CEE26:
            self.seed(0x4F1EF6, struct.pack("<HI", 16, sp))
        if a == 0x4CEE42:
            words(sp + 28, 16, 16, *([0] * 7), *irq)
        if a in (0x4CF65C, 0x4CF664):
            words(0x4F2F81, BASE, 8)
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
                (0x4E0000, 0x40000),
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


def check(exe, game, report):
    image, _, _, blocks = analyze(game)
    keys = (report / "blocks.txt").read_text(encoding="ascii").splitlines()
    if keys != [f"super2sp {a:08x}" for a in blocks]:
        raise AssertionError("Generated block map changed")
    runner = Compare(
        exe.with_name("super2sp_probe").with_suffix(".dll" if exe.suffix else ".so"),
        image,
    )
    reached = set()
    with (report / "probes.tsv").open("w", encoding="ascii") as out:
        print("address\tfixture\tinstructions\tnext", file=out)
        for index, (a, block) in enumerate(blocks.items()):
            for variant in range(7):
                try:
                    target = runner.run(index, block, variant)
                except (UcError, ValueError) as e:
                    # Only retry faults in the reference, never a discrepancy.
                    failure = str(e)
                    continue
                except AssertionError as e:
                    raise AssertionError(
                        f"SUPERSP.EXE {a:08x} fixture {variant}: {e}"
                    ) from e
                print(f"{a:08x}\t{variant}\t{len(block)}\t{target:08x}", file=out)
                reached.add(keys[index])
                break
            else:
                raise AssertionError(f"No reference state at {a:08x}: {failure}")
    # Reference writes and fixture seeds have all been rolled back. Detect
    # any remaining native-only write outside those comparison ranges.
    if runner.native.raw != runner.ram.raw:
        raise AssertionError("Guest memory did not return to its initial state")
    print(f"Matched {len(reached)} compiled blocks with x86 reference states")
    return reached
