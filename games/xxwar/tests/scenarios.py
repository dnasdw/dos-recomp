"""Menu-loaded Qin scenarios. All changes are made to a private slot A."""

LORDS = 38
GENERALS = LORDS + 14 * 80
CITIES = GENERALS + 143 * 54


def record(data, start, stride, index):
    off = start + stride * index
    return memoryview(data)[off:off + stride]


def city(data, index):
    return record(data, CITIES, 40, index)


def general(data, index):
    return record(data, GENERALS, 54, index)


def campaign(source, *, victory=False, expansion=False):
    data = bytearray(source)
    data[LORDS + 42] = 2  # Delegate the first ruler's turns.
    for i in range(36):
        town = city(data, i)
        if victory and town[7] not in (0, 4):
            town[6] = 1
        if expansion and not town[6]:
            town[6] = 1
    if victory:
        for i in range(143):
            officer = general(data, i)
            if officer[21]:
                officer[21] = 1
    return data


def move_garrison(source, destination):
    # Move Guangyang's garrison and the blue ruler to a neutral city.
    data = bytearray(source)
    origin, target = city(data, 6), city(data, destination)
    assert origin[6] == 11 and not target[6]
    target[6], origin[6] = origin[6], 0
    target[14:27] = origin[14:27]
    origin[14:27] = bytes(13)
    data[22:26] = target[28:32]
    return data


def border(source, attacker, defender, strength):
    data = move_garrison(source, 2)
    target = city(data, 2)
    target[14:16] = strength.to_bytes(2, "little")
    for town, first in ((city(data, 1), attacker), (target, defender)):
        assert town[24] == 2
        for old in town[16:18]:
            general(data, old)[21] = 0
        town[16:18] = bytes((first, first + 1))
        for new in town[16:18]:
            general(data, new)[21] = town[6]
    return data


# Open the military menu, head south, assign troops and place the front row.
DEPLOY = [
    (18500, 126, 149, 1, 220), (20200, 196, 106, 1, 280), (22500, 162, 125, 1, 270),
    (24900, 138, 43, 1, 175), (26500, 231, 134, 1, 320), (27600, 247, 135, 1, 230),
    (28900, 210, 144, 1, 210), (30600, 97, 122, 1, 215),
]
ONE = DEPLOY + [(32300, 289, 98, 1, 280)]
TWO = DEPLOY + [
    (32300, 137, 59, 1, 210), (34200, 232, 135, 1, 280), (35600, 245, 135, 1, 250),
    (36700, 210, 144, 1, 240), (38300, 97, 147, 1, 210), (40500, 290, 98, 1, 240),
]


def wars(source):
    for a, b, troops, screen, result in (
        (2, 90, 500, "8c88094a96eb", "fab8e9abf775"),
        (10, 64, 60, "08d179fb21fc", "7772d528bd1b"),
        (36, 74, 100, "3e4e9d633351", "0178458a7d10"),
        (100, 14, 2000, "99e6c30e27b3", "f1acae9fd5e4"),
        (50, 122, 120, "ed80fa51fdd0", "a1fbce9862f8"),
    ):
        yield border(source, a, b, troops), TWO, {52000: screen, 79000: result}

    # Follow both officers through the result and back to the map.
    follow = [(61200 + 1400 * i, 135, 149, 1, 145) for i in range(100)]
    yield border(source, 100, 14, 2000), TWO + follow, {
        82000: "775ad7409d78",
        146000: "775ad7409d78",
        205000: "775ad7409d78",
    }

    # Leave the battle running until the result and resume on the map.
    advance = [(61200 + 1400 * i, 135, 149, 1, 145) for i in range(30)]
    yield border(source, 2, 90, 500), ONE + advance, {
        60500: "6d0d7d1c4a7b", 75000: "17af654cf617", 103000: "ee9ae2aecd2f",
    }
    # Changing the lineup changes the post-battle event on the map.
    for a, b, troops, digest in ((10, 64, 60, "e1387b80699a"), (36, 74, 100, "3c2a272ebcdd"),
                                  (100, 14, 2000, "3c450fbba64a")):
        yield border(source, a, b, troops), ONE + advance, {103000: digest}
    # Pause for tactical orders, inspect items, or retreat.
    for a, b, troops, y, end, digest in (
        (2, 90, 500, 90, 49600, "fa1f093c1dbe"),
        (10, 64, 60, 108, 49600, "7f6abb776500"),
        (36, 74, 100, 124, 126000, "bfd553f4550a"),
    ):
        actions = [(t, 155, y, 1, 230) for t in range(40200, end, 1800)]
        yield border(source, a, b, troops), ONE + actions, {end: digest}


