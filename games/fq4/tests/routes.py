"""Map entrances, battle selectors, field commands and long campaign replays."""

from concurrent.futures import ThreadPoolExecutor
from struct import pack_into

from common.dos import word

from . import commerce, counters, smoke

DIRECTIONS = {
    "west": (90, 191), "east": (550, 190), "north": (335, 50),
    "nw": (192, 111), "ne": (503, 104),
}
AFTER = {"stay": (315, 195), "forward": (335, 50), "back": (317, 346)}
TARGETS = {"unit": (77, 388), "field": (511, 119), "cancel": (76, 422, 2)}


def repeat(start, point, count, delay):
    return [(start + i * delay, *point) for i in range(count)]


def walk(point):
    return repeat(35000, point, 10, 1350) + repeat(50000, (316, 193), 4, 1550)


def route(data, path):
    if path == "enter":
        return repeat(35000, (317, 230), 10, 1450), 51000, ()
    if path == "fight":
        return [(35000, 263, 152)] + repeat(39500, (315, 195), 22, 2000), 84000, ()
    if path in DIRECTIONS:
        return walk(DIRECTIONS[path]), 57000, ()
    if path in AFTER:
        actions = walk(DIRECTIONS["north"]) + repeat(57500, AFTER[path], 24, 1700)
        return actions, 101000, ()
    if path in ("up", "right"):
        actions = commerce.enter_shop() + [(52000, 244, 119)]
        actions += repeat(54500, (312, 180, 2), 4, 1860)
        key = 72 if path == "up" else 77
        return actions, 101000, ((63500, key), (98500, key + 128))
    # Keep both guards at 0056. Selecting a team starts another encounter
    # instead of returning to a world map where we could save.
    assert path == "guards"
    pack_into("<H", data, 0x47E, 300)
    actions = counters.visit(0x121, 119, 104, "walk")[0]
    actions = [a for a in actions if a[0] < 67000]
    actions += [(68200, 608, 16), (70500, 314, 196), (73400, 314, 214), (79000, 263, 152)]
    actions += repeat(85000, (315, 195), 12, 2370) + commerce.save_at(129000)
    return actions, 135000, ()


def pointer_checks(exe, game, work, orders, explore):
    def check_pointer(case):
        if case in DRAGS:
            actions = [(34500, "drag", *case), (37000, 416, 193), (39000, 173, 447, 2)]
            frames, end = {36500: DRAGS[case]}, 41000
        else:
            actions = [(34200, 448, 14), (35400, 465, 119)] if case == "menu" else []
            actions += [(37900, 22, 104), (40100, 156, 395), (42000, 22, 199),
                        (44600, 226, 386), (46800, 35, 166, 2), (49000, 311, 171)]
            frames, end = {46500: SIDEBAR[case]}, 51500
        smoke.play_slot(exe, game, work, orders, explore + actions, frames, end, scenes=("0003",))

    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(check_pointer, [*DRAGS, *SIDEBAR]))
    print(f"Verified {len(DRAGS)} drags and {len(SIDEBAR)} sidebar clicks")


