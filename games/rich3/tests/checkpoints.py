"""Replay prepared saves using only the title, board menus and normal controls."""

import struct
import threading

from common import replay
from common.dos import word

from ..generate import package_assets
from . import smoke

LOAD = [(600, 375, 295), (1400, 291, 251)]
GO = [(3200, 290, 29)]
ONE = [(3000, 456, 25), (4300, 245, 315), (6200, 162, 308), (7800, 292, 30)]
SETUP = struct.pack("<4H", 1, 1, 5, 0x220)


def position(source, x, y, direction):
    slot = bytearray(source)
    struct.pack_into("<3H", slot, 0x2A, x, y, direction)
    return slot


class Replays:
    """Each group owns a fresh installation. Archive writable files between launches."""

    def __init__(self, exe, game, work):
        self.exe = exe
        self.run = replay.directory(work, "rich3-checkpoints-")
        package_assets(game, self.run)

    def play(self, name, slot, clicks, frames, until, *, save_at=None, keys=(), missing=(), right_clicks=()):
        run = self.run
        (run / "SETUP.DAT").write_bytes(SETUP)
        if slot is not None:
            assert len(slot) == 21786
            (run / "3.SAV").write_bytes(slot)
            clicks = LOAD + clicks
        if save_at:
            clicks = clicks + [
                (save_at, 600, 29), (save_at + 1000, 485, 166), (save_at + 2000, 351, 251),
            ]
        trace = smoke.play(
            self.exe, run, clicks, frames, until,
            keys=keys, missing=missing, right_clicks=right_clicks,
        )
        if slot is not None:
            assert "rb+ 3.SAV" in trace and (run / "3.SAV").read_bytes() == slot, name
        result = None
        if save_at:
            assert "wb+ 4.SAV" in trace, name
            result = (run / "4.SAV").read_bytes()
            assert len(result) == 21786
        else:
            assert "wb+ 4.SAV" not in trace
        dest = run / name
        dest.mkdir()
        for path in [*run.glob("*.SAV"), *run.glob("frame*.raw"), run / "trace.txt", run / "replay.txt"]:
            path.rename(dest / path.name)
        return result, trace


def finance(group, loan, shares):
    # Revisit the bank on Tuesday with the actual 100,000 loan. Repay
    # zero, seven or the entire principal after withdrawing or depositing.
    assert word(loan, 8) == 3 and struct.unpack_from("<I", loan, 0x5E) == (100000,)
    slot = position(loan, 28, 27, 0)
    for option in (85, 124):
        for key, amount in ((395, 0), (235, 7), (355, 100000)):
            clicks = GO + [
                (14500, 415, option), (17100, 355, 211), (18300, 398, 242),
                (22300, 273, 125), (25600, key, 211), (27500, 398, 242),
            ]
            after, _ = group.play(
                f"repay-{option}-{amount}", slot, clicks, {}, 59100,
                save_at=54600, keys=[(31000, 1), (31100, 129)],
            )
            balance = 299100 - amount
            assert struct.unpack_from("<3H", after, 4) == (1995, 1, 4)
            assert struct.unpack_from("<II", after, 0x4C) == (
                (balance, 0) if option == 85 else (0, balance)
            )
            assert struct.unpack_from("<I", after, 0x5E) == (100000 - amount,)

    # The original offer remains in the player record. Read the live
    # quantity and total cost from the portfolio after the next turn.
    slot = position(shares, 19, 29, 0)
    assert struct.unpack_from("<HH", slot, 0x2A74) == (1000, 13000)
    for action, row, key, cash, quantity, cost in (
        (531, 49, 355, 85400, 1000, 13000),  # No shares of the first company.
        (531, 126, 395, 85400, 1000, 13000),
        (531, 126, 235, 85518, 993, 12909),
        (531, 126, 355, 102300, 0, 0),
        (593, 126, 395, 85400, 1000, 13000),
        (593, 126, 235, 85282, 1007, 13118),
        (593, 126, 355, 69277, 1954, 29123),
    ):
        clicks = GO + [
            (14500, 240, 252), (16500, action, 64), (18500, 84, row),
            (20500, key, 211), (22500, 398, 242), (24700, 240, 252), (27900, 535, 126),
        ]
        after, _ = group.play(
            f"trade-{action}-{row}-{key}", slot, clicks, {}, 67000, save_at=61500,
        )
        assert struct.unpack_from("<3H", after, 4) == (1995, 1, 4)
        assert struct.unpack_from("<II", after, 0x4C) == (cash, 100700)
        assert struct.unpack_from("<HH", after, 0x2A74) == (quantity, cost)

    clicks = GO + [(14500, 240, 252), (16500, 590, 125), (18500, 84, 126)]
    group.play("inquiry", slot, clicks, {
        20000: "b5de36e58980ed7cccb23a8f14c2a56ffa434e1c0770f6140a1977541b6df228",
    }, 22000)
    print("Verified partial and full repayment, share sales, purchases and inquiry")


