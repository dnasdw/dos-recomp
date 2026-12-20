"""Regression routes through the original menus, boards and saved positions."""

import struct
from concurrent.futures import ThreadPoolExecutor

from . import reference, scenarios, smoke
from .saves import unpack
from .smoke import BOARD, LOAD, TITLE, play, stage


def automatic(start):
    """Select high speed, then transfer the current turn to the computer."""
    return ((start, 295, 8), (start + 500, 295, 82), (start + 1000, 276, 140),
            (start + 2000, 295, 8), (start + 2500, 293, 102))


def multiplayer(y):
    actions = TITLE + (
        (17000, 160, 173), (17800, 246, y),
        (19000, 160, 137), (20000, 160, 155), (22000, 160, 137),
        (23000, 160, 155), (25000, 160, 137), (26000, 160, 155),
        (28000, 160, 137), (30000, 160, 191),
    ) + automatic(43000)
    for start in (65000, 86000, 110000):
        actions += ((start, 295, 8), (start + 500, 293, 102))
    return actions


def balances(saved, cash, bank):
    """Edit the two literal runs in the first RLE stream of our own Taiwan save."""
    data = bytearray(saved)
    assert data[0] == 0xFD and struct.unpack_from("<H", data, 5)[0] == len(data) - 7
    assert struct.unpack_from("<HH", data, 7) == (16, 111)
    for offset, amounts in ((0x2A, cash), (0x3B, bank)):
        assert data[offset - 1] == 0x8D and data[offset + 14:offset + 16] == b"\x09\0"
        # Six 32-bit amounts. The fourth high word and two unused players
        # share a ten-byte zero run. Never write into its control byte.
        for i, amount in enumerate(amounts):
            struct.pack_into("<H" if i == 3 else "<I", data, offset + 4 * i, amount)
    return data


