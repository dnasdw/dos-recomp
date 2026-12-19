"""Dragon Sango, Watcom C++ / DOS/4GW."""
import shutil

from blocks32 import discover, interrupt_stubs, watcom_stack_checks
from le_parse import LEImage, code_pointers, relocated_callbacks, watcom_destructors
from step32 import Step32

from common.dos import checked_file, dos_file
from common.translate32 import generate_flat

TARGET = "DtkPort"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("dtk_probe",)
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
HASHES = {
    "SANGOW.XXX": "cbe6f4571a6343f87bf060efeddeb7a877a824558504be7c3b275e04953e08df",
    "SANBEGIN.XXX": "987c9870e73047d4cff11ee2b425b684c90d9e02f14a5b73b9f6ce20cefab675",
    "SANEND.XXX": "379e7320d431a468fea159d1d8e8e4f369b108f7bc5d79890f63d183cf099502",
}
# Separate linear ranges for SANMAIN's children. Offsets identify __CHK,
# int386, destructor records and the start of the linked Miles library.
MODULES = (
    ("SANGOW.XXX", 0x400000, 0x94AAC, 0x99996, {0x10: 1, 0x7A90: 32, 0x96954: 3}, 0x3633B),
    ("SANBEGIN.XXX", 0x500000, 0x33AC8, 0x38FE4, {0x35B44: 3}, 0x171B),
    ("SANEND.XXX", 0x600000, 0x3387C, 0x38D94, {0x358F4: 3}, 0x162B),
)


def load(game, name, base, check, stubs, tables, ail):
    le = LEImage(checked_file(game, name, HASHES))
    image, base, objects, relocs = le.build(base)
    end = base + objects[0]["vsize"]
    entry = le.entry(objects)
    roots = set(code_pointers(objects, relocs, image, base))
    roots.update((base, entry))
    roots.update(watcom_stack_checks(image, base, base + check, base + check))
    roots.update(interrupt_stubs(image, base, base + stubs))
    lists = [(base + offset, count) for offset, count in tables.items()]
    roots.difference_update(table for table, _ in lists)
    roots.update(watcom_destructors(image, base, relocs, end, lists))
    # Skip the four zero-prefixed object descriptors, the Miles controller
    # list and the unpatched real-mode driver template.
    for target in relocated_callbacks(image, base, relocs, base, end):
        off = target - base
        if off < check and image[off] and off - ail not in (0x4EDD, 0xDAD9):
            roots.add(target)
    # Watcom stream callbacks, error handlers and floating-point helpers.
    callbacks = {
        "SANGOW.XXX": (0x94BD0, 0x968B4, 0x971DA, 0x98315, 0x9831E),
        "SANBEGIN.XXX": (0x34C7F, 0x34ECD, 0x34EF7, 0x35AA4, 0x35F47, 0x39557, 0x39560),
        "SANEND.XXX": (0x34A2F, 0x34C7D, 0x34CA7, 0x35854, 0x35CF7, 0x39307, 0x39310),
    }
    roots.update(base + off for off in callbacks[name])
    blocks = discover(image, base, end, roots)
    return image, entry, le.stack(objects), blocks


def analyze(game):
    program = bytearray()
    blocks = {}
    starts = []
    for spec in MODULES:
        image, entry, stack, code = load(game, *spec)
        program.extend(bytes(spec[1] - BASE - len(program)))
        program.extend(image)
        blocks.update(code)
        starts.append((entry, stack))
    return program, starts, blocks


def block_key(address):
    name = MODULES[(address - BASE) >> 20][0]
    return f"{name[:-4].lower()} {address:08x}"


def generate(game, out):
    program, starts, blocks = analyze(game)
    generate_flat(out, "dtk", program, *starts[0], blocks, [e for e, _ in starts[1:]],
                  Step32(idtr=IDTR, flat_far=True), executable="Dragon Sango")
    # Keep a separate coverage inventory for each child in dispatch order.
    (out / "blocks.txt").write_text(
        "".join(block_key(a) + "\n" for a in blocks), encoding="ascii"
    )
    with (out / "machine.h").open("a") as h:
        for (name, *_), (entry, stack) in zip(MODULES, starts):
            print(f"#define {name[:-4]}_ENTRY {entry:#x}u\n#define {name[:-4]}_STACK {stack:#x}u", file=h)


def package_assets(game, out):
    out.mkdir(parents=True, exist_ok=True)
    for name in ("DATA", "FRAME", "MAP", "PEO", "SOUND"):
        shutil.copytree(dos_file(game, name), out / name, dirs_exist_ok=True)
    for path in game.iterdir():
        if path.suffix.upper() in (".RAW", ".PAT", ".LEN", ".NDX", ".CEL", ".DAT", ".FLI"):
            shutil.copyfile(path, out / path.name.upper())
