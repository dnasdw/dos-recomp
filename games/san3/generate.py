"""Generate the SAN3 shell, resident sound driver and three game images."""

from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_MEM_WRITE
from unicorn.x86_const import UC_X86_REG_CS, UC_X86_REG_IP, UC_X86_REG_SP, UC_X86_REG_SS

from analyze import Analyzer, load_com, load_mz, relocated_far_immediates, relocated_far_pointers
from blocks16 import bx_switch_targets, discover, near_table, stack_interrupt
from step16 import opcode_variants

from common.dos import checked_file
from common.translate import generate_images

TARGET = "San3Native"
VERIFY_TARGETS = ()
HASHES = {
    "KOEI.COM": "a01afd679d20f4c09f40e85a003875293635bda38be12f3fb35bd4e0ba3e016d",
    "FMDRV.COM": "01ccd2fc09544940e208c4f68795441d5920fa351e64fa0062691d12636ac45f",
    "OPEN.EXE": "4875014e1fe897264b8fb0915fc893307836ac03c7bae6f3b2d40f4e1627f66e",
    "MAIN.EXE": "bdb318ed9a05aa04731d7ea6f456afd21ac56a18c3fcff7fd8c44ca3f4a78f70",
    "END.EXE": "b6c86dd176a0f58bee524d18847d668bf136a58970304ccef44f8ee2590a3e85",
}
ENTRY = (0x100, 0x100, 0x31C6, 0x41CC, 0x3352)
BASE = (0x200, 0x300, 0x900, 0x900, 0x900)


def unpack_main(raw, base):
    """Run MAIN's stub up to the original CRT, recording the relocation loop's writes."""
    data, ss, sp, cs, ip = load_mz(raw, base)
    u = Uc(UC_ARCH_X86, UC_MODE_16)
    u.mem_map(0, 0x100000)
    start = base * 16
    end = start + 0x58C50
    u.mem_write(start, bytes(data))
    for reg, value in ((UC_X86_REG_CS, cs), (UC_X86_REG_SS, ss), (UC_X86_REG_SP, sp)):
        u.reg_write(reg, value)
    reloc = []
    loop = end + 0x4EFA
    u.emu_start(cs * 16 + ip, loop, count=20_000_000)
    u.hook_add(UC_HOOK_MEM_WRITE, lambda uc, t, a, s, v, d: reloc.append(a - start),
               begin=start, end=end - 1)
    u.emu_start(loop, start + ENTRY[3], count=100_000)
    regs = (UC_X86_REG_CS, UC_X86_REG_IP, UC_X86_REG_SS, UC_X86_REG_SP)
    cs, ip, ss, sp = (u.reg_read(r) for r in regs)
    assert (cs, ip, ss, sp, len(reloc)) == (base, ENTRY[3], base + 0x56F5, 0x1C00, 0x2404)
    return bytes(u.mem_read(start, end - start)), ss, sp, reloc


def prepare(game):
    for m, name in enumerate(HASHES):
        raw = checked_file(game, name, HASHES)
        base = BASE[m]
        if m == 3:
            data, ss, sp, sites = unpack_main(raw, base)
        else:
            load = load_com if m < 2 else load_mz
            data, ss, sp, cs, ip = load(raw, base)
            assert (cs, ip) == (base, ENTRY[m])
            sites = list(Analyzer(raw).relocation_sites()) if m >= 2 else ()
        yield (m, base, data, ss, sp), sites


def analyze(m, base, data, sites):
    roots = [(base, ENTRY[m])]
    if m == 0:
        roots.extend([(base, 0x298), (base, 0x2D4)])
    elif m == 1:
        roots.extend((base, ip) for ip in (0x108, 0x10A, 0x10C, 0x10E, 0x1D0))
        for start, count in ((0x245, 14), (0xB44, 21), (0xE8C, 21), (0x100C, 5)):
            roots.extend(near_table(data, base, start, count))
    else:
        start, end = {2: (0xACAC, 0xACB4), 3: (0x4B950, 0x55F00), 4: (0xCD44, 0x12504)}[m]
        roots.extend(p for _, p in relocated_far_pointers(data, sites, start, end))
        # Decompression, CRT divide/exit, break and critical-error callbacks.
        handlers = {
            2: (0x179C, 0x17CA, 0x190C, 0x3289, 0x3740, 0x416E, 0x440E, 0x446D),
            3: (0x39F8, 0x3A26, 0x428F, 0x4C74, 0x4CD3),
            4: (0x3415, 0x38CC, 0x42FA, 0x459A, 0x45F9),
        }
        roots.extend((base, ip) for ip in handlers[m])

        # MAIN also constructs far callbacks with MOV CX,off / MOV DX,seg.
        roots.extend(p for _, _, p in relocated_far_immediates(data, sites, cx_dx=m == 3))
        if m == 3:
            roots.extend(near_table(data, base, 0x2F90, 5))

    def indirect(cs, inst, add):
        if inst.mnemonic == "jmp" and inst.op1.seg == "cs" and m >= 2:
            # The blitter and decompressor tables precede their jump sites.
            delta = inst.address - (inst.op1.disp & 0xFFFF)
            count = {43: 5, 44: 5, 15: 6, 73: 6, 86: 6, 98: 8}.get(delta)
            targets = bx_switch_targets(data, base, cs, inst, default_count=count)
            if targets:
                for target in targets:
                    add(*target)
                return
            raise ValueError(f'{m}: unknown switch at {cs:04x}:{inst.address:04x}')

    # The renderer selects OR or AND independently for each of four planes.
    glyph = (0, 0, 0x75F, 0x2A67, 0x75F)[m]
    interrupts = {2: (0x34CE, 0x3558), 3: (0x4496, 0x4520), 4: (0x365A, 0x36E4)}

    def replace(cs, inst):
        if cs == base and glyph and inst.address in range(glyph, glyph + 60, 15):
            assert inst.raw == b"\x0a\xc6"
            return opcode_variants(inst.address, (inst.raw, b"\x08\xf0", b"\x20\xd0"), invalid="missing")
        # int86 and int86x build an interrupt stub on the guest stack.
        if cs == base and inst.address in interrupts.get(m, ()):
            stack_interrupt(inst, 6)

    # These indirect CRT exit calls are immediately followed by data.
    exits = {2: 0x32B7, 3: 0x42BD, 4: 0x3443}
    noreturn = {(base, exits[m])} if m in exits else set()
    return discover(m, base, data, roots, indirect=indirect, replace=replace, noreturn_calls=noreturn)


def generate(game, out):
    inputs = list(prepare(game))
    generate_images(out, (image for image, _ in inputs),
                    lambda m, base, data: analyze(m, base, data, inputs[m][1]))
