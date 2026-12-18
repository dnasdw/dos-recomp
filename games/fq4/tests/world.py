"""World-map orders, party editing and equipment through the original menus."""

from concurrent.futures import ThreadPoolExecutor
from struct import pack_into

from common.dos import word

from . import smoke
from .commerce import save_at

EDITOR = [(464, 112), (466, 152)]
BAG = EDITOR + [(560, 15)]
STOCK = (576, 47)
# Row in the movement menu -> destination word in the original save.
ORDERS = {120: 0x7310, 152: 0x733C, 168: 0x7360}
PLACES = {1: (213, 390), 5: (246, 358), 100: (133, 37), 0: (271, 282)}


def clicks(points):
    return [(30000 + i * 2050, *point) for i, point in enumerate(points)]


def parties(data):
    """Read the player rosters, including teams after a variable-length edit."""
    pos = 0x7306
    teams = []
    while data[pos] != 0xFF:
        count = data[pos + 1]
        assert data[pos] == 0 and count
        pos += 16
        teams.append([word(data, pos + 2 * i) for i in range(count)])
        pos += 2 * count
    return teams


def equipped(data, team, member, item):
    expected = bytearray(data)
    if item:
        slot = 0xE12 + word(data, team + 16 + 2 * member) + 0x15
        assert data[slot] == 0 and data[0x380 + item] > 0
        expected[slot] = item
        expected[0x380 + item] -= 1
    return expected


def check(exe, game, work, orders, team, load):
    def run(name, actions, end, *, data=orders, scenes=(), save=False):
        tick, digest = FRAMES[name]
        return smoke.play_slot(exe, game, work, data, load + actions, {tick: digest}, end,
                               scenes=scenes, save=save)

    def move(case):
        row, place = case
        points = [(496, 80), (467, row), PLACES[place], (621, 15)]
        saved = run(f"move-{row}-{place}", clicks(points) + save_at(41100), 47400, save=True)
        expected = bytearray(orders)
        pack_into("<H", expected, ORDERS[row], place)
        assert saved[256:] == expected[256:], case

    def equip(case):
        member, item, stock_first = case
        actor, selection = (58, 104 + member * 16), (413, 88 + item * 16)
        order = [STOCK, selection, actor] if stock_first else [actor, STOCK, selection]
        actions = clicks(BAG + order) + [(44800, 622, 14), (46900, 622, 14)] + save_at(50000)
        name = f"equip-{member}-{item}-{'stock' if stock_first else 'actor'}"
        saved = run(name, actions, 56200, save=True)
        # The third stock row is empty.
        expected = equipped(orders, team, member, item if item != 3 else 0)
        assert saved[256:] == expected[256:], name
        return saved

    def exchange(case):
        name, member, point, recipient, item = case
        before = weapons[member]
        actions = clicks(BAG + [(57, 104 + member * 16), STOCK, point])
        actions += [(44800, 622, 14), (46900, 622, 14)] + save_at(50000)
        saved = run(name, actions, 56200, data=before, save=True)
        # The old weapon must have returned to stock or changed hands.
        assert saved[256:] == equipped(orders, team, recipient, item)[256:], name

    def edit(case):
        name, member, dest, index = case
        row = 104 + member * 16
        actions = clicks(EDITOR + [(57, row), (433, 104 + dest * 16), (444, 104 + index * 16)])
        actions.append((42200, 622, 14))
        if dest == 4:
            if name == "cancel-dismiss":
                run(name, actions + [(44900, 416, 205, 2), (46950, 622, 14)] + save_at(56500), 62800)
                return
            actions += [(44900, 416, 205)] + save_at(56500)
            end = 62800
        else:
            actions += [(44900, 622, 14), (46600, 309, 192), (48400, 315, 210)] + save_at(53800)
            end = 60000
        saved = run(name, actions, end, save=True)
        teams = parties(orders)
        origin = teams[1]
        if dest == 4:
            origin.pop(member)
        elif dest == 3:
            teams.append([origin.pop(member)])
        elif index >= len(teams[dest]):
            teams[dest].append(origin.pop(member))
        elif name != "locked-leader":
            target = teams[dest]
            origin[member], target[index] = target[index], origin[member]
        assert parties(saved) == teams, name
        assert orders[256:0x7306] == saved[256:0x7306], name

    def menu(case):
        name, button, point = case
        points = [button, (466, 152), point, (84, 94), (412, 119), (72, 128), (572, 49)]
        run(name, clicks(points), 44900)

    def dispatch(case):
        name, x, point, scenes = case
        points = [(x, 80), (467, 120), point, (462, 84), (476, 132), (480, 166), (450, 185)]
        run(name, clicks(points), 44900, scenes=scenes)

    def inspect(case):
        name, points = case
        actions = clicks(points) + [(46200, 622, 14), (48200, 622, 14)] + save_at(51100)
        saved = run(name, actions, 57200, save=True)
        assert saved[256:] == orders[256:], name

    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(move, [(row, place) for row in ORDERS for place in PLACES]))
        saves = list(pool.map(equip, EQUIPMENT))
        weapons = {0: saves[0], 1: saves[1]}
        list(pool.map(exchange, EXCHANGES))
        list(pool.map(edit, EDITS))
        list(pool.map(menu, MENUS))
        list(pool.map(dispatch, DISPATCH))
        list(pool.map(inspect, INSPECT))
    print(f"Verified {len(FRAMES)} world-map orders, party edits and equipment checks")


