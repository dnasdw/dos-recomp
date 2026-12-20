"""Prepare ordinary menu-loadable saves from the first chapter."""

import struct

from common.replay import replay
from .smoke import INTRO, LOAD, events, frame

UP, DOWN, LEFT, RIGHT = 72, 80, 75, 77
ENTER, SPACE, ESC = 28, 57, 1


def repeat(start, count, interval, key=SPACE):
    return [(start + i * interval, key) for i in range(count)]


def opening(exe, run):
    # Let the opening finish without the usual Enter shortcut.
    trace = replay(exe, run, events(60000, 200000, 325000), timeout=180)
    assert "rb horse1.img " in trace and "rb jxqy1.anm " in trace
    assert frame(run, 325000) == "bc2c9d4b082cf0390c65dc382100d33e1518d8ef6723c0f6d028df6d0a2e5666"
    trace = replay(exe, run, events(
        *INTRO, (28000, ENTER), 63000, 170000, *repeat(171000, 105, 650), 241000,
    ), timeout=180)
    assert "CD play 23 " in trace and "CD play 4 " in trace
    assert frame(run, 170000) == "855299f1f133490005c7ff2ba9f42666a51e0b9de9a5968ea5d13cfac2049f25"
    assert frame(run, 241000) == "529cdddb0f0fd05832d3775b8a4f28cfdb461901ff2f94348d221ffee86a9163"


def prepare(game, area=None, position=None, fields=()):
    data = bytearray((game / "SAVE0.DAT").read_bytes())
    assert len(data) == 17266
    if area is not None:
        # Each PLACE record has 30 NPCs. The last 240 save bytes hold their
        # x, y, direction and movement timer. Start at the map's initial state.
        with (game / "PLACE.BIN").open("rb") as places:
            places.seek(area * 2784)
            place = places.read(2784)
        assert len(place) == 2784
        struct.pack_into("<H", data, 1404, area)
        for k in range(30):
            pos = 864 + k * 64 + 20
            struct.pack_into("<4H", data, 17026 + k * 8, *struct.unpack_from("<3H", place, pos), 0)
    if position:
        # Six trail points for the party, newest first.
        x, y, direction = position
        dx, dy = [(0, 1), (0, -1), (1, 0), (-1, 0)][direction]
        for i in range(6):
            # The road entrance is less than six tiles from the map edge.
            struct.pack_into("<3H", data, 1106 + i * 6,
                             max(0, x + dx * i), max(0, y + dy * i), direction)
    for offset, value in fields:
        struct.pack_into("<H", data, offset, value)
    return data


