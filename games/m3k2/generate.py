"""Relocate and compile the DOS/4GW program from either release."""

import shutil

from blocks32 import (
    audit_switch_tables, discover, interrupt_stubs, watcom_frames, watcom_stack_checks,
)
from le_parse import LEImage, code_pointers, relocated_stores
from step32 import Step32

from common.dos import checked_file, dos_file
from common.translate32 import generate_flat

TARGET = "M3k2Port"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("m3k2_probe",)
HASHES = {
    "MK2.EXE": "a0338f10e0d4c412f036160cbf61527e357764ba09857d71a4a386af447d54fb",
    "M3K2.EXE": "85978ce2259ed90e381e5f2d2b2f57ecdcbce6ec1f2c124a4ef48159e9d2e7f2",
}
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
# PIT, palette callbacks, INT 33h mouse callback.
HANDLERS = {
    "MK2.EXE": (0x458F50, 0x45C1FC, 0x45C30B, 0x45D41E),
    "M3K2.EXE": (0x4564F4, 0x451BBB, 0x451CCA, 0x453686),
}


def executable(game):
    return "M3K2.EXE" if dos_file(game, "M3K2.EXE").is_file() else "MK2.EXE"


def package_assets(game, out):
    extensions = {
        ".DAT", ".DRV", ".FNT", ".IND", ".ISV", ".MAP", ".MRK", ".MSG",
        ".NCC", ".PAK", ".PAT", ".PIC", ".RAW",
    }
    out.mkdir(parents=True, exist_ok=True)
    for src in game.iterdir():
        if src.name.upper() == "PPM" and src.is_dir():
            (out / "PPM").mkdir(exist_ok=True)
            for movie in src.iterdir():
                if movie.suffix.upper() in (".PPM", ".PAL"):
                    shutil.copyfile(movie, out / "PPM" / movie.name)
        elif src.suffix.upper() in extensions or src.name.upper() in ("SETUP.INI", "WIN95.INI"):
            shutil.copyfile(src, out / src.name)


def analyze(game):
    name = executable(game)
    le = LEImage(checked_file(game, name, HASHES))
    image, base, objects, relocs = le.build(BASE)
    entry = le.entry(objects)
    end = base + objects[0]["vsize"]
    roots = set(code_pointers(objects, relocs, image, base))
    roots.update((base, base + 3, entry, *HANDLERS[name]))
    roots.update(t for _, t in relocated_stores(image, base, relocs, base, end) if base <= t < end)
    if name == "MK2.EXE":
        limit, offsets = 0x4578FA, 0x41830A
        checker, interrupts = 0x462B7A, 0x4642D6
        # Map drawing, compiler tails, MOD player and Watcom callbacks.
        roots.update((
            0x41825D, 0x43779E, 0x4377BF, 0x45801F, 0x45815D, 0x458168,
            0x459D75, 0x4621A1, 0x462D48,
        ))
    else:
        limit, offsets = 0x44C69C, 0x414DAA
        checker, interrupts = 0x455DB6, 0x458176
        # Optimized procedures without Watcom frames, timer and CRT callbacks.
        roots.update((
            0x409942, 0x409FE5, 0x40A49C, 0x40ADC8, 0x40AE15, 0x40B45C,
            0x40B5C9, 0x41453D, 0x414629, 0x414CFD, 0x430507, 0x442050,
            0x4524BA, 0x45438D, 0x455EAC, 0x459415,
        ))
    roots.update(watcom_frames(image, base, limit))
    roots.update(watcom_stack_checks(image, base, end, checker))
    roots.update(interrupt_stubs(image, base, interrupts))
    blocks = discover(image, base, end, roots)
    # The map renderer keeps two arrays of four offsets inline.
    audit_switch_tables(image, base, limit, blocks, skip=(offsets,))
    return image, entry, le.stack(objects), blocks


def generate(game, out):
    name = executable(game)
    generate_flat(
        out, "m3k2", *analyze(game), HANDLERS[name],
        Step32(idtr=IDTR, flat_far=True), executable=name,
    )
    # The builder updates changed files in place. Clear the longer 1.02
    # image's trailing C chunks when switching to 1.07 in the same tree.
    if name == "M3K2.EXE":
        for chunk in (0x117, 0x118, 0x119):
            (out / f"code_{chunk:x}.c").write_text("/* No pages in 1.07. */\n", encoding="ascii")
    (out / "revision.h").write_text(f'#define GAME_EXE "{name}"\n', encoding="ascii")