def openings(group):
    # Use the local game menu to select each board. Keep player one human
    # on load and switch the other local controller to computer control.
    slots = {}
    for board, x, digest in (
        (0, 172, "076add8958ebb50647a887b2da6efac772bc62534eb8e176dac394775285e781"),
        (1, 306, "b3dcaa982a5f4708a36dd35c5e41a4d73892ded207676bbfa6142d834a948737"),
        (2, 432, "0d9f4003a9c064492cf4a9b2b563be46149b2a0432f5bcd889fb21bb5719cc55"),
    ):
        clicks = [
            (600, 252, 287), (1400, x, 240), (2200, 71, 120),
            (2500, 173, 120), (2900, 450, 350),
        ]
        saved, _ = group.play(f"map-{board}", None, clicks, {6100: digest}, 12500, save_at=7900)
        assert word(saved, 0) == board and word(saved, 0x8E) == 1
        slot = bytearray(saved)
        struct.pack_into("<H", slot, 0x8E, 3)
        slots[board] = slot

    # Also play unedited single-player saves with different opponents.
    if replay.coverage_dir is None:
        return slots
    for player, digest in (
        (3, "8f50f14194a5f8dcd82772b5ea53ba6129ad6aedcec17568d744e1985cc2a9ef"),
        (7, "fe3a71a4ae6ffd2645b90ce16c413c382c13fa0b7f80dbdd381088d761ae79e4"),
        (9, "819371119aae96d561501624e2a87449943e3807751a3f3f6bf6de476691eb9e"),
        (11, "056e6d02b6697f40a0d579a6743d6624e8100842bb86503610511f2c6ab6f871"),
        (0, "5e87a753c76ae7ca43c990eef69a4249ce2d0602cda5b231b091725fccce1f44"),
        (1, "e3b154424c6fced1da3be4eae76182b4d5d5c20cc54a3db209585193f8b929d9"),
        (5, "4fbc0a86086f41bd93104a9120292d1152a04a3521c6b69812d3e6290db29050"),
    ):
        x, y = 70 + 102 * (player % 6), 113 + 102 * (player // 6)
        clicks = [(600, 135, 292), (1450, x, y), (1750, 450, 355)]
        saved, _ = group.play(f"single-{player}", None, clicks, {3950: digest}, 8800, save_at=4500)
        slots[f"single-{player}"] = saved
    return slots


# Board or unedited save, first player's funds, other players' funds,
# DATE.BLK reads, optional movie probes, replay length and last frame.
MATCHES = (
    ("single-3", None, None, 57, "ACA ACA ACA ACA Msa Msb ACA ACA",
     1030000, "2552ace242ca415f1496a91d540901f86ca7209822b3038b7899d3af179ddb17"),
    ("single-7", None, None, 62, "ACA ACA Msa Msb",
     1030000, "3cd374413ba227c7631b2a747a6b030e8ec768dfda17f0012bf239474a84c11b"),
    ("single-9", None, None, 58, "ACA ACA Msa Msb ACA ACA ACA ACA",
     1030000, "af00abb8ed10955d8d405703d03a2f4ab71b8374842b333d4670816640769b14"),
    ("single-11", None, None, 60, "ACA ACA ACA ACA Msa Msb ACA ACA",
     1030000, "e4a8fa910d2fd4d3b8bb810cbd11322921a524c1a8ede1763ab4f75f280ca934"),
    (1, 100000, 500, 40, "ACA ACA ACA ACA Msa Msb",
     460000, "981030b0322f0b746bdccfb005a84a2bf75915b17970ea03692579474f1ce7cd"),
    (2, 100000, 500, 42, "Moa Mob ACA ACA",
     460000, "6480ddc196db0a93bdb18e1dd3fd4735c8549c689480c10614f10412fc059c32"),
    (2, 100000, 0, 34, "Moa Mob PASS3-1",
     460000, "f7adc55c87c153f65e944264967d93d338636e5034c931d9acbed39e2b78a454"),
    (0, 800, 800, 37, "ACA ACA ACA ACA Msa Msb",
     670000, "24c43342a706c12421fab6c2950b7e5cfb7f4fc3d41395b2a402acafee3ae2f1"),
    ("monday", None, None, 20, "ACA ACA ACA ACA",
     320000, "1c70515d77742ee98cd0819cb3e81c0e6774e6e1b2675fa765aa26d29abdb2f9"),
    (1, 100000, 100000, 114,
     "ACA ACA ACA ACA ACA ACA Msa Msb ACA ACA ACA ACA ACA ACA Msa Msb ACA ACA Msa Msb",
     2000000, "dfc2375bc0444e9944f860c81cb4b653ae5f69161539d94c7410b3c395ed8ac9"),
    (2, 100000, 100000, 115,
     "ACA ACA Moa Mob Moa Mob ACA ACA Moa Mob ACA ACA ACA ACA",
     2000000, "1946ad12a9d86352365a6a5c9a9e47b5b1f9bd2a6612ac4fb4524b8885ee7d71"),
    (0, 100000, 100000, 106,
     "ACA ACA Msa Msb ACA ACA ACA ACA ACA ACA ACA ACA ACA ACA Msa Msb ACA ACA ACA ACA ACA ACA Msa Msb ACA ACA",
     2000000, "88231a5e2a158afb77cb8eb9763a76fbe2d1747ced56fd5b482d2e49a60f402c"),
    (2, 3000, 3000, 51, "ACA ACA ACA ACA Moa Mob PASS3-1",
     1080000, "ce2647d5b610c47d5c247c975cdb7257b45368dabb748979e26136ee9cfde390"),
    (1, 0, 0, 91, "ACA ACA ACA ACA ACA ACA Msa Msb ACA ACA Msa Msb",
     1080000, "8bb7745951508cd861ef6028b70ecb04d69fc26a02b77bbdc69b5f95aede6511"),
    ("single-5", None, None, 62, "ACA ACA ACA ACA ACA ACA Msa Msb ACA ACA",
     1030000, "8888ec7fe49b518bda3fd6c24cd7cffe5c6c07e605117e693934e31f4ee9e1a0"),
    (0, 100000, 3000, 24, "ACA ACA PASS1-1",
     670000, "ce2647d5b610c47d5c247c975cdb7257b45368dabb748979e26136ee9cfde390"),
    (2, 100000, 3000, 35, "Moa Mob PASS3-1",
     720000, "ce2647d5b610c47d5c247c975cdb7257b45368dabb748979e26136ee9cfde390"),
    (0, 3000, 3000, 23, "ACA ACA",
     600000, "96e61721497202d72ec43cc990bbfffd6ba63f1e32fa227e89c59bb89a1ffa5c"),
    (1, 3000, 3000, 31, "ACA ACA ACA ACA ACA ACA",
     820000, "e12ff5ee11c9c5fd457b8b045a6c2933fb367ccad61eb625d99dc2e9d983f448"),
    ("single-1", None, None, 57, "ACA ACA ACA ACA Msa Msb ACA ACA ACA ACA",
     1030000, "dee2db8bf20ee25ff519e74a10895d635b5cabdcf3cbe0b12e78de13be6f8b41"),
    ("single-0", None, None, 64, "ACA ACA Msa Msb ACA ACA ACA ACA Msa Msb",
     1030000, "71e60fc4d869ccbd8dc480746c13b31448b18461e6ddc08324bfeffb504d6fe0"),
    (1, 100000, 0, 6, "PASS2-1",
     470000, "ce2647d5b610c47d5c247c975cdb7257b45368dabb748979e26136ee9cfde390"),
)


# Retain the 18-minute board positions when extending the even matches.
EVEN_BOARDS = {
    0: "9a9054040b84c5221d97bad4699fcea7fbd4ba922562409c4c493d5af0bb27e2",
    1: "a938aa4c80ca1612e4bbb2ae1a854009b9b791066182647aff56ac075426fcce",
    2: "9a37bea99889e2e2dc33bd3c1715e564394fce3e0728e0172c60aa9f457a07b5",
}


def match(group, slots, case):
    # Set maximum speed through the options menu and let the game's
    # computer players handle decisions, bankruptcies and victory screens.
    clicks = [
        (3100, 600, 29), (4000, 500, 277), (5200, 528, 240),
        (7300, 600, 29), (8500, 506, 99),
    ]
    board, first, others, dates, movies, duration, digest = case
    slot = bytearray(slots[board])
    if first is not None:
        for player, amount in enumerate((first, others, others, others)):
            struct.pack_into("<II", slot, 0x4C + 102 * player, amount, amount)
    missing = tuple(f"rb {name}.PVS failed" for name in movies.split())
    name = f"match-{board}" if first is None else f"match-{board}-{first}-{others}"
    frames = {duration: digest}
    if first == others == 100000:
        frames[1080000] = EVEN_BOARDS[board]
    _, trace = group.play(name, slot, clicks, frames, duration, missing=missing)
    assert trace.count("rb DATE.BLK") == dates, name


def shop(group, monday):
    prices = (25, 100, 25, 30, 30, 15, 150, 80)
    use = (
        (144, 259, "c3244a0be954898f84194c8d6f3197aa1379349b7b351d050072ce34a056f462",
         "8311c15399174dd4e4d14ddbd993dc72b398e4c0000bd91aa39be327d4e65e85"),
        (238, 259, "3ee9c7a3b8a9389e6fbc377b2243eafcdbfb0c8b66f688c4f58198b8c0081e6e",
         "cdec12ecefcbc984e6c01f46ea86d08486c3aac81e978c18ba8954268a73b3ed"),
        (430, 259, "f6c5f496d44609c207c6d6994ea885f5b00f6e4afaab6c92f6d9396e32959137",
         "24d47d9df608631eeed5cc78a69e39a57f2ae4ba4d866f0fa81eb723ed037a16"),
        (141, 317, "4753be1fd6253a6050da4369c02b77abef16e6c8e39344dfb1d8a51879c33360",
         "49d94e4b660d5408c28704b08f7a71f0feb9e14b86320bfd043c2d12335922bc"),
        (241, 317, "283eee048fdadff1482bde1f957b4ebb76b5c62d6d76e1a286c44fa321ea50c2",
         "c3d721b3314d22aa45a67dcf47ce2d85794226c69600ef5c2083a5a9dbb185cc"),
        (343, 316, "79c7bb08e65231d50845026a39e52f527dc60f4895d5308e014650e74163442a",
         "0a3e68acad61fd69f4017667f498030bf429f22c8c19e078232ccac4243cfbd1"),
    )
    cases = [(i, 180) for i in range(8)] + [(6, 149), (6, 150)]
    for item, points in cases:
        slot = position(monday, 20, 20, 1)
        struct.pack_into("<H", slot, 0x6C, points)
        x, y = (47, 118, 195, 252)[item % 4], 83 if item < 4 else 163
        after, _ = group.play(
            f"shop-{item}-{points}", slot, ONE + [(14500, x, y), (16500, 55, 285)],
            {}, 55600, save_at=51000,
        )
        assert word(after, 8) == 3
        bought = points >= prices[item]
        assert word(after, 0x6C) == points - (prices[item] if bought else 0)
        vehicle = {6: 2, 7: 1}.get(item, 0) if bought else 0
        assert (word(after, 0x30), word(after, 0x3C)) == (vehicle, vehicle + 1)
        # The remote die was spent reaching the shop.
        inventory = [0, 0, 1, 1, 0, 1]
        if item < 6:
            inventory[item] += 1
        assert [word(after, 0x5322 + 14 * i) for i in range(6)] == inventory
        if item < 6:
            x, y, selected, outcome = use[item]
            clicks = [
                (3000, 456, 25), (4300, x, y), (6600, 384, 188),
                (8400, 240, 252), (11000, 290, 30),
            ]
            group.play(f"use-{item}", after, clicks, {7890: selected, 20400: outcome}, 20600)

    for key, amount, digest in (
        (395, 0, "ed1e3e100049d664d904bd10a813a340c0a6a98842230ea0e3d6ed324249d14f"),
        (235, 7, "83bf74d3288c6b7766a68ae1a736b4d0a487a85896984f14756ba4bf904f5626"),
        (355, 100, "bc9a926417fbede5cacd5f2a4e00f049cdf655b9d90fd8a8c1c5cc024e32b28a"),
    ):
        clicks = ONE + [(14500, key, 211), (16500, 398, 242), (18500, 241, 253), (20500, 241, 253)]
        after, _ = group.play(
            f"points-{amount}", position(monday, 10, 29, 2), clicks, {}, 61100, save_at=56500,
        )
        assert word(after, 8) == 3 and word(after, 0x6C) == 100 + amount
        assert struct.unpack_from("<II", after, 0x4C) == (98400 - 100 * amount, 100700)
        group.play(
            f"redeem-{amount}", position(monday, 26, 29, 0), clicks, {18100: digest}, 21500,
        )

    after, _ = group.play(
        "court", position(monday, 21, 40, 1),
        ONE + [(14500, 401, 150), (16500, 456, 293), (18500, 240, 252)],
        {
            21500: "f3da56d1da6c8c94919125742634883e42251dcc06d73d31cb1421c5a7a043a7",
            73600: "db6235c97d03de04d509c11e82b17983a89149819f9405c4dc7cbc1940198041",
        }, 86600, save_at=82000, missing=("rb ACA.PVS failed",) * 2,
    )
    assert struct.unpack_from("<3H", after, 4) == (1995, 1, 5)
    print("Verified shop inventory, vehicle threshold, point exchange and court")


def exchange_card(source, card):
    # Swap the Stop card with one existing card. Keep the deck length,
    # every other hand and the total number of each card unchanged.
    assert word(source, 0x27F4) == 98 and word(source, 0x28CC) == 15
    deck = struct.unpack_from("<98H", source, 0x27F6)
    slot = bytearray(source)
    struct.pack_into("<H", slot, 0x27F6 + 2 * deck.index(card), 15)
    struct.pack_into("<H", slot, 0x28CC, card)
    return slot


def events(group, monday, tuesday):
    for x, y, digest in (
        (597, 99, "09694297a571fe8e31da67e35d587420eedcfbdb4ee26268704c3e9a930b57ed"),
        (598, 217, "bad6f2b5ffe7c87c53b5a1e413315108f7619ad95149ef64491c298c7ee2e42c"),
        (501, 214, "84a2149f072b61d6b6b54a0bc49dc55e4d740961a663fcade1930e3c8925d47b"),
        (595, 168, "db4fddd9a92ba1d486878314c31e95e9d1277392a192048e77db114cf7553adb"),
        (599, 277, "54f73768a227565d56c33c46b9b82f95b5848f0e061ac8126607d41d7e50879c"),
    ):
        clicks = [(3000, 600, 29), (4150, x, y)]
        group.play(f"menu-{x}-{y}", monday, clicks, {5500: digest}, 7200)

    # Select an owned plot or a nearby character from the same road.
    source = position(tuesday, 29, 27, 0)
    menu = [(3000, 390, 25), (4300, 130, 150)]
    for card, selected, outcome in (
        (6, "cf46627a1441c7f3daca6b1a2692a5b236053623e344da78ea7ed5b314cdbf20",
         "9b291a22782a943505bb9ad6cad3e0f269c14dd69c4175b1d24d44088d84408f"),
        (7, "95b6b84947785139599f1475f373553a8976b119d7cdf1353570b419fa95c42c",
         "66f71401fced724311148df630b5692c2b5b1b8b20a319131e4a76410d193cf2"),
        (8, "cf46627a1441c7f3daca6b1a2692a5b236053623e344da78ea7ed5b314cdbf20",
         "9b291a22782a943505bb9ad6cad3e0f269c14dd69c4175b1d24d44088d84408f"),
        (9, "cc9418a3e6c657ca2712bf2c33dc86c9592d8d6e9e83ced289abbc3792ea2549",
         "8fe169f5f571f59fbc496339a8c8a07276cee74e56cc7eb1fc1de2c56ff9798d"),
        (10, "f4423eb127b634fe3af9d3d6b0bb10184263b4d053cf7015e117417bc9b810ea",
         "54c619bd1258651c8f000d99bce645f928275302b39e598987fecd3ef369e413"),
        (12, "e1c35c3475e59c36e65aa45d4acc3d5da14cf99c480a6e1dd11010cb34fa7199",
         "0c95734cf662e34c95b139733643a8d78347e0ca0a7047ff7a475053c3b43805"),
        (19, "cf46627a1441c7f3daca6b1a2692a5b236053623e344da78ea7ed5b314cdbf20",
         "9b291a22782a943505bb9ad6cad3e0f269c14dd69c4175b1d24d44088d84408f"),
    ):
        clicks = menu + [(6100, 241, 253), (7800, 240, 252), (9700, 383, 146)]
        group.play(
            f"plot-{card}", exchange_card(source, card), clicks,
            {7160: selected, 12150: outcome}, 12500,
        )
    for card, selected, outcome in (
        (1, "ec1c87f85db42d660d15953f1b5d6dde9769209ff790515c228dd78b80b5daee",
         "48dd35c760d05570eca66e9e640bcb07c697d488c5b615ccaac4c30cfd6c1ea5"),
        (11, "698a7604c394229ced4b559edacd175957e90a5fc61bab0e11f9c82377723eb6",
         "78a0369709012932146798017523ec01724646aaebf3e886d18a48030ed49a8e"),
        (15, "5c22c69ed7a3e3fdb0ad09732186c89ee624f31c4e7c1dd4d8b022decc70cef7",
         "e64c5dda86dc70aa53dfebc5d78d72705eedd9f11ad94cfea78de9a91660530b"),
    ):
        clicks = menu + [
            (6100, 458, 182), (7800, 240, 252), (9900, 383, 146),
            (11900, 290, 30), (19700, 240, 250),
        ]
        group.play(
            f"target-{card}", exchange_card(source, card), clicks,
            {7100: selected, 21300: outcome}, 21600,
        )

    # Move an existing four-byte record to the front of the draw pile.
    # Roll one with the remote die and let the board resolve the event.
    for index, digest in (
        (11, "b65ff645d163ffdf2114e14c1f99881b65a468b33f410740ac452e386c579402"),
        (13, "70ff247923a552bbea82fbef6a514ff52967df74229d43415caa9a6a3f8a3ef5"),
        (18, "0dcb00b0435b2f1a222dac802f80be258cee0a4cddbf9f1d186b66cf07318970"),
        (22, "2977ba569809b33d2eddd878babc603a9a8aa79f31c3d980599010124481bc89"),
        (23, "bc48fe6c7ad37c406ed40ccaf7d6d0c572cddf9f5c8d53ef962b2e97ad721d80"),
        (25, "110ac6f8294cb83af126825f65a19eff0ebd773beb2ffa55c88a6416a88621c6"),
        (28, "4a3009632d1d45717d7575f837f0fd81b43199ae36fecdfef45b9ecca49e2650"),
        (34, "2da658590a054ed572f0f63fdb43e254cad3fd0888382b666b494c7302bd83e3"),
        (36, "a69148b6e15d1190dd37f75a1b00472bd551ca2e969f207bee9061d7d87ef0f2"),
        (38, "8f77a87818ba4c1ee84dc31760a7282e99b48d0760d32ebef5884074b2041bd8"),
        (40, "26323266d97751bb57ec732d462d8013f465b236bc11049ba67205585a1068ed"),
        (52, "921b927e95f32f586da1654e95cfccf32406cd59ca11144f328429130b52c186"),
        (72, "9e05b87454eb346b9c75f8bfd42b33bd0718851fde2880b44be01c8b5d5826d7"),
        (87, "b05becbd34e4986473b804cfa97bd5a4eb9cfcb71e92a213d2d34d68855241eb"),
        (91, "7e0e051fa56580227e729c622442131814fdd2543d9b65119d058e110e8f21bb"),
        (96, "b7c4062858a1e646c601e3509b892cc43ba58947669231611ea54213a45b7ce7"),
    ):
        slot = position(monday, 34, 28, 1)
        start = 0x538A
        offset = start + 4 * index
        assert word(slot, offset + 2) in (9, 10)
        slot[start:start + 4], slot[offset:offset + 4] = (
            slot[offset:offset + 4], slot[start:start + 4],
        )
        _, trace = group.play(f"draw-{index}", slot, ONE, {11600: digest}, 21000)
        assert "rb Chance.BLK" in trace
    print("Verified system menu, card targets and 16 draws from the saved pile")


def controls(group, monday, tuesday, shares):
    # A secondary click on the board opens the map. In a menu it
    # cancels the selection. Check both the map and the return to play.
    group.play("map-return", monday, [], {
        5470: "0ee614e4742438b1428839bbf60a43198079aeb9e9b74f5b4fd31b5d4d2cf334",
        6880: "9b7eaf3c8d3e6390d2adf2533ce6cfed911bee0934adf812d77084470c026248",
    }, 9600, right_clicks=[(3020, 241, 253), (6000, 21, 338)])
    group.play("panel", monday, [(3020, 220, 50), (6000, 220, 30)], {
        5470: "30fe487d92df632bbc3665b9d192918e39861ca6e35ebfffb7d487fb54590552",
        6880: "8f412433d71fe6a7330fe4ce75fbcc93788bbd3eeb3108a94869c64951805730",
    }, 9600)
    for x, y, digest in (
        (390, 25, "4b4bf62c1398f6f07c4d0c0f87c95c9e6851302647211557e138fb1d29066e3b"),
        (108, 210, "43071e19e933699de56dad99313129d6d29eceaad62627b2e4e9c450a7f57202"),
    ):
        group.play(f"right-{x}", monday, [], {6400: digest}, 8500, right_clicks=[(4080, x, y)])
    for x, y, digest in (
        (629, 218, "80bdf4bac955c723a57525869859911b7e7625363df6033f93dc980782f49113"),
        (551, 361, "c4cfa5cb60f48a7f687b585f8e36c5f510bd66cbecf77152aa6d8bbbf12549d9"),
    ):
        group.play(f"inspect-{x}", monday, [(4080, x, y)], {6400: digest}, 8500)

    sale = exchange_card(tuesday, 9)
    for source, menu, heading, cancel, opened, closed in (
        (sale, 390, (105, 117), (130, 150),
         "00205d4b59b9329de8f29c5ace368c9db59bea6d3f7e380d6ede6274e794db48",
         "01672e8322c754c0560acef05a7512cc7c2665044adb9b8a34d85e50de56c199"),
        (monday, 456, (103, 226), (155, 310),
         "50746e4c80e6c08e412c8f4d6bb9e48f3af68ba5f7227014257f9090c5758830",
         "a79545669152e62c223cfd2f3583f0016041b85030505a01def98e89d5c29c7d"),
    ):
        clicks = [(3000, menu, 25)]
        group.play(f"heading-{menu}", source, clicks + [(4080, *heading)], {6400: opened}, 8500)
        group.play(
            f"cancel-{menu}", source, clicks, {6400: closed}, 8500, right_clicks=[(4080, *cancel)],
        )
    group.play("balance", monday, [(3000, 520, 29), (4150, 520, 183)], {
        5500: "f689266aa9561dd785406fa2c25ed32db40b2a0b15994114e7ca872fad032e2a",
    }, 5500)
    group.play("quotes", shares, [(3000, 520, 25), (4200, 525, 90), (6800, 350, 124)], {
        5520: "bd17bd7f4f8e99a50690b54d913ee02ca09eb62ed661dac2ab9477d1110632b2",
        7700: "772f2fa49d606c529e961fc04f4f77ab0fe3e2406b515b8b770676eda29fede2",
    }, 9600)
    print("Verified board details, map, right-click cancellation and market panels")


# Year, month, day and weekday, checked separately against 1AC5:0033.
# In the original executable 1995 has a zero-length February.
BILL_DATES = {
    (1995, 1, 3, 3): (1995, 1, 4, 4),
    (1995, 1, 31, 3): (1995, 3, 1, 4),
    (1995, 12, 31, 1): (1996, 1, 1, 2),
    (1996, 1, 31, 4): (1996, 2, 1, 5),
    (1996, 2, 28, 4): (1996, 2, 29, 5),
    (1996, 2, 29, 5): (1996, 3, 1, 6),
}


def billing(group, monday):
    # Deposit the cash, then apply for a card through the bank's menu.
    clicks = ONE + [(14500, 415, 124), (17100, 355, 211), (18300, 398, 242), (22300, 180, 198)]
    card, _ = group.play(
        "credit-card", position(monday, 28, 27, 0), clicks,
        {21000: "ecb1f72b1809374db3d63cca48445137fa4c9c3fe4764293455dba07aa3fb716"}, 59400, save_at=54000,
    )
    assert struct.unpack_from("<4H", card, 4) == (1995, 1, 3, 3)
    assert struct.unpack_from("<4I", card, 0x4C) == (0, 199100, 100000, 0)

    # Transfer part of the limit to the outstanding balance. The first
    # payment on this road uses 4,000 of the deposit before settlement.
    def turn(date, deposit, used, remaining, unpaid, frames):
        slot = bytearray(card)
        struct.pack_into("<4H", slot, 4, *date)
        struct.pack_into("<3I", slot, 0x50, deposit, 100000 - used, used)
        clicks = GO + [(11700, 240, 252), (14100, 240, 252), (17200, 240, 252)]
        save_at, missing = 51000, ()
        if date != (1995, 1, 3, 3):
            clicks += [
                (49000, 240, 252), (53300, 242, 245), (59600, 240, 252),
                (64500, 240, 252), (70000, 240, 252),
            ]
            save_at = 81000
        if BILL_DATES[date][2] == 1:
            missing = ("rb Msa.PVS failed", "rb Msb.PVS failed")
        year, month, day, _ = date
        name = f"bill-{year}-{month}-{day}-{deposit}-{used}"
        after, _ = group.play(
            name, slot, clicks, frames, save_at + 4500, save_at=save_at, missing=missing,
        )
        assert struct.unpack_from("<4H", after, 4) == BILL_DATES[date], name
        assert struct.unpack_from("<4I", after, 0x4C) == (
            0, remaining, 100000 - unpaid, unpaid,
        ), name

    for date, after in BILL_DATES.items():
        if after[2] == 1:
            turn(date, 199100, 1600, 213730, 800, {})
        else:
            turn(date, 199100, 1600, 195100, 1600, {})

    # Check the amount due with one unit too little, exactly enough and
    # one extra. The statement still shows 800 due when only 799 was paid.
    for deposit, remaining, unpaid, digest in (
        (4799, 0, 801, "9e782b316363915c51ea16ea13262ddd30b03816c1a9ea10cbe039ee4c48ce77"),
        (4800, 0, 800, "c1ef066f3f0de6489fd405aed8a509c59a6e1cb82257970f3d25779cb304fe41"),
        (4801, 1, 800, "c1ef066f3f0de6489fd405aed8a509c59a6e1cb82257970f3d25779cb304fe41"),
    ):
        turn((1995, 1, 31, 3), deposit, 1600, remaining, unpaid, {51500: digest})
    for used, remaining, unpaid in (
        (0, 214610, 0), (1, 214610, 0), (1599, 213731, 799),
        (1601, 213730, 800), (100000, 159610, 50000),
    ):
        turn((1995, 1, 31, 3), 199100, used, remaining, unpaid, {})
    print("Verified credit limits, statement thresholds, leap day and year rollover")


def keypad(group, monday, loan):
    # Enter 111 with a limit of 100. The third digit is rejected.
    # With 11 displayed, backspace leaves 1 and clear leaves zero.
    for x, y, amount in ((235, 255, 11), (395, 211, 1), (355, 235, 0)):
        clicks = ONE + [(14500, 235, 255), (16500, 235, 255), (18500, x, y), (20500, 398, 242)]
        after, _ = group.play(
            f"keypad-{amount}", position(monday, 10, 29, 2), clicks, {}, 60200, save_at=55600,
        )
        assert word(after, 0x6C) == 100 + amount
        assert struct.unpack_from("<II", after, 0x4C) == (98400 - 100 * amount, 100700)

    clicks = ONE + [
        (14500, 235, 211), (16500, 398, 242), (18500, 241, 253), (20500, 241, 253),
        (23000, 485, 166), (24900, 351, 251), (26700, 398, 242), (28700, 240, 252),
    ]
    after, _ = group.play(
        "redeem-and-buy", position(monday, 26, 29, 0), clicks,
        {25700: "ef4aa3460db9812b96641b191bd50b44b00263ef8113ef670cd3c6e23d55d7fe"}, 69800, save_at=65200,
    )
    assert word(after, 0x6C) == 93
    assert struct.unpack_from("<II", after, 0x4C) == (99050, 100700)

    # Try repaying without a loan and paying a card bill before applying.
    withdraw = [(14500, 415, 85), (17100, 355, 211), (18300, 398, 242)]
    clicks = ONE + withdraw + [(22300, 273, 125), (25600, 355, 211), (27500, 398, 242)]
    after, _ = group.play(
        "no-loan", position(monday, 28, 27, 0), clicks, {}, 59100,
        save_at=54600, keys=[(31000, 1), (31100, 129)],
    )
    assert struct.unpack_from("<II", after, 0x4C) == (199100, 0)
    assert struct.unpack_from("<I", after, 0x5E) == (0,)
    clicks = GO + [(14500, 415, 124), (17100, 355, 211), (18300, 398, 242), (22300, 273, 198)]
    group.play("no-credit-card", position(loan, 28, 27, 0), clicks, {
        24900: "314b9f83114ac668ea33c9323eb810b63da2051ee675da41f5fa2cfe924d0800",
    }, 30000)

    # Repeat the remote-die sequence after spending the last die. The
    # inventory stays open until the click outside the window.
    assert word(loan, 0x535A) == 0
    for x, y, digest in (
        (273, 125, "94168fc7fa096f725a8d7e5b09100e760b20afe5d61cd549a838455f5ea2d6ba"),
        (180, 205, "06a1cb32570ce32d2efb5800f47eb6a08b573d8e509d7c234039a3bb8e03b8fa"),
    ):
        clicks = ONE + withdraw + [(22300, x, y)]
        group.play(f"empty-die-{x}", loan, clicks, {28100: digest}, 28100)
    print("Verified keypad editing, empty inventory and absent credit accounts")


def check(pool, exe, game, work, monday, loan, shares, tuesday):
    # Give each worker its own installation. Reuse it only after the
    # previous replay has archived its saves, trace and captured frames.
    worker = threading.local()

    def run(test, *args):
        if not hasattr(worker, "group"):
            worker.group = Replays(exe, game, work)
        return test(worker.group, *args)

    tasks = [
        pool.submit(run, finance, loan, shares),
        pool.submit(run, shop, monday),
        pool.submit(run, events, monday, tuesday),
        pool.submit(run, billing, monday),
        pool.submit(run, keypad, monday, loan),
    ]
    slots = run(openings)
    slots["monday"] = monday
    # Keep one short Taiwan victory in regular builds.
    cases = MATCHES if replay.coverage_dir is not None else MATCHES[-1:]
    for case in sorted(cases, key=lambda row: row[-2], reverse=True):
        tasks.append(pool.submit(run, match, slots, case))
    run(controls, monday, tuesday, shares)
    for task in tasks:
        task.result()
    print(f"Verified {len(cases)} computer matches from fresh board saves")