def check(exe, game, work, orders, team, load, explore):
    def replay(data, actions, end, digest, scenes, *, keys=(), save=False, tick=None):
        return smoke.play_slot(exe, game, work, data, actions, {tick or end: digest}, end,
                               scenes=scenes.split(), keys=keys, save=save)

    def visit(case):
        location, path = case
        data = bytearray(orders)
        pack_into("<H", data, team + 2, location)
        actions, end, keys = route(data, path)
        scenes, digest = ROUTES[case]
        replay(data, explore + actions, end, digest, scenes, keys=keys)

    def command(case):
        x, target = case
        actions = [(34500, x, 14), (36700, *TARGETS[target]), (39000, 111, 410),
                   (41400, 302, 193), (43800, 312, 210), (46200, 305, 200)]
        replay(orders, explore + actions, 48500, COMMANDS[case], "0003", tick=38100)

    def panel(case):
        x, row, choice, position = case
        points = [(x, 14), (465, row), choice, position, (218, 165),
                  (315, 192, 2), (135, 128, 2), (463, 120, 2), (538, 47)]
        actions = [(34500 + i * 2200, *p) for i, p in enumerate(points)]
        replay(orders, explore + actions, 54600, PANELS[case], "0003", tick=43000)

    def settings(case):
        x, row = case
        if x == 416:  # Formation and message options
            points = [(492, y) for y in range(104, 201, 16)]
        else:  # Toggle auto-battle, select a unit and issue a field command.
            points = [(111, 410), (301, 192), (260, 119), (418, 206),
                      (72, 382), (312, 199), (591, 48)]
        actions = [(34500, x, 14), (36700, 465, row)]
        actions += [(39000 + 2200 * i, *p) for i, p in enumerate(points)]
        replay(orders, explore + actions, 55000, SETTINGS[case], "0003", tick=45200)

    def stable(cash):
        data = bytearray(orders)
        pack_into("<H", data, team + 2, 0x144)
        pack_into("<H", data, 0x47E, cash)
        actions = repeat(35000, DIRECTIONS["east"], 10, 1350)
        actions += repeat(50000, (268, 104), 3, 1550) + repeat(55300, (312, 180, 2), 3, 1860)
        actions += repeat(63000, (440, 347), 26, 1250)
        actions += [(100400, 608, 15), (102900, 315, 196), (105500, 314, 211)]
        replay(data, explore + actions + commerce.save_at(112000), 118700, STABLE[cash],
               "0144 0044", tick=54800)

    def recruit(case):
        location, cash = case
        data = bytearray(orders)
        pack_into("<H", data, team + 2, location)
        pack_into("<H", data, 0x47E, cash)
        actions = walk(DIRECTIONS["east"]) + repeat(57300, (312, 180, 2), 4, 1860)
        actions += repeat(66000, (55, 193), 19, 1250)
        actions += [(92400, 608, 15), (94900, 315, 196), (97500, 314, 211)]
        saved = replay(data, explore + actions + commerce.save_at(104000), 110700,
                       HIRING[case], f"{location:04x}", save=True, tick=56500)
        # The first recruit enters the FC reserve team. All following
        # team headers move forward by one word when the hire succeeds.
        cost = 58 if cash >= 58 else 0
        assert word(saved, 0x47E) == cash - cost
        assert word(saved, 0x72C6) == location and saved[0x72CA] == 0xFC
        assert saved[0x72C5] == int(bool(cost))
        if cost:
            assert word(saved, 0x72D4) == 0x4260
            assert saved[0xE12 + 0x4260 + 12] == 84
        party = 0x7348 if cost else 0x7346
        assert word(saved, party + 2) == location
        assert saved[party + 16:party + 36] == orders[team + 16:team + 36]

    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(visit, ROUTES))
        list(pool.map(command, COMMANDS))
        list(pool.map(panel, PANELS))
        list(pool.map(settings, SETTINGS))
        list(pool.map(recruit, HIRING))
        list(pool.map(stable, STABLE))
    pointer_checks(exe, game, work, orders, explore)

    # Advance from turn one without editing any event counters.
    assert word(orders, 0x16) == 1
    actions = [(30000, 464, 80)] + [(t, 461, 80) for t in range(32500, 197000, 1150)]
    saved = replay(orders, load + actions + commerce.save_at(200000), 207000, CAMPAIGN,
                   "01f4 01f5 01fc 01fe 01f7", save=True, tick=196000)
    assert word(saved, 0x16) == 32 and word(saved, 0x47E) == word(orders, 0x47E)
    # Interrupt time advancement with clicks on the map.
    points = [(461, 80), (315, 195), (262, 152)]
    actions = [(30000, 464, 80)]
    actions += [(t, *points[i % 3]) for i, t in enumerate(range(32500, 197000, 1150))]
    replay(orders, load + actions + commerce.save_at(200000), 207000, INTERRUPTED, "")
    commands = len(COMMANDS) + len(PANELS) + len(SETTINGS)
    print(f"Verified {len(ROUTES)} field routes, {commands} combat commands, "
          f"{len(HIRING)} hiring visits, {len(STABLE)} stable visits and five consecutive story events")


# Source and release coordinates. Hold the button through a change of row
# to exercise the exchange at 0A59:98BE and the restoration of mouse bounds.
DRAGS = {
    (71, 36, 22, 119): "f9ce920f79195371482a02afc32ed164e5d946f4d04eda1e3c9763ac97a1f1de",
    (23, 136, 179, 391): "60b932ae3dfbccc29885a3ec00795ce6025a3ace4ad877f232820ba2cf4abd66",
    (334, 208, 22, 119): "e9f23d576bf3467c7b7d0337a66519287e1217298604a1216f88d970c275e1bd",
    (82, 475, 22, 119): "50829291cc273c541b3edfca37cc5f4116773b62146754d9ee8a368de85a7d06",
}
SIDEBAR = {
    "field": "d6cb45f879b76a5d055b5e8f180ac6db68afd0aee1a1ef715dbbeddce40b9d37",
    "menu": "8db1b7db85b7eaecf647ed8ae1b0561aa439923db35b32b0e7f9aa44a1aafaf5",
}

