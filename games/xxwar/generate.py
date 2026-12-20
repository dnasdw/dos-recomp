"""Translate the relocated Borland image from PLAY.EXE."""

import shutil

from analyze import load_mz, relocated_far_calls
from blocks16 import bx_switch_targets, discover, near_table, near_tables, stack_interrupt
from unicorn import UC_ARCH_X86, UC_MODE_16, Uc
from unicorn.x86_const import (
    UC_X86_REG_CS, UC_X86_REG_DS, UC_X86_REG_ES, UC_X86_REG_IP,
    UC_X86_REG_SI, UC_X86_REG_SP, UC_X86_REG_SS,
)

from common.dos import checked_file, word
from common.translate import generate_images

TARGET = "XXWarNative"
VERIFY_TARGETS = ()
HASHES = {
    "PLAY.EXE": "5511ae31258c2ae54bc91205155b3529a697ac22f9e3baa691d073c292ee055f",
    "UNALIS.SUN": "4ac984b735a8798dcf2b3d71b2a437ba86a2f754d4cd77ba3df5aa1884dec5a8",
    "PSLOGO.SUN": "fdf6be5b1a076007c4f0eb3ab3828894f29cfcd8e83190a78d3fc224194237cf",
    "WSTART.SUN": "aa40c44a60153cebd273958148dcc0371380ea498ccdbfad5622885871c58e45",
    "ABOUT.SUN": "1fe7121000d2e32e10cfa125c135b1acf01692f3dbce2a66a98a33980e6f75f8",
    "ACTCEL.SUN": "b447b95dbdfae1fd8a12a8fcc9d6d388a38881f60480eb041e89c663ac573b08",
    "OVERCEL.SUN": "a3be238f98abdc4907d3cf1cb283b42a47eeed5636e146e9ce9c13c2636cc9d0",
}
CHILD = 0x6000
BASE = 0x500
DGROUP = 0x35A5
# Module -> software floating point segment and hardware probe IP
MATH = {0: (0x32D0, 0x529), 1: (CHILD + 0x455, 0x10DD),
        2: (CHILD + 0x568, 0x1852), 4: (CHILD + 0x62F, 0x2E5B)}
# INT 11h reports no x87. Trap hardware-only probe blocks if reached.
DEAD_BLOCKS = {
    f"{m} {CHILD if m else BASE:04X}:{probe + delta:04X}"
    for m, (_, probe) in MATH.items() for delta in (0, 2, 7, 9, 14, 26, 28, 57)
}


def unpack(raw, base):
    data, ss, sp, cs, ip = load_mz(raw, base)
    uc = Uc(UC_ARCH_X86, UC_MODE_16)
    uc.mem_map(0, 0x100000)
    uc.mem_write(base * 16, data)
    uc.mem_write(base * 16 - 254, b"\x00\xa0")
    for reg, value in (
        (UC_X86_REG_CS, cs), (UC_X86_REG_SS, ss), (UC_X86_REG_SP, sp),
        (UC_X86_REG_DS, base - 16), (UC_X86_REG_ES, base - 16),
    ):
        uc.reg_write(reg, value)

    if base == CHILD:
        # LZEXE 0.91 stores original IP, CS, SP and SS at stub CS:0000.
        pos = (cs - base) * 16
        uc.emu_start(cs * 16 + ip, base * 16, count=1000000)
        stack = base + word(data, pos + 6), word(data, pos + 4)
        return extracted(uc, base, stack), ()

    # The copied PKLITE loop at 3F7B:01CB consumes count/paragraph/offsets.
    reloc = 0x3F7B0 + 0x1CB
    uc.emu_start(cs * 16 + ip, reloc, count=5000000)
    table = uc.mem_read(uc.reg_read(UC_X86_REG_DS) * 16 + uc.reg_read(UC_X86_REG_SI), 0x1629)
    sites = []
    pos = 0
    while table[pos]:
        count, start = table[pos], word(table, pos + 1) * 16
        pos += 3
        sites.extend(start + word(table, pos + 2 * i) for i in range(count))
        pos += 2 * count
    uc.emu_start(reloc, BASE * 16, count=100000)
    if len(sites) != 2815:
        raise ValueError("Unexpected PKLITE relocation count")
    return extracted(uc, base, (0x3D1C, 0x80)), sites


def extracted(uc, base, stack):
    regs = UC_X86_REG_CS, UC_X86_REG_IP, UC_X86_REG_SS, UC_X86_REG_SP
    if tuple(uc.reg_read(r) for r in regs) != (base, 0, *stack):
        raise ValueError("Unexpected entry after decompression")
    return bytes(uc.mem_read(base * 16, (stack[0] - base) * 16)), *stack


