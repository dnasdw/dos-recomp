"""TunTown, traditional Chinese DOS edition."""

import re
import shutil

from blocks32 import audit_switch_tables, discover, interrupt_stubs
from le_parse import LEImage, code_pointers, relocated_immediates, relocated_stores
from step32 import Step32

from common.dos import checked_file, dos_file
from common.translate32 import generate_flat

TARGET = "TunTownPort"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("tuntown_probe",)
HASHES = {"TUNTOWN.EXE": "8c26896362681b1184f24948436d3ad78fb076de91ff3c6b4dfd5b5baa59d1ba"}
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
# Keyboard IRQ, Miles timer, mouse callback.
HANDLERS = (0x41AC7C, 0x41C544, 0x41C804)
# Assembly tails, alternate entry points and linked sound/file wrappers.
TAILS = (
    0x400109, 0x4005EC, 0x400793, 0x4008A3, 0x4008C1, 0x400907, 0x400951, 0x400A1C,
    0x400A3C, 0x400A5C, 0x400AD7, 0x400B4B, 0x400BF5, 0x400C48, 0x400C53, 0x400C67,
    0x400CAE, 0x400CBE, 0x400E7D, 0x400FAC, 0x401434, 0x401523, 0x401588, 0x4036B5,
    0x404A29, 0x404D5D, 0x405F54, 0x4060DE, 0x406333, 0x406579, 0x40683E, 0x40BFD3,
    0x40C350, 0x40C4A3, 0x40E42D, 0x40E502, 0x411637, 0x4117BE, 0x4119E7, 0x4183EC,
    0x4184BD, 0x418937, 0x418A10, 0x418AF0, 0x418B0C, 0x419123, 0x4192C6, 0x41ABA0,
    0x41B16C, 0x41C439, 0x41C498, 0x41C510, 0x41C6E0, 0x41C9E6, 0x41CD55, 0x41CD79,
    0x41D7F0, 0x41D85D, 0x41D939, 0x41DBD5, 0x41DC52, 0x41DF44, 0x41EA40, 0x41EB33,
    0x41EC56, 0x41EC5C, 0x420AEB,
)


def package_assets(game, out):
    out.mkdir(parents=True, exist_ok=True)
    # The engine reads MZ/LE containers as data, including both DOMO tables.
    for name in ("CHAIN.DSK", "NAME.DSK", "SETUP.SAV", "MAPA.EXE", "MAPZ.EXE",
                 "MAPW.EXE", "MAPWA.EXE", "ORC.EXE",
                 *(f"CHNA{c}.EXE" for c in "12456789ABCDEFG")):
        shutil.copyfile(dos_file(game, name), out / name)
    for folder in ("MAP", "MVE", "WAV", "WSK", "XMI", "DEMO"):
        shutil.copytree(dos_file(game, folder), out / folder, dirs_exist_ok=True)
    (out / "DRIVERS").mkdir(exist_ok=True)
    for name in ("DIG.INI", "MDI.INI"):
        shutil.copyfile(dos_file(dos_file(game, "DRIVERS"), name), out / "DRIVERS" / name)
    for folder in ("SAVE", "PCX"):
        (out / folder).mkdir(exist_ok=True)


def audit(image, blocks):
    # DOMO padding can follow a short branch or a return. Accept only a
    # complete run ending at another known entry. The fixed exceptions are
    # two space constants and six detached RET bytes in this revision.
    skip = {0x400C5F, 0x401AFA, 0x40D995, 0x418A0F, 0x41AC3F, 0x41AC47, 0x41FAE1}
    pad = re.compile(rb"\x90+|\x87\xdb\x90?")
    for block in blocks.values():
        pc = block[-1].end_address
        match = pad.match(image, pc - BASE)
        if match and BASE + match.end() in blocks:
            skip.add(pc)

    # The first codec table follows 11 zero bytes. Its last table is unaligned.
    audit_switch_tables(image, BASE, 0x4068A8, blocks, skip=skip,
                        table_starts={0x400015: 0x400020}, unaligned=True)
    audit_switch_tables(image[0xBF00:], 0x40BF00, 0x425C81, blocks, skip=skip)


def analyze(game):
    le = LEImage(checked_file(game, "TUNTOWN.EXE", HASHES))
    image, base, objects, relocs = le.build(BASE)
    end = base + objects[0]["vsize"]
    entry = le.entry(objects)
    roots = set(code_pointers(objects, relocs, image, base))
    roots.update((entry, base, base + 16, *HANDLERS, *TAILS))
    roots.update(interrupt_stubs(image, base, 0x4318DE))
    # Relocated operands also point at "con", a 16-bit Miles driver thunk
    # template and a Watcom lookup table. None are flat code entries.
    for scan in (relocated_immediates, relocated_stores):
        for _, target in scan(image, base, relocs, base, end):
            if base <= target < end and target not in (0x40691E, 0x426100, 0x42F490):
                roots.add(target)
    blocks = discover(image, base, end, roots)
    audit(image, blocks)
    return image, entry, le.stack(objects), blocks


def generate(game, out):
    generate_flat(out, "tuntown", *analyze(game), HANDLERS, Step32(idtr=IDTR, flat_far=True))