# Member index, item number, whether to select the item first.
EQUIPMENT = [
    (0, 2, False), (1, 1, False), (0, 1, False), (0, 3, True), (0, 4, True),
    (0, 5, False), (0, 10, False), (0, 11, False), (1, 18, True),
]
EXCHANGES = [
    ("replace", 0, (413, 152), 0, 4),
    ("unidentified", 0, (413, 184), 0, 6),
    ("dagger", 0, (413, 246), 0, 10),
    ("return", 0, (413, 136), 0, 0),
    ("pass", 0, (57, 120), 1, 2),
    ("close-list", 0, (570, 48), 0, 2),
    ("change-panel", 0, (255, 48), 0, 2),
    ("right-click", 1, (413, 104, 2), 1, 1),
]
# Member in team three, destination row (teams 2-4, new team, dismiss), target member.
EDITS = [
    ("locked-leader", 0, 0, 0), ("exchange", 0, 0, 1), ("same", 0, 1, 0),
    ("rotate", 0, 1, 11), ("promote", 1, 1, 0), ("transfer", 1, 2, 11),
    ("swap-leader", 1, 2, 0), ("new-team", 0, 3, 0), ("new-member", 1, 3, 1),
    ("dismiss-leader", 0, 4, 0), ("dismiss-last", 9, 4, 0), ("cancel-dismiss", 0, 4, 0),
]
MENUS = [
    ("edit-book", (464, 112), (592, 15)), ("edit-target", (464, 112), (608, 45)),
    ("edit-first", (464, 112), (286, 51)), ("edit-row", (464, 112), (59, 118)),
    ("map-close", (528, 112), (617, 15)), ("clock", (464, 80), (560, 15)),
    ("book-target", (496, 112), (608, 45)), ("book-top", (496, 112), (592, 15)),
    ("book-tab", (496, 112), (272, 17)),
]
DISPATCH = [
    ("diplomacy-5", 560, (246, 358), ("0005",)),
    ("diplomacy-96", 560, (34, 55), ("0060",)),
    ("march", 496, (213, 390), ()),
]
INSPECT = [
    ("roster", [(496, 112), (466, 152), (56, 104), (295, 48), (452, 120), (404, 170)]),
    ("roster-bag", [(496, 112), (466, 152), (560, 15), (256, 48)]),
    ("party", EDITOR + [(57, 119), (282, 47), (455, 147), (392, 168)]),
]