# Starting location and action -> scene sequence and final frame.
ROUTES = {
    (0x001, "enter"): ("0001",
        "290f95443b5d8fb9af7f7010825c9193fc96689015d2b73a30fab3b3bad7f30e"),
    (0x005, "enter"): ("",
        "ffa2238eca69e5a1ed2264154f3186f321433c8a1000d5eccc493bfa3fdbf819"),
    (0x005, "fight"): ("0005",
        "45b6dd8ae2e60238f21e25227efe2e22b41262d66ce6e95326b8cef3884f9fb4"),
    (0x008, "fight"): ("0008",
        "91d55ed31a41568c559d47836ee745a8f71da3056441358a5f0ca4e7d982f549"),
    (0x012, "fight"): ("0012 01f2",
        "2c03e01833466026466c4c71e2134217966069468006f72095591b25991da7e6"),
    (0x019, "fight"): ("0019 01f8",
        "250013aca44837472cd9d8208eaa8c8e3165f1e7b0560d69d7867d7c01417e8b"),
    (0x01F, "enter"): ("001f",
        "5dfb0da6b47dfbce4a523eeff67e1d528afed5580949698158bb38f144621793"),
    (0x026, "fight"): ("0026 01f8",
        "bf876a7e0281505488624b23d560e8d817786d8e4133958fde3b0cb3aa028fd9"),
    (0x027, "fight"): ("0027 01f8 01f9",
        "51de9cebd86700af64df897180c04e10dea246b40a58237856837d3634a3539f"),
    (0x02F, "fight"): ("002f 01e9",
        "0cc4f5630e7a77aa0aa2eae1e1e0ee1dfb0d6d19a95e4715a0f266e4f214304d"),
    (0x037, "fight"): ("0037",
        "7f3ee4e20c1eb9dc2d4652438b605887b6e72fc8a4b346b4f784dd61f1610b21"),
    (0x03F, "fight"): ("003f",
        "730d6a905d84878133a91d00b18c11d5a4ad424ed14c362a7244d16410d2ec88"),
    (0x04B, "fight"): ("004b",
        "0505474d49b2181dab2ef7b663e616aea4152df6da39102868efa64cfaa24d24"),
    (0x050, "fight"): ("0050",
        "52aaecf51f4aaafb2828cde5c869453cb27fa18a0a620689c07147b6d3e302a7"),
    (0x057, "fight"): ("0057",
        "7f3ee4e20c1eb9dc2d4652438b605887b6e72fc8a4b346b4f784dd61f1610b21"),
    (0x05C, "fight"): ("005c",
        "46c77085a2630b4430a154fbc3c1b4533a39480df4551a43708905fa933bef55"),
    (0x05D, "fight"): ("005d",
        "7f3ee4e20c1eb9dc2d4652438b605887b6e72fc8a4b346b4f784dd61f1610b21"),
    (0x062, "fight"): ("0062",
        "7f3ee4e20c1eb9dc2d4652438b605887b6e72fc8a4b346b4f784dd61f1610b21"),
    (0x064, "fight"): ("0064",
        "dad1450aba4a8fd74d41bac3444f1a5942ab886d9be79a517df9f1652ccc146e"),
    (0x10E, "north"): ("010e",
        "e042d380052102c27276fa1654e4ffc6b2a3702f48b6feaf7cbc37ce4357c757"),
    (0x121, "guards"): ("0121 0056 0056",
        "305bf666aa283b046b58a5026dca2f735dc82a6d55837719aaf22fdcbcbc4d9e"),
    (0x131, "ne"): ("0131",
        "fc0a9a70f3369ce70504ce9bdfa240e10333efc0fa59718326b33e63482918ef"),
    (0x140, "back"): ("0140 000a",
        "a62ed27baa10265d874b9483e0a93c44301e8b3cc788d98b889aa8736cedb038"),
    (0x144, "east"): ("0144",
        "806096e1cfba163daefc2fd426d708373823796756b5638dc806e890f1746992"),
    (0x14C, "east"): ("014c",
        "e4d219e4b5b6b08b0c503022f5e84e15c1a7bc2d6e1ddbdcff298aae3d9c8297"),
    (0x15C, "stay"): ("015c 0154 015c",
        "8fa8467f0e7dd3fba67cc345ca49cd2fdf81c4b8fb6b197f0d87bfe6664741bd"),
    (0x168, "forward"): ("0168",
        "d3428a6baccd83b25202ac48504205167e7a7fcd0d5f3691a1f60f1b81c366e4"),
    (0x16C, "enter"): ("016c",
        "72928d78ad468f432aa51a7cc96c76d35399a517ba5ac55d11eed9dbce5a3ebc"),
    (0x187, "back"): ("0187 0186",
        "ff08387edf6e4aa80947513d70c53683da4cf242617f488476b0f60227b0490e"),
    (0x18B, "nw"): ("018b",
        "9378f190e870ef40f0631c9f1b2e58f5765a8288ac4660724c43e31aae1237f0"),
    (0x18D, "east"): ("018d",
        "42e8ffd8cd5cfb05ab695f1d82ca9340c8ebf82c337cbd622296a1b984315220"),
    (0x18E, "enter"): ("018e",
        "1feaf76d96e5c8a7e0885acbd9943fb27463c0ff4811b1c6093419417345a194"),
    (0x19A, "west"): ("019a",
        "3c34da18722dc784bb5d90c75b9f6b0538862978fe7fe6bc9dd4c6f6e7ba5ca1"),
    (0x19F, "east"): ("019f",
        "83b3d141f7e76d175b1f805ccaa7874b23fd23912c11232a0a035102cb889034"),
    (0x1B2, "enter"): ("01b2",
        "851f23d76f29d406a388842684f1e5a5427c782af03eb8834dc5410e1add0ae4"),
    (0x1B6, "forward"): ("01b6 0150",
        "8c2b5f8395764efde977d91538c95aac9d42ca908f70c0b9a483e86469fa8389"),
    (0x1B7, "east"): ("01b7",
        "0631c077954e540d54f017c858c127caac33f938e588da097539686aa62208b0"),
    (0x1B9, "ne"): ("01b9",
        "20c002cdea968df0ecc0bed938298dba3f8b6c7ddee751d0320e193d83ddf336"),
    (0x1BD, "west"): ("01bd",
        "f2cb6ac925f3ef5ef3ec0f41ff087f84d71f8636ac73d4b24f6af74a6bdbd893"),
    (0x1C0, "enter"): ("01c0 01b8",
        "88f21f21e2dec4be1aaaf6749c4022e96841b2cbb8c516ba7fdf4f5b227987e0"),
    (0x1C1, "north"): ("01c1",
        "a1ade015e079bbfa61584d91c04ef058e634bfbaf2ea17c7fec6c4e364ca3ccc"),
    (0x1C2, "right"): ("01c2",
        "056c41b4c8d62969d006c007292ec1a640d98c2caa1edc1cd107a7dcf2b7fcc9"),
    (0x1C2, "up"): ("01c2 01bf",
        "2b3c6ce4680d2afd260d7a0746a337712b6c4202a25e4494eb2149f3483757be"),
    (0x1C3, "enter"): ("01c3",
        "974ebdaaa0f687abf27fbdbbfc8cdd19ce532bcfbcc5e088d32bf09ea30f37e6"),
    (0x1C7, "stay"): ("01c7",
        "730d6a905d84878133a91d00b18c11d5a4ad424ed14c362a7244d16410d2ec88"),
    (0x1C9, "nw"): ("01c9 01ca",
        "4f532a9f59fd0d2dcbfb59c69e10566d527c4354668ff37fd554b964b51039bc"),
    (0x1DB, "north"): ("01db 01d8",
        "a5f21926541deefb17aa670491abba2804e126d71e6dd90847a8d9c845bb7bed"),
    (0x1E4, "north"): ("01e4",
        "3286608dcfc1277a59a6b135de104916dc655296cb226981e552ad93fcf88b44"),
}

