"""Compare DOS and native RNG results, then create and reload a fresh voyage."""

import hashlib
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

from common import replay
from common.dos import checked_file

from ..generate import HASHES
from . import scenes, smoke


def compare_random(exe, game):
    raw = checked_file(game, "MAIN.EXE", HASHES)
    data, _, _, cs, _ = load_mz(raw, 0x500)
    machine = Uc(UC_ARCH_X86, UC_MODE_16)
    machine.mem_map(0, 0x100000)
    machine.mem_write(cs * 16, data)
    ds = 0x3D15
    seed_address = ds * 16 + 0xBD88
    cases = [(s, n) for s in (0, 1, 0xFFFF, 0x12345678, 0xFFFFFFFF) for n in (0, 1, 6, 100, 65535)]
    actual = subprocess.check_output(
        [exe.with_name("koukai2_rules" + exe.suffix)],
        input="".join(f"{s} {n}\n" for s, n in cases),
        text=True,
    ).splitlines()
    for (seed, limit), line in zip(cases, actual, strict=True):
        machine.mem_write(seed_address, struct.pack("<I", seed))
        machine.mem_write(ds * 16 + 0xEFFC, struct.pack("<HH", 0xFFFF, cs))
        machine.reg_write(UC_X86_REG_CS, cs)
        machine.reg_write(UC_X86_REG_DS, ds)
        machine.reg_write(UC_X86_REG_SS, ds)
        machine.reg_write(UC_X86_REG_SP, 0xEFFC)
        machine.reg_write(UC_X86_REG_AX, limit)
        machine.emu_start(cs * 16 + 0x4DC4, cs * 16 + 0xFFFF, count=256)
        expected = (
            machine.reg_read(UC_X86_REG_AX),
            int.from_bytes(machine.mem_read(seed_address, 4), "little"),
            machine.reg_read(UC_X86_REG_SP),
        )
        assert tuple(map(int, line.split())) == expected, (seed, limit, line, expected)
    print(f"{len(cases)} DOS/native random number comparisons matched")


def check(exe, game, work):
    compare_random(exe, game)
    smoke.check(exe, game, work)
    run = smoke.prepare(game, work)
    # Select the first captain, keep his name and save through the port menu.
    new_game = [(13000, 80), (13600, 28), (16000, 28), (18000, 28), (21000, 31, 63), (23000, 28)]
    trace = smoke.play(
        exe,
        run,
        smoke.BOOT + new_game + scenes.SAVE_FIRST,
        {
            15500: "855feab192298b2890ca80681a28c71f025b7ffe68a0eb303c1d50d68eed58d8",
            17300: "9d07a15df49df6f622f3643b3f1ad40472fa4df6cd8015cb13f24ab4562a8373",
            20700: "a45b8eb9bdd9e9315fe057d89dd299c31d787dc6f0ecfbc72fd0cd673e6a77f2",
            32000: "3ba6bd2870a03bb6355899da357021742ec058ffd55efa0e6a11e2204b89afe5",
            40000: "4d1ce8977a61abf9931b9bf3ba136a8fff82b7a23e9edd7a9c39fc3f4a264183",
        },
        43000,
    )
    assert "wb+ KOUKAI2.DAT" in trace and "rb+ KOUKAI2.DAT" in trace, trace
    path = run / "KOUKAI2.DAT"
    saved = path.read_bytes()
    assert len(saved) == 328991 and saved[1:12] == b"17/  5/1522"

    # Restart from slot one and walk north into the harbour office.
    resume = [
        (13000, 28),
        (15000, 28),
        (17000, 28),
        (26000, 72),
        (28000, 72),
        (30000, 28),
        (33000, 28),
    ]
    smoke.play(
        exe,
        run,
        smoke.BOOT + resume,
        {
            14000: "bebc8f8e2c294807dacebd8afef6e5d82897c12c390892dc663591679f4d2af1",
            27000: "d5001d0c3f3fd5c76c894ac9e57b12046c36dbc0e34550385dac5a912fe56c2b",
            32500: "fb626ac56e7cac0aa4031d3d00596f68c020611acaf556b36ece0a61caa12f62",
            35000: "5d258f47327062c1222fda38c9064e09f39e017436fd36f7e828f048c40e659c",
        },
        35000,
    )
    assert path.read_bytes() == saved
    print("Verified captain selection, Lisbon, save, restart, movement and harbour dialogue")
    scenes.check(exe, game, work, saved)
    if replay.coverage_dir is not None:
        endings(exe, game, work)


def endings(exe, game, work):
    # Pass each captain to the resident launcher, then let END check
    # the encoded record, play the credits and return to DOS.
    # At 141 seconds all six endings have distinct frames.
    frames = (
        "acadcfa4c669c27dcdd8795dec315583cfdde98ea246a3d43d8e2525b99583a1",
        "ff414c050469e9c65f232bda1e6b770b45ab109e3cdb2b2ac4e822bff425abbc",
        "21abd50c0c6596c69c8c036c8f73fa0dad25eaa11d2336b624ea6ab5e4591d8c",
        "8007b31cbbad58f258617dd3a347ea17dc2995f5b4c198e293ea0590ca7b769f",
        "c52cd03e6f996970bb29ce33f5d335bdb36da7f269e5fecdec72d80d2f04083d",
        "2910dae5e9f22df8377fd3a5268b5bf170caa978bfb3fe9a1347ebfb4f0a9b4c",
    )
    for captain, expected in enumerate(frames):
        run = smoke.prepare(game, work)
        events = f"0 e 0 0 {captain + 1}\n6000 k 0 0 28\n6080 k 0 0 156\n"
        for t in range(15000, 540000, 1500):
            if t in (21000, 51000, 141000):
                events += f"{t} f 0 0 {t}\n"
            events += f"{t} k 0 0 28\n{t + 80} k 0 0 156\n"
        trace = replay.replay(exe, run, events, timeout=180)
        assert "frame 141000 module 4 " in trace and "failed" not in trace
        assert "exit 0 4c00" in trace.partition("exit 4 4c00")[2]
        assert hashlib.sha256((run / "frame141000.raw").read_bytes()).hexdigest() == expected