def formations(source):
    # Put the second officer in the rear row to exercise ranged abilities.
    rear = TWO[:-2] + [(38300, 181, 143, 1, 300), TWO[-1]]
    for a, b, effect, result in (
        (4, 17, "2f1bddff1b89", "377418541bb0"),
        (24, 85, "a10ff56070e9", "38d06aa428c6"),
        (69, 41, "0d9d2a149cca", "28fd2512ecdc"),
        (94, 110, "1dc174f036be", "2030d6752a53"),
    ):
        yield border(source, a, b, 500), rear, {58200: effect, 81400: result}

    # Use each combat card from the second inventory page during a live fight.
    effects = (
        "00104d742f31", "7214d9ae64b1", "572c08ea963f", "17a5ae7c55b3",
        "d26f3bb10dd8", "720775959596", "720775959596", "720775959596",
        "ac3f941bdca5", "1b55799d577c", "22f22c6b4add", "7cabb21314f7", "420b4c907a10",
    )
    for card, effect in enumerate(effects, 36):
        data = border(source, 2, 90, 500)
        first = min(card, 40)
        data[LORDS + 63:LORDS + 72] = bytes(range(first, first + 9))
        actions = ONE + [(t, 155, 108, 1, 230) for t in (40200, 42000, 43800)]
        actions += [(49200, 264, 43 + 16 * (card - first), 1, 270),
                    (51000, 194, 120, 1, 200), (53600, 90, 115, 1, 320)]
        yield data, actions, {55900: effect}


def cards(source):
    # Fill the first page with nine consecutive item IDs, select and use one.
    own = {7: "7ef01ec2175c", 8: "8d20cd099e03", 15: "c433e66595e9",
           16: "9e0b2ed839f9", 17: "08d63450f8ec", 29: "d6a85adc6156",
           30: "c57b816405e8", 31: "2f952f2c691c", 32: "070e7bfe5631",
           33: "4bbb83ff43e0", 34: "29a6e9f19f72", 35: "23368dd6f109"}
    other = {20: "2312b0343d88", 21: "f563f15e260a", 22: "7a0b308515f2"}
    ruler = {9: "abfa204499ef", 10: "647448bf43c6", 11: "a79cef50d015",
             12: "647448bf43c6", 13: "647448bf43c6", 14: "abfa204499ef",
             18: "9a421b4b2c17", 19: "e5cb2d4d94df", 23: "35f71472273b",
             24: "a79cef50d015", 25: "29e4e4b2d77b", 26: "cb9a17e1d1f4",
             27: "647448bf43c6", 28: "a79cef50d015"}
    for item, digest in ({1: "3885c53f0476"} | own | other | ruler).items():
        data = bytearray(source)
        page, row = divmod(item - 1, 9)
        data[LORDS + 54:LORDS + 63] = bytes(range(1 + 9 * page, 10 + 9 * page))
        actions = [(18500, 145, 128, 1, 220), (20400, 270, 42 + 16 * row, 1, 200),
                   (22100, 193, 122, 1, 290)]
        if item in own or item in other:
            x, y = (241, 37) if item in own else (219, 53)
            actions += [(24500, x, y, 1, 220), (26200, 116, 170, 1, 250)]
            end = 28600
        elif item in ruler:
            actions += [(24100, 220, 49, 1, 245), (26000, 163, 90, 1, 290)]
            end = 28500
        else:
            actions += [(24100, 161, 92, 1, 220)]
            end = 25500
        yield data, actions, {end: digest}


def menus(source):
    # Map, officer transfer and equipment, siege, recruitment and reserves.
    for x, y, second, third, digest in (
        (107, 148, (20100, 239, 30, 1, 270), [], "c8d66d6690d1"),
        (125, 127, (20200, 196, 123, 1, 280), [(22700, 139, 47, 1, 250)], "550fb3199c51"),
        (125, 127, (20200, 194, 140, 1, 280), [(22700, 139, 47, 1, 250)], "cd2d9c1e3ef9"),
        (126, 149, (20200, 196, 120, 1, 280), [(23100, 168, 90, 1, 300)], "d5e9212bf0a4"),
        (144, 148, (20200, 194, 84, 1, 280), [], "f97a14103aca"),
    ):
        yield source, [(18500, x, y, 1, 220), second] + third, {25500 if third else 21700: digest}
    for y, digest in ((138, "4b0e04e6bbee"), (153, "45c73abfb83e")):
        yield source, [(18500, 126, 149, 1, 220), (20200, 196, y, 1, 280),
                       (22500, 155, 128, 1, 290), (23700, 117, 136, 1, 220)], {25500: digest}


