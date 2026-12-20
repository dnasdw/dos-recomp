"""Longer normal-input replays from fresh campaigns and their own save files."""

import struct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import scenes, smoke
from .scenes import ENTER, FLEET, INDEX, ROUTES, SAVE, SHIP, SLOT, choose, field

# SNR1..6 events keyed by (captain, port, facility, chapter, substage).
# The last events for these five captains are ordinary town visits.
ENDINGS = [
    (0, 0, 7, 5, 7),
    (2, 29, 5, 5, 4),
    (3, 97, 7, 4, 4),
    (4, 0, 7, 3, 3),
    (5, 2, 1, 5, 3),
]
VISITS = [
    (0, 0, 2, 1, 1),
    (0, 0, 7, 1, 2),
    (0, 74, 1, 3, 2),
    (0, 74, 7, 3, 7),
    (0, 99, 3, 4, 1),
    (1, 1, 3, 0, 1),
    (1, 26, 4, 5, 3),
    (2, 29, 5, 0, 0),
    (2, 1, 3, 0, 2),
    (2, 29, 1, 3, 0),
    (2, 29, 6, 4, 1),
    (2, 1, 7, 5, 2),
    (3, 33, 7, 0, 0),
    (3, 33, 7, 1, 0),
    (5, 2, 1, 0, 1),
    (5, 2, 2, 0, 2),
    (5, 2, 3, 1, 0),
    (5, 13, 8, 5, 2),
]


def keys(start, count, interval=1900, key=28):
    return [(start + i * interval, key) for i in range(count)]


def save_at(start):
    return [(start + t - 33000, *args) for t, *args in scenes.SAVE_FIRST]


def balance(data):
    return struct.unpack_from("<I", data, field(0x12AE))[0]


def shipyard(play, lisbon):
    # Use the same 960-coin offer as B8. Enter AB, assign five sailors and
    # accept the default gun count. Save the pending order through the menu.
    actions = (
        ROUTES["exact-funds"]
        + [
            (55500, 167, 222),
            (57000, 185, 222),
            (58500, 31, 110),
            (60000, 30, 63),
            (62000, 547, 371),
            (63700, 605, 421),
        ]
        + keys(65700, 3)
        + keys(72400, 3, 2100, 1)
        + save_at(85600)
    )
    order = play("order", lisbon(2, 960), actions, writes=True)
    days = field(0x6AA3)
    assert balance(order) == 0 and order[days] == 25
    # The name editor stores its own two-byte glyph indices.
    assert order[field(0x5892) : field(0x5897)] == b"\x82\xc0\x82\xc1\0"
    assert order[field(0x58A4)] == 5

    # Replay the same order one day before and on the delivery date.
    pending = bytearray(order)
    pending[days] = 1
    actions = ENTER + keys(37900, 4) + keys(51800, 3, 2100, 1) + save_at(63000)
    early = play("early", pending, actions, writes=True)
    assert early[days] == 1 and balance(early) == 0
    assert early[field(SHIP) : field(SHIP + 9)] == order[field(SHIP) : field(SHIP + 9)]
    pending[days] = 0
    # Cancel at the offer, then confirm it on a fresh load of the same slot.
    leave = [(58000, 1)] + save_at(70600)
    play("decline", pending, ENTER + keys(37900, 4) + leave)
    actions = ENTER + keys(37900, 5) + leave
    delivered = play("deliver", pending, actions, writes=True)
    assert delivered[days] == 255 and balance(delivered) == 15000
    assert delivered[field(SHIP + 2) : field(SHIP + 6)] == bytes((24, 24, 70, 80))


def market(play, lisbon):
    one = [(65000, 525, 395), (66500, 605, 420)]
    # An extra Escape changes which menu receives the save clicks.
    play(
        "leave-market",
        lisbon(0),
        choose(0) + one + keys(71700, 3, 2000, 1) + save_at(84100),
    )
    actions = choose(0) + one + keys(71700, 2, 2000, 1) + save_at(84100)
    first = play("dairy", lisbon(0), actions, writes=True)
    assert balance(first) == 25000 - 36
    actions = choose(1) + [(64900, 525, 395), (66900, 605, 420)]
    actions += keys(69900, 3) + keys(78000, 3, 2100, 1) + save_at(89200)
    second = play("restock", first, actions, writes=True)
    assert balance(second) == balance(first) - 36
    deposit = choose(0) + [(65000, 525, 395), (66500, 525, 420), (68000, 605, 420)]
    play(
        "bank-ten",
        lisbon(8),
        deposit + keys(71300, 6) + keys(84000, 5, 2200, 1) + save_at(97000),
    )
    for name, facility, row in (
        ("bank-1", 8, 1),
        ("bank-3", 8, 3),
        ("house", 7, 0),
        ("audience", 5, 1),
    ):
        play(name, lisbon(facility), choose(row))


