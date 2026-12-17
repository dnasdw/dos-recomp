"""Compare the DOS currency routine and replay both sides of a land purchase."""

import re
import struct
import subprocess

from unicorn import UC_ARCH_X86, UC_MODE_16, Uc
from unicorn.x86_const import (
    UC_X86_REG_CS,
    UC_X86_REG_EFLAGS,
    UC_X86_REG_SP,
    UC_X86_REG_SS,
)

from common import replay
from common.dos import checked_file

from ..generate import BASE, HASHES, unpack
from . import smoke

DAY_TWO = "9d784bd237653d6d47de3efc7745fc25e68fd917505b124bd11e59d3085444c1"


def compare_prices(exe, game):
    data, *_ = unpack(checked_file(game, "RICH3.DAT", HASHES))
    machine = Uc(UC_ARCH_X86, UC_MODE_16)
    machine.mem_map(0, 0x100000)
    machine.mem_write(BASE * 16, data)
    cs, ss = 0x2A7E, 0x3A35
    values = (
        0,
        1599,
        1600,
        1601,
        65535,
        65536,
        100000,
        0x7FFFFFFF,
        0x80000000,
        0xFFFFFFFF,
    )
    cases = [(a, b) for a in values for b in values]
    lines = subprocess.check_output(
        [exe.with_name("rich3_rules" + exe.suffix)],
        input="".join(f"{a} {b}\n" for a, b in cases),
        text=True,
    ).splitlines()
    for (a, b), line in zip(cases, lines, strict=True):
        machine.reg_write(UC_X86_REG_CS, cs)
        machine.reg_write(UC_X86_REG_SS, ss)
        machine.reg_write(UC_X86_REG_SP, 0xEFF4)
        machine.mem_write(ss * 16 + 0xEFF4, struct.pack("<HHII", 0xFFFF, cs, b, a))
        machine.emu_start(cs * 16 + 0x95, cs * 16 + 0xFFFF, count=32)
        flags = machine.reg_read(UC_X86_REG_EFLAGS) & 0x8C1
        sp = machine.reg_read(UC_X86_REG_SP)
        assert sp == 0xF000 and line == f"{flags} {sp}", (a, b, line, flags, sp)
    print(f"{len(cases)} DOS/native long comparison results matched")


