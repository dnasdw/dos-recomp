"""DOS comparisons, a fresh campaign and a dated save/restart fixture."""

import hashlib
import struct
import subprocess

from analyze import load_mz
from unicorn import UC_ARCH_X86, UC_MODE_16, Uc
from unicorn.x86_const import (
    UC_X86_REG_AX,
    UC_X86_REG_BP,
    UC_X86_REG_CS,
    UC_X86_REG_DS,
    UC_X86_REG_IP,
    UC_X86_REG_SP,
    UC_X86_REG_SS,
)

from common import replay
from common.dos import checked_file

from ..generate import HASHES
from . import scenes, smoke
from .smoke import ENTER, ESC, play


def compare_rules(exe, game):
    data, _, _, cs, _ = load_mz(checked_file(game, "MAIN.EXE", HASHES), 0x500)
    machine = Uc(UC_ARCH_X86, UC_MODE_16)
    machine.mem_map(0, 0x100000)
    machine.mem_write(cs * 16, data)
    ds = 0x5A78
    state = ds * 16 + 0xC6F4
    # Include both sides of the character ranges used to index 1.PAT and 2.PAT.
    values = [
        0,
        1,
        6,
        100,
        0x812F,
        0x8130,
        0x8139,
        0x8141,
        0x829F,
        0x82A0,
        0x82F3,
        0x82F4,
        0xAF68,
        0xB030,
        0xD8C3,
        0xD900,
        0xFFFF,
    ]
    cases = [(s, v) for s in (0, 1, 0xFFFF, 0x12345678, 0xFFFFFFFF) for v in values]
    actual = subprocess.check_output(
        [exe.with_name("taikou_rules" + exe.suffix)],
        input="".join(f"{s} {v}\n" for s, v in cases),
        text=True,
    ).splitlines()
    for (seed, value), line in zip(cases, actual, strict=True):
        machine.mem_write(state, struct.pack("<I", seed))
        expected = []
        for ip in (0x6625, 0x5D19):
            machine.mem_write(ds * 16 + 0xEFFA, struct.pack("<HHH", 0xFFFF, cs, value))
            machine.reg_write(UC_X86_REG_CS, cs)
            machine.reg_write(UC_X86_REG_DS, ds)
            machine.reg_write(UC_X86_REG_SS, ds)
            machine.reg_write(UC_X86_REG_SP, 0xEFFA)
            machine.emu_start(cs * 16 + ip, cs * 16 + 0xFFFF, count=256)
            assert machine.reg_read(UC_X86_REG_IP) == 0xFFFF
            expected.extend([machine.reg_read(UC_X86_REG_AX), machine.reg_read(UC_X86_REG_SP)])
        expected.append(int.from_bytes(machine.mem_read(state, 4), "little"))
        assert list(map(int, line.split())) == expected, (seed, value, line, expected)
    print(f"{len(cases)} DOS/native random number and font index pairs matched")
    compare_dice(exe, machine, ds)