def routes(game, saved, second_day):
    # Run the three long games first so shorter cases can finish alongside them.
    yield multiplayer(54), {
        90000: "fa69c4ee9be9abc8", 300000: "bfa41f6b3eabc188", 790000: "b173c7e8ef5f0276",
        850000: "2074d2946be537c2", 1120000: "d7519d32032878dd", 1500000: "a3c0ea1194abef33",
    }, None, "rb PART2.PAK"
    yield multiplayer(72), {
        117000: "835e0311b8ae6819", 490000: "e9787ae62973a789", 770000: "d16f7c828711cb72",
        850000: "2148082be37e9efc", 1120000: "ec26bc3f3d2d1b94", 1500000: "7405ec2d1ba91e90",
    }, None, "rb PART3.PAK"
    yield BOARD + automatic(28000), {
        86000: "68e3ae843d12a6b8", 300000: "dd302d594f40dc80", 650000: "0eceb09a9c5f3ae6",
        850000: "ec905aa80796b7db", 1120000: "9c0ef539435fb694", 1500000: "b5380367d30be6e2",
    }, None, "rb 777.PIX"
    yield from scenarios.boards(game, saved, LOAD + automatic(31000))
    # Bankruptcy, digitized speech, tax and a sleeping player.
    yield LOAD + automatic(31000), {
        150000: "f15716be1228fc40", 400000: "4040e552dda534f2",
    }, balances(saved, (10000000, 100, 100, 100), (10000000, 0, 0, 0)), "PCM 62150 15479"
    yield LOAD + automatic(31000), {
        250000: "c468d9629d0ee81f", 400000: "019724b25d20cb46",
    }, balances(saved, (1,) * 4, (0,) * 4), "rb SAY1.PXX"

    # Uninterrupted Softstar animation, title help, cards and character introductions.
    yield (), {1000: "866a21576862ac6e", 10000: "9578488c1e9831b1",
               40000: "e0af0de41269cb56"}, None, "rb KATO.P"
    help_menu = TITLE + ((17000, 160, 192), (24500, 28))
    yield help_menu + ((26100, 94, 69),), {
        39000: "2b5c962cc3501071", 55000: "9b7966e97d01a095",
    }, None, "rb RICHM.RIX"
    yield help_menu + ((26100, 91, 86), (31500, 28)), {
        27000: "b60576cc420ad990", 37000: "f24466e294640593",
    }, None, "rb RICHM.RIX"
    yield help_menu + ((26100, 91, 104),), {33000: "2bdb895cabb4fceb"}, None, "rb BP1.PXX"

    yield BOARD + ((28100, 123, 10), (32000, 242, 108)), {36500: "012304e0745ecc4e"}, None, "rb RICHA.RIX"
    # At 2,199 cash the game refuses the 2,200 lot. At 2,200 it offers to sell.
    roll = LOAD + ((31000, 121, 8),)
    yield roll, {34000: "2d90dd19c4ed35c0"}, balances(saved, (2199,), (0,)), "rb SAVE_1.DSK"
    yield roll + ((38000, 240, 94),), {
        34000: "a213fb664ffc577d", 39000: "52072fec81b44c23",
    }, balances(saved, (2200,), (0,)), "rb SAVE_1.DSK"
    # A different roll visits the bank. Deposit 1,981 and keep 220.
    yield roll + ((37200, 242, 57), (38000, 229, 145), (39000, 262, 145)), {
        38500: "d6b0df0431e4f255", 45000: "b2b8e4623b5a9820",
    }, balances(saved, (2201,), (0,)), "rb SAVE_1.DSK"

    yield BOARD + (
        (28000, 165, 8), (28500, 169, 28), (29500, 170, 72), (30000, 165, 8),
        (30500, 169, 47), (31500, 220, 82), (32000, 165, 8), (32500, 169, 64),
        (33500, 169, 68), (34500, 169, 68), (35000, 165, 8), (35500, 169, 81),
        (36500, 210, 36), (37000, 211, 8),
    ), {31000: "fdb46bcf525bf720", 33000: "0160ea4b32d034a8", 34000: "e68a82c9f77a5f2b",
        36000: "ae60d9ff16cc5959", 37500: "9184ea521ba71014"}, None, "rb WOR.PAK"
    yield BOARD + ((28000, 165, 8), (28500, 169, 47)), {
        29000: "f0ee860315a9b795",
    }, None, "rb MA.PXX"
    yield BOARD + (
        (28000, 295, 8), (28500, 295, 66), (30000, 28), (35500, 162, 154),
    ), {34000: "140686e67cf89fbb", 49000: "42b15da086b32d8a"}, None, "rb RICHB.RIX"

    # Change the sound, music and speed settings, then restore audio.
    yield BOARD + (
        (28000, 295, 8), (28500, 295, 28), (28800, 265, 75), (29500, 295, 8),
        (30000, 295, 46), (30300, 265, 74), (31000, 295, 8), (31500, 295, 82),
        (31800, 267, 103), (32500, 295, 8), (33000, 295, 28), (33400, 264, 91),
        (34100, 295, 8), (34600, 295, 46), (35000, 264, 94),
    ), {30600: "2d01afe5716067eb", 35500: "d4bd569e7db48870"}, None, "rb RICHA.RIX"
    # Try both directions in the character selector with the M and Z keys.
    for key, portrait, board in ((50, "6ba79d4599d9f845", "979a60f768f99419"),
                                 (44, "6ccca0d4f2ad9b32", "bcd992cce8c18d9e")):
        yield TITLE + (
            (16800, key), (17000, 160, 173), (17800, 246, 54), (19200, 160, 155),
            (21000, 160, 173), (23400, 160, 137), (25000, 160, 155), (27000, 160, 137),
            (29000, 160, 155), (30800, 160, 137), (32800, 160, 191), (48000, 121, 8),
        ), {30500: portrait, 50800: board}, None, "rb PART2.PAK"
    yield TITLE + (
        (17000, 160, 173), (17800, 246, 34), (19000, 161, 154), (21000, 163, 172),
        (23000, 161, 137), (25000, 160, 192),
    ), {20500: "96348651c32ee753", 25600: "e1e65dee2d34b5e4"}, None, "rb PHEAD.PXX"

    yield from scenarios.destinations(saved)
    yield from scenarios.cards(saved, second_day)


def check(exe, game, work):
    reference.check(game)
    saved = (smoke.check(exe, game, work) / "SAVE_1.DSK").read_bytes()

    # Buy the first lot, let three opponents play, then save the new position.
    run = stage(game, work)
    trace = play(exe, run, BOARD + (
        (28100, 123, 10), (32000, 241, 92), (58000, 251, 8), (58500, 278, 30),
        (59000, 265, 67),
    ), {32500: "0d23fc60364529a7", 59500: "6695a3e8efeddc80"})
    assert "rb+ SAVE_1.DSK" in trace
    second_day = (run / "SAVE_1.DSK").read_bytes()
    sections = unpack(second_day)
    assert struct.unpack_from("<I", sections[0])[0] == 22800
    assert struct.unpack_from("<H", sections[6], 202)[0] == 2

    def verify(case):
        actions, frames, slot, marker = case
        run = stage(game, work)
        if slot is not None:
            (run / "SAVE_1.DSK").write_bytes(slot)
        trace = play(exe, run, actions, frames, exiting=marker == "exit 4c00")
        assert marker in trace, trace

    with ThreadPoolExecutor(max_workers=7) as pool:
        list(pool.map(verify, routes(game, saved, second_day)))
