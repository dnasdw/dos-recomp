"""SHK3, PMODE/W Watcom LE release."""

import re
import shutil
import struct

from blocks32 import audit_switch_tables, discover, interrupt_stubs
from le_parse import LEImage, code_pointers, relocated_immediates, relocated_stores
from step32 import Step32

from common.dos import checked_file, dos_file
from common.translate32 import generate_flat

TARGET = "Shk3Port"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("shk3_probe",)
HASHES = {
    "SHK3_.EXE": "76252b577a6d531c83b3a92d0493095a0e3dc43626f83a785b79d23fbb6f8230",
    "SHK3_1.iso": "8c0b41527c290c638e9c6c3faedc2fb8ccb49470bae09821905adca4452ea3a3",
    "SHK3_2.iso": "b68ae7017adfeaeaeaa91fd8cc7425eaa320ba960429e378bec4de946475a81a",
}
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
HANDLERS = (0x4078F3, 0x42C6C7, 0x42A87F, 0x42B37F)
TAILS = (0x40DC6E, 0x416644, 0x424C62, 0x425E04, 0x426647, 0x426A5E, 0x426B08,
         0x426E8B, 0x4275E5, 0x42951B, 0x4295C7, 0x429611, 0x4296B3, 0x429733,
         0x429FC1, 0x42A92D, 0x42C2FD, 0x42C54D, 0x42C850, 0x42C995, 0x42E965,
         0x42EC80, 0x42EE8C, 0x43142C, 0x431503, 0x43156E, 0x4318E5, 0x4318F6,
         0x431919, 0x433E07, 0x433ED7, 0x434449, 0x4345C7, 0x426A7E, 0x426B32, 0x426EB3, 0x429625, 0x42A029,
         0x42C454, 0x42E998, 0x4318FD, 0x43DD16, 0x43DE41, 0x43DF69, 0x43E084)


class SoundStep(Step32):
    def lift(self, block):
        pc = block[0].address
        if 0x4275F5 <= pc < 0x429406 and block[0].bytes == bytes.fromhex("e8 01 00 00 00"):
            yield f"if (MEM16({pc:#x}) == 0x19eb) return {pc+27:#x};"
        yield from super().lift(block)


def sound_blocks(image, end, roots):
    # The driver writes each IN/OUT or MOV opcode just before executing it,
    # then restores the original bytes. Decode the live encodings only.
    live = bytearray(image)
    for pc in (0x427767, 0x4279D6, 0x427B6F, 0x427D46, 0x4281C4, 0x4284AB,
               0x4285A7, 0x42871D, 0x4289CA, 0x428F81):
        live[pc-BASE:pc-BASE+2] = bytes.fromhex("e4 21")
    for pc in (0x42782E, 0x427C36, 0x42828B, 0x42866E, 0x4287E4, 0x42901D):
        live[pc-BASE:pc-BASE+2] = bytes.fromhex("e6 21")
    for pc in (0x427924, 0x427AB3, 0x42810F, 0x4283F4, 0x428C57):
        live[pc-BASE] = 0xB8

    # The CALL target overlaps its return JMP's displacement. The callee
    # writes +10 there. Its continuation replaces the CALL with JMP +25.
    # Decode the return path separately from the original CALL and MOV.
    sites = set()
    for m in re.finditer(bytes.fromhex("e8 01 00 00 00 eb c7 05"), image):
        pos = m.start()
        pc = BASE + pos
        if struct.unpack_from("<II", image, pos+8) != (pc+6, 10):
            raise ValueError(f"Unexpected sound patch at {pc:x}")
        sites.add(pc)
        live[pos+1] = 12
        live[pos+6] = 10
    blocks = discover(live, BASE, end, roots | sites | {pc+27 for pc in sites})
    blocks.update(discover(image, BASE, end, sites, noreturn_calls=sites))
    return dict(sorted(blocks.items()))


def package_assets(game, out):
    (out / "CD").mkdir(parents=True, exist_ok=True)
    for name in ("PUBDATA.YIN", "SSFIGHT.YIN", "SETUP.CFG", *(f"LOADING{i}.PCX" for i in range(4))):
        shutil.copyfile(dos_file(game, name), out / name)
    for name in [f"SHK3_{i}.{ext}" for i in (1, 2) for ext in ("cue", "iso")] + [
        f"track{i:02}.ogg" for i in range(2, 17)
    ]:
        shutil.copyfile(dos_file(game / "CD", name.upper()), out / "CD" / name)


def analyze(game):
    le = LEImage(checked_file(game, "SHK3_.EXE", HASHES))
    image, base, objects, relocs = le.build(BASE)
    end = base + objects[0]["vsize"]
    entry = le.entry(objects)
    roots = set(code_pointers(objects, relocs, image, base))
    roots.difference_update({0x42A4D8, 0x42A4FA, 0x42AD30})
    roots.update((entry, base, *HANDLERS, *TAILS))
    roots.update(interrupt_stubs(image, base, 0x433F58))
    for scan in (relocated_immediates, relocated_stores):
        for _, target in scan(image, base, relocs, base, end):
            if 0x425852 <= target < end and target not in (
                0x4275F2, 0x42910E, 0x42A0FE, 0x42A3D8, 0x42A9A0, 0x42ACF0,
                0x42B0B4, 0x434EE2, 0x434EE4, 0x43B99E, 0x43BC5A, 0x43D54D,
            ):
                roots.add(target)
    for pos in range(end - base - 9):
        if image[pos] == 0x68 and image[pos+5] == 0xE8 and int.from_bytes(image[pos+6:pos+10], 'little', signed=True) == 0x24C52 - pos - 10:
            roots.add(base + pos)
    blocks = sound_blocks(image, end, roots)
    return image, entry, le.stack(objects), blocks


def generate(game, out):
    for n in (1, 2):
        checked_file(game / "CD", f"SHK3_{n}.iso", HASHES)
    generate_flat(out, "shk3", *analyze(game), HANDLERS, SoundStep(idtr=IDTR, flat_far=True),
                  executable="SHK3_.EXE")
