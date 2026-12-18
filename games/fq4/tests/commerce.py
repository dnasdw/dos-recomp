"""Walk to town counters, return to the world map and verify slot four after restart."""

from concurrent.futures import ThreadPoolExecutor
from struct import pack_into

from common import replay
from common.dos import word

from . import counters, smoke

# Display order in the shop in FQFBANK 46. Prices are for the entire bundle,
# in tens of gold. The stock byte can hold at most 99 of an item.
GOODS = {
    3: (1, 40), 4: (1, 40), 27: (1, 50), 41: (1, 10),
    42: (1, 20), 43: (1, 20), 45: (1, 100), 65: (1, 10),
    68: (10, 10), 69: (1, 30), 70: (2, 4), 71: (2, 4),
}
CLASSES = {119: (84, 1), 135: (85, 10), 151: (87, 5), 167: (88, 15)}
DESTINATION = {0x121: 0x56, 0x12C: 0x34, 0x11C: 0x18}


def save_at(t):
    return [(t, 560, 111), (t + 2100, 480, 72), (t + 3900, 461, 167)]


def enter_shop():
    return [(35000 + 1350 * i, 335, 50) for i in range(10)]


def clear_route(data, location, leave=0):
    # The scan at 1A58:1AC4 checks the low location byte for foreign
    # teams. Regroup the guards with another unit of their own faction.
    faction, target, count = {0x121: (4, 0x55, 2), 0x12C: (5, 0x2D, 1)}[location]
    teams = []
    pos = 0x5E12
    while data[pos] != 0xFF:
        if data[pos] == faction and data[pos + 6] < 0xFB:
            teams.append(pos)
        pos += 16 + 2 * data[pos + 1]
    assert any(data[t + 2] == target for t in teams)
    guards = [t for t in teams if data[t + 2] == DESTINATION[location]]
    assert len(guards) == count
    for t in guards[leave:]:
        data[t + 2] = target


def trip(data, location, row):
    if location == 0x11C:
        # Select the first soldier, confirm the class and right-click out.
        actions = enter_shop() + [(50000, 260, 87), (52000, 250, row)]
        actions += [(54500 + 1860 * i, 312, 180, 2) for i in range(4)]
        actions += [(63500 + 1250 * i, 317, 348) for i in range(22)]
        actions += [(93700, 608, 15), (96200, 315, 196), (98600, 314, 211)]
        return actions + save_at(105500), 53700, 111700

    clear_route(data, location)
    actions = counters.counter(location, row, 104)
    actions += [(t, 1) for t in range(44600, 52000, 1700)]
    actions += [(53000 + i * 1350, 312, 345) for i in range(5)]
    actions += [(65200, 608, 16), (67600, 314, 196), (69800, 314, 214)]
    return actions + save_at(77600), 74700, 83600