def check(exe, game, work):
    # The same RICH3.DAT ships with different board resources. Identify the
    # replay revision before relying on pixel hashes and timed clicks.
    checked_file(game, "DATE.BLK", {
        "DATE.BLK": "71e82558769cd1004fca8b0c77de45c190be71d524d2da2582d3411603df1b3c",
    })
    compare_prices(exe, game)
    run = smoke.check(exe, game, work)
    trace = smoke.play(
        exe,
        run,
        smoke.START
        + [
            (3000, 290, 30),
            (9900, 241, 253),
            (32500, 600, 29),
            (33000, 485, 166),
            (33500, 228, 251),
        ],
        {
            9000: "d1e5e81b194872e725afb39726835db3ff9c77e8183f0c7770ba51caa0afdc16",
            10050: "f9a0b0335da231a6ed3d43d056812f6aa726cd37be6c07d3009f0c37dc0a84fa",
            32000: DAY_TWO,
        },
        34500,
    )
    assert "wb+ 2.SAV" in trace, trace
    saved = (run / "2.SAV").read_bytes()
    assert struct.unpack_from("<3H", saved, 4) == (1995, 1, 2)
    assert struct.unpack_from("<II", saved, 0x4C) == (98400, 100700)
    trace = smoke.play(
        exe, run, [(600, 375, 295), (1400, 228, 251)], {2500: DAY_TWO}, 2500
    )
    assert "rb+ 2.SAV" in trace and (run / "2.SAV").read_bytes() == saved

    # Move the opening player along the starting road. On reload the next
    # roll lands on Jianguo South Road. Only the cash field differs.
    opening = bytearray((run / "1.SAV").read_bytes())
    struct.pack_into("<H", opening, 0x2A, 30)
    for cash, digest in (
        (1599, "d4089d53d62f344fc856d48dd04763d04732eb7c0905edb3c1c7fa0841b967cd"),
        (1600, "59ea4330578d04619b897605042edc9eae0f77519dc040694a606cb5ae70d2df"),
    ):
        struct.pack_into("<I", opening, 0x4C, cash)
        (run / "3.SAV").write_bytes(opening)
        smoke.play(
            exe,
            run,
            [(600, 375, 295), (1400, 291, 251), (3000, 290, 30)],
            {8500: digest},
            8500,
        )

    board_menus(exe, run, saved)
    if replay.coverage_dir is not None:
        roads(exe, run)

    # Choose two local human players on the other maps.
    for x, time, digest in (
        (306, 5500, "b3dcaa982a5f4708a36dd35c5e41a4d73892ded207676bbfa6142d834a948737"),
        (432, 6000, "0d9f4003a9c064492cf4a9b2b563be46149b2a0432f5bcd889fb21bb5719cc55"),
    ):
        clicks = [
            (600, 252, 287),
            (1400, x, 240),
            (2200, 71, 120),
            (2500, 173, 120),
            (2900, 450, 350),
        ]
        smoke.play(exe, run, clicks, {time: digest}, time)

    # Computer control triggers a voice sample in locked extended memory.
    trace = smoke.play(
        exe, run, smoke.START + [(3100, 600, 29), (4000, 506, 99)], {}, 60000
    )
    assert re.search(r"^PCM [1-9a-f][0-9a-f]{5} [1-9]\d{3,}$", trace, re.MULTILINE), (
        trace
    )
    trace = smoke.play(exe, run, [(650, 501, 281)], {}, 1500)
    assert "vector 08=f000:0008" in trace and "exit 4c00" in trace, trace
    print(
        "Verified purchase threshold, next day, reload, multiplayer boards, computer control, PCM and exit"
    )


def board_menus(exe, run, saved):
    # The two real saves straddle the Sunday market closure. Move the
    # player to the same road position in each and open the quote screen.
    path = run / "3.SAV"
    load = [(600, 375, 295), (1400, 291, 251)]
    for day, source, rows in (
        (1, (run / "1.SAV").read_bytes(), {
            90: "7d48ec2165b6716904cc656c3a735b54c3428de5b997c51d7a6b36b1431d1dd4",
            133: "8a35d1be3ecec1477592eaf0d7d3532e114374dc36956885060cfa8dec5a0355",
            184: "26a3583d6667b3b9cb377feb3ada5da7a16f410230eb11af5082cef4dd6cd5a8",
            232: "91e99c010603581f4cc11c9ef47a5bb0cded979a93828f568c1bbe943f4d9718",
        }),
        (2, saved, {
            90: "726413d6a00daafd5e8d37264664527747d808a66e770267a362ae35a48787d3",
        }),
    ):
        slot = bytearray(source)
        assert struct.unpack_from("<3H", slot, 4) == (1995, 1, day)
        struct.pack_into("<H", slot, 0x2A, 30)
        path.write_bytes(slot)
        for y, digest in rows.items():
            clicks = load + [(3000, 520, 25), (4200, 525, y)]
            end = 5600 if day == 1 else 5900
            trace = smoke.play(exe, run, clicks, {end: digest}, end)
            assert "rb+ 3.SAV" in trace and path.read_bytes() == slot

    # Select the remote die and the robot from the second day's inventory.
    for x, digest in (
        (245, "dffe26120f37fab3d0c63dd856fb8c71cade417336d5161146ebfed810e60db1"),
        (345, "d0413d82e410e988e5b6850effba2f15b0340cfd5c7f69b3e69396307021e82c"),
    ):
        clicks = load + [(3000, 456, 25), (4300, x, 315)]
        trace = smoke.play(exe, run, clicks, {6100: digest}, 6100)
        assert "rb+ 3.SAV" in trace and path.read_bytes() == slot
        if x == 345:
            assert "rb BB.MKF" in trace

    # On Monday, use the remote die to land at a property or the card
    # shop. Spend 20 of the 100 points on a Stop card and leave the shop.
    for face, frames in (
        (1, {
            13800: "2b5a389a04b2c7c4e4bf72f4ca6bea3f6e5a8df93af4ffb7fcd811d78790a123",
            17800: "796dba37b7ee9a158b89d1064767d63c1042f11cfe8183a129e156cc1138fd4d",
        }),
        (4, {
            14000: "1752541bd2646ed86cbbec651d63708fc6b23d795418399ed0a96447af0f1694",
            15400: "972dc617328d6f35075a38445eaa4b28aa4ff655d6d4f927e25f2a674b4abbd3",
        }),
    ):
        clicks = load + [
            (3000, 456, 25), (4300, 245, 315), (6200, 162 + (face - 1) * 48, 308),
            (7800, 292, 30),
        ]
        if face == 4:
            clicks += [(12900, 63, 381), (14600, 241, 253)]
        else:
            clicks.append((14500, 241, 253))
        trace = smoke.play(exe, run, clicks, frames, max(frames))
        assert "rb+ 3.SAV" in trace and path.read_bytes() == slot