COMMANDS = {
    (160, "unit"): "715645c23f049a4649c79508df8ce2a1f162eed0180486d27af67e125c64656b",
    (192, "unit"): "950f96aeec80900883c7bb2a2a64253e05d9d10dfe1280361c1498ee9fc5718d",
    (32, "unit"): "cd7e3ebe4ee48c8756003cd2b5977a35ff7949a1791c85107ee7682811a0f1f7",
    (32, "cancel"): "cc6dbd8104fa8a1ea90f909697445e10ce7a65353530f7d1a262ae4b99e92ced",
    (416, "field"): "3db16dd5294a67e4ef8bd557536cc9a5a470170801f2711bd1d41460c4e19507",
    (416, "cancel"): "8c5ad18be071a6ef0737d56489378a39faef2deec3a1d126e56d158b07a15030",
    (448, "field"): "164cdabfc76575c5a9d37eab03ae37fe449bab8f8b69935af70c39d344320fe9",
    (448, "cancel"): "09972b4303e417059854209e972dbbec5de4186f85bc5f0861d1384b8ef4fe32",
    (480, "field"): "6a31f0c1e57dd9a5723e1ddee56b1de12c08d225e549f80639c2781d5f5010b0",
    (480, "cancel"): "8f02917f25c347ac913d21421461350ccf88a2b6d97d7a21bedaa68da88f29bb",
    (512, "field"): "eabadd015bc05bdf2561b701a669fe7b258e3fb60bd4554e1ec8683127fe5441",
    (512, "cancel"): "a4342931188ce17b9c516cad3fbebbc003f3a33dc150c34a226ee4dfa6c61ce3",
    (544, "cancel"): "3fae9fa0834d76d2c6e8ee94ba5d3ff5823dddc5537530e3ebad6408c5f75975",
    (576, "unit"): "79b8db9bdc644303c3861c0b1f4871cc445efb234a0a3e9ec58d9b0fd6cbc8b8",
    (576, "cancel"): "90acbda856b8c09a98705f071ceb0ca914686064f5456618ce8103ebf54bb7f1",
}