def check_state(case, data, saved, team):
    location, row, cash = case
    actor = 0xE12 + word(data, team + 18)
    assert actor == 0x42B2
    assert len(saved) == len(data) and saved[:4] == b"FQ-4"
    assert saved[0x37B] == word(saved, 0x7348) == DESTINATION[location]
    if location == 0x121:
        cost, offset = 300, actor + 8
        change = 0x10 << ((row - 119) // 16)
    elif location == 0x12C:
        cost, offset, change = 50, 0x4A4, 1
    else:
        change, cost = CLASSES[row]
        offset = actor + 12
    assert data[offset] == (85 if location == 0x11C else 0)
    paid = cash >= cost and data[offset] != change
    assert word(saved, 0x47E) == cash - (cost if paid else 0), case
    assert saved[offset] == (change if paid else data[offset]), case


def check(exe, game, work, orders, team, explore):
    if replay.coverage_dir:
        blocks = (replay.coverage_dir / "blocks.txt").read_text(encoding="ascii").splitlines()
        offsets = {int(k[-4:], 16): i for i, k in enumerate(blocks) if k.startswith("2 1A58:")}

    def visit(case):
        location, row, cash = case
        data = bytearray(orders)
        pack_into("<H", data, team + 2, location)
        pack_into("<H", data, 0x47E, cash)
        actions, tick, end = trip(data, location, row)
        run = smoke.prepare(game, work)
        first, fourth = run / "FQ4GD.0", run / "FQ4GD.3"
        first.write_bytes(data)
        fourth.write_bytes(bytes(len(data)))
        result, restored = TRIPS[case]
        log = smoke.play(exe, run, explore + actions, {tick: result}, end)
        assert log.count("rb FQ4GD.0") >= 2 and first.read_bytes() == data
        assert f" scene {location:04x}" in log and f" scene {DESTINATION[location]:04x}" in log
        assert "rb+ FQ4GD.3" in log
        if replay.coverage_dir and location != 0x11C:
            counters.check_charges((location, row, 104, cash, "walk"), run, offsets)
        saved = fourth.read_bytes()
        check_state(case, data, saved, team)

        # Start a new process with an untouched copy of the fourth slot.
        run = smoke.prepare(game, work)
        (run / "FQ4GD.0").write_bytes(orders)
        fourth = run / "FQ4GD.3"
        fourth.write_bytes(saved)
        log = smoke.play(exe, run, [(27000, 300, 213)] + save_at(30000), {29500: restored}, 36700)
        assert log.count("rb FQ4GD.3") >= 2 and "rb+ FQ4GD.3" in log
        assert (run / "FQ4GD.0").read_bytes() == orders
        again = fourth.read_bytes()
        assert saved[8:32] == again[8:32] and saved[256:] == again[256:], case

    def buy(case):
        item, cash, count = case
        row = 119 + 16 * list(GOODS).index(item)
        data = bytearray(orders)
        pack_into("<H", data, team + 2, 0x1C2)
        pack_into("<H", data, 0x47E, cash)
        data[0x380 + item] = count
        run = smoke.prepare(game, work)
        first, fourth = run / "FQ4GD.0", run / "FQ4GD.3"
        first.write_bytes(data)
        fourth.write_bytes(bytes(len(data)))
        actions = enter_shop() + [(52000, 244, row), (54000, 312, 180, 2)]
        log = smoke.play(exe, run, explore + actions, {53800: PURCHASES[case]}, 56200)
        assert " scene 01c2" in log and first.read_bytes() == data
        assert "rb+ FQ4GD.3" not in log and not any(fourth.read_bytes())
        if replay.coverage_dir:
            quantity, price = GOODS[item]
            expected = 0x8078 if count + quantity > 99 else 0x8073 if cash < price else 0x8064
            hits = (run / "blocks.bin").read_bytes()
            assert [ip for ip in (0x8064, 0x8073, 0x8078) if hits[offsets[ip]]] == [expected], case

    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(visit, TRIPS))
        list(pool.map(buy, PURCHASES))
    print(f"Verified {len(TRIPS)} shop save/reload pairs and {len(PURCHASES)} item purchases")