def compare_dice(exe, machine, ds):
    # MAIN stores zero-based faces in the stack frame at BP-4, BP-3 and BP-2.
    # Recreate the frame after the animation, including the saved SI and BP.
    cs = 0x4006
    scores = subprocess.check_output(
        [exe.with_name("taikou_rules" + exe.suffix), "dice"], text=True
    )
    for roll, line in zip(range(216), scores.splitlines(), strict=True):
        faces = bytes(roll // factor % 6 for factor in (1, 6, 36))
        machine.mem_write(
            ds * 16 + 0xEFE4, bytes(18) + faces + bytes(3) + struct.pack("<HH", 0xFFFF, cs)
        )
        machine.reg_write(UC_X86_REG_CS, cs)
        machine.reg_write(UC_X86_REG_SS, ds)
        machine.reg_write(UC_X86_REG_BP, 0xEFFA)
        machine.reg_write(UC_X86_REG_SP, 0xEFE4)
        machine.emu_start(cs * 16 + 0x4E56, cs * 16 + 0xFFFF, count=256)
        assert machine.reg_read(UC_X86_REG_IP) == 0xFFFF
        result = machine.reg_read(UC_X86_REG_AX) & 255
        ordered = machine.mem_read(ds * 16 + 0xEFF6, 3)
        assert list(map(int, line.split())) == [result, 0xF000, *ordered], (faces, line)
        assert machine.reg_read(UC_X86_REG_SP) == 0xF000 and list(ordered) == sorted(faces)
    print("All 216 DOS/native dice rolls matched on sorted faces, score and stack pointer")


def campaign(exe, run):
    # Pick the first archetype and spend all 50 bonus points on diplomacy.
    actions = [(18000, 320, 112), (20500, ENTER), (22500, ENTER), (25000, ENTER)]
    actions.extend((26000 + 180 * i, ENTER) for i in range(50))
    actions.extend([(36000, ESC), (38000, ENTER), (40000, ENTER), (42000, ENTER)])
    actions.extend((48500 + 800 * i, ENTER) for i in range(52))
    # Choose Wait, advance the other units' turns and choose Wait again.
    actions.extend((93000 + 1400 * i, 320, 144) for i in range(21))
    actions.append((131000, 320, 176))
    trace = play(
        exe,
        run,
        actions,
        {
            19300: "834cee7dd8963166106329c468d81e85b47dc69ba93cdd81da4bfe594004414a",
            35200: "cd9f021fc0622ac0deb17ead5db9f59389a5551a7525c4db8654074d7a19c1fa",
            44000: "6550c95d2073365b99330019e84dfc428061275a6953b8b158bb17089b647d6b",
            48000: "e973def3731b612e41c056afe849ddacb4af98203b22b7eb598936ced10c483e",
            59000: "7beab19c4ff2109b032eca8c602c30b2e1260e79f3dfd05e6b33186e2b23f1ad",
            92000: "fae7652ecd6a2b075872350d72cc6390625b7a32c67b6af25b3003e308f5f34f",
            111000: "b42d77feaf17850aba63abc8c88b705a57dc2b004477ee8b5434170919797316",
            130000: "1a10901566b26a7832bd72e2cc60c3c1b0c0ace5a9a83d1394ade30b3e610769",
            135000: "af93aaf64d9def13ad06dd0d540841a869760c579a0e9888042b06986f100784",
        },
        136000,
    )
    assert "rb UNIT.PUT" in trace and "rb hex.put" in trace, trace
    print("Verified character creation, Owari, council and two battlefield commands")


def save_and_restart(exe, run):
    path = run / "save.dat"
    # The format command seeds each slot with the initial scenario. Enable
    # slot one with a date a week later so the messenger returns control to the map.
    fixture = bytearray(path.read_bytes())
    fixture[0] = 1
    fixture[5:9] = bytes([60, 5, 24, 17])  # 24 May 1560, Owari
    fixture[29] = 24
    path.write_bytes(fixture)
    trace = play(
        exe,
        run,
        [
            (18000, 320, 142),
            (20000, ENTER),
            (25800, ENTER),
            (27500, ENTER),
            (30100, 345, 420),
            (31600, 345, 271),
            (33500, ENTER),
            (35000, ENTER),
        ],
        {
            25500: "fd5be96fcafbcab7b11db31c795275091cfc751b025864cdb9519ab8c893e5d6",
            31000: "7ba6a8f839329e4535baf640d8704c7e2167b3e857fba19d1323c6a6646a1200",
            32500: "952c7c7987f3d2bc58c6822ddda5c2fd6f0308470c8c1c6e372916704566a70f",
            34500: "14c4e7d4d3986e2a8db64b74ca9896eca11b0e3145518ec09ef5d268f30c0fc9",
            36500: "3ecaefb48be91eb8b3dd749ecb712047e5aeac8826b27c132c9fa6bd9350959a",
        },
        36600,
    )
    assert "rb+ SAVE.DAT" in trace, trace
    saved = path.read_bytes()
    assert len(saved) == smoke.SAVE_SIZE and saved[:5] == bytes([1, 0, 0, 0, 1])
    assert saved[21:25] == fixture[5:9] and saved[25:-24314] == fixture[25:-24314]
    assert saved[-24314:] != fixture[-24314:]
    # Load the newly written fifth slot and exit without saving again.
    trace = play(
        exe,
        run,
        [
            (18000, 320, 142),
            (20000, 312, 304),
            (26500, 345, 420),
            (28500, 346, 382),
            (31000, 552, 416),
            (33000, 517, 416),
        ],
        {
            19000: "d46bd07dcbf89a4f0fe6f0c87b3937331eecddb2998b61fcc2e894933ef69160",
            24500: "3841429c244c0d4615a9763293c15ef52db19c2dab8ff8ea1ae435bead8f428c",
            32200: "6826e974c9214c874d8d55ed8ce5bb704bc2c9f29b41da73f72f6836ab289d54",
        },
        40000,
    )
    assert path.read_bytes() == saved and "rb save.dat" in trace, trace
    assert "exit 3 4c00" in trace and "exit 0 4c00" in trace, trace
    assert "vector 08=f000:0008" in trace, trace
    print("Verified slot five save, reload, clean exit and IRQ0 restoration")


def check(exe, game, work):
    compare_rules(exe, game)
    run = smoke.check(exe, game, work)
    campaign(exe, run)
    save_and_restart(exe, run)
    scenes.check(exe, game, work, (run / "save.dat").read_bytes())
    if replay.coverage_dir is not None:
        endings(exe, game, work)


def endings(exe, game, work):
    # END:7166 checks a five-byte record. With a zero payload the final
    # big-endian word is (variant + 1) * 1102h. Variant 8 retains a
    # different pair of drawing callbacks.
    for variant, expected in (
        (0, "64ec1033815384b45f7f311328fa2422d41e45bb3921f1f89466ac11192702a4"),
        (8, "e2d6a447b0d1a3be325bea955963bf2c03c12138f80c5cad39ab3b824696ec1a"),
    ):
        run = replay.directory(work, "ending-")
        smoke.package_assets(game, run)
        status = run / "end.sta"
        status.write_bytes(bytes([variant, 0, 0]) + ((variant + 1) * 0x1102).to_bytes(2, "big"))
        events = "0 e 0 0 1\n10000 k 0 0 28\n10080 k 0 0 156\n"
        for t in range(15000, 540000, 1500):
            if t in (21000, 51000, 141000):
                events += f"{t} f 0 0 {t}\n"
            events += f"{t} k 0 0 28\n{t + 80} k 0 0 156\n"
        trace = replay.replay(exe, run, events, timeout=180)
        assert "frame 141000 module 4 " in trace and "failed" not in trace
        assert "exit 0 4c00" in trace.partition("exit 4 4c00")[2]
        assert "rb end.sta " in trace and not status.exists()
        assert hashlib.sha256((run / "frame21000.raw").read_bytes()).hexdigest() == expected
