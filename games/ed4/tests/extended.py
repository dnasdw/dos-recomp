"""Continue through the normal menu, then use keyboard input and real saves."""

import struct
from concurrent.futures import ThreadPoolExecutor

from common.dos import word
from common.replay import replay

from .saves import beside, checkpoint, decode, position, stock
from .smoke import check_frame, frame, key, keys, prepare, resume


TALK = key(22500, 72, 300) + key(23000, 28)
BAG = (0x86, 0x87, 0x8D, 0x8E, 0x8F, 0x92, 0x6B, 0x6C, 0x73, 1, 0x21, 0x59, 0x4B)


def suspend(t):
    events = key(t, 1) + keys(t + 1000, [80] * 5)
    events += key(t + 4000, 28) + keys(t + 5000, [80] * 3, 450)
    return events + key(t + 7000, 28) + key(t + 9000, 28) + frame(t + 11000)


def save_after(exe, run, s, events):
    resume(exe, run, s, events, saving=True)
    return decode((run / "SAVE/ED4_S99_.DAT").read_bytes())


def town(game, record, x, y, height=9, facing=2):
    s = checkpoint(game, record, 10)
    return position(s, x, y, height, facing)


def money(s, rose):
    struct.pack_into("<I", s, 0x650, rose)
    return s


def check_commission(exe, game, run, record):
    # Visit the commission desk, take the library job and keep each actual
    # suspend's quest flags and inventory when moving to the next NPC.
    desk = key(22500, 72, 950)
    s = money(town(game, record, 13, 43), 500)
    s[0x9A0] = 1
    events = desk + keys(24500, [28] * 4 + [72, 28, 28, 1, 1], 1050)
    s = save_after(exe, run, s, events + suspend(40000))
    assert s[0x8DF:0x8E1] == bytes((1, 0x20))

    # Revisit the desk before delivering the book. Reuse this suspend for
    # both answers to the withdrawal prompt, then continue the original job.
    for presses, digest in (
        (1, "18dc1ea67623c7a5919c2226a0699b84b8804c3ea119f0df2cf6d6eee302eb6f"),
        (3, "178b22886d7dcfdc1043454e9294460afb4166c6943ad1ad41248e837900e793"),
    ):
        scans = [28] * presses + [72] + [28] * (7 - presses) + [1] * 3
        events = desk + keys(24500, scans, 920) + suspend(43000)
        trace = resume(exe, run, s, events)
        check_frame(run, trace, 54000, 5, digest)

    s = beside(game, s, 14, 11)
    s = save_after(exe, run, s, TALK + keys(24500, [28] * 11, 730) + suspend(38500))
    assert s[0x611] == 0xB7 and s[0x631] == 1

    s = beside(game, s, 16, 1, 4)
    s = save_after(exe, run, s, TALK + keys(24500, [28] * 12, 730) + suspend(37500))
    assert s[0x611] == s[0x631] == 0 and s[0x8E0] == 0x30

    s = beside(game, s, 14, 11)
    s = save_after(exe, run, s, TALK + key(24500, 28) + suspend(37500))
    assert s[0x8DF] == 1 and word(s, 0x650) == 500
    s = town(game, s, 13, 43)
    s = save_after(exe, run, s, desk + keys(24500, [28] * 3, 730) + suspend(37500))
    assert s[0x8DF] == 0 and word(s, 0x650) == 530


def check_shops(exe, game, run, record):
    # The cheapest sword costs 110 Rose. Only the funded case adds it.
    for balance in (109, 110):
        s = money(beside(game, record, 10, 9, 3), balance)
        events = TALK + keys(24500, [80] + [28] * 5, 650)
        events += keys(32000, [1] * 4) + suspend(35000)
        out = save_after(exe, run, s, events)
        bought = int(balance >= 110)
        assert word(out, 0x650) == balance - 110 * bought
        assert out[0x611] == out[0x631] == bought

    # Buy two small restoratives, then sell one from that suspend.
    s = money(beside(game, record, 10, 10), 1000)
    events = TALK + keys(24500, [80, 28, 28, 72, 28, 28], 650)
    s = save_after(exe, run, s, events + keys(31000, [1] * 3, 700) + suspend(36500))
    assert word(s, 0x650) == 980 and s[0x611] == 0x86 and s[0x631] == 2
    events = key(23000, 28) + keys(24500, [80, 80, 28, 80, 28, 28, 28], 650)
    s = save_after(exe, run, s, events + keys(31000, [1] * 3, 700) + suspend(36500))
    assert word(s, 0x650) == 985 and s[0x631] == 1

    # Use the last one on the injured leader from the field menu.
    s[0x6A6] = 30
    events = keys(23000, [1, 80, 28, 80, 28, 80, 28, 28, 28, 1], 550)
    events += keys(33000, [80] * 4) + key(36200, 28) + keys(37400, [80] * 3)
    events += key(39600, 28) + key(41000, 28) + frame(43000)
    s = save_after(exe, run, s, events)
    assert word(s, 0x6A6) == 50 and s[0x631] == 0


