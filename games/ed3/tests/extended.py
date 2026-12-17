"""Extra Continue records for the map, inventory and battle coverage runs."""

import struct

from .checkpoints import encode_record, enter, record_data, run_case, save_image
from .smoke import key


# CD tracks and ordered frame hashes, recorded separately from the opening slots.
EXPECTED = {
    "road-script": ((3, 4), "8498f287ac17eda8ccf7d4872eb42843042b977843f4949582471b18cb4b61e7"),
    "blackjack": ((3, 36, 36), "7953ed0980493aae3f58c7e87f2afbe65c572af9ad921fc0acbe99fce6924480"),
    "purchase": ((3, 43), "6b9b851c7e804070cd2d6531e013d001c47f7e6af1134066889ec7b299b7ad17"),
    "ruins": ((3, 47), "b732c5af00662b7fc05e128949f86281e91125d054fd7e4f6e989339e06e38c9"),
    "castle": ((3, 51), "ebc5f4ae5a374660392cc3f13e1b49633ed512ff607b1ae2216a86d1ee3334cf"),
    "cavern": ((3, 49, 8), "68f1c96a383d683ef8227a7da7806363809b2c03c39e6ddd8cf22cbf0338cfe7"),
    "level-up": ((3, 5, 8, 10, 5), "3adee80fce8eac9a570d90366e89706c9c2db48249d23f3a82c18758b2f83fe6"),
    "spell": ((3, 5, 8), "66b4e1c61192e6de0e047b97b84ccb29b10caa1d72ee1081c9b059b95ceb723e"),
    "formation": ((3, 5), "ac0cd42c6762cc16d2fd46cbc71dfefb9dc64c67584456c618a04234b3e44502"),
    "observatory": ((3, 55, 9, 22, 55), "4dfdc91601c284072ae600f2f75d12b99b913883fea582f21c7554e953d1d8ad"),
}


def party(data, *, magic=False):
    # Four active characters with a shared strategy and distinct formation cells.
    data[0x2FC:0x300] = bytes((129, 147, 181, 191) if magic else (129, 130, 131, 132))
    data[0x300:0x304] = bytes((137, 137, 182, 190) if magic else (137, 138, 139, 140))
    data[0x308:0x30C] = bytes([30] * 4)
    ids = (0, 1, 4, 8) if magic else (0, 1, 2, 3)
    data[0x30C:0x310] = bytes(ids)
    template = data[0x340:0x360]
    for i, actor in enumerate(ids):
        at = 0x340 + i * 32
        data[at:at + 32] = template
        data[at] = 0x10 + i
        if magic:
            struct.pack_into("<HH8B", data, at + 2, 96, 999, actor, 12, 7, 8, 30, 35, 26, 23)
            # One learned spell, experience, school and action row.
            struct.pack_into("<HI2B", data, at + 14, 0x100, 3062, 0x20, 0)
        else:
            struct.pack_into("<HH9B", data, at + 2, 512, 999, actor, 30, 35, 36, 37, 38, 39, 40, 41)
    if magic:
        data[0x2D0:0x2D4] = bytes([1] * 4)


