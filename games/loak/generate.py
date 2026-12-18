"""Lords of Ancient Kingdom, DOS/4GW release 1.2b."""

import shutil

from blocks32 import audit_switch_tables, discover, interrupt_stubs, watcom_frames
from le_parse import LEImage, code_pointers, relocated_immediates, relocated_stores
from step32 import Step32

from common.dos import checked_file, dos_file
from common.translate32 import generate_flat

TARGET = "LoakPort"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("loak_probe",)
HASHES = {
    "LOAK.EXE": "44dad2c2a945becf9966fb2366bb7809edc3bfb33fa2a3ec969e5d35496839d8",
    "LOAK_1.iso": "6e1506e08a3801a7bbed1cffd13fd0810b15f12b0985fc9970a9cc26ac0c6dd9",
    "LOAK_2.iso": "5aed9782883f5fb4764fd8420054c905b85f6408b764f2f4983689b53381d329",
}
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
GAME_END = 0x482D6C  # First Watcom library routine.
HANDLERS = (
    0x49D7B0, 0x49D813, 0x49D88A, 0x49D924, 0x49D98A, 0x49DA00, 0x49DA77, 0x49DB5F,
    0x4BE851, 0x4D6332, 0x4D63C7, 0x4D72BC, 0x4D732C, 0x50F041, 0x50F0B3, 0x50F1C3,
    0x50F40C, 0x50F530,
)
# Tails after unconditional branches in the unoptimized game code.
TAILS = (
    0x405CC6, 0x40A702, 0x40A720, 0x422ADE, 0x434C1A, 0x434C35, 0x4386E0, 0x43B030,
    0x44AF35, 0x45067F, 0x45BD4E, 0x464E38, 0x4653CD, 0x4653EB, 0x4706B3, 0x473924,
    0x473938, 0x473960, 0x47786E, 0x4778C6, 0x47D2DC, 0x47D334, 0x47DC12, 0x47DC46,
    0x4805BA,
)
# Compact byte/word indices before the first pointer.
TABLE_STARTS = {
    0x44BD2D: 0x44BD46, 0x46176B: 0x461787, 0x468B09: 0x468B55, 0x46918B: 0x4691C9,
}
# Mode tables, strings, range ends and the Miles real-mode thunk template
# (unpatched 9999:9999 selectors and 16-bit RETF).
NON_CALLBACKS = {
    0x484270, 0x48E264, 0x49D7AE, 0x49DC0E, 0x4BEC4B, 0x4CE0E4,
    0x4D12A0, 0x4D12C0, 0x4D6F06, 0x4D6F08, 0x4F8388, 0x508310,
}


def package_assets(game, out):
    files = ["OCIV.CFG", "OCIV.BIN", "OCIV.PRG", "OCIV.CEL", "OCIV1.MAP", "OCIV.PAL",
             "LOAK.001", "LOAK.RKS", *(f"LOAKUP.{n:03}" for n in range(16))]
    disc = [f"LOAK_{n}.{ext}" for n in (1, 2) for ext in ("cue", "iso")]
    disc.extend(f"Track{n:02}.ogg" for n in range(2, 17))
    disc.extend(f"Track {n:02}.ogg" for n in range(2, 24) if n != 11)
    for folder, names in (("", files), ("CD", disc)):
        dest = out / folder
        dest.mkdir(parents=True, exist_ok=True)
        for name in names:
            shutil.copyfile(dos_file(game / folder, name), dest / name)
    (out / "SAVE").mkdir(exist_ok=True)


def analyze(game):
    le = LEImage(checked_file(game, "LOAK.EXE", HASHES))
    image, base, objects, relocs = le.build(BASE)
    end = base + objects[0]["vsize"]
    entry = le.entry(objects)
    roots = set(code_pointers(objects, relocs, image, base))
    # Miles instrument parameter descriptors (six bytes per field) point
    # to strings, including "Partial #1" and "Partial #2" WAVE entries.
    roots.difference_update({0x4CD95C, 0x4CDA1C})
    roots.update((base, base + 3, entry, *HANDLERS, *TAILS))
    roots.update(watcom_frames(image, base, GAME_END))
    roots.update(interrupt_stubs(image, base, 0x49D0A0, stride=4))
    roots.update(interrupt_stubs(image, base, 0x50EC00))
    stores = relocated_stores(image, base, relocs, base, end)
    roots.update(target for _, target in stores if GAME_END <= target < end)
    # PUSH imm32 and MOV r32,imm32 pass callbacks to MGL, Miles and Smacker.
    args = relocated_immediates(image, base, relocs, base, end)
    roots.update(target for _, target in args if GAME_END <= target < end and target not in NON_CALLBACKS)
    blocks = discover(image, base, end, roots)
    audit_switch_tables(image, base, GAME_END, blocks, table_starts=TABLE_STARTS, unaligned=True)
    return image, entry, le.stack(objects), blocks


def generate(game, out):
    for n in (1, 2):
        checked_file(game / "CD", f"LOAK_{n}.iso", HASHES)
    generate_flat(out, "loak", *analyze(game), HANDLERS, Step32(idtr=IDTR, flat_far=True))