def check_guilds(exe, game, run, record):
    # Martial rank changes at level 4. Training points open a reward list.
    # The magic guild uses the second level and its own rank byte.
    for actor, level, points, digest in (
        (4, 3, 0, "d0a64ea87506ee0daf2ad8caa5cabb9bd5469f7d40a59eaf21f973ae411475e7"),
        (4, 4, 100, "0e88604f911112e0fb6648ca4ba01ff76c232aac367ec4e71b0153856c3cb301"),
        (5, 10, 0, "c4c474642170da57d48e15850e06a4ce18c1797bfff9817e309889fab8f694f9"),
    ):
        s = money(beside(game, record, 0x2015, actor), 30000)
        s[0x6A0:0x6A2] = bytes((level, level))
        struct.pack_into("<H", s, 0x658, points)
        trace = resume(exe, run, s, TALK + keys(24500, [28] * 16, 650) + frame(36000))
        check_frame(run, trace, 36000, 5, digest)

    s = money(beside(game, record, 10, 5), 1000)
    trace = resume(exe, run, s, TALK + keys(24500, [28] * 8, 650) + frame(30200))
    check_frame(run, trace, 30200, 5, "cd59da7be4bfa4f4a89a8d1ffdc20e30f9d6f931fb5a4f18ec6842882d15315d")


def check_scenes(exe, game, run, record):
    # Number, stage and zero-based entrance index. In 4019h the priest
    # joins and the map transfers her statistics into the party record.
    for number, stage, entrance, digest in (
        (0x4019, 35, 8, "5217aa0b73230d63d08d0bb017665eda0a98f0c84b0fffcedcb92a6dd91ba8e6"),
        (0x6046, 20, 0, "7f6607e34d9821d4f00f35f2c60b7fb6aef2a0ee42f4723f00b4d34f5a31e4c6"),
        (0x3022, 50, 0, "7890cb4e4d92a8e7f9d5aacb6e8b7ddb2584a828532607adc88fd42bbbe95c08"),
        (0x000E, 20, 9, "6a44e5d45d87430760d9f5c351202ed84e0ae48c9381f224ac6ff3dc4895610d"),
    ):
        s = checkpoint(game, record, number, stage, entrance)
        s[2] &= 0x7F
        s[4] &= 0x7F
        trace = resume(exe, run, s, keys(23000, [28] * 58, 320) + frame(42500))
        check_frame(run, trace, 42500, 5, digest)

    # The boat holds two. Start with a third member for the farewell text.
    s = checkpoint(game, record, 0x3022, 73)
    s[2] &= 0x7F
    s[0x661:0x663] = bytes((1, 2))
    trace = resume(exe, run, s, keys(23000, [28] * 38, 370) + frame(38000))
    check_frame(run, trace, 38000, 5, "09756f68db1440affdf0a8c5b9bbda6522f2e7115dcadfc1fc2231ede2c46040")