# Location, menu row and balance. Check the visit and the reloaded map.
TRIPS = {
    (0x11C, 119, 0): (
        "7fe3c88be279e1d2e77ebb1a3f9120805cc59425e33c58fcfa6795136fbe164b",
        "a5ff33f0cfdd7ab68131814a6e4b68bea00abf592e57978324c96dda388ff703",
    ),
    (0x11C, 119, 1): (
        "6076225d1cc018cbeb3a1ac99f1a1ee2716856babf2c7e5cb7a2799ae591d590",
        "a5ff33f0cfdd7ab68131814a6e4b68bea00abf592e57978324c96dda388ff703",
    ),
    (0x11C, 119, 2): (
        "7d77657fb23ca5deb315359895fe475a7a45b4555b0f934f1a23724eb8b34fe5",
        "a5ff33f0cfdd7ab68131814a6e4b68bea00abf592e57978324c96dda388ff703",
    ),
    (0x11C, 135, 10): (
        "26b7d97eb8c63f51c344fecc66ee3a231a920ff737af5c3eeb70457d2f6e2618",
        "a5ff33f0cfdd7ab68131814a6e4b68bea00abf592e57978324c96dda388ff703",
    ),
    (0x11C, 135, 11): (
        "19900477a4aa7f256ef177779d61b18b786316d7ced5c565aeecc3234cd2fbc3",
        "a5ff33f0cfdd7ab68131814a6e4b68bea00abf592e57978324c96dda388ff703",
    ),
    (0x11C, 135, 9): (
        "4fdecd7ea8d538fe21494725b77d24d02a72cf766b38238511b903e0d773a327",
        "a5ff33f0cfdd7ab68131814a6e4b68bea00abf592e57978324c96dda388ff703",
    ),
    (0x11C, 151, 4): (
        "c437a67508ffd69ea496e4d2e627a74cc5837898a00463a4ff3191bcb0069082",
        "a5ff33f0cfdd7ab68131814a6e4b68bea00abf592e57978324c96dda388ff703",
    ),
    (0x11C, 151, 5): (
        "8c4388690978c2667fe998bc98dda72e87b73c424ac17b2017db573a115985c2",
        "a5ff33f0cfdd7ab68131814a6e4b68bea00abf592e57978324c96dda388ff703",
    ),
    (0x11C, 151, 6): (
        "831d146db8bdc654c94058cdbb1278727498324e0e24ad775eb2268afd5d1476",
        "a5ff33f0cfdd7ab68131814a6e4b68bea00abf592e57978324c96dda388ff703",
    ),
    (0x11C, 167, 14): (
        "20924adf772e44602cf0c3781b235f454834a5d0bcf477807cc673a5043feada",
        "a5ff33f0cfdd7ab68131814a6e4b68bea00abf592e57978324c96dda388ff703",
    ),
    (0x11C, 167, 15): (
        "533db9a29a67556e83e500873675fe34824cd432147a5db5f834e4e70a571495",
        "a5ff33f0cfdd7ab68131814a6e4b68bea00abf592e57978324c96dda388ff703",
    ),
    (0x11C, 167, 16): (
        "314581c40fb88fe1fe588a5c6f438ce8ed05beb523ea945982e9fdac33f8685d",
        "a5ff33f0cfdd7ab68131814a6e4b68bea00abf592e57978324c96dda388ff703",
    ),
    (0x121, 119, 299): (
        "9714693a098757b1d801fa6816cecdcf0a83ba1c5da3d5a45b6e3829a0162b39",
        "4676fd9f2e3db6c83328b3b2e8decb5c861201bcffd87dba890d12545b074d22",
    ),
    (0x121, 119, 300): (
        "e759922d5c639a517fa9ba016984a070112b729b27437419a2c5cca8f3bff27b",
        "4676fd9f2e3db6c83328b3b2e8decb5c861201bcffd87dba890d12545b074d22",
    ),
    (0x121, 135, 300): (
        "e759922d5c639a517fa9ba016984a070112b729b27437419a2c5cca8f3bff27b",
        "4676fd9f2e3db6c83328b3b2e8decb5c861201bcffd87dba890d12545b074d22",
    ),
    (0x121, 151, 300): (
        "e759922d5c639a517fa9ba016984a070112b729b27437419a2c5cca8f3bff27b",
        "4676fd9f2e3db6c83328b3b2e8decb5c861201bcffd87dba890d12545b074d22",
    ),
    (0x121, 167, 300): (
        "e759922d5c639a517fa9ba016984a070112b729b27437419a2c5cca8f3bff27b",
        "4676fd9f2e3db6c83328b3b2e8decb5c861201bcffd87dba890d12545b074d22",
    ),
    (0x121, 119, 301): (
        "9714693a098757b1d801fa6816cecdcf0a83ba1c5da3d5a45b6e3829a0162b39",
        "4676fd9f2e3db6c83328b3b2e8decb5c861201bcffd87dba890d12545b074d22",
    ),
    (0x12C, 199, 49): (
        "e355d6392f072337fb220d18bb61e63f33f46505a19a58556780d872deede668",
        "d2756ca2f26f699edf8854f468b91aa085ec9485eb1db44bf14ea2143ebcd290",
    ),
    (0x12C, 199, 50): (
        "e51d1bd78b9c75465e2346dc49ac2ad791dfc94f18a0c8988f54a55a256f0669",
        "d2756ca2f26f699edf8854f468b91aa085ec9485eb1db44bf14ea2143ebcd290",
    ),
    (0x12C, 199, 51): (
        "5f29afa51b3508834d1d4c90563e97baf61081e6e4b7987c97c4cf887e538eee",
        "d2756ca2f26f699edf8854f468b91aa085ec9485eb1db44bf14ea2143ebcd290",
    ),
}