def campaign(exe, game, run):
    def play(name, inputs, checks, **save):
        (run / "SAVE0.DAT").write_bytes(prepare(game, **save))
        trace = replay(exe, run, events(*LOAD, *inputs), timeout=120)
        assert "rb save0.dat " in trace and "rb map.dat " in trace
        for ms, digest in checks.items():
            actual = frame(run, ms)
            assert actual.startswith(digest), (name, ms, actual)
        print("Verified", name, *checks.values(), flush=True)
        return trace

    # Step through the doorway at (33,82), then save inside in slot five.
    trace = play("house", [
        (38500, UP, 200), 40700, (41000, UP, 700), 42600, (43000, ESC),
        (43400, UP), (43700, UP), (44000, ENTER), *repeat(44300, 4, 300, DOWN),
        (45700, ENTER), 46200,
    ], {40700: "8aab935b5788d93fd0419359", 46200: "a13348d807be6a93e52454ab"}, position=(33, 83, 0))
    assert "rb+ save4.dat " in trace
    inside = (run / "SAVE4.DAT").read_bytes()
    assert struct.unpack_from("<H", inside, 1404) == (2,)
    assert struct.unpack_from("<3H", inside, 1106) == (19, 14, 0)

    talk = [(38500, SPACE), 39800, *repeat(40000, 12, 800), 50000, 54000]
    for name, area, x, y, money, ms, digest in (
        ("market", 5, 67, 116, 100, 39800, "e4bd1f0f470a18a9f05f34e9"),
        ("smith", 8, 14, 9, 1000, 50000, "d74f646f30de3eac993fb8d4"),
        ("gambler", 9, 6, 9, 100, 39800, "1aefd3e3e2ab3facf7e0969d"),
        ("master", 1, 48, 9, 100, 50000, "93835b3d4833e98620c34bfb"),
        ("assassin", 18, 40, 16, 100, 50000, "2bdcfcecf3f1684c84a8edd1"),
        ("inn", 10, 22, 10, 100, 50000, "7a8fd9c3fe0160943ffa2eb2"),
        ("empty purse", 10, 22, 10, 0, 50000, "696bc0d859050e4f6c87c1e7"),
    ):
        play(name, talk, {ms: digest}, area=area, position=(x, y, 0), fields=[(1096, money)])
    play("dice", [
        *talk, (54500, UP), (54800, RIGHT), (55200, DOWN), (55500, ENTER),
        56000, 61800, (64000, ENTER), 66000, (67000, ESC), 69000,
    ], {56000: "5592c2e02902efd0e4858516", 69000: "f638ad9e02e001dea19faac4"}, area=9, position=(22, 8, 0))
    play("cave", [(38500, UP, 8000), 47900, (49500, RIGHT, 7900), 58500],
         {47900: "0fa9d772f0b3b8d178859731", 58500: "c9ae01e08891ebd04c07f4a1"}, area=22, position=(8, 78, 0))

    # HP and four (item, quantity) pairs, beginning with two healing pills.
    bag = [(20, 100), (1148, 58), (1150, 2), (1152, 4), (1154, 1),
           (1156, 42), (1158, 1), (1160, 61), (1162, 3)]
    play("healing", [
        (38500, ENTER), (38900, DOWN), (39300, ENTER), 40000, (40200, ENTER),
        (41000, DOWN), (41700, ENTER), (42500, ENTER), 43400,
    ], {40000: "99d6b4c96709ad4e74e5d61a", 43400: "c629dea508997a2baa62cee8"}, fields=bag)

    road = [(38500, RIGHT, 11500), 51000]

    def battle(name, inputs, checks, fields=()):
        trace = play(name, [*road, *inputs], checks, area=3, position=(2, 8, 3), fields=fields)
        assert "CD play 15 " in trace and "rb fight/enemy000.anm " in trace
        assert "PCM 50000 " in trace
        return trace

    # Hengshan Snow costs five points. One below, exactly enough and one above.
    for mp in (4, 5, 6):
        battle(f"cost {mp}", [
            (51500, UP), (51900, ENTER), 52500, (52800, ENTER), 53900,
            (54500, ENTER), 56100, 57500, 61000,
        ], {53900: "8a5171ad4698455ffa2d9f4d" if mp == 4 else "73ff7b699eb2c481296062e8"}, [(22, mp)])

    battle("defeat", [*repeat(51500, 10, 900, ENTER), 61000],
           {61000: "2763d03d07a370657ade1bc1"}, [(20, 1), (30, 1)])
    battle("combat inventory", [
        (51500, DOWN), (51800, DOWN), (52100, ENTER), 52600, (52900, ENTER),
        (53800, ENTER), (54900, ENTER), 56700,
    ], {52600: "99d6b4c96709ad4e74e5d61a", 56700: "89e10e944b524fd3c308040c"}, bag)
    finish = [
        (51500, UP), (51900, ENTER), 52500, (52800, ENTER), (54000, ENTER),
        (55500, ENTER), 57000, 64000, *repeat(64500, 30, 750, ENTER), 88000,
    ]
    for name, party, digest in (("victory", [], "1f9c30fa31fbcd8ad48cf030"),
                                ("party", [(1102, 1), (1104, 2)], "a521b271d4dc6f6c887a9cfd")):
        trace = battle(name, finish, {88000: digest}, party)
        assert "CD play 20 " in trace and trace.count("CD play 4 ") >= 2

    # The same encounter, with enough internal energy for each learned move.
    for skill, keys, digest in (
        (10, [RIGHT], "29e9279bc77b8242ef888319"),
        (11, [DOWN], "f1901c8a6fe0d611de3cf27d"),
        (12, [DOWN, RIGHT], "956866e7d18aa5856f80571e"),
        (13, [DOWN, DOWN], "d39109488af20052d4a2098b"),
        (61, [RIGHT, DOWN, DOWN], "f45f0e55f33c7211206bbc23"),
    ):
        mp = 250 if skill == 61 else 150
        trace = battle(f"move {skill}", [
            (51500, UP), (52000, ENTER), *((52400 + i * 400, k) for i, k in enumerate(keys)),
            53700, (53900, ENTER), (54700, ENTER), 65000,
        ], {53700: digest}, [(22, mp), (26, mp)])
        assert ("CD play 20 " in trace) == (skill != 10)

    play("equip", [
        (38500, ENTER), (38900, DOWN), (39300, ENTER), (40100, RIGHT),
        (40600, ENTER), (41500, ENTER), (41800, ENTER), 42300,
    ], {42300: "3bb28c8c9cd937ec230ab743"}, fields=bag)
    play("tavern", talk, {39800: "0ce4e8df468e4dd0d01a29da"}, area=11, position=(25, 12, 0))
    # The eastern boundary is guarded by a story condition. Lu Qing turns
    # the party around, then control returns to normal movement.
    play("east gate", [
        (38500, RIGHT, 300), 42100, (42500, SPACE), 43200, (44000, LEFT, 3500), 49000,
    ], {42100: "3c18b6d05f6239fb5ce89c7c", 49000: "c40cc2a3ce7983746bcc4d77"}, position=(78, 82, 3))
    play("hall", [(38500, UP, 6000), 46000, (46500, UP, 5000), 52000],
         {46000: "5eb18fdb44c2c8f009332828"}, area=1, position=(39, 48, 0))
    battle("ally attack", [
        (51500, ENTER), (52000, ENTER), 52700, (53100, UP), (53500, ENTER), 54200,
        (54500, ENTER), (55100, ENTER), 60000, 66200,
    ], {60000: "71ad3e1718d1173faab58446", 66200: "2c557b1bb806c28ed74b19be"}, [(1102, 1)])
    battle("combat status", [
        (51500, DOWN), (51800, ENTER), 52300, (52500, ESC), (53400, DOWN),
        (53700, ENTER), (54700, ENTER), (55500, ESC), (55800, ESC), 56500,
    ], {52300: "a76740797ecbd4b180686de8", 56500: "bdef490348b88b20f59ec75a"})

    # Take the full party through five encounters and then inspect different
    # party members by varying the directions on the next three walks.
    for directions, digest in (
        ((LEFT, LEFT, UP), "99d3b25e428184be74466e97"),
        ((DOWN, LEFT, DOWN), "60209077e02a391d56f4b2ee"),
        ((UP, RIGHT, DOWN), "6fff36fd1a8ef9c70b6a2251"),
    ):
        commands = [*repeat(51500, 55, 720, ENTER), (93000, RIGHT, 12500), *repeat(106000, 60, 720, ENTER)]
        for i, direction in enumerate(directions):
            start = 150000 + 42000 * i
            commands += [(start, direction, 8800), *repeat(start + 9000, 41, 750, ENTER)]
        trace = battle(f"forest {directions}", [*commands, 278000], {278000: digest},
                       [(1102, 1), (1104, 2)])
        assert trace.count("CD play 20 ") == trace.count("CD play 15 ") == 5

    # Keep the full party together for nine victories on a longer walk.
    directions = (UP, RIGHT, DOWN, UP, UP, LEFT, LEFT, UP, RIGHT, RIGHT)
    commands = [*repeat(51500, 55, 720, ENTER), (93000, RIGHT, 12500), *repeat(106000, 60, 720, ENTER)]
    for i, direction in enumerate(directions):
        start = 150000 + 42000 * i
        commands += [(start, direction, 8800), *repeat(start + 9000, 41, 750, ENTER)]
    checks = {
        377000: "7e05ecfec53109689a8517bb",
        489000: "6f4cd8b4c9afb01396ec4719",
        572000: "bcab81a6fcf2e281f43f106b",
    }
    inputs = sorted([*commands, *checks], key=lambda e: e if isinstance(e, int) else e[0])
    trace = battle("long forest walk", inputs, checks, [(1102, 1), (1104, 2)])
    assert trace.count("CD play 20 ") == trace.count("CD play 15 ") == 9