def check_road(exe, game, run, record):
    # Walk south from town into DATA_J. A low-level defeat returns to the
    # title. Continue pressing Enter to start the opening again.
    south = key(22500, 80, 950)
    s = town(game, record, 118, 73, 9, 6)
    s[0x9A0] = 1
    events = south + keys(25000, [28] * 385, 375) + frame(170000)
    trace = resume(exe, run, s, events)
    assert "CD play 27 " in trace and trace.count("overlay 4 ") == 2
    check_frame(run, trace, 170000, 6, "d7796df44752ebb3958d072c3cdb299d146e7010ac5b6437f3e48ad4b6b43b0d")

    # Victory produces a genuine wilderness save. Walk north from it and
    # verify the game restores the town map and the new Pisc balance.
    s = money(town(game, record, 108, 78, 8, 6), 500)
    s[0x9A0] = 1
    struct.pack_into("<BB4H", s, 0x6A0, 50, 50, 999, 500, 999, 500)
    s[0x6AA:0x6B2] = bytes([230] * 8)
    s = save_after(exe, run, s, south + keys(24500, [28] * 108, 380) + suspend(68000))
    assert word(s, 0x12) == 0x902C and word(s, 0x654) == 3
    events = key(23000, 72, 2600) + keys(28000, [28] * 40, 340)
    trace = resume(exe, run, s, key(23000, 80, 2600) + keys(28000, [28] * 40, 340) + frame(42000))
    check_frame(run, trace, 42000, 5, "96a5e837cefadaadc7752fad002a097d015ffee032bd1b69eaa9db3e748bba5a")
    out = save_after(exe, run, s, events + suspend(44000))
    assert word(out, 0x12) == 10 and word(out, 0x654) == 3

    # Repeat the encounter with the companions' original levels and spells.
    for ids, order, hp, mp in (
        ((1, 2, 3), 1, 49, 31),
        ((10, 11, 12), 2, 64, 35),
    ):
        s = stock(money(town(game, record, 118, 73, 9, 6), 500), BAG)
        s[0x661:0x664] = bytes(ids)
        s[0x664:0x668] = bytes(range(4))
        for actor in (0, *ids):
            s[0x9A0 + actor] = order
        events = south + keys(25000, [28] * 330, 375) + frame(151000)
        out = save_after(exe, run, s, events + suspend(152000))
        assert word(out, 0x12) == 0x902C and word(out, 0x654) == 3
        assert (word(out, 0x6A6), word(out, 0x6A8)) == (hp, mp)


def check_battles(exe, game, run, record):
    # Party IDs select 24-byte status records. Combat orders are indexed
    # by character ID, while the four formation bytes index party slots.
    for number, ids, level, orders, digest in (
        (0x6042, (1, 2, 3), 44, (1, 1, 1, 1), "87e52966c1c7685cbbb12719a5ef3dcab64c0882ba701da03464f651261820af"),
        (0x6042, (4, 5, 6), 44, (2, 2, 2, 2), "d0e42fdbc0a0677b15864153376c09c8d35e77f5c796f016a09efab71b33ad16"),
        (0x0033, (1, 2, 3), 14, (1, 1, 1, 1), "425144a8ce8292619f3df61a7c2e22ac38e1b0572cfa4ec963972400af0f3651"),
        (0x0033, (10, 11, 12), 14, (1, 2, 3, 1), "c0f3b762e8d8b02a53720f505b8aa0f40e840b712188a9230ba3492ce19f5738"),
    ):
        if number == 0x6042:
            s = checkpoint(game, record, number, 60, 1)
        else:
            s = checkpoint(game, record, number, 25)
            s[0x20:0x25] = bytes((0xCF, 0x27, 6, 6, 6))
            s[0x26:0x28] = bytes((6, 6))
        stock(s, BAG)
        s[0x661:0x664] = bytes(ids)
        s[0x664:0x668] = bytes(range(4))
        hp, mp = level * 16, level * 8
        for actor, order in zip((0, *ids), orders):
            start = 0x6A0 + 24 * actor
            struct.pack_into("<BB4H", s, start, level, level, hp, mp, hp, mp)
            s[start + 10:start + 17] = bytes([level * 4] * 7)
            s[0x9A0 + actor] = order
        trace = resume(exe, run, s, keys(23000, [28] * 420, 340) + frame(166000))
        check_frame(run, trace, 166000, 5, digest)


