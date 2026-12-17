"""Check the disc, opening, save format, sampled scenes, battles and ending."""

import re
import shutil
import struct
import subprocess

from unicorn import UC_ARCH_X86, UC_MODE_16, Uc
from unicorn.x86_const import (
    UC_X86_REG_CS,
    UC_X86_REG_DS,
    UC_X86_REG_ES,
)

from common import replay as runs
from common.dos import checked_file
from common.replay import replay, stage_binary

from ..generate import HASHES
from . import checkpoints, extended, machine, paths
from .smoke import BOOT, MENU, check_frame, frame, key, opening, prepare


def msf(sector):
    minutes, rest = divmod(sector + 150, 4500)
    seconds, frames = divmod(rest, 75)
    return (minutes << 16) | (seconds << 8) | frames


def compare(exe, game, run):
    rules = stage_binary(exe.with_name("ed3_rules" + exe.suffix), run)
    machine.check(rules, game, run)
    lines = subprocess.check_output([rules], cwd=run, text=True, timeout=30).splitlines()
    # Read the last Ogg page's PCM granule independently of stb_vorbis.
    sector = (run / "CD/TRACK01.ISO").stat().st_size // 2048 + 150
    tracks = [f"1 {msf(0)}"]
    for n in range(2, 68):
        tracks.append(f"{n} {msf(sector)}")
        ogg = (run / f"CD/TRACK{n:02}.OGG").read_bytes()
        last = ogg.rindex(b"OggS")
        (samples,) = struct.unpack_from("<Q", ogg, last + 6)
        sector += (samples + 587) // 588
    assert tracks == lines[1:]
    # The driver's disc-info handler converts the absolute lead-out to HSG.
    uc = Uc(UC_ARCH_X86, UC_MODE_16)
    uc.mem_map(0, 0x100000)
    uc.mem_write(0x2500, checked_file(game, "CDDRV.COM", HASHES))
    for reg in (UC_X86_REG_CS, UC_X86_REG_DS, UC_X86_REG_ES):
        uc.reg_write(reg, 0x240)
    uc.mem_write(0x2400 + 0xDE2, struct.pack("<BBBI", 10, 1, 67, msf(sector)))
    uc.emu_start(0x2400 + 0x46B, 0x2400 + 0x4C9, count=128)
    count = int.from_bytes(uc.mem_read(0x2400 + 0x8BE, 2), "little")
    end = int.from_bytes(uc.mem_read(0x2400 + 0xD36, 4), "little")
    assert lines[0] == f"{count} {end}" and (count, end) == (67, sector)
    print("Verified all 67 track positions, 66 Vorbis streams, seeking and the DOS lead-out calculation")


def check_title_error(exe, run):
    # TITLE reports both open and read errors through an indirect stream writer.
    # Only change the isolated replay copy. The normal opening runs afterwards.
    movie = run / "TANDON.TTN"
    original = movie.read_bytes()
    try:
        movie.unlink()
        for missing in (True, False):
            if not missing:
                movie.write_bytes(b"")
            trace = replay(exe, run, frame(6800))
            assert ("rb TANDON.TTN failed" in trace) == missing
            assert "exit 7 4c00" in trace and "CD play 3 " in trace
            check_frame(run, trace, 6800, 4, MENU)
    finally:
        movie.write_bytes(original)
    print("Verified the title menu with a missing or empty publisher animation")


def check(exe, game, work):
    run = prepare(game, work)
    compare(exe, game, run)
    compared = paths.check(exe, game, run)
    if runs.coverage_dir is not None:
        for name in ("blocks.tsv", "paths.tsv"):
            shutil.copyfile(run / name, runs.coverage_dir / name)
    check_title_error(exe, run)
    # Let both opening tracks finish, advance the prologue and select Other > Save.
    events = BOOT + frame(384000) + frame(450000)
    events += "".join(key(451000 + i * 400, 0x1C) for i in range(285))
    events += frame(567000) + key(568000, 1)
    events += "".join(key(568600 + i * 500, 0x50) for i in range(4))
    events += "".join(key(t, 0x1C) for t in (570600, 571500, 572500)) + frame(574000)
    trace = replay(exe, run, events, timeout=180)
    opening(run, trace)
    assert re.findall(r"CD play (\d+)", trace) == ["3", "64", "65", "27", "28", "27"]
    check_frame(run, trace, 384000, 5, "067eb47f20f31ded3f1c73aa9919d556a8ade6f0a75c84c658de8d12fd553a4f")
    check_frame(run, trace, 450000, 6, "015a1b936c35176e1c9f59110e72be946536127137a02378e0ef2a377631ad08")
    village = "3b813a5f1fb3c53a654e6da961e56ebb16ace2f0c73fb7758ccfb35d6458593b"
    check_frame(run, trace, 567000, 6, village)
    save = (run / "SAVE/ED3_S000.DAT").read_bytes()
    assert save == (run / "SAVE/ED3_S00@.DAT").read_bytes()
    # Opening the menu after the end of track 27 makes DT10 poll CDDRV.
    reload = key(15500, 0x1C) + frame(21500) + key(22000, 0x50, 1200) + frame(24000)
    trace = replay(exe, run, reload + key(121000, 1) + frame(124000))
    assert "rb SAVE/ED3_S00@.DAT " in trace and "overlay 5" not in trace
    # Both villagers have a different animation frame on reload.
    check_frame(run, trace, 21500, 6, "10727d205a1c57f1f65779199c0be423b08ebfc75058cdaa391039ae9a190240")
    check_frame(run, trace, 24000, 6, "3eacc924fabd5ae86be388484a0aec6d5e80920d56d4b20380fad29062c7d242")
    assert trace.count("CD play 27 at 97883 length 7048") == 2
    print("Verified the full opening, prologue, save checksum, continue, movement and CD looping")
    checkpoints.check(exe, run, save)
    extended.check(exe, run, save)
    return compared