def roads(source):
    # Identical rolls land on neutral ground or a garrison. Repeat via the west road.
    south = [(18500, 107, 128, 1, 290), (20200, 130, 130, 1, 250)]
    south += [(t, 166, 129, 1, 350) for t in (22500, 25600, 28600, 31800, 35000)]
    south += [(t, 128, 135, 1, 240) for t in (36700, 38700, 41200)]
    yield source, south, {36100: "038727b52b76", 46400: "621775215670"}
    yield move_garrison(source, 20), south, {36100: "4c41025fb029", 46400: "41f6ce8f14ef"}
    west = [(18500, 107, 128, 1, 245), (19880, 130, 130, 1, 242)]
    west += [(t, 128, 85, 1, 310) for t in range(21800, 29601, 1950)]
    west += [(37600, 142, 151, 1, 230), (40000, 142, 151, 1, 230)]
    yield move_garrison(source, 7), west, {37000: "f878fdc09faa", 46100: "04631a4d02bb"}


def scenarios(source):
    yield from wars(source)
    yield from formations(source)
    yield from menus(source)
    yield source, [(18500, 145, 128, 1, 220), (20100, 273, 28, 1, 120)], {21400: "7950f255b005"}
    yield from cards(source)
    # Rest with the last player to trigger monthly, quarterly and yearly updates.
    for month, digest in ((1, "50183a7ef0be"), (3, "4a7f17fa6c62"), (12, "9d437f592af3")):
        data = bytearray(source)
        data[2], data[4], data[5] = 3, 29, month
        data[LORDS + 8 * 80 + 42] = 1
        actions = [(18500, 162, 128, 1, 240), (21800, 158, 160, 1, 130), (23100, 158, 160, 1, 130)]
        yield data, actions, {24000: digest}
    for expansion, end, result in ((False, 160000, "f27ed0dcaeb2"), (True, 100000, "dd2bbae80f5c")):
        actions = [(t, 172, 161, 1, 165) for t in range(20200, end, 1100)]
        yield campaign(source, expansion=expansion), actions, {end: result}
    yield campaign(source, victory=True), [], {
        33000: "be93975cddc7", 66500: "8342a631b0c5", 88000: "312fa69a95a7",
    }
    # Switch the opening seat to Wu Zetian for a different personal ending.
    data = campaign(source, victory=True)
    data[8] = 13
    data[LORDS + 42] = 0
    data[LORDS + 13 * 80 + 42] = 2
    for i in range(36):
        town = city(data, i)
        if town[6] == 1:
            town[6] = 14
    for i in range(143):
        officer = general(data, i)
        if officer[21]:
            officer[21] = 14
    yield data, [], {33000: "dcd2de489874", 45500: "63055f147543", 89000: "1f148d1a4d8b"}
    yield from personal_endings(source)


# Two picture checks in each remaining ruler's own OVERCEL film.
PERSONAL = {
    1: ("8e74ffffe978", "b26f161a0873"),
    2: ("6d873a971a88", "0e85023b87e5"),
    3: ("97cb7173da04", "46cdbc581089"),
    4: ("5bf777edb687", "a4aacfd1efcd"),
    5: ("5913bd6eddb1", "f5e1d74b0cc3"),
    6: ("b25d44de4c40", "555595dfbf63"),
    7: ("1ebb7a2e9a4c", "19d50d3ba5c7"),
    8: ("17cbde6d3a1f", "7cd7b9af1f0d"),
    9: ("6c248158eb7a", "131833cd1de1"),
    10: ("ad2cd7a5962d", "ead17de92af3"),
    11: ("f38a1298e861", "aed2f48dba91"),
    12: ("91059230debd", "7029aefc91d3"),
}


def personal_endings(source):
    for ruler, (first, last) in PERSONAL.items():
        data = campaign(source, victory=True)
        manual = ruler in (1, 2, 4, 6, 7, 9, 11)
        initial = LORDS + 42
        target = LORDS + ruler * 80 + 42
        if not manual:
            # Move the active seat without replacing portrait or voice IDs.
            # If this ruler is already in play, swap seat records.
            if ruler in data[9:12]:
                data[data.index(ruler, 9, 12)] = 0
                data[initial:initial + 38], data[target:target + 38] = (
                    data[target:target + 38], data[initial:initial + 38]
                )
            else:
                data[target:target + 38] = data[initial:initial + 38]
        data[8] = ruler
        if 0 not in data[9:12]:
            data[initial] = 0
        data[target] = 1 if manual else 2
        for i in range(36):
            town = city(data, i)
            if town[6] == 1:
                town[6] = ruler + 1
        for i in range(143):
            officer = general(data, i)
            if officer[21]:
                officer[21] = ruler + 1
        actions = []
        if manual:
            actions = [(18500, 162, 128, 1, 240), (21800, 158, 160, 1, 130), (23100, 158, 160, 1, 130)]
            actions.extend((t, 108, 117, 1, 165) for t in range(24500, 41000, 1100))
        common, title = (("50dd9115794d", "cddcf61abd5f") if manual
                         else ("8342a631b0c5", "312fa69a95a7"))
        yield data, actions, {33000: first, 45500: last, 66500: common, 89500: title}