def check_party(exe, game, run, record):
    s = stock(record.copy(), BAG)
    s[0x661:0x664] = bytes((1, 2, 3))
    s[0x6A6] = 30
    # Spell lists, weapon selection, formation and system settings.
    for cursor, commands, time, digest in (
        (0, [80, 28, 28, 28, 28], 27160, "4e3997c240283ebfa2bb7f2362c04077bf03a35a9c47127b24e228e8a2e8dec0"),
        (2, [28, 28, 80, 28, 28, 28], 28360, "0a08f584aaf43e8ff4a96383a8369eb4c161edef98aa044ca13d357611272242"),
        (3, [28, 77, 28, 80, 28, 28], 28360, "fd263944425ae94b169a604649f5c11210ee67ba68fcc7c134ae816dd6fbbfc2"),
        (5, [80, 80, 28, 28, 80, 28, 80, 28, 80, 28], 34100, "14e26817a70271791bd09564951110eafd70ac915f53952493ab3269b3d15a2d"),
    ):
        scans = [1] + [80] * cursor + [28] + commands
        events = "".join(key(23000 + i * 600, scan) + frame(23560 + i * 600)
                         for i, scan in enumerate(scans))
        trace = resume(exe, run, s, events + frame(23900 + len(scans) * 600))
        check_frame(run, trace, time, 5, digest)





def check_startup(exe, run):
    # Exercise the original title's stream error handlers on the copy.
    movie = run / "TANDON.TTN"
    original = movie.read_bytes()
    try:
        movie.unlink()
        for absent in (True, False):
            if not absent:
                movie.write_bytes(b"")
            trace = replay(exe, run, frame(6800))
            assert ("rb TANDON.TTN failed" in trace) == absent
            assert "exit 8 4c00" in trace
            check_frame(run, trace, 6800, 4, "1b25b65014993068c9338779b25d683cabd82da64535954268a4a0ad98e686da")
    finally:
        movie.write_bytes(original)

    # Choose the LCD palette, then restore the normal display for later runs.
    config = run / "SAVE/ED4_98.CFG"
    original = config.read_bytes()
    try:
        scans = [80, 80, 28, 28, 77, 80, 28, 77, 80, 28, 77, 80, 28, 1]
        trace = replay(exe, run, keys(15500, scans, 600) + frame(24800))
        check_frame(run, trace, 24800, 4, "f335545877881b81fe089ce9e1b48ddd7c6c8359b386dbc0f00bff89c90af117")
    finally:
        config.write_bytes(original)


def check_origins(exe, game, run, record):
    # Immediately before the map 0006h character questionnaire is scored,
    # vary the answers. Play until control returns and inspect the new save.
    for answers, attributes in (
        (0x10A, "1e231c27291a1c"),
        (0x1A4, "1b1e221e251f27"),
        (0x054, "1e182520222523"),
        (0x040, "2b1f291c1a1f1c"),
    ):
        s = checkpoint(game, record, 6, 95)
        s[0x2A] = 6
        struct.pack_into("<H", s, 0x4B8, answers)
        events = keys(23000, [28] * 360, 300) + suspend(135000)
        out = save_after(exe, run, s, events)
        assert out[0x9C2:0x9C9] == bytes.fromhex(attributes)


