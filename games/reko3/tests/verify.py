"""Run DOS references, a fresh campaign, script checkpoints and all three endings."""

import struct
import subprocess

from analyze import load_mz
from unicorn import UC_ARCH_X86, UC_MODE_16, Uc
from unicorn.x86_const import (
    UC_X86_REG_AX,
    UC_X86_REG_CS,
    UC_X86_REG_DS,
    UC_X86_REG_SP,
    UC_X86_REG_SS,
)

from common.dos import checked_file, word

from ..generate import BASE, HASHES
from . import scenes, smoke


def compare_viewports(exe, game):
    data, _, _, cs, _ = load_mz(checked_file(game, "MAIN.EXE", HASHES), BASE[5])
    cases = [(2, 16, 32, 20), (0, 0, 40, 30), (3, 7, 31, 19), (1, 1, 2, 1)]
    actual = subprocess.check_output(
        [exe.with_name("reko3_rules" + exe.suffix)],
        input="".join(f"{x} {y} {w} {h}\n" for x, y, w, h in cases),
        text=True,
    ).splitlines()
    for case, line in zip(cases, actual, strict=True):
        machine = Uc(UC_ARCH_X86, UC_MODE_16)
        machine.mem_map(0, 0x100000)
        machine.mem_write(cs * 16, data)
        machine.reg_write(UC_X86_REG_CS, cs)
        machine.reg_write(UC_X86_REG_DS, 0x8000)
        machine.reg_write(UC_X86_REG_SS, 0x8000)
        # The second routine consumes the loop count patched by the first.
        for ip in (0x1D50, 0x1DF0):
            machine.reg_write(UC_X86_REG_SP, 0xEFF2)
            machine.mem_write(0x8EFF2, struct.pack("<7H", 0xFFFF, cs, *case, 208))
            machine.emu_start(cs * 16 + ip, cs * 16 + 0xFFFF, count=4096)
            assert machine.reg_read(UC_X86_REG_SP) == 0xEFF6
        image = machine.mem_read(cs * 16, 65536)
        expected = (0xEFF6, word(image, 0x20C6), word(image, 0x20FD))
        sp, origin, stride, tiles = line.split()
        assert (int(sp), int(origin), int(stride)) == expected, case
        assert bytes.fromhex(tiles) == image[0x16C2:0x1B72], case
    print("DOS and native TF-SSC viewport and dirty-tile results matched")


def compare_flags(game, run):
    # Execute MAIN's event-flag reader on the bytes used by the native replays.
    data, _, _, _, _ = load_mz(checked_file(game, "MAIN.EXE", HASHES), BASE[5])
    machine = Uc(UC_ARCH_X86, UC_MODE_16)
    machine.mem_map(0, 0x100000)
    machine.mem_write(BASE[5] * 16, data)
    cs = 0x17F6
    machine.reg_write(UC_X86_REG_CS, cs)
    machine.reg_write(UC_X86_REG_DS, 0x8000)
    machine.reg_write(UC_X86_REG_SS, 0x8000)
    for slot, present in enumerate(scenes.PRESENT):
        event = (run / f"ESAVE{slot}.R3S").read_bytes()
        machine.mem_write(0x80011, event[0x395:0x3B5])
        for flag in (scenes.GUAN_YU, scenes.ZHANG_FEI):
            machine.reg_write(UC_X86_REG_SP, 0xEFF8)
            machine.mem_write(0x8EFF8, struct.pack("<4H", 0xFFFF, cs, 0, flag))
            machine.emu_start(cs * 16 + 0x94E8, cs * 16 + 0xFFFF, count=64)
            assert machine.reg_read(UC_X86_REG_SP) == 0xF000
            assert machine.reg_read(UC_X86_REG_AX) == int(flag in present)
    print("Verified the three sets of ending flags with DOS MAIN")


def check(exe, game, work):
    compare_viewports(exe, game)
    run = smoke.prepare(game, work)
    trace = smoke.play(
        exe,
        run,
        [(1300, 310, 257), (12900, 200, 220)],
        {
            6200: "5f2d56043cff844f4c62be2f9d2cf234ad178360a4c432aeba7129241d57a29d",
            15400: smoke.MENU,
        },
        "0123545",
    )
    assert "exit 4 4c00" in trace

    # Advance the prologue, open the scroll in Chenliu and save to the empty first slot.
    start = smoke.NEW_GAME + [(t, 250, 310) for t in range(8800, 79800, 500)]
    save = [(83000, 606, 352), (84000, 335, 188), (85000, 215, 176), (86000, 304, 231)]
    trace = smoke.play(
        exe,
        run,
        start + save,
        {
            **smoke.OPENING,
            56000: "75e488d01ac13ab34ef097f0bca5599d505d3ff3b589a4ee2cef4f7817c3d24e",
            81000: "d7a61e637e988a8f743b23d03b70cfdec5421f55c23a1bb962a6fdbcf836c5d1",
            87000: "fe420915832e089bfc1fe92377f312be7e9a8a213b90f74b616fde1c0c39e6db",
        },
    )
    for name, size in (("MSAVE0.R3S", 8789), ("ESAVE0.R3S", 1369)):
        assert f"wb+ {name}" in trace and (run / name).stat().st_size == size

    # Restart, talk to Guan Yu, decline a second save and move Liu Bei.
    load = [(1300, 300, 211), (2300, 301, 176), (3200, 348, 232)]
    march = [(10800, 228, 247), (13300, 382, 152), (15000, 297, 230)]
    march.extend((t, 300, 312) for t in range(15500, 39000, 500))
    battle = [
        (40000, 342, 295),
        (45000, 321, 280),
        (46100, 286, 210),
        (48300, 237, 294),
    ]
    trace = smoke.play(
        exe,
        run,
        load + march + battle,
        {
            9000: "df8d5ccac32b923f64aff96d7cf4a007faff58496093d594c23e3ab0a771d56c",
            39500: "0dd2817bad512754142c3ecd92fa3de7d63f76a3f6f67b166e4d68b89ceb7b14",
            48000: "2dc0cd595c5d08f0c75b8f2a2d564ca562ce92d3b9d904e196bb91144c383477",
            51000: "019baeb66723ec9bb76dce4ddd6de9a87096edfec42bcfa61a5f37d27e39bb9a",
        },
    )
    assert "rb ESAVE0.R3S" in trace and "wb+" not in trace

    leave = [
        (10800, 606, 352),
        (11700, 335, 93),
        (12500, 237, 232),
        (13500, 295, 231),
        (17000, 312, 213),
    ]
    trace = smoke.play(exe, run, load + leave, {}, "0123523", until=19500)
    assert "exit 0 " in trace
    for vector in ("08", "18", "62", "65", "66"):
        assert f"vector {vector}=f000:00{vector}" in trace
    print("Verified intro return, new game, save, restart, Sishui Pass movement and exit")
    scenes.check(exe, game, work, run, compare_flags)
