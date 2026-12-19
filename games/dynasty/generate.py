"""Magic Dynasty, Chinese version 1.0 (Watcom C++ / DOS/4GW)."""

import shutil

from blocks32 import audit_switch_tables, discover, interrupt_stubs, watcom_frames, watcom_stack_checks
from le_parse import LEImage, code_pointers, watcom_destructors
from step32 import Step32

from common.dos import checked_file, dos_file
from common.translate32 import generate_flat

TARGET = "DynastyPort"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("dynasty_probe",)
HASHES = {"GAME.EXE": "c2556841ed1f64c1b7cfd957927ea43049144284d654e5dc5beddad399a3f571"}
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
GAME_END = 0x439959
# Mouse, keyboard, timer, Sound Blaster and Watcom floating-point handlers.
HANDLERS = (0x42AC82, 0x436060, 0x43F2BA, 0x4426D6, 0x44A90C, 0x44A97C)
# Sparse switches, tails after jumps and Watcom library callbacks.
EXTRA = (
    0x4088AE, 0x4224A9, 0x437439, 0x437472, 0x437484,
    0x444AB8, 0x445E49, 0x448FD7, 0x4492C9, 0x4492CE, 0x44AAD4, 0x44AB10,
)


def package_assets(game, out):
    out.mkdir(parents=True, exist_ok=True)
    for name in ("DYNASTY.CFG", "CONFIG.SYS"):
        shutil.copyfile(dos_file(game, name), out / name)
    for name in ("FLI", "FNT", "FST", "MAP", "MUSIC", "WAV"):
        shutil.copytree(dos_file(game, name), out / name, dirs_exist_ok=True)


def analyze(game):
    le = LEImage(checked_file(game, "GAME.EXE", HASHES))
    image, base, objects, relocs = le.build(BASE)
    entry = le.entry(objects)
    end = base + objects[0]["vsize"]
    roots = set(code_pointers(objects, relocs, image, base))
    # In this image each tag-3 list is immediately followed by code.
    lists = ((0x4442E4, 3), (0x444758, 3))
    roots.update(watcom_destructors(image, base, relocs, end, lists))
    for table, count in lists:
        roots.remove(table)
        roots.add(table + 4 + 8 * count)
    roots.update((base, base + 3, entry, *HANDLERS, *EXTRA))
    roots.update(watcom_stack_checks(image, base, end, 0x4441F8))
    roots.update(watcom_frames(image, base, 0x4441F8))
    roots.update(interrupt_stubs(image, base, 0x448280))
    blocks = discover(image, base, end, roots)
    # Two compact switch key arrays. Other gaps contain exception records,
    # three alignment NOPs and a word lookup table respectively.
    tables = {0x410CEB: 0x410D08, 0x4315FA: 0x431616}
    audit_switch_tables(image, base, GAME_END, blocks, table_starts=tables,
                        skip={0x421580, 0x4229BB, 0x438C14})
    return image, entry, le.stack(objects), blocks


def generate(game, out):
    generate_flat(out, "dynasty", *analyze(game), HANDLERS,
                  Step32(idtr=IDTR, flat_far=True), executable="GAME.EXE")