def check_commands(exe, game, run, record):
    # Field healing, item details, sorting, companion equipment, slot paging.
    party = stock(record.copy(), BAG)
    party[0x661:0x664] = bytes((1, 2, 3))
    party[0x6A6] = 30
    for cursor, commands, digest in (
        (0, [80, 28, 80, 28, 28, 28], "97e90e1f5f36d7d4f6cf743562a061dc877ca5b97be70697692a130d1b2550eb"),
        (1, [77, 80, 28, 28], "7aeef738cd84a37f71d8d5ccd64f224b7f60b6970e87ccf2f5d03cc59a5c2df8"),
        (1, [80, 28, 80, 80, 28, 77, 28], "fec215391ac78a878f0504b4ae51ae1f7fbd8c0022e0edf4d273557573433dbf"),
        (2, [77, 28, 80, 80, 28], "e7d7b99953ea3f3c694bb77aa06501019aae4095074693f1679a5be5902470ca"),
        (4, [80, 28, 80, 80, 28], "9a7c776a50bc16387fc63eaf797256e68d0681e7a96b9f9bdfefd5e0890e7988"),
        (5, [28, 77, 77, 80, 77], "ccb6687faae1472eb7c18c6e987fd0f0a9e19d8e17da274de72456d7205b4ce2"),
    ):
        scans = [1] + [80] * cursor + [28] + commands + [28] * 5
        trace = resume(exe, run, party, keys(23000, scans, 580) + frame(38000))
        check_frame(run, trace, 38000, 5, digest)

    # Browse swords at the counter without enough money to buy one.
    s = town(game, record, 81, 37, 10)
    events = key(22500, 72, 950) + keys(24500, [28] * 8) + frame(29500)
    trace = resume(exe, run, s, events)
    check_frame(run, trace, 29500, 5, "845e028db79f3b9accbfd45c1f25e84be78eb1dc3b3fdb4ee255fd8c17ce031e")

    # Use a consumable in battle. The turn ends with 420 HP.
    s = checkpoint(game, record, 0x33, 25)
    s[0x20:0x25] = bytes((0xCF, 0x27, 6, 6, 6))
    s[0x26:0x28] = bytes((6, 6))
    struct.pack_into("<BB4H", s, 0x6A0, 50, 50, 999, 500, 400, 500)
    s[0x6AA:0x6B2] = bytes([230] * 8)
    # Select the only usable row after the quest item. Check the effect
    # requested after confirmation, before the next combatant moves.
    for item, sound in (
        (0x6B, 27), (0x6C, 28), (0x6D, 29), (0x6E, 31), (0x73, 32),
        (0x74, 33), (0x75, 34), (0x78, 35), (0x79, 21), (0x8D, 40), (0x8F, 40),
    ):
        events = keys(40000, [77, 28, 80, 28, 28, 28], 700) + frame(46400)
        trace = resume(exe, run, stock(s.copy(), [item]), events)
        assert f"rb effect/{sound:03}.efc " in trace.splitlines()
        assert "frame 46400 module 5 " in trace

    stock(s, BAG)
    events = keys(40000, [77, 28] + [80] * 4 + [28] * 5, 680)
    trace = resume(exe, run, s, events + frame(53500))
    check_frame(run, trace, 53500, 5, "4bedb22bdf1a0fee5e66fd0797c9d627cb5d0da367e07283df4421d485c25668")

    # Three companions with independent orders after the first automatic turn.
    s = money(town(game, record, 108, 78, 8, 6), 500)
    s[0x661:0x664] = bytes((7, 8, 9))
    s[0x9A0] = 1
    events = key(22500, 80, 950) + keys(25000, [28] * 385, 375) + frame(170000)
    # At 172 seconds Esc opens combat commands instead of the field menu.
    trace = resume(exe, run, s, events + suspend(172000))
    check_frame(run, trace, 183000, 5, "af844077541b4c01bbecb373d98f0796f0cf1c398f9d5e19600b6c37c6fbd08c")
    check_frame(run, trace, 170000, 5, "a88d9fbccf2a0770557f852b40d7517a767f83fdf95a39695c533013d0a41fb8")


def check_inn(exe, game, run, record):
    # A four-person stay costs 40 Rose. Compare the refused stay with an
    # exact payment, then load the inn's own persistent checkpoint.
    s = checkpoint(game, record, 0x1003, 14, 2)
    s[0x661:0x664] = bytes((1, 2, 3))
    s[0x6A6] = 13
    events = keys(23000, [28] * 5 + [1, 1], 850) + suspend(41000)
    out = save_after(exe, run, money(s, 39), events)
    assert word(out, 0x650) == 39 and word(out, 0x6A6) == 13

    events = keys(23000, [80, 28, 80, 28, 28], 850)
    events += keys(29000, [28] * 3, 1150) + keys(34000, [1, 1], 1200)
    out = save_after(exe, run, money(s, 500), events + suspend(45000))
    assert out[0x660:0x664] == bytes((0, 1, 3, 0x80)) and out[0x66A] == 5

    events = keys(23000, [28] * 12, 850) + frame(48000)
    trace = resume(exe, run, money(s, 40), events)
    for name in ("ED4_S00_.DAT", "ED4_S000.DAT"):
        assert f"wb+ SAVE/{name} " in trace
        out = decode((run / "SAVE" / name).read_bytes())
        assert word(out, 0x650) == 0 and word(out, 0x6A6) == 64
    trace = replay(exe, run, key(15500, 28) + frame(24000))
    assert trace.count("rb SAVE/ED4_S00_.DAT ") == 2 and "overlay 5 " in trace
    for name in ("ED4_S00_.DAT", "ED4_S000.DAT"):
        (run / "SAVE" / name).unlink()


def check_exchange(exe, game, run, record):
    for pisc in (0, 100):
        s = money(beside(game, record, 10, 9, 3), 200)
        struct.pack_into("<I", s, 0x654, pisc)
        events = TALK + keys(24500, [80] * 3 + [28] * 4 + [1] * 3, 750)
        s = save_after(exe, run, s, events + suspend(38000))
        assert word(s, 0x650) == 200 + pisc * 5 and word(s, 0x654) == 0


