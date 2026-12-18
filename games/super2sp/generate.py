"""Super 2 Gaiden: Northern Envoy, Taiwanese DOS/4GW release 1.3."""

import shutil

from blocks32 import audit_switch_tables, discover, interrupt_stubs, watcom_frames
from le_parse import LEImage, code_pointers, relocated_stores
from step32 import Step32

from common.dos import checked_file, dos_file
from common.translate32 import generate_flat

TARGET = "Super2SPPort"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("super2sp_probe",)
HASHES = {
    "SUPERSP.EXE": "6732ada35fbf413b466ec1844103b43ba36aa0bcd58dff18a0489bd7132ac197",
    "SUPERSP_1.iso": "d459770687ae740ed29dd25c20b2eb606ed9112d02cf9de3beabc0c98c0d22d1",
    "SUPERSP_2.iso": "3ecefc6fc9a010a418adde5b3dffe06d468f7193625af6c90eb7b01dec780789",
}
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
GAME_END = 0x477B96  # Last Watcom procedure before the library code.
# The two compact switch indices precede their unaligned target vectors.
TABLE_STARTS = {0x44704F: 0x447071, 0x45BF53: 0x45BF6D}
HANDLERS = (
    0x48EE04, 0x48EE67, 0x48EEDE, 0x48EF78, 0x48EFDE, 0x48F054,
    0x48F0CB, 0x48F1B3, 0x4A143E, 0x4AD278, 0x4AD30D, 0x4ADDF8,
    0x4ADE68, 0x4CED49, 0x4CED56, 0x4CF540, 0x4CF664,
)
# Watcom tails after jumps, two sparse switch destinations and sound wrappers.
TAILS = (
    0x405A8E, 0x40A733, 0x40A751, 0x40D506, 0x4217B6, 0x42C7A9,
    0x432F64, 0x432F7F, 0x436A7F, 0x447E33, 0x456971, 0x45F513,
    0x45FA59, 0x45FA6D, 0x46274A, 0x4627B1, 0x46281A, 0x46288C,
    0x462E96, 0x462EEE, 0x4697EC, 0x46A15B, 0x46CE44, 0x46CE58,
    0x474565, 0x4745BD, 0x474DFF, 0x474E33, 0x476B15, 0x477B98,
    0x477C6C,
)
# MGL, Miles and Watcom callbacks passed in registers or pushed as immediates.
CALLBACKS = (
    0x478355, 0x4783A0, 0x4784B0, 0x478688, 0x478A7C, 0x478CB8,
    0x478DDF, 0x478E08, 0x47EB30, 0x47EB64, 0x480100, 0x480290,
    0x4802E4, 0x482340, 0x48C180, 0x48C378, 0x48C440, 0x48C460,
    0x48C470, 0x48C480, 0x48C490, 0x48ECA8, 0x48FFD3, 0x48FFD8,
    0x49E870, 0x49E940, 0x4A1032, 0x4A1FB0, 0x4A2C40, 0x4A2D30,
    0x4A4410, 0x4A4B90, 0x4A4EE0, 0x4A5060, 0x4A5370, 0x4A53A0,
    0x4A7210, 0x4A8E70, 0x4A9110, 0x4A9530, 0x4A98D0, 0x4AA7E0,
    0x4AB190, 0x4AB1D0, 0x4AB210, 0x4AB280, 0x4AC190, 0x4AC1C0,
    0x4AC310, 0x4AD927, 0x4ADA70, 0x4ADFC0, 0x4ADFFC, 0x4B2642, 0x4B26DF,
    0x4B3FD4, 0x4B4008, 0x4B40AC, 0x4B6CAC, 0x4BBFC8, 0x4C4F5C,
    0x4C63FB, 0x4C64AA, 0x4C654D, 0x4C65DC, 0x4C6689, 0x4C6770,
    0x4C6845, 0x4C690C, 0x4C71A4, 0x4C7F10, 0x4C7F58, 0x4C832C,
    0x4C836C, 0x4C83F0, 0x4C84D4, 0x4C84E8, 0x4C8538, 0x4C8BB8,
    0x4C8BE0, 0x4C8F48, 0x4C9164, 0x4C91C0, 0x4C94E0, 0x4C94F8,
)


def package_assets(game, out):
    files = ("SUPERSP.CFG", "SUPERSP.BIN", "SUPERSP.CEL", "SUPERSP.PAL", "SUPERSP.PRG",
             "FSTAGE.BIN", "KINDSP.BIN", "ITEMSP.BIN", "ITEMHLSP.BIN")
    disc = [f"SUPERSP_{n}.{ext}" for n in (1, 2) for ext in ("cue", "iso")]
    disc.extend(f"Track{n:02}.ogg" for n in range(2, 25))
    disc.extend(f"Track {n:02}.ogg" for n in (3, 4, 6, 7, 8, 9, 10, 11, 13, 14))
    for folder, names in (("", files), ("CD", disc)):
        dest = out / folder
        dest.mkdir(parents=True, exist_ok=True)
        for name in names:
            shutil.copyfile(dos_file(game / folder, name), dest / name)
    (out / "SAVE").mkdir(exist_ok=True)


def analyze(game):
    le = LEImage(checked_file(game, "SUPERSP.EXE", HASHES))
    image, base, objects, relocs = le.build(BASE)
    end = base + objects[0]["vsize"]
    entry = le.entry(objects)
    roots = set(code_pointers(objects, relocs, image, base))
    roots.update((base, base + 3, entry, *HANDLERS, *TAILS, *CALLBACKS))
    roots.update(watcom_frames(image, base, GAME_END))
    roots.update(interrupt_stubs(image, base, 0x48E728, stride=4))
    roots.update(interrupt_stubs(image, base, 0x4C4C5C))
    stores = relocated_stores(image, base, relocs, base, end)
    roots.update(target for _, target in stores if 0x477B00 <= target < end)
    # CALL over the inline powers of ten to POP EDI / RET.
    blocks = discover(image, base, end, roots, noreturn_calls={0x4D03B9})
    audit_switch_tables(image, base, GAME_END, blocks, table_starts=TABLE_STARTS)
    return image, entry, le.stack(objects), blocks


def generate(game, out):
    for n in (1, 2):
        checked_file(game / "CD", f"SUPERSP_{n}.iso", HASHES)
    generate_flat(out, "super2sp", *analyze(game), HANDLERS,
                  Step32(idtr=IDTR, flat_far=True), executable="SUPERSP.EXE")