def scenarios(game, village):
    def field(slot, scene, camera, x, y, height, direction):
        d = record_data(game, village, slot, scene, resume=True)
        d[:6] = bytes.fromhex(camera)
        d[0x20:0x2B] = bytes([x, y, height, direction, direction, 1] + [height] * 4 + [direction])
        d[0x230:0x280] = bytes(80)
        struct.pack_into("<II", d, 0x2F0, 9999, 999)
        party(d)
        return d

    # The road's entry script calls 810A:001A in the secondary script segment.
    d = record_data(game, village, 0, 0x8002)
    yield "road-script", d, enter(22400, 33), (22100, 40000)

    d = record_data(game, village, 1, 0x203B)
    d[0x236] = 50  # Chip count copied to the table when the game starts.
    keys = key(24500, 28) + key(27250, 28)
    for hand in range(8):
        start = 30000 + 13 * 550 * hand
        keys += key(start, 28) + key(start + 2750, 80) + enter(start + 3300, 5, 550)
    yield "blackjack", d, keys, (26000, 32000, 47000, 89500)

    d = field(2, 0x4072, "16 06 00 60 00 3c", 38, 16, 8, 2)
    # Buy two bronze armours, leave the shop and inspect the new inventory.
    keys = key(21900, 72, 430) + enter(23000, 7, 650)
    keys += "".join(key(t, 1) for t in (30000, 30550, 31100, 32750, 34400))
    keys += key(36050, 80) + key(36600, 80) + key(37700, 28) + enter(39350, 2, 550)
    yield "purchase", d, keys, (24700, 29100, 38500, 43000)

    d = field(3, 0x6028, "00 33 00 20 00 3c", 4, 61, 18, 6)
    yield "ruins", d, key(22100, 28) + key(22800, 80, 200) + enter(23500, 17), (26200, 34000)

    d = field(4, 0x8018, "4f 08 40 60 00 3c", 95, 18, 18, 2)
    yield "castle", d, key(22000, 72, 380) + enter(24000, 30), (23900, 40000)

    d = field(5, 0x7012, "4d 0a 20 60 00 3c", 93, 20, 16, 2)
    d[0x16] = 2
    d[0x2D0:0x2D4] = bytes([1, 3, 5, 7])
    yield "cavern", d, key(22000, 72, 300) + enter(46000, 17), (27000, 41000, 55000)

    d = record_data(game, village, 6, 0x2001)
    struct.pack_into("<HH9B", d, 0x342, 999, 999, 1, 1, *([99] * 7))
    struct.pack_into("<I", d, 0x350, 49)  # One point below the level 2 threshold.
    d[0x354] = 0x10
    yield "level-up", d, key(22000, 80, 300) + enter(51000, 46), (47000, 53800, 56500, 75500)

    d = record_data(game, village, 7, 0x2001)
    struct.pack_into("<II", d, 0x2F0, 9999, 999)
    party(d, magic=True)
    yield "spell", d, key(22000, 80, 300) + enter(40000, 46), (32000, 38800, 48500, 65000)

    d = record_data(game, village, 8, 0x2001)
    struct.pack_into("<II", d, 0x2F0, 9999, 999)
    party(d, magic=True)
    # Field menu > Battle settings > Formation. Move a party member.
    scans = {"x": 1, "e": 28, "d": 80, "r": 77}
    moves = "x.e..dde..de..ddrree..xe..xx"
    keys = "".join(key(22000 + 620 * i, scans[c]) for i, c in enumerate(moves) if c != ".")
    yield "formation", d, keys, (27600, 31600, 35500, 42500)

    d = field(9, 0x804F, "0f 24 00 20 00 3c", 31, 46, 8, 2)
    d[0x235] = 30  # Observatory dialogue and battle 8093h.
    d[0x30C:0x310] = bytes([9, 1, 4, 6])
    yield "observatory", d, enter(23000, 14, 450) + enter(45500, 28), (31000, 36000, 48000, 61000)


def check_effects(exe, run, village):
    # Use Continue only. Each character gets one spell and its own action row.
    # Depleting VP and starting at low HP exercise different target selectors.
    healthy = (582, 881, 942, 977)
    injured = (27, 133, 55, 776)
    cases = (
        # Compare the same injured party across spell groups. Keep spells
        # 20-23 fixed for the paired strategy rows.
        ("school-08-order-1", injured, (8, 9, 10, 11), (1,) * 4,
         "1a39f294556e72b149ba258aa6b882da706da51e099cd28ab2095e072a53ac65"),
        ("school-14-order-1", injured, (20, 21, 22, 23), (1,) * 4,
         "865188bca10836ac6cb5bbcfc12247ad9d60ee62071eefb0706be455293f35b9"),
        ("school-14-order-2", injured, (20, 21, 22, 23), (2,) * 4,
         "71dcab0b1923c35ea409d69e7eef6b810644d971d279aa731266f8602c44df52"),
        ("school-20-order-1", injured, (32, 33, 34, 35), (1,) * 4,
         "6dfb19a90cba56fb484ebef4446b8b6f90f750e895a8fb32975f9a65a757d1f1"),
        ("school-28-order-1", injured, (40, 41, 42, 43), (1,) * 4,
         "2ed60c246bb63ac3336369e87cc3a421f0fa26369d78fa15ffb9641a7a292901"),
        ("mixed-effects", healthy, (9, 10, 11, 0x25), (1, 1, 1, 2),
         "acd7ab38daa0cd833005fb4a1af3ff9a03d0ee7ce730d2f40b538e6222111071"),
        ("low-vp", injured, (0x1B, 0x1A, 0x26, 0x2A), (2, 2, 2, 2),
         "8b6a324034736e8c3adcc8a710671a224dd7b057a5cfb9f0c8ba2d0ac63752e9"),
        ("support", injured, (0x13, 0x25, 0x26, 0x27), (2, 2, 2, 2),
         "d7f3da055cf7897ef220d4aa8bf9717805b793240275788d96648bd6ea61ba68"),
    )
    keys = key(22000, 80, 300) + enter(59000, 105)
    times = (35500, 56700, 85700, 114000)
    for name, health, spells, orders, digest in cases:
        d = record_data(run, village, 7, 0x2001)
        struct.pack_into("<II", d, 0x2F0, 9999, 999)
        party(d, magic=True)
        for i, (hp, spell, order) in enumerate(zip(health, spells, orders, strict=True)):
            at = 0x340 + i * 32
            struct.pack_into("<H", d, at + 2, hp)
            struct.pack_into("<6BH", d, at + 8, 14, 7, 55, 55, 19, 64, 1 << (spell & 15))
            d[at + 20] = spell & 0xF0
            d[at + 21] = i
            d[0x2D0 + i * 4:0x2D4 + i * 4] = bytes([order] * 4)
        run_case(exe, run, encode_record(run, d), name, keys, times, ((3, 5, 8, 8), digest))