def check_chapters(exe, game, run, record):
    # Talk to the high priest with the recruitment flags set.
    # The opposite side of the desk is a separate entrance on this map.
    s = position(checkpoint(game, record, 0x401E, entrance=5), 102, 15, 7)
    s[0x439] = 1
    s[0x438], s[0x43B], s[0x43F], s[0x444], s[0x5BB] = 0xFF, 0x60, 4, 0, 8
    trace = resume(exe, run, s, TALK + keys(24500, [28] * 24, 650) + frame(40500))
    check_frame(run, trace, 40500, 5, "8b34694adfa82039b663d1d6d0f84b40d3bbf1b9f8099f974b57c01452a81265")

    for number, stage, entrance, digest in (
        (0x2014, 147, 8, "8589269c2235da34e478401a1b29ad42d295cdb9ae4aa27222df92ebcfb4483c"),
        (0x202D, 105, 0, "13994a132045a117af7eb3db2b796422576eb0536a965aaeb6eccfa8d62cdb9f"),
        (0x3028, 5, 0, "4f17496e7f1f584acde1bd3c1c942d4cb480840485442ff017bc5a763df24dd2"),
        (0x301E, 65, 0, "c1fa5a7514a57c96c60dec16f344c430aed4aa9f24da46b74471afa3959db0f5"),
    ):
        s = checkpoint(game, record, number, stage, entrance)
        s[0x661:0x664] = bytes((1, 2, 3))
        trace = resume(exe, run, s, keys(23000, [28] * 40, 350) + frame(38000))
        check_frame(run, trace, 38000, 5, digest)

    # Enter the final encounter with weapon 10h. The map callback
    # converts this specific weapon to 67h before starting combat.
    s = checkpoint(game, record, 0x6042, 60, 1)
    s[0x880] = 0x10
    trace = resume(exe, run, s, keys(23000, [28] * 58, 320) + frame(42500))
    check_frame(run, trace, 42500, 5, "5de4fb43042d7003a3bd09403e7144d5c9d1fdbc56b99a3caa044ecc1873ef24")


def check_field_items(exe, game, run, record):
    use = keys(23000, [1, 80, 28, 80, 28, 80, 28, 28], 550)
    s = stock(record.copy(), [0xB4], 1)
    events = use + frame(30600) + key(31000, 75, 5300) + key(37000, 72, 5400)
    events += frame(43000) + key(44000, 77, 9800) + key(54500, 80, 6000)
    events += frame(61000) + key(62000, 1) + frame(63500)
    trace = resume(exe, run, s, events)
    for t, digest in (
        (30600, "487438ff69be766e17491b7eb1b97ccec27e0ecb8baf69e5b457a070dddef24d"),
        (43000, "dec5f0df7671fbabed3fd4f42878e8f9ae4d4a97da48f371d7789bc6417458a2"),
        (61000, "14773077fcea44bb03eec419a57256b5c3f242168b7d47e0cf34e4c0c3d11260"),
        (63500, "052a40ef749c731d92384a07dc72127cb423501c40373aaadc52b2fc87781247"),
    ):
        check_frame(run, trace, t, 5, digest)

    s = stock(record.copy(), [0x92], 1)
    events = use + key(27400, 28) + frame(31200) + keys(32000, [28] * 4) + frame(39000)
    trace = resume(exe, run, s, events)
    check_frame(run, trace, 39000, 5, "15a32361b6e5b85618f290af3b762a8de375faea67f1ea423069f5db9f0b60be")
    # The tent also creates persistent saves. Leaving them in place
    # enables Continue and moves the cursor in the next title test.
    for name in ("ED4_S00_.DAT", "ED4_S000.DAT"):
        assert f"wb+ SAVE/{name} " in trace
        slot = run / "SAVE" / name
        out = decode(slot.read_bytes())
        assert out[0x610:0x650] == record[0x610:0x650]
        assert word(out, 0x12) == word(record, 0x12)
        slot.unlink()