# Item, balance and existing quantity.
PURCHASES = {
    (27, 50, 0): "0cc793c720844c35fc5eab3c1cabd0766bcaf0ba6ce20ae04575c1992c663a76",
    (3, 39, 0): "219737d82a7f22c3213064538fde5d89ec32f865b1f81b4d5dc7ca872c297026",
    (3, 40, 0): "1d3e32d42e1f6e1abaae95df4e48bdb32eb27e8afd95584c1b283532239ea66f",
    (3, 40, 98): "e1f2368d286eaea0ef4cbfc38f792189baf48fc003a8aaf2d15c53e7764eec04",
    (3, 40, 99): "dfb5d77b96f692141e6d0ee98c46d663dc80a6b57d68a57b1b5c77534ea98b39",
    (3, 41, 0): "74d0941e45dc7059eec1241dd7e333eecfc43f430524e712c64f9adc3098e168",
    (4, 40, 0): "8fa0a7b7bf5a007cda15b60484525960fe31a2011e3edce7207e5c6812a4958e",
    (41, 10, 0): "93bdd54e46819cf14e1687e3a383474a51ab2a8ba2907f90172feecd005e0f51",
    (42, 20, 0): "2d8f88f354ed8a5bfe1acc0978c6fbae022ecfb801f3275f8d423e461f503521",
    (43, 20, 0): "0a943fdccbb6f5c45e42bb6a0a4f61ac5abc2112d111183f1168eb8ae06afa48",
    (45, 100, 0): "c56d7b0a5da8dc1a507f2c5711226b34a11e8e4066e094489e128e774dde9db9",
    (65, 10, 0): "3994cfd46f541751bdd93c762880c21f467845448be4b7e07bc224d62e0b66ea",
    (68, 10, 0): "31712d29f2556c6c76c05b6fc371656e8c994f5c952a328533458a9e18752d8c",
    (68, 10, 89): "a68181a3daeedec12760c2d4754d095dcea2e6c4ec6144fc06a41c6c8647c989",
    (68, 10, 90): "47c60f981a57d629cb8d80ebea333ec40e684e81279a509a3726d4b6b1950491",
    (68, 11, 0): "5ecb7f0edcee5517dedeed931bdc23bc8bc8811b39a28fc89d4b7500b48bbb4b",
    (68, 9, 0): "652b607c755b832d3b22b6d2b31673a3a1b31dd7da3a3ff5367665e820faf6a8",
    (69, 30, 0): "39df6149a79b357bdad1ee4ce9c53a338e95c15d1bcbd1c20b3126368a29ce7a",
    (70, 3, 0): "1b256325029d7815cb5816f9390a39d4c6bfef3af0d78ae484d517716f41afd6",
    (70, 4, 0): "415ad098ec05d46c424009ccc1a29c33c5e9e6075167f07870e8afc9d1f624cb",
    (70, 4, 97): "a67d7edfad0338f9e900363adfd80d6bb8fbf8091f537fcdd8922777086a202d",
    (70, 4, 98): "74e577119f8c517494cdf5f21ce58346d70d52f89329a4ee2340fdc98275d230",
    (70, 5, 0): "27d2f892bc46b5e310d1573e24c115d3e72975b9d2ad33762fdf2c43151830d9",
    (71, 4, 0): "0d0158b9d6f072ff1a4fe10ca3edc3fd39ac1fe5c51ae34171b9c3faa9590c03",
}
