"""Xuan Yuan Sheng Zhan Lu, DOS/4G CD edition."""

import shutil

from blocks32 import audit_switch_tables, discover, interrupt_stubs, watcom_stack_checks
from le_parse import LEImage, code_pointers, relocated_immediates, relocated_stores
from step32 import Step32

from common.dos import checked_file, dos_file
from common.translate32 import generate_flat

TARGET = "XysPort"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("xys_probe",)
HASHES = {
    "MAP.EXE": "2715beb87647a9eb1dde4ae419563e40da4da117236d8e8c620cd2956e19a6ee",
    "SHENWEN.iso": "4ddc4e2fea1108c232dba0aa23df0b7b077a0fc18c76c7b94dde956912a5d447",
}
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
HANDLERS = (0x40C360, 0x434BB3, 0x43E992, 0x4465E4, 0x44FA62, 0x4652E8, 0x465384)


def analyze(game):
    le = LEImage.from_dos4g(checked_file(game, "MAP.EXE", HASHES))
    image, base, objects, relocs = le.build(BASE)
    end = base + objects[0]["vsize"]
    entry = le.entry(objects)
    roots = set(code_pointers(objects, relocs, image, base))
    roots.update((entry, base, *HANDLERS))
    roots.update(interrupt_stubs(image, base, 0x4518D4, stride=4))
    roots.update(interrupt_stubs(image, base, 0x453936))
    # Skip resource names, switch indices, the unpatched real-mode Miles
    # driver template, Watcom constants and addresses of jump tables.
    for scan in (relocated_immediates, relocated_stores):
        for _, target in scan(image, base, relocs, base, end):
            if (
                0x400A14 <= target < end
                and not 0x43510E <= target < 0x435187
                and target
                not in (
                    0x4130A8,
                    0x41F680,
                    0x445AE8,
                    0x445D4B,
                    0x44FE5C,
                    0x45E7C2,
                    0x45E7C4,
                    0x461CDC,
                )
            ):
                roots.add(target)
    # Unoptimized Watcom routines pass the stack reservation to __CHK.
    roots.update(watcom_stack_checks(image, base, 0x444550, 0x444550))
    roots.update((0x43285B, 0x432AB6, 0x4338A5, 0x433A62, 0x433B39, 0x433BE0, 0x43FE6F, 0x43FFC5))
    blocks = discover(image, base, end, roots)
    # Resource names before the first routine, the event ID list, and the
    # keyboard translation tables are the only non-switch data gaps.
    audit_switch_tables(
        image, base, 0x444550, blocks, unaligned=True, skip={0x400003, 0x4130A6, 0x43510E}
    )
    return image, entry, le.stack(objects), blocks


def generate(game, out):
    checked_file(dos_file(game, "cd"), "SHENWEN.iso", HASHES)
    generate_flat(
        out, "xys", *analyze(game), HANDLERS, Step32(idtr=IDTR, flat_far=True), executable="MAP.EXE"
    )


def package_assets(game, out):
    out.mkdir(parents=True, exist_ok=True)
    for folder in ("ANI", "cd", "CEL", "DAT", "IMG", "MAPANI", "PCX", "SCE", "WAR", "WAV", "XMI"):
        shutil.copytree(dos_file(game, folder), out / folder, dirs_exist_ok=True)
    for path in game.iterdir():
        if path.name.upper().startswith(("DIALOG.", "LEVEL.", "MAP-", "TITLE.ANI")):
            shutil.copyfile(path, out / path.name)
