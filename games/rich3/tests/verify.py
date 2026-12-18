"""Compare DOS currency and date routines and replay Richman 3 board scenarios."""

import re
import struct
import subprocess
from concurrent.futures import ThreadPoolExecutor

from unicorn import UC_ARCH_X86, UC_MODE_16, Uc
from unicorn.x86_const import (
    UC_X86_REG_CS,
    UC_X86_REG_DS,
    UC_X86_REG_EFLAGS,
    UC_X86_REG_IP,
    UC_X86_REG_SP,
    UC_X86_REG_SS,
)

from common import replay
from common.dos import checked_file

from ..generate import BASE, HASHES, unpack
from . import checkpoints, smoke

DAY_TWO = "9d784bd237653d6d47de3efc7745fc25e68fd917505b124bd11e59d3085444c1"


def compare_prices(exe, data):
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


def next_date(data, date):
    # DOS callee receives the offset of the day increment on the stack.
    cs, ss = 0x1AC5, 0x3A35
    machine = Uc(UC_ARCH_X86, UC_MODE_16)
    machine.mem_map(0, 0x100000)
    machine.mem_write(BASE * 16, data)
    machine.reg_write(UC_X86_REG_CS, cs)
    machine.reg_write(UC_X86_REG_SS, ss)
    machine.reg_write(UC_X86_REG_DS, ss)
    machine.reg_write(UC_X86_REG_SP, 0xEFFA)
    base = ss * 16
    machine.mem_write(base + 0xEFFA, struct.pack("<3H", 0xFFFF, cs, 0x11E))
    machine.mem_write(base + 0x11E, struct.pack("<H", 1))
    machine.mem_write(base + 0x202, struct.pack("<4H", *date))
    machine.mem_write(base + 0x594, struct.pack("<H", ss))
    machine.mem_write(base + 0x59C, struct.pack("<H", 0x8000))
    # The original routine recalculates February before stepping the date.
    months = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    machine.mem_write(base + 0x8002, struct.pack("<12H", *months))
    machine.emu_start(cs * 16 + 0x33, cs * 16 + 0xFFFF, count=512)
    assert machine.reg_read(UC_X86_REG_SP) == 0xF000
    assert machine.reg_read(UC_X86_REG_IP) == 0xFFFF
    return struct.unpack("<4H", machine.mem_read(base + 0x202, 8))


def check(exe, game, work):
    # The same RICH3.DAT ships with different board resources. Identify the
    # replay revision before relying on pixel hashes and timed clicks.
    checked_file(game, "DATE.BLK", {
        "DATE.BLK": "71e82558769cd1004fca8b0c77de45c190be71d524d2da2582d3411603df1b3c",
    })
    data, *_ = unpack(checked_file(game, "RICH3.DAT", HASHES))
    compare_prices(exe, data)
    for date, expected in checkpoints.BILL_DATES.items():
        assert next_date(data, date) == expected, date
    print(f"Verified {len(checkpoints.BILL_DATES)} DOS date transitions at 1AC5:0033")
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
    loan, shares = transactions(exe, run, saved)
    tuesday = (run / "4.SAV").read_bytes()
    with ThreadPoolExecutor(max_workers=8) as pool:
        routes = pool.submit(roads, exe, run) if replay.coverage_dir is not None else None
        checkpoints.check(pool, exe, game, work, saved, loan, shares, tuesday)
        if routes:
            routes.result()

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
            # Finish the round and save the purchased Stop card in slot four.
            clicks += [(43000, 600, 29), (44000, 485, 166), (45000, 350, 251)]
        else:
            clicks.append((14500, 241, 253))
        trace = smoke.play(exe, run, clicks, frames, 47000 if face == 4 else max(frames))
        assert "rb+ 3.SAV" in trace and path.read_bytes() == slot
        if face == 4:
            assert "wb+ 4.SAV" in trace
            cards(exe, run)


