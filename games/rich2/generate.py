"""Extract and translate the two QuickBASIC programs in RICH2."""

import struct

import unexepack
from analyze import Analyzer, load_dos, load_mz, relocated_far_calls, relocated_far_pointers
from blocks16 import discover, near_tables, quickbasic_calls
from unicorn import UC_ARCH_X86, UC_MODE_16, Uc, x86_const as x

from common.dos import checked_file, word
from common.translate import generate_images

TARGET = "Rich2Native"
VERIFY_TARGETS = ()
HASHES = {
    "SS.EXE": "61c0b4985b006cf1f3d610a85162538fa806f24783a904619adc9c40bb178055",
    "RUN.EXE": "ac2bf9c5432a70d781164bd069108aac6eaf806a90fdea35f2c9538446a14f48",
}
BASE = 0x500
ENTRY = ((0x59A, 0x826), (0x286A, 0x9D2))
MATH = (0xCB9, 0x2932)
DEAD_BLOCKS = {
    f"{module} {cs:04X}:{ip}"
    for module, cs in enumerate(MATH)
    for ip in "00EE 00FB 010B 0184 018D 05FF 0617 0637 063C 064E 0651 067C 0681 0693 0698".split()
}


def unpack(game, module):
    name = ("SS.EXE", "RUN.EXE")[module]
    raw = checked_file(game, name, HASHES)
    _, ss, sp, cs, ip = load_mz(raw, BASE)
    u = Uc(UC_ARCH_X86, UC_MODE_16)
    u.mem_map(0, 0x100000)
    # Both packed files store part of the unpacker in the last DOS sector,
    # beyond the size declared in e_cblp. Neither has outer relocations.
    u.mem_write(BASE * 16, raw[word(raw, 8) * 16:])
    u.mem_write(BASE * 16 - 254, b"\x00\xa0")
    regs = (x.UC_X86_REG_CS, x.UC_X86_REG_SS, x.UC_X86_REG_SP, x.UC_X86_REG_DS, x.UC_X86_REG_ES)
    u.reg_write_batch(zip(regs, (cs, ss, sp, BASE - 16, BASE - 16)))
    inner = (0x1298, 0x33E3)[module]
    u.emu_start(cs * 16 + ip, inner * 16 + 0x10, count=6000000)
    if u.reg_read_batch((x.UC_X86_REG_CS, x.UC_X86_REG_IP)) != (inner, 0x10):
        raise ValueError(f"{name} did not reach EXEPACK")
    # Reconstruct the MZ wrapper for the inner Microsoft linker image.
    header = bytearray(32)
    header[:2] = b"MZ"
    struct.pack_into("<H", header, 8, 2)
    struct.pack_into("<H", header, 22, inner - BASE)
    size = word(u.mem_read(inner * 16, 16), 6)
    exe = unexepack.unpack(header + u.mem_read(BASE * 16, (inner - BASE) * 16 + size))
    return load_dos(exe, BASE, entry=ENTRY[module]), tuple(Analyzer(exe).relocation_sites())


def analyze(module, base, data, sites):
    qb = (0x628, 0x21BE)[module]
    fp = MATH[module]
    ds = (0x161F, 0x36E9)[module]
    basic = (base, 0x11ED) if module else (base,)
    calls = relocated_far_calls(data, sites, 0, ((qb if module else 0x59A) - base) * 16)
    # ON GOSUB and ON GOTO consume the count and offsets after the far call.
    targets, stop = quickbasic_calls(
        data, base, basic, calls, on_goto=[(qb, 0x1FCA), (qb, 0x1FD1)] if module else ()
    )
    roots = {ENTRY[module], (base, 0x30), *targets}
    for _, target in relocated_far_pointers(data, sites, (ds - base) * 16, len(data)):
        if base < target[0] < fp and target[1]:
            roots.add(target)
    roots.update((fp, ip) for ip in (0xBA0, 0xB5F, 0xD56))
    roots.update(near_tables(data, base, (
        (fp, fp, 0x10, 13), (fp, fp, 0x7A2, 164), (fp, fp, 0xB57, 4),
    )))

    # Selectors for text and VGA modes, plus interrupt handlers.
    handlers = (
        (0x54D3, 0x3242, 0x213C, 0x43D2, 0x43D6, 0x655D),
        (0x3C47, 0x44A2, 0x15E0, 0x255E, 0x2562, 0x68B3),
    )
    roots.update((qb, ip) for ip in handlers[module])
    roots.add((0x2C37 if module else 0xFBE, 0x33))
    visitors = (0x51E1, 0x5208, 0x5410) if module else (0x4513, 0x453A, 0x4742)
    roots.update((qb, ip) for ip in visitors)
    # BASIC runtime dispatch, file operations and text screen descriptors.
    tables = [
        (qb, ds, 0x2281 if module else 0x22D, 10),
        (qb, qb, 0x2016 if module else 0x405C, 10),
        (qb, qb, 0x2E9E if module else 0x14F2, 11),
        (qb, qb, 0x4DDE if module else 0x3780, 22),
    ]
    screen = 0x40EC if module else 0x2E8C  # SCREEN 13, 320x200 VGA
    tables.extend(((qb, qb, screen + 25, 8), (qb, qb, screen + 57, 23)))
    for i in range(3):
        tables.append((qb, qb, (0x3BD5 if module else 0x5461) + 41 * i, 8))
    # YJA decompression, music commands and the installed keyboard/timer IRQs.
    sound, pic, key = (0x3404, 0x33CF, 0x2E72) if module else (0x1407, 0x13D2, 0xFE6)
    tables.extend(((sound, sound, 0xB31 if module else 0xB37, 34),
                   (pic, pic, 8 if module else 14, 9)))
    if module:
        tables.append((qb, qb, 0x32D0, 11))
        # CT-VOICE functions 0..1Bh, buffer handlers and DSP vectors.
        # DSP E2h writes 69h, 0Bh via DMA into the function 6 slot.
        tables.extend(((0x359E, 0x359E, 0x89, 6), (0x359E, 0x359E, 0x97, 21),
                       (0x359E, 0x359E, 0xBF, 8)))
        roots.add((0x359E, 0xB69))
        roots.update((0x359E, ip) for ip in (0x437, 0x553, 0x733))
    roots.update(near_tables(data, base, tables))
    roots.add((sound, 0x1507 if module else 0x150D))
    roots.update(((key, 0x41 if module else 0x3D), (sound, 0x16F8 if module else 0x16FE)))

    def replace(cs, inst):
        if cs == fp and inst.fpu and not inst.emu87_int:
            # INT 11h reports no coprocessor. Trap hardware-only paths.
            return inst.length, "missing(cpu);"

    return discover(module, base, data, roots, noreturn_calls=stop,
                    emu87_ints=True, replace=replace)


def generate(game, out):
    parts = [unpack(game, i) for i in range(2)]
    images = [(i, BASE, *image) for i, (image, _) in enumerate(parts)]
    generate_images(out, images, lambda i, base, data: analyze(i, base, data, parts[i][1]))
