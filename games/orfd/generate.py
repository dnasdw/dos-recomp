"""Translate the APPARE resident and the seven MZ children in its EXEC table."""

import hashlib
import re
import shutil

from analyze import Analyzer, load_dos, relocated_far_immediates, relocated_far_pointers
from blocks16 import bx_switch_targets, discover, near_table

from common.dos import checked_file, dos_file, word
from common.translate import generate_images

TARGET = "OrfdNative"
VERIFY_TARGETS = ()
HASHES = {
    "APPARE.EXE": "09a99f0f03ff46975562f56cb36307cfadb2aaad2adb57b1b579c5f755ec4bf2",
    "ORTITLE.DAT": "7d5ca5c7c2aecfe98023e9c547f97953132638b7239f234b339642ac23dd32f2",
    "ORFIELD.DAT": "dc0027f396ca0488309ae80d13f273d05eac436509d64d8aec221a9da9ead2c4",
    "ORBTL.DAT": "b11ae553768e2da42c404e01353b38921e89fb382d1e0e0e840b43ab05351999",
    "SFIGHT.DAT": "7f7bfcfa8dedede204b1b7a41434ed1ee1b9944ef72f9e3a818c0a684b661d69",
    "NEKORUN.DAT": "1611e02c554ec47b8a4ded9c7d4b3f3fe85b9ec63e25796efda1c9b9bcbe6a1b",
    "OPENING.DAT": "b3565dec034b4ce766fbb9e889c4c38eaa1c2c23254af830039551c41b1e75d2",
    "ENDING.DAT": "ee76e47e3a58985f56c17ad5fd86ad6281a81ff1a2a31e75ad3652f6d6f78f37",
}


def images(inputs):
    for module, raw in enumerate(inputs):
        base = 0x1800 if module else 0x200
        yield module, base, *load_dos(raw, base, entry=(base, 0))


def analyze(module, base, data, raw):
    roots = {(base, 0)}
    if not module:
        # Keyboard, CD interrupt and periodic callback, PIT API and IRQ0.
        roots.update([(0x283, 0x7E), (0x29D, 0x3E2), (0x29D, 0x3F7),
                      (0x2F7, 0x304), (0x2F7, 0x338)])
        # INT F2h, DMA completion and the IRQ detection handlers.
        roots.update((0x332, ip) for ip in (0x1EE, 0x391, 0x454, 0x459, 0x45E, 0x463, 0x468))
    else:
        # INT F1h receives ES:DX pointing to a DS-restoring timer trampoline.
        roots.add((base, (0, 0xE42, 0x7B0, 0xECD, 0xC13, 0xC13, 0x37, 0x37)[module]))
        # INT F2h installs an ES:BX callback to fetch samples from EMS.
        if module <= 5:
            roots.add((base, (0, 0xF9F, 0x1FDA, 0x214D, 0x1758, 0x1758)[module]))
        # The startup MOV DS/SS immediate separates code from DGROUP.
        end = (word(data, 12) - base) * 16
        sites = list(Analyzer(raw).relocation_sites())
        roots.update(target for _, target in relocated_far_pointers(data, sites, end, len(data)))
        roots.update(target for _, form, target in relocated_far_immediates(data, sites)
                     if form == "push" and target[0] < word(data, 12))
        # Menu redraw callbacks written into the 14-byte descriptors.
        roots.update({
            1: [(base + 0x152, 0x64D)],
            2: [(base + 0x42A, 0x5BF)],
            3: [(base + 0x624, 0x657), (base + 0x624, 0x72C)],
        }.get(module, ()))

    def indirect(cs, inst, add):
        if inst.mnemonic != "jmp":
            return
        at = inst.offset - base * 16
        targets = bx_switch_targets(data, base, cs, inst)
        # Sparse choices have parallel arrays of keys and near offsets.
        table = {(2, 0x9891): (0xFFC, 6), (2, 0x178A7): (0x5F78, 6),
                 (3, 0x31F0): (0x10C7, 9)}.get((module, at))
        if table:
            start, size = table
            targets = tuple(near_table(data, cs, (cs - base) * 16 + start, size))
        if not targets:
            raise ValueError(f"{module}: unknown jump at {cs:04x}:{inst.address:04x}")
        for target in targets:
            add(*target)

    return discover(module, base, data, roots, indirect=indirect)


def package_assets(game, out):
    out.mkdir(parents=True, exist_ok=True)
    for name in ("OR.DAT", "ORFD.BIN"):
        shutil.copyfile(dos_file(game, name), out / name)


def generate(game, out):
    assets = {
        "OR.DAT": "eade75b464e566e429d7c6f9369acc397658591b77e7cb44f04a845fc5c4d650",
        "ORFD.CUE": "e6a9db099b50adf9f4ab3b58fe162410a9835c0772bc873f8d1f3dbd72fd4c36",
        "ORFD.BIN": "58dedfba379a5ad24f5946f1c1e08d07e2ac51db25b199f1e72c5fe11e5ea370",
    }
    for name, digest in assets.items():
        with dos_file(game, name).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"Unsupported game asset: {name}")
    cue = dos_file(game, "ORFD.CUE").read_text(encoding="ascii")
    sectors = [(int(m) * 60 + int(s)) * 75 + int(f)
               for m, s, f in re.findall(r"INDEX 01 (\d+):(\d+):(\d+)", cue)]
    sectors.append(dos_file(game, "ORFD.BIN").stat().st_size // 2352)
    (out / "tracks.h").write_text(
        "static const unsigned tracks[] = {" + ", ".join(map(str, sectors)) + "};\n",
        encoding="ascii", newline="\n",
    )
    inputs = [checked_file(game, name, HASHES) for name in HASHES]
    generate_images(out, images(inputs), lambda m, b, d: analyze(m, b, d, inputs[m]))