def check_transitions(exe, game, run, record):
    # Additional stage-table cases selected for distinct script handlers,
    # transitions and combat paths. Use the entrance's absolute camera bounds.
    for number, stage, entrance, time, digest in (
        (0x100E, 20, 0, 41000, "57501b12c9d1dc51c20fbd40f42ba3d06ee786426c4a417ae8460d52a4ff4a1f"),
        (0x1020, 10, 0, 41000, "42d390994479b52d8839465c5f563f6f60743ea44a9606baaaaa5362b4adb1e5"),
        (0x2000, 5, 0, 38000, "6df3e30ee0d5379003cda23f4fa27dccb307c69c6fea65949a827c007893fc69"),
        (0x200C, 30, 1, 41000, "e37021078751e791132c93392f661beb946e7fcb3db44c290194ce338a43aa08"),
        (0x201C, 35, 0, 41000, "b8413a088a24a333980a06d814cee7a58e441dff0a978789cabe8329da66125b"),
        (0x201E, 10, 0, 41000, "8cc97dc1ba97c8b7095cbaece4b3c31be286942b45ccd69bc819f48f33c41ec1"),
        (0x2025, 45, 0, 41000, "b0206e5b737210b1b89e552d5bc58d85e07bbd72248286e36ec99b59cf7d7785"),
        (0x2031, 20, 1, 41000, "1cf7a3015c12b55288d069bfca7d2280611b2c8cc1743b4e922dc505c02aea7a"),
        (0x3027, 10, 0, 41000, "e83fa76582984ab06305e3b5c1152218753149075fe8563a3ded32c32bb15e27"),
        (0x302A, 20, 0, 38000, "d8b3ceb53e920bab55531a0574999aaa9b32f9fad0fd6517f01149bde145d207"),
        (0x401C, 10, 0, 38000, "19e72f17a6dd3050a0d40f64da53ffc51cf3a001443dcf47bbf1bdf7fa712939"),
        (0x402F, 10, 0, 38000, "c1ec3f3c5256072279c4742517bb4290c99846c92d19bbf4bd9ad899c3d8b782"),
        (0x500E, 155, 1, 38000, "7d9ebff63458201293459efa0271d1f504fa77482550d3bd7248f52696685a07"),
        (0x502E, 20, 0, 38000, "79732523fef8ce8c8cc9f2bc16b8a914da800997458642af89ad1481b8d803ba"),
        (0x5033, 32, 0, 38000, "6af14e1507cbe825c48f7469782e512ac6b83ee593cbf526c7ad05f10f9f6161"),
        (0x6005, 10, 0, 41000, "29129b22423c5a76abf40678eab5337477cac04d208ab895dae3ad9d8eebfd7b"),
        (0x6013, 10, 0, 38000, "5a333bc5b6dd501a93551912e3cfbe4aea83e0c2dda1331c80b67a81e6d664a0"),
        (0x6013, 50, 0, 38000, "06cedc66ec07660f079da168f3131278043a53a961d024b7ba3b1753d3c7fade"),
    ):
        s = checkpoint(game, record, number, stage, entrance)
        s[2] &= 0x7F
        s[4] &= 0x7F
        s[0x661:0x664] = bytes((1, 2, 3))
        count, step = (40, 350) if time == 38000 else (50, 345)
        trace = resume(exe, run, s, keys(23000, [28] * count, step) + frame(time))
        check_frame(run, trace, time, 5, digest)


def check_limits(exe, game, run, record):
    # Buy one restorative with room in the stack, a capped stack, or no
    # free slots. A rejected transaction leaves money and inventory intact.
    for count in (9, 10, 32):
        s = money(beside(game, record, 10, 10), 1000)
        if count == 32:
            stock(s, range(1, 32))
        else:
            stock(s, [0x86], count)
        events = TALK + keys(24500, [80] + [28] * 5, 650)
        if count == 9:
            events += keys(32000, [1] * 4) + suspend(35000)
        else:
            events += keys(32500, [1] * 7, 720) + suspend(41500)
        out = save_after(exe, run, s, events)
        if count == 9:
            assert word(out, 0x650) == 990 and out[0x631] == 10
        else:
            assert out[0x610:0x654] == s[0x610:0x654]

    # With all 32 slots occupied, changing swords needs to free a slot
    # for sword 2. Equipping the last copy of sword 1 makes room.
    for count in (1, 2):
        s = stock(record.copy(), (1, *range(3, 33)), count)
        s[0x880] = 2
        events = keys(23000, [1, 80, 80, 28, 28, 80, 28, 28, 28, 1, 1, 1], 620)
        out = save_after(exe, run, s, events + frame(33800) + suspend(35000))
        if count == 1:
            assert out[0x880] == 1 and out[0x611:0x630] == bytes((*range(3, 33), 2))
        else:
            assert out[0x880] == 2 and out[0x610:0x650] == s[0x610:0x650]


