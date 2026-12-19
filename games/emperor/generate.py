"""Emperor (SKING.EXE, Watcom DOS/4GW)."""

import shutil

from blocks32 import audit_switch_tables, discover, interrupt_stubs, watcom_stack_checks
from le_parse import LEImage, code_pointers
from step32 import Step32

from common.dos import checked_file
from common.translate32 import generate_flat

TARGET = "EmperorPort"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("emperor_probe",)
HASHES = {"SKING.EXE": "48103d169240f108878f0ff842e3c55c176792e2bfc82e0c8b69055bb81f478a"}
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
# INT 1Ch and Watcom floating-point handlers.
HANDLERS = (0x412735, 0x48FDA4, 0x48FD34)


def package_assets(game, out):
    out.mkdir(parents=True, exist_ok=True)
    for path in game.iterdir():
        name = path.name.upper()
        if not path.is_file():
            continue
        if name.endswith((".PIC", ".FLC")) or name in {
            "CHINESE.IDX", "CHINESE.FNT", "SOUND.BIN", "SOUNDRV.COM", "VECTOR.COM",
        }:
            shutil.copyfile(path, out / name)


def analyze(game):
    le = LEImage(checked_file(game, "SKING.EXE", HASHES))
    image, base, objects, relocs = le.build(BASE)
    entry = le.entry(objects)
    end = base + objects[0]["vsize"]
    roots = set(code_pointers(objects, relocs, image, base))
    roots.update((base, base + 3, entry, *HANDLERS))
    roots.update(watcom_stack_checks(image, base, end, 0x48A9B4))
    roots.update(interrupt_stubs(image, base, 0x48DBB0))
    # Bypassed startup warning, switch arm, Watcom callbacks and math helpers.
    roots.update((0x40587E, 0x4399C5, 0x48C74D, 0x48CB6D, 0x48CB76,
                  0x48F84B, 0x48F97F, 0x48FEFC, 0x48FF38))
    # The Watcom stack failure call exits before three padding bytes.
    # POP EDI / RET consumes the address of the inline powers table.
    blocks = discover(image, base, end, roots, noreturn_calls={0x48A9EC, 0x494C17},
                      loop_tails_until=0x48A380)
    audit_switch_tables(image, base, 0x48A380, blocks, skip={0x405876})
    return image, entry, le.stack(objects), blocks


def vga_byte(insn, mem):
    """Indirect pixel accesses in the drawing, cursor and FLC routines."""
    a = insn.address
    return mem.base and not mem.disp and (
        0x409000 <= a < 0x40C000 or 0x410A00 <= a < 0x411800 or 0x47C400 <= a < 0x47CA90
    )


def generate(game, out):
    generate_flat(out, "emperor", *analyze(game), HANDLERS,
                  Step32(idtr=IDTR, flat_far=True, vga_byte=vga_byte), executable="SKING.EXE")
