"""Super 2 (U&J, DOS/4GW)."""

import shutil

from blocks32 import audit_switch_tables, discover, interrupt_stubs, watcom_frames
from le_parse import LEImage, code_pointers, relocated_stores
from step32 import Step32

from common.dos import checked_file, dos_file
from common.translate32 import generate_flat

TARGET = "Super2Port"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("super2_probe",)
HASHES = {
    "SUPER2.EXE": "4359d51fa84d8ec14b960de39eeda6d7db284583bc1cc7b9aff9e27f6985cb7e",
    "Track01.iso": "9d1580f317b8e88865cb739ff4d3f3eb09a7535479f41a23c0accd0c0dd9dde2",
}
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
HANDLERS = (
    0x4378F2,
    0x43BD20,
    0x474F7C,
    0x474FDF,
    0x475056,
    0x4750F0,
    0x475156,
    0x4751CC,
    0x475243,
    0x47532B,
    0x489553,
    0x4895E8,
    0x4A5036,
    0x4A5274,
    0x4A5398,
)


def package_assets(game, out):
    files = ("SUPER2.CFG", "SUPER2.BIN", "SUPER2.CEL", "SUPER2.PAL", "FSTAGE2.BIN")
    drivers = ("MIDPAK.AD", "MIDPAK.ADV", "MIDPAK.COM", "SOUNDRV.COM", "VECTOR.COM")
    disc = ("SUPER2.cue", "Track01.iso", *(f"Track{n:02}.ogg" for n in range(2, 16)))
    for folder, names in (("", files), ("DRV", drivers), ("CD", disc)):
        dest = out / folder
        dest.mkdir(parents=True, exist_ok=True)
        for name in names:
            shutil.copyfile(dos_file(game / folder, name), dest / name)
    (out / "SAVE").mkdir(exist_ok=True)
    (out / "SAVE/FILE.IND").write_bytes(bytes(500))


def analyze(game):
    le = LEImage(checked_file(game, "SUPER2.EXE", HASHES))
    image, base, objects, relocs = le.build(BASE)
    entry = le.entry(objects)
    roots = set(code_pointers(objects, relocs, image, base))
    roots.update([base, base + 3, entry, *HANDLERS])
    roots.update(watcom_frames(image, base, 0x46939C))
    # Assembly routines and resident sound driver wrappers.
    roots.update(
        (
            0x468411,
            0x468D7E,
            0x468DD7,
            0x468DEE,
            0x468E0A,
            0x468E16,
            0x468E29,
            0x468E35,
            0x468E4D,
            0x468E73,
            0x468EA1,
            0x468EAD,
            0x468EC2,
            0x468ED7,
            0x469171,
            0x46917D,
            0x469193,
            0x4691B5,
            0x4691F6,
            0x469207,
            0x46921D,
            0x469229,
            0x469255,
            0x46926A,
            0x469284,
            0x46929A,
            0x4692B0,
            0x4692BC,
            0x4692D1,
            0x469382,
            0x4693B0,
        )
    )
    # MGL and Watcom callbacks loaded as immediates, and the two int386 tables.
    roots.update(
        (
            0x4696F0,
            0x469800,
            0x4699D8,
            0x469DCC,
            0x46A008,
            0x46A010,
            0x47145E,
            0x471487,
            0x471B50,
            0x471E4F,
            0x471EA3,
            0x474E20,
            0x4884DB,
            0x49DA04,
            0x470290,
            0x4702C4,
            0x484DB0,
            0x484E80,
            0x48B422,
            0x48B4BF,
            0x48CDB4,
            0x48CDE8,
            0x48CE8C,
            0x48FA8C,
            0x494DA8,
            0x49E1F0,
            0x49E238,
            0x49E60C,
            0x49E64C,
            0x49E6D0,
            0x49E7B4,
            0x49E7C8,
            0x49E818,
            0x49EE98,
            0x49EEC0,
            0x49F228,
            0x49F444,
            0x49F4A0,
            0x49F7C0,
            0x49F7D8,
            0x4A60A7,
            0x4A60AC,
        )
    )
    # Compiler-emitted tails after unconditional jumps. Keep them eligible.
    roots.update(
        (
            0x404F20,
            0x407944,
            0x40A1F4,
            0x4111CD,
            0x417BE3,
            0x426F01,
            0x4273BE,
            0x42CF22,
            0x4307B5,
            0x448C25,
            0x44DD44,
            0x455F44,
            0x4584C3,
            0x458A23,
            0x45FB85,
            0x45FB99,
            0x4667F6,
            0x468FC5,
            0x46937A,
        )
    )
    roots.update(interrupt_stubs(image, base, 0x4748A0, stride=4))
    roots.update(interrupt_stubs(image, base, 0x486E4E))
    # MGL installs driver function tables with MOV [mem], imm32.
    end = base + objects[0]["vsize"]
    stores = relocated_stores(image, base, relocs, base, end)
    roots.update(target for _, target in stores if 0x4693C4 <= target < end)
    blocks = discover(image, base, end, roots)
    # REPNE SCASB at 440D81 scans byte keys before the CS jump table.
    audit_switch_tables(image, base, 0x4693C4, blocks, table_starts={0x440CFA: 0x440D12})
    return image, entry, le.stack(objects), blocks


def generate(game, out):
    checked_file(game / "CD", "Track01.iso", HASHES)
    generate_flat(
        out, "super2", *analyze(game), HANDLERS, Step32(idtr=IDTR, flat_far=True)
    )