def images(game):
    for m, name in enumerate(HASHES):
        base = CHILD if m else BASE
        (data, ss, sp), sites = unpack(checked_file(game, name, HASHES), base)
        yield m, base, data, ss, sp, sites


# Timer and file library callbacks in the four Borland small-model children.
CALLBACKS = {
    1: (0xB98, 0x17DD, 0x44DE, 0x4519),
    2: (0xD02, 0x1F52, 0x4C4F, 0x4C8A, 0x14AD, 0x148F, 0x14BA, 0x14C7, 0x1640),
    3: (0xAEA, 0x26B1, 0x53AE, 0x53E9, 0x25C4),
    4: (0xE54, 0x355B, 0x627A, 0x62B5, 0x2CC0),
    # The two animation players install INT 09h, 16h and 08h.
    5: (0x261, 0x588, 0x614, 0x1670),
    6: (0x277, 0x59E, 0x62A, 0x1686),
}


def analyze(module, base, data, sites):
    roots = [(base, 0)]
    if not module:
        # Skip the hardware NMI handler's call to the x87 library.
        roots.extend(t for off, t in relocated_far_calls(data, sites, 0, (DGROUP - base) * 16)
                     if off != 0x465)
        # Stream cleanup, keyboard IRQ, INT 16h, vector restore and spawn callback.
        roots.extend((base, ip) for ip in (0xF5B, 0x4B8B, 0x4BC8, 0x318, 0x3A4, 0x637, 0x31FB))
        roots.extend([(0x9C0, 0x3024), (0x31D8, 0xCB)])  # Game and music IRQ0
        roots.extend((0x31ED, ip) for ip in (0x1D1, 0x1B3, 0x1DE, 0x1EB, 0x366))
        roots.extend(near_tables(data, base, [
            (base, DGROUP, 0x2C2C, 6, 6), (base, DGROUP, 0x2C20, 5),
            (base, base, 0x85F, 3), (base, base, 0x471E, 4), (base, base, 0x490E, 7),
        ]))
    else:
        roots.extend((base, ip) for ip in CALLBACKS[module])
        if module <= 4:
            # Six-byte startup/exit records follow the numeric formatting table.
            first, end = word(data, 0x130), word(data, 0x15E)
            pos = (word(data, 1) - base) * 16 + first
            roots.extend(near_table(data, base, pos + 2, (end - first) // 6, 6))
            roots.extend(near_table(data, base, pos - 8, 4))
            if module in MATH:
                roots.extend(near_table(data, base, pos - 10))
                roots.extend(near_table(data, base, MATH[module][1] + 0x336, 3))

    if module in (0, 2):
        # CT-VOICE command slot 6 is filled by the DSP identification DMA.
        voice = base + (data.index(b"CT-VOICE") - 3) // 16
        roots.extend((voice, ip) for ip in (0x83A, 0x34E, 0x3E1, 0x4F7))
        roots.extend(near_tables(data, base, [
            (voice, voice, 0x85, 6), (voice, voice, 0x93, 7), (voice, voice, 0xA1, 8),
        ]))
    if module in MATH:
        # Borland INT 34h..3Eh, addressing, arithmetic and control operations.
        fp, _ = MATH[module]
        # Instructions that push a synthetic return before jumping into the tables.
        roots.extend((fp, ip) for ip in (0x2152, 0x26E0, 0x2692, 0x2697, 0x269C))
        roots.extend(near_tables(data, base, [
            (fp, fp, 0x209C, 48), (fp, fp, 0x2435, 16), (fp, fp, 0x2520, 32),
            (fp, fp, 0x257B, 6), (fp, fp, 0x26C6, 13),
        ]))

    def indirect(cs, inst, add):
        for target in bx_switch_targets(data, base, cs, inst) or ():
            add(*target)

    def replace(cs, inst):
        if cs == base and inst.raw == b"\xff\x5e\xfc":
            stack_interrupt(inst, -12)
        if cs == base and inst.fpu and not inst.emu87_int:
            return inst.length, "missing(cpu);"

    # The insufficient-memory handler calls _exit(3) just before the DGROUP word.
    stop = {(base, 0x288 if module else 0x28E)} if module <= 4 else set()
    return discover(module, base, data, roots, indirect=indirect, replace=replace,
                    emu87_ints=True, noreturn_calls=stop)


def generate(game, out):
    sources = list(images(game))
    generate_images(out, (s[:5] for s in sources),
                    lambda m, b, d: analyze(m, b, d, sources[m][5]))


def package_assets(game, out):
    out.mkdir(parents=True, exist_ok=True)
    for path in game.iterdir():
        if path.is_file() and path.suffix.upper() in {
            ".MAO", ".MAP", ".FON", ".GP", ".CEL", ".PAL", ".SUN", ".DNS", ".BMC", ".SOU", ".DAT"
        }:
            shutil.copyfile(path, out / path.name)