def check_alternatives(exe, game, run, record):
    # Browse the shop's item details, sell and exchange menus.
    for actor, row, digest in (
        (10, 0, "67f25b2f6f51ff83427ef4bd017155633df6c737a7329cd244b1a1de4c36e219"),
        (10, 3, "dc8d78384ee11248ebcd3bf9a5f06e61a9a0f20c7ac10a3413f55a86c053cf26"),
        (9, 2, "235476eaf59b7346eacf48c84eb9456918f72bfce0527b8fadbffc126236f765"),
    ):
        s = money(beside(game, record, 10, actor, 3 if actor == 9 else 2), 30000)
        events = TALK + keys(24500, [80] * row + [28] * 8, 650) + frame(33000)
        trace = resume(exe, run, s, events)
        check_frame(run, trace, 33000, 5, digest)

    # Cancel at two different depths of the martial guild reward menu.
    s = money(beside(game, record, 0x2015, 4), 30000)
    s[0x6A0:0x6A2] = bytes((4, 4))
    struct.pack_into("<H", s, 0x658, 100)
    for presses, digest in (
        (2, "d8cce1c2b7bae6fe5437721a12604232f6d3e36a81b4aa6021a8e932cc232d84"),
        (5, "751168be539caf90ca2f20b614b732009fd07dccb50eeafaca077c3d308bd1c9"),
    ):
        events = TALK + keys(24500, [28] * presses + [1] * 3, 800) + frame(34500)
        trace = resume(exe, run, s, events)
        check_frame(run, trace, 34500, 5, digest)

    # Back out of companion selection and leave via the inn's last row.
    s = money(checkpoint(game, record, 0x1003, 14, 2), 500)
    s[0x661:0x664] = bytes((1, 2, 3))
    s[0x6A6] = 13
    trace = resume(exe, run, s, keys(23000, [80, 28, 28] + [1] * 4, 850) + frame(34000))
    check_frame(run, trace, 34000, 5, "f8927f13c1ea1bf77e284dc723287c68283a393f6dab9786b65a7b61327a878c")
    trace = resume(exe, run, s, keys(23000, [80, 80] + [28] * 7, 800) + frame(35000))
    check_frame(run, trace, 35000, 5, "0f9efbade813acbe5ae00c1dc31f16da8f780b5e4d1a6c6f40990f4d12102e39")

    # A three-member party takes the same road with members 1 and 3.
    s = stock(money(town(game, record, 118, 73, 9, 6), 500), BAG)
    s[0x661:0x663] = bytes((1, 3))
    s[0x664:0x667] = bytes(range(3))
    for actor in (0, 1, 3):
        at = 0x6A0 + 24 * actor
        struct.pack_into("<BB4H", s, at, 5, 5, 80, 40, 80, 40)
        s[at + 10:at + 17] = bytes([20] * 7)
        s[0x9A0 + actor] = 2
    events = key(22500, 80, 950) + keys(25000, [28] * 330, 375) + frame(151000)
    out = save_after(exe, run, s, events + suspend(152000))
    assert word(out, 0x12) == 0x902C and word(out, 0x654) == 2
    assert word(out, 0x6A6) == 60 and word(out, 0x6A8) == 28


def check_more(exe, game, run, record):
    check_startup(exe, run)
    # Long runs can overlap, but groups must never share a save or replay file.
    groups = (
        (check_commission, check_shops, check_limits, check_guilds, check_inn, check_exchange),
        (check_road, check_origins, check_battles),
        (check_commands, check_party, check_field_items, check_alternatives),
        (check_scenes, check_chapters, check_transitions),
    )

    def play_group(tests):
        copy = prepare(game, run.parent)
        for test in tests:
            test(exe, game, copy, record)
            print(f"ED4 {test.__name__} passed", flush=True)

    with ThreadPoolExecutor(max_workers=len(groups)) as pool:
        list(pool.map(play_group, groups))