def transactions(exe, run, monday):
    # Reuse Monday's remote die. A roll of one reaches the bank, share
    # offer or station depending only on the starting road position.
    start, result = run / "3.SAV", run / "4.SAV"
    previous = result.read_bytes()
    roll = [
        (600, 375, 295), (1400, 291, 251), (3000, 456, 25), (4300, 245, 315),
        (6200, 162, 308), (7800, 292, 30),
    ]

    def next_day(position, actions, frames, save_at, keys=()):
        slot = bytearray(monday)
        struct.pack_into("<H", slot, 0x2A, position)
        start.write_bytes(slot)
        step = 1100 if position == 28 else 1000
        save = [(save_at, 600, 29), (save_at + step, 485, 166), (save_at + 2 * step, 350, 251)]
        trace = smoke.play(exe, run, roll + actions + save, frames, save_at + 4300, keys=keys)
        assert "rb+ 3.SAV" in trace and "wb+ 4.SAV" in trace
        assert start.read_bytes() == slot
        after = result.read_bytes()
        assert struct.unpack_from("<3H", after, 4) == (1995, 1, 3)
        return after

    # Withdraw or deposit the entire balance. After depositing, apply
    # for credit with zero, seven or the maximum amount on the keypad.
    for option, key, amount, frames in [
        (85, None, 0, {
            18100: "362e1ad6dc98ebd8ee7a64bd4efe862d26e8d011000f4313b8b7449ba551626a",
            50700: "f9b871d770a0a370141309b38432c129998b00d7cd656d28e5569624d89d8b6f",
        }),
        (124, None, 0, {
            18100: "750fa9701b44f26cb3ac7ce94c5eaecbcdc1241bc2642c3c40d21eee7f407402",
            50700: "fd4bd402dd98f9f8ae02d5c813601d962a557e37405b2117bfe26734505e2d4e",
        }),
        (124, 395, 0, {
            26500: "b9a797308b2e9182c6eb783b7d22e9cc1fb406c8a00097c357a8b83a3535a321",
            50700: "fd4bd402dd98f9f8ae02d5c813601d962a557e37405b2117bfe26734505e2d4e",
        }),
        (124, 235, 7, {
            26500: "dcb71345f1ccf4ba0b146926bef28a352e789c22d431bb2c0da9ad533d14b4e2",
            50700: "6ef5ea0fb033d9d1d2416e6b68e7fd39013c825272d7ba85fb4cec86beb13595",
        }),
        (124, 355, 100000, {
            26500: "2ee9085ab6b6672c01f5bbba122e2884f1b332629489e9beb309783ce3f01e02",
            50700: "c296904b4b59a2dc6b2a5ff22b431905b3ca4dca331f4f1664b6a0a176d9ad47",
        }),
    ]:
        actions = [(14500, 415, option), (17100, 355, 211), (18300, 398, 242)]
        keys = [(30300, 1), (30380, 129)]
        if key is None:
            keys += [(22300, 1), (22380, 129)]
            actions.append((25600, 412, 280))
        else:
            actions += [(22300, 188, 122), (25600, key, 211), (27500, 398, 242)]
        after = next_day(28, actions, frames, 51500, keys)
        balances = (199100, 0) if option == 85 else (amount, 199100)
        assert struct.unpack_from("<II", after, 0x4C) == balances
        assert struct.unpack_from("<I", after, 0x5E) == (amount,)
        if amount == 100000:
            loan = after

    # Buy 1,000 shares at 13. Verify both the holding and the cash debit.
    shares = [(14500, 241, 253), (17100, 355, 211), (18300, 398, 242), (20300, 241, 253)]
    after = next_day(18, shares, {
        18100: "f73380584ff898c613165584fa87d94b0678f19aa6bb390c3671d16a79913229",
        19200: "80a8cb3a0fc3bbd2af4efa8e39880e1ab00509d01aca7da479768705fe006e45",
        41500: "d784a7ad9ceccbc7ada79cfae39511ccb867b0ae4bd443e9b59de2fae65a3336",
    }, 43000)
    assert struct.unpack_from("<IH", after, 0x40) == (1000, 13)
    assert struct.unpack_from("<II", after, 0x4C) == (85400, 100700)
    holding = after

    # Taipei, Gongguan and Wanhua have different destination road IDs.
    for y, road, digest in [
        (149, 24, "f4e26e810135dd5c8f23e2a4f843b6ee335ff3e0b26a89cd5aa837284d07f931"),
        (210, 28, "f8d6ff7a3b904fe6c171b162becce5ee2485c47a42d51ca2b9b2cd0b633365a9"),
        (244, 8, "50624a3b293637d729a0f3062653940c08b8cb4ce288cfdaac79c6d4bcde66cf"),
    ]:
        actions = [(14500, 142, y), (17100, 241, 253)]
        after = next_day(24, actions, {41500: digest}, 43000)
        assert struct.unpack_from("<H", after, 0x2A) == (road,)
    result.write_bytes(previous)
    return loan, holding