def tavern(play, lisbon):
    # Pick the sixth command and compare the two sides of both wager limits.
    menu = choose(5)[:9]
    one, zero, five, nine = (525, 395), (525, 420), (548, 372), (572, 348)

    def wager(start, digits):
        return [(start + i * 1450, *xy) for i, xy in enumerate([*digits, (605, 420)])]

    cards = menu + keys(52900, 6, 1750)
    for amount, digits in [
        (9, [nine]),
        (10, [one, zero]),
        (500, [five, zero, zero]),
        (501, [five, zero, one]),
    ]:
        actions = cards + wager(65200, digits) + keys(72400, 13)
        play(f"blackjack-{amount}", lisbon(1), actions)
    for t in (55100, 56600):
        dice = menu + [(42000, 28), (t, 80)] + keys(t + 1600, 5, 1750)
        play(f"dice-{t}", lisbon(1), dice + wager(69600, [one, zero]) + keys(78000, 13))


def sailing(play, base):
    fleet = scenes.ocean(base, enemy=True, slow=True)
    # Add a second ship from fleet six to get past the single-ship warning.
    src = field(SHIP + 6 * 133)
    fleet[field(SHIP + 9) : field(SHIP + 18)] = base[src : src + 9]
    for command in ("formation", "captain", "sail"):
        play(command, fleet, ROUTES[command])
    for name, x, y in (
        ("east", 612, 405),
        ("south", 587, 449),
        ("southwest", 546, 422),
    ):
        # Carry the eastbound voyage into the crew's later reports.
        count = 142 if name == "east" else 26
        play(name, scenes.ocean(base), [(23000, x, y)] + keys(47600, count, 4000))


def encounter(catalina, opponent, stage):
    # Catalina commands fleet 10. Put the other fleet one tile to the east, give
    # her fleet 65's flagship and leave one opposing ship in the encounter.
    own, other = field(FLEET + 10 * 133), field(FLEET + opponent * 133)
    src = field(SHIP + 65 * 133)
    data = bytearray(catalina)
    data[field(0xCAE)] = 255
    struct.pack_into("BB", data, field(0xCD4), 7, stage)
    struct.pack_into("<HH", data, own, 107, 347)
    struct.pack_into("<HH", data, other, 108, 347)
    data[own + 43 : own + 52] = data[src : src + 9]
    data[other + 41] = 1
    data[other + 52 : other + 133] = catalina[own + 52 : own + 133]
    return data, own, other


def stop(turns):
    commands = scenes.ENGAGE[:-1]
    for i in range(turns):
        t = 40000 + i * 5250
        commands.extend([(t, 577, 375), (t + 1450, 28)])
    return commands


def chapter_seven(play, catalina):
    # Fleet 15 triggers the SNR2 7.6 dialogue. Fleet 1 at 7.7 takes a
    # different branch. Have MAIN save each outcome from the sea menu.
    def advance(fleet, step, count, t):
        data, _, other = encounter(catalina, fleet, step)
        struct.pack_into("<HB", data, other + 43, 1, 1)
        data[other + 48] = 1
        actions = (
            scenes.ENGAGE + keys(42600, count, 1650) + save_at(t) + keys(t + 11000, 3)
        )
        saved = play(f"chapter-{fleet}", data, actions, writes=True)
        assert saved[field(0xCD4) : field(0xCD6)] == b"\x07\x07"
        assert saved[field(0xCE0)] == fleet
        return saved

    advance(1, 7, 8, 55700)
    saved = advance(15, 6, 31, 92800)
    own = field(FLEET + 10 * 133)
    actions = scenes.ENGAGE + keys(42600, 110, 1650)
    play("resume", saved, actions)
    # Change just the player's position relative to the regrouped fleets.
    data = bytearray(saved)
    struct.pack_into("<HH", data, own, 108, 347)
    play("nearby", data, actions)
    # Bring fleet 61 to two known sea tiles on the same stretch of coast.
    for x in (109, 119):
        struct.pack_into("<HH", data, own, x, 347)
        struct.pack_into("<HH", data, field(FLEET + 61 * 133), x + 1, 347)
        play(f"pirates-{x}", data, scenes.ENGAGE + keys(42600, 35, 1650))