def check_orders(exe, run, village):
    # Use the same party as the formation test. Select the first battle
    # settings row instead, then edit the order grid in the field menu.
    d = record_data(run, village, 8, 0x2001)
    struct.pack_into("<II", d, 0x2F0, 9999, 999)
    party(d, magic=True)
    scans = {"x": 1, "e": 28, "d": 80, "r": 77}
    moves = "x.e..e..e..erede..e..e"
    keys = "".join(key(22000 + 620 * i, scans[c]) for i, c in enumerate(moves) if c != ".")
    digest = "0af91550618e8cc4858418bab9e1d25a30a80ee4cd599ca560341b5d0fc22590"
    run_case(exe, run, encode_record(run, d), "orders", keys, (25600, 28600, 33000, 38200), ((3, 5), digest))


def check_route(exe, run, village):
    # On map 2011h, approach encounter 2087h from the north. The first enemy
    # encounters a cycle in its route before the party opens the retreat menu.
    d = record_data(run, village, 7, 0x2011, resume=True)
    d[:6] = bytes.fromhex("11 21 00 20 00 3c")
    d[0x20:0x2B] = bytes((33, 43, 3, 6, 6, 1, 3, 3, 3, 3, 6))
    d[0x230:0x280] = bytes(80)
    d[0x2D0:0x2D4] = bytes([2] * 4)
    struct.pack_into("<II", d, 0x2F0, 9999, 999)
    party(d)
    for i, mask in enumerate((0x400, 8, 0x200, 0x400)):
        at = 0x340 + i * 32
        struct.pack_into("<H", d, at + 2, 926)
        struct.pack_into("<7BH", d, at + 7, 18, 14, 10, 42, 54, 26, 63, mask)
        d[at + 20] = 0x10
    keys = key(22000, 80, 300) + enter(75000, 96)
    keys += key(132000, 1, 240) + key(133000, 80) + key(134000, 28) + key(135700, 28)
    keys += enter(137200, 10)
    times = (30500, 96000, 132800, 135100, 144000, 158000)
    digest = "e33216ba410f2b7dbadf8670e2cab006474cbf52507a1d272ea236bcaa0770da"
    run_case(exe, run, encode_record(run, d), "route-cycle", keys, times, ((3, 4, 8, 8, 8, 4), digest))


def check(exe, run, save):
    village = save_image(run, save)
    bank = run / "extra" / "SAVE"
    bank.mkdir(parents=True)
    (bank / "ED3_S00@.DAT").write_bytes(save)
    for slot, (name, data, keys, times) in enumerate(scenarios(run, village)):
        assert data[0x15] == slot
        record = encode_record(run, data)
        (bank / f"ED3_S00{slot}.DAT").write_bytes(record)
        run_case(exe, run, record, name, keys, times, EXPECTED[name])
    check_orders(exe, run, village)
    check_effects(exe, run, village)
    check_route(exe, run, village)
    (run / "SAVE/ED3_S00@.DAT").write_bytes(save)
    print(f"Verified {len(EXPECTED)} extra slots in {bank}")
