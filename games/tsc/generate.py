"""Translate the Watcom DOS/4GW game selected by TSC.BAT."""

import re
from struct import unpack_from
import shutil

from blocks32 import audit_switch_tables, discover, interrupt_stubs
from le_parse import LEImage, code_pointers, relocated_immediates, relocated_stores
from step32 import Step32

from common.dos import checked_file
from common.translate32 import generate_flat

TARGET = "TscPort"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("tsc_probe",)
INTRO = 0x500000
HASHES = {"T-TIME.EXE": "dd3d4865f62bbf237facd5768d3d20544e45ef592ec5cc817639a32a95a56dac",
          "T-TIME.GSV": "11c3f91e5db4e2f0755f5165f455352ee045f30408957bb3a7bba49d9e66353c",
          "T-TIME.ISV": "1cfeb74ac1590e52a6cc10780546996685efafb472a195b7a5cdb34325cd1c7f",
          "INTRO.EXE": "bbf6d9bf877fa4553af4970d2a0f6c624c3e4c4cd04172380eb06e2b925c3d11",
          "MAIN.EXE": "a91ebac08baff916605fd8c9e174134f0590aa6f919b3e4c66c5e0545ecf163c"}
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
# INT 1Ch palette handler and INT 33h mouse callback.
HANDLERS = (0x4274D0, 0x42A1DC)
# Optimized application routines and isolated tails without direct callers.
PROCEDURES = (
    0x4004B8, 0x4006C8, 0x4006FC, 0x400CFC, 0x400D6C, 0x4014E0, 0x40232C, 0x4023C0, 0x402490,
    0x4026B4, 0x402748, 0x4027B4, 0x402834, 0x402950, 0x402A6C, 0x402D94, 0x403BF8, 0x403F74,
    0x4040F0, 0x404320, 0x4050C0, 0x4064BC, 0x40683C, 0x407240, 0x407454, 0x4075A4, 0x407664,
    0x407798, 0x409370, 0x4094B8, 0x4095D8, 0x40965C, 0x4097D8, 0x409D44, 0x409E2C, 0x40A1AC,
    0x40AE70, 0x40AEB4, 0x40AFDC, 0x40B2A4, 0x40B520, 0x40C5EC, 0x40C694, 0x40D020, 0x40D034,
    0x40E3F4, 0x40E4CC, 0x40E868, 0x40EB40, 0x40ED2C, 0x40EFB8, 0x40F1A0, 0x40F798, 0x40F97C,
    0x40FBD0, 0x40FF84, 0x4101C0, 0x4102EC, 0x410C24, 0x4126EC, 0x4128E8, 0x412C90, 0x412CD0,
    0x412CE0, 0x412CF0, 0x412D00, 0x412D10, 0x412D20, 0x412D30, 0x412D60, 0x412D80, 0x412DA0,
    0x413FDC, 0x414310, 0x4145B4, 0x414F8C, 0x415164, 0x415BF4, 0x415E80, 0x4174A8, 0x4174F0,
    0x418FBC, 0x4199B8, 0x419DA4, 0x419F68, 0x41A958, 0x41D280, 0x41D388, 0x41D418, 0x41D488,
    0x41D8A0, 0x41D910, 0x41D920, 0x41D930, 0x41D940, 0x41D950, 0x41D990, 0x41DA10, 0x41DA60,
    0x41DAB0, 0x41DAE0, 0x41DAF0, 0x41DB00, 0x41DB10, 0x41DB20, 0x41DB50, 0x41DB60, 0x41DB70,
    0x41DB80, 0x41DBA0, 0x41DBF0, 0x41DC00, 0x41DC10, 0x41DC20, 0x41DC30, 0x41DC40, 0x41DC50,
    0x4211C8, 0x422340, 0x422348, 0x4223B4, 0x4223C0, 0x422538, 0x42269C, 0x4226E8, 0x42291C,
    0x4232AC, 0x423C64, 0x423D70, 0x423F67, 0x424188, 0x42422C, 0x42423C, 0x4242C8, 0x4242E8,
    0x424734, 0x424DC4, 0x424EF0, 0x424F08, 0x4255A8, 0x4255C8, 0x4255D8, 0x42565C, 0x425694,
    0x4256E4, 0x4258CC, 0x425904, 0x425CBC, 0x425D30, 0x426094, 0x42643C, 0x426514, 0x426524,
    0x426550, 0x426720, 0x4267B8, 0x4267D0, 0x426954, 0x426CDC, 0x426F74, 0x426F84, 0x427234,
    0x427248, 0x427260,
)


def package_assets(game, out):
    out.mkdir(parents=True, exist_ok=True)
    # Never stage the user's slot index without its corresponding saves.
    if not (out / "SAVE.LOG").exists():
        (out / "SAVE.LOG").write_bytes(b"****/** $**********\0" * 5)
    for src in game.iterdir():
        name = src.name.upper()
        if src.is_file() and (
            src.suffix.upper() in {".DAT", ".FNT", ".MRK", ".PAK", ".PAL", ".RAW", ".TAB", ".TPM", ".WAV"}
            or name in {"MUSDRV.386", "SCORP.INI", "VDL32.DRV", "MAPS.0", "NODES.0", "DESIGNS.0", "PLAYER.0"}
            or re.fullmatch(r"(TEXT|EXPRNS)\d+", name)
        ):
            shutil.copyfile(src, out / src.name)