def battles(play, catalina):
    data, own, other = encounter(catalina, 60, 7)
    struct.pack_into("<HB", data, other + 43, 45, 30)
    play(
        "broadside",
        data,
        stop(4) + [(62000, 577, 310), (64200, 143, 215)] + keys(66600, 17),
    )
    # After a loss, confirm the load prompt and check the restored sea map.
    for name, crew, hull, enemy_hull, speed, actions in [
        ("retreat", 320, 90, 1, 1, stop(16)),
        ("sinking", 40, 10, 50, 80, stop(16) + keys(141000, 4, 2300)),
        ("last-sailor", 1, 90, 50, 80, stop(8) + keys(82000, 4, 2300)),
    ]:
        struct.pack_into("<HB", data, own + 43, crew, hull)
        struct.pack_into("<HB", data, other + 43, 100, enemy_hull)
        data[other + 48] = speed
        play(name, data, actions)


def check(exe, game, root, base, captains):
    entrances = (game / "ZA_DAT.DAT").read_bytes()

    def visit(captain, port, facility, chapter=255, stage=0, cash=25000):
        # Each port has twelve pairs of entrance coordinates. Face north
        # from the walkable tile immediately below the selected entrance.
        x, y = struct.unpack_from("BB", entrances, 24 * port + 2 * facility)
        assert x < 96 and y < 95
        data = scenes.town(captains[captain], port, x, y + 1, chapter, stage, cash)
        data[13] = port
        return data

    def lisbon(facility, cash=25000):
        return scenes.equip(visit(0, 0, facility, cash=cash))

    def opening(play):
        play("opening", None, [], until=360100)
        for t in (25500, 45000):
            play(f"skip-{t}", None, [(t, 28)])

    def stories(play):
        for event in VISITS:
            name = "story-" + "-".join(map(str, event))
            play(name, visit(*event), [(26000, 72)] + keys(28500, 20, 1600))

    def finish(play, event):
        captain, port, *_ = event
        data = visit(*event, cash=20000)
        actions = [(26000, 72)] + keys(28500, 339, 1600)
        end = play(
            f"ending-{captain}", data, actions, writes=True, ending=True, until=575000
        )
        assert end[13:15] == bytes((port, 2)) and end[field(0x12B5)] == captain

    expected = {}
    for line in Path(__file__).with_suffix(".sha256").read_text().splitlines():
        digest, name, t = line.split()
        expected.setdefault(name, {})[int(t)] = digest
    count = len(expected)

    def group(task):
        # Each group has private assets. Cold starts in it only share a save
        # when the preceding case explicitly supplies the newly written bytes.
        run = smoke.prepare(game, root)
        path = run / SAVE

        def play(name, data, actions, *, writes=False, ending=False, until=None):
            frames = expected.pop(name)
            if data is not None:
                path.write_bytes(data)
                actions = scenes.load_slot(0) + actions
            trace = smoke.play(
                exe, run, actions, frames, until or max(frames) + 100, ending=ending
            )
            if ending:
                assert "exit 3 4c01" in trace and "rb END_PUT.DAT" in trace
                assert "frame 159000 module 4 " in trace
                assert "exit 0 4c00" in trace.partition("exit 4 4c00")[2]
            evidence = run / name
            evidence.mkdir()
            for file in ["trace.txt", "replay.txt", *(f"frame{t}.raw" for t in frames)]:
                (run / file).rename(evidence / file)
            if data is None:
                assert not path.exists()
                return
            saved = path.read_bytes()
            if writes:
                assert "rb+ KOUKAI2.DAT" in trace and saved != data
                assert (
                    len(saved) == len(data)
                    and saved[INDEX + SLOT :] == data[INDEX + SLOT :]
                )
                (evidence / SAVE).write_bytes(saved)
            else:
                assert saved == data, name
            return saved

        function, *args = task
        function(play, *args)

    groups = [(finish, event) for event in ENDINGS] + [
        (stories,),
        (chapter_seven, captains[1]),
        (battles, captains[1]),
        (sailing, base),
        (tavern, lisbon),
        (shipyard, lisbon),
        (market, lisbon),
        (opening,),
    ]
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(group, groups))
    assert not expected, expected.keys()
    print(
        f"Verified {count} opening, port, fleet and story replays including five endings in {root}"
    )
