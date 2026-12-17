"""Super (U&J 1.70, DOS/4GW)."""

import re
import shutil

from blocks32 import discover
from le_parse import LEImage, code_pointers
from step32 import Step32

from common.dos import checked_file, dos_file

TARGET = "SuperPort"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("super_probe",)
HASHES = {
    "Track01.iso": "725c50a47ce7f7a8b4e7cade03a8527159117e13b64573170f981fa4316045bd",
    "SUPER.EXE": "8ee1b156c5cf76fd842f8d9aa52a4900e08734c28eba73f515e21864d36d72ee",
}
BASE = 0x400000
HANDLERS = (0x431977, 0x4328CA, 0x4376F3)
CALLBACKS = (0x45C3FA, 0x45D2A0, 0x45CAFA, 0x45CB23, 0x45D42A, 0x45D47E, 0x4635B6)
# Each abandoned branch or epilogue follows an unconditional jump. Require
# that jump to retain its target, and reject any new incoming edge or fixup.
SKIPPED = {
    0x405192: 0x404E25,
    0x407545: 0x407516,
    0x407575: 0x407516,
    0x4098CF: 0x4098D9,
    0x41610F: 0x4160AE,
    0x443A8B: 0x443A1C,
    0x445A50: 0x445A5D,
    0x44D05C: 0x44CFE1,
    0x44E5DF: 0x44E567,
    0x4521B5: 0x45217E,
    0x4521C9: 0x45217E,
    0x45BA11: 0x45BA04,
    0x45BDC6: 0x45BDB9,
}
DEAD = set(SKIPPED)
DEAD_BLOCKS = {f"super {a:08x}" for a in DEAD}


def package_assets(game, out):
    """Stage resources for an independent play directory with empty slots."""
    files = (
        "ANI.BIN",
        "CD.CFG",
        "EMAN.CEL",
        "EMAN.IND",
        "FIRST.VMC",
        "GROUND.CEL",
        "HEAD.CEL",
        "ICON.CEL",
        "INST.CEL",
        "LARGE.CEL",
        "MAIN.CEL",
        "MAP.PAL",
        "MENU.CEL",
        "MIDI.BIN",
        "PMAN.CEL",
        "PMAN.IND",
        "SHOP.BIN",
        "SNDCARD.CFG",
        "SOUND.BIN",
        "SPELL.CEL",
        "SPHELP.BIN",
        "STAGE.BIN",
        "STORY.BIN",
        "STORY.CEL",
        "SUPER.CFG",
        "TREE.CEL",
        "UPLEVEL.BIN",
    )
    drivers = ("MIDPAK.AD", "MIDPAK.ADV", "MIDPAK.COM", "SOUNDRV.COM", "VECTOR.COM")
    disc = ("SUPER.cue", "Track01.iso", *(f"Track{n:02}.ogg" for n in range(2, 25)))
    for folder, names in (("", files), ("DRV", drivers), ("CD", disc)):
        source = dos_file(game, folder)
        dest = out / folder
        dest.mkdir(parents=True, exist_ok=True)
        for name in names:
            shutil.copyfile(dos_file(source, name.upper()), dest / name)
    (out / "FILE.IND").write_bytes(bytes(150))