def cards(exe, run):
    path = run / "4.SAV"
    source = path.read_bytes()
    assert struct.unpack_from("<3H", source, 4) == (1995, 1, 3)
    assert struct.unpack_from("<H", source, 0x6C) == (80,)
    clicks = [
        (600, 375, 295), (1400, 350, 251), (3000, 390, 25), (4300, 130, 150),
        (6000, 246, 253), (7600, 245, 254), (8900, 382, 144),
    ]
    def exchange(card):
        slot = checkpoints.exchange_card(source, card)
        path.write_bytes(slot)
        return slot

    for card, menu, outcome in (
        (1, "b212fe9d508d9941872b40bb16b092063aa854dc363cd656c69d7d937da5e4d9",
         "4935ecd955350aa24f3626a62ff3be8ecb50b0e305a5b3e6d1ca411ce2a4a9c7"),
        (2, "5bde72efb33646ca088b0fe87248e17175c33a12345ad6acc7f8b6e9a205e1ea",
         "04f8361c5b4a16cefca38a854965daede995b499c4fcf01f9f8bd1ece81f64d2"),
        (4, "42251b31b68c78acc6cbfd90fa3495ad4ed5e49433715e98c3d3f9e5d275195f",
         "fa491c7633e20d5656c933ecac92fbf5625a0cc195cf96a4f3f772329c6696ca"),
        (5, "a6a6b3af933d7405698e0b9d0dc81963cd73d7fdeb1a2c9ce76dce620b4bb49c",
         "2df70d76449d3812443450ec0e93b45e7676fecba27bc70779555b618d083815"),
        (6, "7bd1d5b5546f4bebd67ed1aaf134b13a01e5a544c1ea62069784f1f9e065bd92",
         "c7a9a0afda7eb96a5067e4e5e9dea8fa75dc3f16321def5399c806db95ba4d64"),
        (8, "76df8c8c3c1d2f2a264998f07559dacdbd667c21cb81e9e4929fa2125a7bdc0c",
         "c7a9a0afda7eb96a5067e4e5e9dea8fa75dc3f16321def5399c806db95ba4d64"),
        (16, "1a85bcf4a96a5b558b9b829c5b2ca1f81bea6c4f2ec45707430b31a9a527e322",
         "5a70f1cd2c92ffa79337d5816178b6926b9063e5a0d5a06dcdd41c9e8e4f52ce"),
        (23, "05aa5b1de82479040e27d9ef8b5dbcd34a611899523a549625eece4f3d812391",
         "55c605c863e784a70474235407c949590f1cb6fe45ac0aa3978b2880f575735a"),
        (24, "d34798d96a72bf5d1d23935d5703dd06ebe824c4ae6385434b52c2b3feb9d8b5",
         "55c605c863e784a70474235407c949590f1cb6fe45ac0aa3978b2880f575735a"),
        (25, "7cbb2919bf28b5af229fd29c13c6dfdf0654e9f130bf0571dfc423de762c4c60",
         "c7a9a0afda7eb96a5067e4e5e9dea8fa75dc3f16321def5399c806db95ba4d64"),
        (26, "689eafdc0e6ecbe3041e2fb76233892646c1de8e5bfc4de4e2ac9783d684d967",
         "c7a9a0afda7eb96a5067e4e5e9dea8fa75dc3f16321def5399c806db95ba4d64"),
    ):
        slot = exchange(card)
        # The two stock cards open the quote panel before the board returns.
        frames = {4000: menu, 5400 if card in (23, 24) else 10200: outcome}
        trace = smoke.play(exe, run, clicks, frames, 10200)
        assert "rb+ 4.SAV" in trace and path.read_bytes() == slot
    # Follow the target selection with a roll and the next player's turn.
    for card, x, y, selected, outcome in [
        (7, 175, 264, "3a49fcc48dd780906235a19406f55b3371649621d8ae20cc0afa8a067e609c16",
         "580d3fee1985d51b85c6ff73eb76e0e53a681ca5dad78f0c360f131ceb5b02df"),
        (9, 107, 108, "710eb3bd360fe035bcf6f03658e26c2649bb7a4c0da644ccf89a9dc07cb65eb2",
         "c87aa6370995c2dbc022a53edad7597ce53e46e75025529b8ec2732272cf00da"),
        (12, 461, 180, "fe158e466cca622e89bbd1810d9b81abc02f1d721892d84a9731357c36648fc9",
         "8fe02db91f72fb8b5ca570b073cd9131dc4cdfd073f38dfeed9301b712dcad2b"),
    ]:
        slot = exchange(card)
        actions = clicks[:4] + [
            (6100, x, y), (7800, 240, 252), (9900, 383, 146),
            (11900, 290, 30), (19700, 240, 250),
        ]
        trace = smoke.play(exe, run, actions, {7150: selected, 21600: outcome}, 21600)
        assert "rb+ 4.SAV" in trace and path.read_bytes() == slot
    path.write_bytes(source)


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