FRAMES = {
    "move-120-1": (35700, "961e1d93ccf544e1f31e24988adc2b383f89f356a3db36359edd867f1547f57d"),
    "move-120-5": (35700, "77f3ddaae308c318bc57fa5aa1921567582dd8f446d890eb232270c6e4faaf16"),
    "move-120-100": (35700, "9a55dd6acaacefe5a2d289259d4035246eafbe643144ee121e5a7140147c9e46"),
    "move-120-0": (35700, "85c203f24235b27ab049caa5ac221c2b643a930336237936491a83142c95a97e"),
    "move-152-1": (35700, "d9d0b7b49e1e2be5925bcd9e262b6501f6bb2b8b5982b9eed11698174193eccc"),
    "move-152-5": (35700, "f3a96b13c1b56ac463e74703db70287eca86235a55927a81eaf63a29879b0c20"),
    "move-152-100": (35700, "ab372f3e0969689a083b9492f3361dbb5b173d8819df8af6716ce5fce074fc49"),
    "move-152-0": (35700, "e2f466d492a54888984802cab5b2004a3abe1ad27f5ff98e20b0b24639cdab73"),
    "move-168-1": (35700, "6aea23e3d27dfa6baae1ea297fb13f32a11e7f387101f704a4184dc1e0b8d941"),
    "move-168-5": (35700, "e0817c4957185a8a4c042c2aa3ad7cce8c34545925f997d560ea4c30896b5bc0"),
    "move-168-100": (35700, "bff3b7e2c88a1a3c870c59a6ed8428bffdb7120fa6cb29794a70394415554076"),
    "move-168-0": (35700, "66a772bf440b3f7e254af6a4540d3bd4805c4656954bec7866f3b815760ee299"),
    "equip-0-2-actor": (42100, "397a4eac4d4e7eec4488cbd624178993d0b0a7a5c81ed38b33d6d53f5ced743d"),
    "equip-1-1-actor": (42100, "7f113a3a3f2747b7b4bcd2d2cf5e30296ce89f4eefefab8ecab79b20cbdc0eac"),
    "equip-0-1-actor": (42100, "e217b899f3fbb6555917f73cebdea3fac34c915788cf416bde6f2bcacab94982"),
    "equip-0-3-stock": (42100, "576c338a9ec0cfda20d89acec9a27f6cbb27de51ceb778f5157b257e9cb312cb"),
    "equip-0-4-stock": (42100, "0134a5fb94035234b5e5321e0ff49b71fe950d278b2fcca2526655bf76da0f36"),
    "equip-0-5-actor": (42100, "5aefe23f9088a53529598122fc7252c9565cf271302a0e8ad3527fcfc6e42d68"),
    "equip-0-10-actor": (42100, "4963af382f75d27c937334736dc33ca7e6690cf340220fe7282704968c0c628f"),
    "equip-0-11-actor": (42100, "2eeac664f63c3e068a8b6889d21927d17ecec7e8c93479498fc2be875b0495f6"),
    "equip-1-18-stock": (42100, "718e1c199279229c143c1e154cc1ac8b6386bf41258b60279726b03cc619be0f"),
    "replace": (42100, "f792d9786de3f6e9b64eca7b86d5bba76e22087a8576ac8512299afa75dbf402"),
    "unidentified": (42100, "a7f37a7d5fb1707bd4f625c02c4e1f3d6f42bebe060d293abd6c12a00eaa31a9"),
    "dagger": (42100, "578cbc81f5501e3842225784c62037991dc5dd7619d5df0ea40481448a510ce9"),
    "return": (42100, "9d922c321d205aa83e89e552d533987d0380f1c324dc6580a8cd214c32f7f9de"),
    "pass": (42100, "1a6999de91211a75cd7c1a4c65585dceb3b9c50f7833ae022b22ed2487a79d20"),
    "close-list": (42100, "28a038336ed0b7d34ec9fd4aac764045f355491d695b8fbe2fd8084bbe483851"),
    "change-panel": (42100, "20ebea9d58d55e627daa7262a1287d238a338bf00eb3ead6d43cf409179a67d2"),
    "right-click": (42100, "7f113a3a3f2747b7b4bcd2d2cf5e30296ce89f4eefefab8ecab79b20cbdc0eac"),
    "locked-leader": (40100, "04899a0d4148832be6886accdb4d8f00216ef222124dd261797dfc858d9fc1b9"),
    "exchange": (40100, "ceebf839c1c41d177564985018eb1ddc3bf1577f4f170b88f24651c4c11940e7"),
    "same": (40100, "15db1773777e5e35e1a6c3d32a46605e84cbf41e0f3a9d400491ab19286fc8f5"),
    "rotate": (40100, "c4d1d63600cc77b20a7c7d1e7256df95d8419aebe90d7655ca35781f2987378d"),
    "promote": (40100, "df54ecbbd147a2ac721101fccf73cc305fe35fc88855327d19f79c3ec15e60a6"),
    "transfer": (40100, "c7804c43851c554e68c66ac790ba8055793c2b3523fcdfecae5c15b2f16b960a"),
    "swap-leader": (40100, "eea59dedf7171d96009ef30ee9e55b8f1b3613923c2b7a31eff29a33bec11e87"),
    "new-team": (40100, "1ff66378170ca0c740edee0df770847c8eaf2eb331cbe1f576c38d75b1c0e847"),
    "new-member": (40100, "83c9b700f1360ac214ccfa7a44230dda26f4a6c3b60ca2105d748bd89e17dac7"),
    "dismiss-leader": (48100, "9ac93e00d8d2bd78264bb29611fc3b6b1d5bfc93d1b853b717ca9bbac1927fdd"),
    "dismiss-last": (48100, "9ac93e00d8d2bd78264bb29611fc3b6b1d5bfc93d1b853b717ca9bbac1927fdd"),
    "cancel-dismiss": (48100, "06622eb0e26fbe343be797861f44cdc5ee60c0a9f0fa66cf952cd52bea80ea59"),
    "edit-book": (40100, "7c1dbc721e42822427784724e1ff97f893378a7967602f44ba6955fdc268a58d"),
    "edit-target": (40100, "f9fa19b0a65d5cb6ba7ef7de85aca17c0da4b747d039bd52d84a9e39b05a26a3"),
    "edit-first": (40100, "91a0a83d1bfd77810fdbb4c6003e8be68fa83f748ae50620ef685fa48d010fce"),
    "edit-row": (40100, "1811d0585f36aaf60a2ef850f05f853cd1d142a9f6bab53a448059cb7689086f"),
    "map-close": (40100, "eadf08d8ccbb367e022865466e392847609c4958bcba0b83eba39ce6e1b3a5cf"),
    "clock": (40100, "b3658eed48ffa97bbe5b48f4a8b23989079f0c7bcb800e4ea4e2d4ef59e389e5"),
    "book-target": (40100, "764921913170546533579b935c56ee48fe7410d7601b444eba99d6cf4362e5b5"),
    "book-top": (40100, "805eac28ef8e4be36e8447fd50329676f81d1d330b764edca2068db2679f0172"),
    "book-tab": (40100, "1345331343e0a97bd19f4001d7a129aef479082aec1704dab70479848becf5ff"),
    "diplomacy-5": (44900, "0d9e3d5c5592da95d990d736478839fc4025fc9ae79764cb38c7736bfc5dc041"),
    "diplomacy-96": (44900, "975aeb4491456c545d91e3adb2abcedf7d98c5e37448f05866830955cef64c21"),
    "march": (44900, "23089529e0d0bd95b78a8b1a14ce887f90c84ded11e75357e587c35c49de51dd"),
    "roster": (42400, "2544fcfa111e363ca577b995b2873876281b49cb9be0cf01ca9fdffdcf815392"),
    "roster-bag": (42400, "ee4ba0ecc448ebe19ce7df6121f355597ddbfe34e33fa922fcf3ccc1a881e427"),
    "party": (42400, "d414ef0524566ec91d208461e7d80cdb47db900a20c7b1185a5ef3c882bd94b1"),
}