def analyze(game):
    le = LEImage(checked_file(game, "SUPER.EXE", HASHES))
    image, base, objects, relocs = le.build(BASE)
    entry = le.entry(objects)
    roots = set(code_pointers(objects, relocs, image, base))
    roots.update([entry, *HANDLERS, *CALLBACKS])
    # Unoptimised game procedures include switch owners with no direct callers.
    frames = rb"(?<![\x50-\x57])[\x51-\x53\x56\x57]*\x55\x89\xe5\x81\xec"
    roots.update(base + m.start() for m in re.finditer(frames, image[:0x5AE18]))
    # Assembly routines between the game and the Watcom runtime.
    roots.update(
        (
            0x45AE99,
            0x45B615,
            0x45B7CA,
            0x45B823,
            0x45B899,
            0x45B8BF,
            0x45BBBD,
            0x45BC01,
            0x45BC42,
            0x45BCA1,
            0x45BDCE,
        )
    )
    # INT 3 guard, alignment entry, remaining DIGPAK and MIDPAK wrappers.
    roots.update(
        (
            BASE,
            BASE + 3,
            0x45B83A,
            0x45B856,
            0x45B862,
            0x45B875,
            0x45B881,
            0x45B8ED,
            0x45B8F9,
            0x45B90E,
            0x45B923,
            0x45BBC9,
            0x45BBDF,
            0x45BC53,
            0x45BC69,
            0x45BC75,
            0x45BCB6,
            0x45BCD0,
            0x45BCE6,
            0x45BCFC,
            0x45BD08,
            0x45BD1D,
            0x45BDFC,
        )
    )
    # Watcom int386x pushes one of these 256 INT n / RET stub addresses.
    roots.update(range(0x460224, 0x460524, 3))
    blocks = discover(image, base, base + objects[0]["vsize"], roots | DEAD)
    incoming = roots | {r["target"] for r in relocs}
    for block in blocks.values():
        i = block[-1]
        if i.is_call or i.is_jump:
            incoming.add(i.get_branch_target())
        if not (i.is_uncond_jump or i.is_ret or i.mnemonic == "iretd"):
            incoming.add(i.end_address)
    jumps = {
        b[-1].end_address: b[-1].get_branch_target()
        for b in blocks.values()
        if b[-1].is_uncond_jump
    }
    for a, target in SKIPPED.items():
        if jumps.get(a) != target or any(
            a <= v < blocks[a][-1].end_address for v in incoming if v is not None
        ):
            raise ValueError(f"Unexpected control flow at excluded block {a:08x}")
    # Audit the game and driver code up to the Watcom library. Remaining
    # nonzero bytes are inline jump tables (possibly with alignment) or the
    # real-mode driver scratch area. Every table target must dispatch.
    covered = bytearray(0x45BE10 - BASE)
    for a, block in blocks.items():
        if a < 0x45BE10:
            n = block[-1].end_address - a
            covered[a - BASE : a - BASE + n] = b"\1" * n
    for gap in re.finditer(b"\0+", covered):
        a, b = gap.span()
        if not any(image[a:b]) or BASE + a == 0x45BA19:
            continue
        table = (a + 3) & ~3
        if (
            image[a:table] not in (b"", b"\x90", b"\x8b\xc0", b"\x8d\x40\0")
            or table >= b
            or b % 4
        ):
            raise ValueError(f"Unclassified gap {BASE + a:08x}")
        for pos in range(table, b, 4):
            if int.from_bytes(image[pos : pos + 4], "little") not in blocks:
                raise ValueError(f"Unknown table target at {BASE + pos:08x}")
    return image, entry, le.stack(objects), blocks


def generate(game, out):
    image, entry, stack, blocks = analyze(game)
    print(
        f"SUPER.EXE: {len(blocks)} blocks, {sum(map(len, blocks.values()))} instructions",
        flush=True,
    )
    (out / "blocks.txt").write_text(
        "".join(f"super {a:08x}\n" for a in blocks), encoding="ascii"
    )
    pages = {}
    for n, (a, block) in enumerate(blocks.items()):
        pages.setdefault(a >> 12, []).append((n, a, block))
    lifter = Step32()
    with (out / "machine.h").open("w") as h:
        print(
            f"#define BLOCK_COUNT {len(blocks)}\n#define ENTRY {entry:#x}u\n#define STACK {stack:#x}u",
            file=h,
        )
        for p in pages:
            print(f"uint32_t page_{p:x}(uint32_t);", file=h)
    for chunk in sorted({p >> 2 for p in pages}):
        with (out / f"code_{chunk:x}.c").open("w") as f:
            print('#define RECOMP_GENERATED_CODE\n#include "step.h"', file=f)
            for p, group in pages.items():
                if p >> 2 != chunk:
                    continue
                print(
                    f"uint32_t page_{p:x}(uint32_t pc) {{ uint32_t next;\nswitch (pc) {{",
                    file=f,
                )
                for n, a, block in group:
                    print(f"case {a:#x}: {{ HIT({n});", file=f)
                    print(*lifter.lift(block), sep="\n", file=f)
                    print("}", file=f)
                print("default: return missing_pc(pc);\n}}", file=f)
    with (out / "image.c").open("w") as f:
        print('#include "step.h"\nconst uint8_t program[] = {', file=f)
        for i in range(0, len(image), 32):
            print(",".join(map(str, image[i : i + 32])) + ",", file=f)
        print("};\nconst uint32_t program_size = sizeof program;", file=f)
        print("uint32_t step(uint32_t pc) {\nswitch (pc >> 12) {", file=f)
        for p in pages:
            print(f"case {p:#x}: return page_{p:x}(pc);", file=f)
        print("default: return missing_pc(pc);\n}}", file=f)
        for a in sorted([entry, *HANDLERS]):
            print(f"static void start_{a:x}(void) {{ run_guest({a:#x}u); }}", file=f)
        print("const recomp_dispatch_entry_t recomp_dispatch_table[] = {", file=f)
        for a in sorted([entry, *HANDLERS]):
            print(f"{{ {a:#x}, start_{a:x} }},", file=f)
        print(
            "};\nconst uint32_t recomp_dispatch_count = sizeof recomp_dispatch_table / sizeof *recomp_dispatch_table;",
            file=f,
        )