def roads(exe, run):
    # Change only the first player's road position. Replay the same roll
    # manually or turn on computer control and let all players act for 12 min.
    opening = bytearray((run / "1.SAV").read_bytes())
    load = [(600, 375, 295), (1400, 291, 251)]
    for auto, position, digest in (
        (False, 0, "aca6ff59f452fa3914fc36d0e8b06da947c9720617e0f0616d2bc410665f2e8a"),
        (False, 8, "233fa5dd04f95affe09e97508017bb70c4b04180d754cab6a82bb2d2de70a1d4"),
        (False, 14, "c02f9150b8c95a198d31d584e7fe470dd279e01b2bdde25684c76c85f4bc0b73"),
        (False, 18, "aa20610aa13c3be2128ab0eb9542b4ef35508565593e20f76db4168c05830ddb"),
        (False, 20, "24fd2e5af5c9c9409f742f3b5fceb73e732da80d899fd38b8e90f63620683c2f"),
        (False, 24, "c4f6a83f6bb56ad8034efcdb05c7dc9613095d728e2c3756c1241b112e70b1b9"),
        (False, 36, "a0aa4d68ca4ea80e0ac02c319b623f0794f153290fa2526eb0a0d09c7cd6e4be"),
        (False, 78, "f980ddc1dccf1fb67bb9d654b948025413b1de086c329290d743c29a357bc8ab"),
        (True, 0, "52c36a8d75ae0df7e0f081f1e748e4ef6fd5f19973c8a8f944253ca23fff7277"),
        (True, 12, "76f69cdc44e3a2272db5934b5d20dd42f95e156bbfe65efcc38c335c841f07ed"),
        (True, 30, "7a8dfcbc02b3c94f6b3be3f14bbba1a75ea6b6f21b25d53ecf40a17b26ef531f"),
    ):
        struct.pack_into("<H", opening, 0x2A, position)
        path = run / "3.SAV"
        path.write_bytes(opening)
        if auto:
            actions = [(3100, 600, 29), (4000, 506, 99)]
            end = 720000
        else:
            actions = [(3000, 290, 30), (9900, 241, 253)]
            end = 15500
        # The reference installation lacks the optional PVS animations.
        # Check the exact probes and the board after the fallback.
        missing = ()
        if auto:
            missing = ("rb Msa.PVS failed", "rb Msb.PVS failed")
            if position == 12:
                missing = ("rb ACA.PVS failed",) * 2 + missing
        trace = smoke.play(exe, run, load + actions, {end: digest}, end, missing=missing)
        assert "rb+ 3.SAV" in trace and path.read_bytes() == opening
        if auto:
            assert trace.count("rb DATE.BLK") > 10 and "rb SAYWIN.MKF" in trace