# Toolbar button, menu row, display choice and position.
PANELS = {
    (480, 167, (304, 184), (177, 187)):
        "652fb70d885021fe84eccf327d063aeb9359322c7828847b4853b9901a38a7bf",
    (480, 167, (310, 198), (203, 101)):
        "52d67bff198dc4830cdbb0320615ae4376f1afae298ded0768079b2e4b01dfb9",
    (480, 167, (315, 215), (163, 115)):
        "e6a452c6c20c04ff5230372b55500a99ccf2abe11a803e6825a11efd00a6b67a",
    (480, 167, (318, 230), (172, 93)):
        "a7873568a5063262e19674f54cd317a0ef1adcd269cca832106b005e9782d538",
    (512, 87, (281, 88), (183, 105)):
        "4e9ae51b4e7e29c4a9ad3bc2fd2fc5a70c9987ecea35f0c7693ba718e0fdeafa",
    (512, 135, (241, 326), (180, 235)):
        "54f6e2782b4fc256b8ada7f7a7c67dfc011519751baf6701f8e23e3a4efb9154",
    (512, 135, (316, 248), (174, 117)):
        "0e09fdf5db1139c866e901de4d4b07d27421bd5b01a53344240f4e7aa43a7228",
}

SETTINGS = {
    (416, 103): "99875364589fddaba417667b4b67083b61cb185495eb4e342b09edb47e8eed53",
    (512, 151): "c1cc428d700f5606a01ec407f2a23d40a7e940fb743416ce9ba43c5214ea808d",
}

HIRING = {
    (0x14C, 57): "2acca72c9fa061215f815b6c39c7fc2e1c7430696dbae7dee6bf82eb73a76b0b",
    (0x14C, 58): "d76d4352389ada7c593ba78e1adffb03c6768ce959be9c311b4931a5d0438419",
    (0x14C, 59): "2a260a6b63093f57e3797e28592ad5a0889aeb5aebd3b7f154dce759c17bfd26",
}

STABLE = {
    199: "b5c7017c45a03e4116d4f24c4380de6cb11fed9a4d99d82980e028f6352d543d",
    200: "ecb5852a945107ed85d3bc067f1dd622d66c8aa4bf30d05811c94d468ebf0071",
    201: "7c2dd7335db9b6ad0e83d8ccda448f6f8071020d7e9c980e6f6a69dffe2cb073",
    1200: "b4d63b47e6e489acdefaa6af54e08b1b29613491c79a830cc1a16724fb91afb3",
}

CAMPAIGN = "be15a7701538299a247762a1a38609104fbc092fc0e12431456f25b8b1df01d6"
INTERRUPTED = "e863353e4338cc4ab6d406ff7afb1d22c780289c5db26c20dc7200fcfcb43e3e"
