"""Translate the two EXEPACK QuickBASIC programs launched by PLAY.BAT."""

import shutil

import unexepack
from analyze import Analyzer, load_dos, relocated_far_calls, relocated_far_pointers
from blocks16 import discover, near_table, near_tables, quickbasic_calls

from common.dos import checked_file, dos_file
from common.translate import generate_images

TARGET = "StardomNative"
VERIFY_TARGETS = ()
HASHES = {
    "STAROPEN.EXE": "6cd9b75eeaae47c3c467aae6047fcfec48229c284ba2260d102e9c7bb6185b5c",
    "STARDOM.EXE": "67aa62fc6320b9516b6c904e2b4aee7ded121d69ca1a744fddb91efdbde0b570",
}
# The hardware-only MSEM87 paths require a coprocessor (INT 11h bit 1).
DEAD_BLOCKS = {
    f"{module} {cs:04X}:{ip}"
    for module, cs in enumerate((0x35DA, 0x373C))
    for ip in "00EE 00FB 010B 0184 018D 05FF 0617 0637 063C 064E 0651 067C 0681 0693 0698".split()
}
BASE = 0x500
START = (0x34D3, 0x3635)
BASIC = ((BASE, 0x1118, 0x207E), (BASE, 0x0FDD, 0x1FD4))
RUNTIME = (0x2E69, 0x2FC2)


def unpack(game, module):
    name = ("STAROPEN.EXE", "STARDOM.EXE")[module]
    exe = unexepack.unpack(checked_file(game, name, HASHES))
    image = load_dos(exe, BASE, entry=(START[module], 0x42C))
    return image, tuple(Analyzer(exe).relocation_sites())


def analyze(module, base, data, sites):
    qb = RUNTIME[module]
    rt = START[module]
    fp = rt + 0x107
    ds = rt + 0xC4B
    sound = rt + 0x8F1
    driver = rt + 0xBAB
    # The timer changes hands between the delay and music routines.
    # The DSP probe and playback handlers are written directly to the IVT.
    roots = {
        (rt, 0x42C), (base, 0x30), (sound, 0x1605), (sound, 0xDEF),
        (driver, 0x739), (driver, 0x756),
    }
    # DGROUP contains the runtime initializer and cleanup lists.
    for _, target in relocated_far_pointers(data, sites, (ds - base) * 16, len(data)):
        if qb <= target[0] <= fp:
            roots.add(target)
    # The last BASIC procedure extends into the first paragraph of
    # the runtime in STAROPEN. Include its final far calls.
    end = (qb - base) * 16 + (12 if not module else 0)
    calls = relocated_far_calls(data, sites, 0, end)
    targets, stop = quickbasic_calls(
        data, base, BASIC[module], calls,
        on_goto=[(qb, 0x1B91)] if module else (),
        exits=[(qb, (0x153E, 0x1532)[module])],
    )
    roots.update(targets)

    roots.update((fp, ip) for ip in (0xBA0, 0xB5F, 0xD56))
    roots.update(near_tables(data, base, (
        (fp, fp, 0x10, 13), (fp, fp, 0x7A2, 164), (fp, fp, 0xB57, 4),
        (qb, ds, (0x166B, 0x181B)[module], 10),
        (rt, rt, 0x110, 4),
        (qb, qb, (0x30DE, 0x3170)[module], 14),
        (qb, qb, (0x4E3C, 0x4ECE)[module], 10),
        # QuickBASIC file operation tables, including OPEN and CLOSE.
        (qb, qb, (0x29FA, 0x2A8C)[module], 11),
        (qb, qb, (0x46D6, 0x4768)[module], 22),
        (sound, sound, 0x1528, 24),
        (rt + 0xA8D, rt + 0xA8D, 0x3D5, 12),
        (rt + 0xAFF, rt + 0xAFF, 0x416, 24),
        (driver, ds, (0x1C91, 0x1E41)[module], 8),
        (driver, ds, (0x1C3F, 0x1DEF)[module], 8),
    )))

    # Text mode screen descriptors end with eight near procedures.
    for offset in (0x5A6A, 0x5A93, 0x5ABC):
        roots.update(near_table(data, qb, (qb - base) * 16 + offset + 0x92 * module + 25, 8))
    # SCREEN 9 adds the planar drawing procedures after the mode callbacks.
    screen = (qb - base) * 16 + (0xF2C, 0xF20)[module]
    roots.update(near_table(data, qb, screen + 25, 8))
    roots.update(near_table(data, qb, screen + 57, 23))
    # Runtime shutdown, interrupt vectors and address-taken heap visitors.
    roots.add((rt, 0x4DE))
    roots.update((qb, ip + 0x92 * module) for ip in (0x51AA, 0x51AE, 0x602D, 0x42E6, 0x52E4, 0x530B, 0x6264))

    def replace(cs, inst):
        if cs == fp and inst.fpu and not inst.emu87_int:
            # INT 11h always selects the linked software emulator.
            return inst.length, "missing(cpu);"

    return discover(module, base, data, roots, noreturn_calls=stop,
                    emu87_ints=True, replace=replace)


def generate(game, out):
    parts = [unpack(game, i) for i in range(2)]
    images = [(i, BASE, *image) for i, (image, _) in enumerate(parts)]
    generate_images(out, images, lambda i, base, data: analyze(i, base, data, parts[i][1]))


def package_assets(game, out):
    out.mkdir(parents=True, exist_ok=True)
    for name in """
        STAROPEN.EXE STARDOM.EXE BOWLING.ARB MODELALL.ARB OPDANCE.ARB STARARJ.ARB STARMAP.ARB STAROPEN.ARB
        STARDOM.MKB STARFON.MKB STARFONA.MKB STARMUSA.MKB INST.CFG
    """.split():
        shutil.copyfile(dos_file(game, name), out / name)