def main_image(game):
    le = LEImage(checked_file(game, "MAIN.EXE", HASHES))
    image, base, objects, relocs = le.build(BASE)
    entry = le.entry(objects)
    end = base + objects[0]["vsize"]
    roots = set(code_pointers(objects, relocs, image, base))
    roots.update((base, entry, *HANDLERS, *PROCEDURES))
    roots.update(interrupt_stubs(image, base, 0x42F01C))
    roots.update(t for _, t in relocated_stores(image, base, relocs, base, end) if base <= t < end)
    # Stop before the real-mode register buffer embedded in the driver wrappers.
    roots.update(t for _, t in relocated_immediates(image, base, relocs, base, 0x42AFFC)
                 if base <= t < end)
    # Watcom stream callbacks, floating-point context helpers and formatting.
    roots.update((0x42CC2D, 0x42D25B, 0x42E3C3, 0x42E3C8, 0x4306A4, 0x4307C9))
    limit = 0x42748E
    # CALL pushes the powers-of-ten table address. POP EDI / RET at
    # 434D00h consumes the address and returns to the outer caller.
    blocks = discover(image, base, end, roots, loop_tails_until=limit, noreturn_calls=(0x434C4B,))
    # Watcom aligns some procedures to 16 bytes with NOPs followed by zeros.
    padding = []
    last = base
    for start, block in blocks.items():
        if start >= limit:
            break
        if start > last and re.fullmatch(rb"(?:\x90|\x8b\xc0|\x8d\x40\0|\0)+",
                                         image[last - base:start - base]):
            padding.append(last)
        last = max(last, block[-1].end_address)
    audit_switch_tables(image, base, limit, blocks, skip=padding)
    return image, entry, le.stack(objects), blocks


def analyze(game):
    main, entry, stack, blocks = main_image(game)
    le = LEImage(checked_file(game, "INTRO.EXE", HASHES))
    image, base, objects, relocs = le.build(INTRO)
    end = base + objects[0]["vsize"]
    start = le.entry(objects)
    roots = set(code_pointers(objects, relocs, image, base))
    roots.update((base, start, 0x501930, 0x5068AE))
    roots.update(interrupt_stubs(image, base, 0x507B82))
    roots.update(t for _, t in relocated_stores(image, base, relocs, base, end) if base <= t < end)
    roots.update(t for _, t in relocated_immediates(image, base, relocs, base, start) if base <= t < end)
    code = discover(image, base, end, roots, loop_tails_until=0x505500)
    blocks.update(code)
    return main + bytes(INTRO - BASE - len(main)) + image, entry, stack, blocks, start, le.stack(objects)


def block_key(a):
    return f"{'intro' if a >= INTRO else 'tsc'} {a:08x}"


def publisher(game, out):
    # T-TIME uses a blank 640x480 PCX and a directory of 32 sprites.
    # Each ISV record points past its scanline descriptors to 8-bit pixels.
    checked_file(game, "T-TIME.EXE", HASHES)
    background = checked_file(game, "T-TIME.GSV", HASHES)
    sprites = checked_file(game, "T-TIME.ISV", HASHES)
    with (out / "publisher.h").open("w", encoding="ascii") as f:
        def emit(name, data):
            print(f"static const uint8_t {name}[] = {{", file=f)
            for i in range(0, len(data), 32):
                print(",".join(map(str, data[i:i+32])) + ",", file=f)
            print("};", file=f)

        emit("publisher_palette", background[-768:])
        for i in range(32):
            start, skip, size, w, h = unpack_from("<I4H", sprites, i * 12)
            if (w, h) != ((78, 73) if i < 30 else (197, 29 if i == 30 else 16)):
                raise ValueError("Unexpected publisher sprite")
            if w * h != size or start + skip + size > len(sprites):
                raise ValueError("Invalid ISV sprite size")
            emit(f"sprite_{i}", sprites[start + skip:start + skip + size])
        print("static const uint8_t *const sprites[] = {", file=f)
        print(", ".join(f"sprite_{i}" for i in range(32)) + "};", file=f)


def generate(game, out):
    publisher(game, out)
    image, entry, stack, blocks, start, top = analyze(game)
    generate_flat(out, "tsc", image, entry, stack, blocks, (*HANDLERS, start, 0x501930),
                  Step32(idtr=IDTR, flat_far=True), executable="MAIN.EXE and INTRO.EXE")
    (out / "blocks.txt").write_text("".join(block_key(a) + "\n" for a in blocks), encoding="ascii")
    with (out / "machine.h").open("a") as h:
        print(f"#define INTRO_ENTRY {start:#x}u\n#define INTRO_STACK {top:#x}u", file=h)
