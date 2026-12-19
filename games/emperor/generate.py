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
# Keep the compiler's isolated loop back edges in the inventory.
TAILS = (
    0x400570, 0x400853, 0x4016C0, 0x401748, 0x4023CD, 0x40370D, 0x40E910, 0x41F3AB,
    0x42B911, 0x42CB11, 0x42D52F, 0x42D706, 0x436981, 0x436FA5, 0x4370A2, 0x4376B6,
    0x437999, 0x437B03, 0x437F34, 0x437FD2, 0x438260, 0x439984, 0x43B295, 0x43B297,
    0x43C4FF, 0x43F1C7, 0x441FA7, 0x441FB9, 0x442868, 0x4440E0, 0x4448A1, 0x444F0F,
    0x44563A, 0x446EC7, 0x4479D9, 0x44E2B6, 0x44E2F0, 0x44FCAD, 0x458712, 0x46DED4,
    0x47C1E8, 0x47DB58, 0x487E88, 0x488800, 0x488824,
)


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
    roots.update((base, base + 3, entry, *HANDLERS, *TAILS))
    roots.update(watcom_stack_checks(image, base, end, 0x48A9B4))
    roots.update(interrupt_stubs(image, base, 0x48DBB0))
    # Bypassed startup warning, switch arm, Watcom callbacks and math helpers.
    roots.update((0x40587E, 0x4399C5, 0x48C74D, 0x48CB6D, 0x48CB76,
                  0x48F84B, 0x48F97F, 0x48FEFC, 0x48FF38))
    # The Watcom stack failure call exits before three padding bytes.
    # POP EDI / RET consumes the address of the inline powers table.
    blocks = discover(image, base, end, roots, noreturn_calls={0x48A9EC, 0x494C17})
    audit_switch_tables(image, base, 0x48A380, blocks, skip={0x405876})
    return image, entry, le.stack(objects), blocks


class EmperorStep(Step32):
    """Route planar drawing and FLC pixel accesses through VGA."""

    video = False

    def lift_instruction(self, insn):
        a = insn.address
        self.video = (0x409000 <= a < 0x40C000 or 0x410A00 <= a < 0x411800
                      or 0x47C400 <= a < 0x47CA90)
        return super().lift_instruction(insn)

    def _fmt_mem_read(self, mem, size):
        if self.video and size == 1 and mem.base and not mem.disp:
            return f"screen_read({self._fmt_mem_addr(mem)})"
        return super()._fmt_mem_read(mem, size)

    def _fmt_mem_write(self, mem, size, value):
        if self.video and size == 1 and mem.base and not mem.disp:
            return f"screen_write({self._fmt_mem_addr(mem)}, {value})"
        return super()._fmt_mem_write(mem, size, value)


def generate(game, out):
    generate_flat(out, "emperor", *analyze(game), HANDLERS,
                  EmperorStep(idtr=IDTR, flat_far=True), executable="SKING.EXE")
