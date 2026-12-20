"""Continue the scene saves through councils, field orders, town visits and END."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..generate import package_assets
from .scenes import OFFICERS, RECORD, STRIDE, inspect_save, keys, resume, route, save
from .smoke import ENTER, ESC, SAVE_SIZE, play

FACTIONS = 0x89C
RANK = OFFICERS + 42
DOWN = 80


def prepare(data, slot, *, date=None, rank=None):
    # MAIN saves DS:0042 onward. Keep the directory date and clan leader
    # consistent with the selected record when changing the player's rank.
    data = bytearray(data)
    start = 25 + slot * RECORD
    record = memoryview(data)[start : start + RECORD]
    if date:
        entry = 5 + 4 * slot
        data[entry : entry + 3] = record[2:5] = bytes(date)
    if rank is not None:
        record[RANK] = rank
        if rank == 8:
            record[FACTIONS] = 0
            record[RANK + STRIDE] = 6
    return data, record


def check_write(before, after, slot):
    entry, start = 5 + 4 * slot, 25 + slot * RECORD
    assert len(after) == SAVE_SIZE
    assert before[:entry] == after[:entry]
    assert before[entry + 4 : start] == after[entry + 4 : start]
    assert before[start + RECORD :] == after[start + RECORD :]
    record = after[start : start + RECORD]
    assert after[entry : entry + 3] == record[2:5]
    assert record != before[start : start + RECORD]
    return record


def council(count, slot=2):
    return (
        resume(slot)
        + [(25000, 145, 420)]
        + keys(2, 26500, 1100)
        + keys(count, 30900, 1500)
    )


def meetings(run, source):
    # Keep advancing days after council. Enter the next audience after
    # crossing the month boundary in both winter and spring.
    for name, pack in (("june-audience", "april-27"), ("february-audience", "new-year")):
        actions = council(52) + keys(105, 111000, 1050, ESC) + keys(50, 225000, 1300)
        run(name, source(pack), actions)
        # Continue beyond the audience. The April save returns to DOS
        # after the July encounter. The winter save reaches April.
        later = actions + keys(150, 293000, 1200, ESC) + keys(75, 475000, 1400)
        run(name + "-later", source(pack), later, until=584100)

    # Use the slots the game actually wrote after the calendar rolled over.
    for name, pack, count, steps, delay in (
        ("may", "april-27", 50, 4, 31000),
        ("may-early", "april-27", 47, 0, 5500),
        ("may-late", "april-27", 55, 0, 5500),
        ("january", "new-year", 48, 7, 41000),
        ("january-early", "new-year", 48, 3, 21600),
        ("january-direct", "new-year", 48, 0, 11000),
    ):
        t = 30900 + count * 1500
        actions = (
            council(count)
            + keys(2, t + 500, 1500, ESC)
            + keys(steps, t + 7000, 3300, ESC)
        )
        before = source(pack)
        if name == "may":
            saved = run(name, before, actions + save(2, t + delay), slot=2)
            record = check_write(before, saved, 2)
            assert saved[13:17] == bytes([65, 5, 5, 17])
            assert (
                record[18] == 0
                and record[OFFICERS + 34] == 20
                and record[OFFICERS + 43] == 90
            )
            run("reload-may", saved, inspect_save(2, name))
        else:
            run(name, before, actions + save(2, t + delay))

    for rank, moves in ((2, 0), (3, 2), (6, 0), (7, 2), (8, 0)):
        before, _ = prepare(source("Actions"), 2, rank=rank)
        actions = council(7) + keys(moves, 42600, 730, DOWN) + keys(21, 49300, 1500)
        run(f"audience-{rank}", before, actions)
        if rank == 8:
            select = keys(8, 49300, 1500) + keys(3, 61100, 590, DOWN)
            run("audience-roster", before, council(7) + select + keys(19, 67000, 1500))


def councils(run, source):
    # Test the event selectors independently of historical prerequisites.
    for event, stage, date in (
        (1, 2, (66, 5, 10)),
        (2, 2, (70, 4, 10)),
        (4, 2, (71, 9, 10)),
        (5, 0, (73, 8, 10)),
        (6, 0, (75, 5, 10)),
        (7, 0, (76, 5, 10)),
        (8, 0, (80, 7, 10)),
        (9, 0, (82, 6, 1)),
        (9, 2, (82, 6, 1)),
    ):
        before, record = prepare(source("Actions"), 2, date=date)
        record[18] = 0x80
        record[21:23] = bytes([event, stage])
        record[24:26] = ((1 << event) - 1).to_bytes(2, "little")
        run(f"council-{event}-{stage}", before, council(57))


def field(run, source):
    data = source("Story")
    # Move to either of two highlighted hexes in the rain.
    for x, y in ((450, 286), (426, 262)):
        actions = (
            route("okehazama", 0, {})
            + [
                (88000, 144, 312),
                (91150, x, y),
                (93350, ENTER),
                (95350, 144, 328),
                (97450, 333, 232),
            ]
            + keys(50, 99800, 980)
        )
        run(f"move-{x}", data, actions)

    rally = route("anegawa", 2, {}) + [(78300, 144, 359)] + keys(290, 81500, 850)
    run("anegawa-rally", data, rally)

    # Wait through the opening engagements. On the earlier return the
    # same save clicks on the map must leave the file intact.
    for name, slot, start, end, escapes in (
        ("okehazama", 0, 88000, 295000, 2),
        ("okehazama", 0, 88000, 340000, 1),
        ("anegawa", 2, 78300, 630000, 0),
    ):
        actions = route(name, slot, {}) + [(start, 144, 343)]
        actions += keys((end - start - 3200) // 850, start + 3200, 850)
        actions += keys(escapes, end, 1500, ESC) + save(slot, end + 6500)
        if end != 340000:
            run(name + "-field", data, actions)
            continue
        saved = run(name, data, actions, slot=slot)
        record = check_write(data, saved, slot)
        assert saved[5:9] == bytes([60, 5, 21, 17])
        assert record[18] == 0 and record[21:23] == bytes([255, 0])
        assert record[24:26] == bytes([1, 0])
        run("reload-okehazama", saved, inspect_save(slot, name))


def stories(run, source):
    for name, slot, first in (
        ("kanegasaki", 1, 86500),
        ("hiei", 3, 85100),
        ("sunomata", 0, 76500),
    ):
        data = source("Sunomata" if name == "sunomata" else "Story")
        actions = route(name, slot, {}) + keys(
            (185000 - first - 3200) // 850, first + 3200, 850
        )
        if name == "kanegasaki":
            for order, y in (("rear-guard", 344), ("stratagem", 391)):
                orders = [(186000, 144, y), (189100, 310, 205)] + keys(24, 191200, 980)
                run(order, data, actions + orders)
            run(name, data, actions + keys(3, 185000, 1500, ESC) + save(slot, 191700))
            continue
        actions += keys(3, 185000, 1500, ESC) + save(slot, 191700)
        saved = run(name, data, actions, slot=slot)
        record = check_write(data, saved, slot)
        assert record[18] == 0
        if name == "hiei":
            assert saved[17:21] == bytes([71, 9, 19, 17])
            assert record[21:23] == bytes([255, 0]) and record[24:26] == bytes([31, 0])
        else:
            assert saved[5:9] == bytes([66, 5, 10, 17])
            assert record[21:23] == bytes([1, 2]) and record[24:26] == bytes([1, 0])
            for x in (103, 264, 305):
                actions = (
                    resume(slot)
                    + [(25000, x, 420), (26700, 192, 277)]
                    + keys(57, 29600, 1500)
                )
                run(f"fort-{x}", saved, actions)
        run("reload-" + name, saved, inspect_save(slot, name))


def visits(run, source):
    data = source("Actions")
    run("info", data, resume(2) + [(25000, 224, 420)] + keys(10, 33600, 1500))
    # Confirm saving while leaving MAIN, then wait for the launcher to exit.
    actions = resume(2) + [(25000, 345, 420), (26700, 350, 384)] + keys(20, 29900, 1500)
    saved = run("save-exit", data, actions, slot=2, until=59100)
    assert check_write(data, saved, 2)[14] == 254 and saved[:25] == data[:25]
    promoted, _ = prepare(data, 2, rank=3)
    actions = resume(2) + [(25000, 267, 420), (26700, 272, 312)] + keys(20, 29900, 1500)
    run("visit-officer", promoted, actions)
    for x, y in ((345, 288), (345, 320), (345, 352), (224, 352), (224, 384)):
        actions = (
            resume(2) + [(25000, x, 420), (26700, x + 5, y)] + keys(20, 29900, 1500)
        )
        run(f"menu-{x}-{y}", data, actions)
    for y in (294, 348):
        actions = resume(2) + [
            (25000, 103, 420),
            (26700, 540, y),
            (30200, ENTER),
            (39000, 310, 185),
        ]
        run(f"town-{y}", data, actions + keys(18, 42200, 1500))
    travel = resume(2) + [(25000, 103, 420)]
    run("road", data, travel + [(26700, 540, 203)] + keys(6, 30200, 1500))
    kyoto = travel + [(26700, 540, 294), (30200, ENTER)]
    run("kyoto-walk", data, kyoto + [(36500 + i * 2300, 365, 342) for i in range(6)])
    town = travel + [(26700, 540, 224), (30200, ENTER)]
    for direction, key in (("north", 72), ("east", 77)):
        run(direction, data, town + keys(16, 36500, 500, key))
    walk = town + [(36500 + i * 2300, 427, 205) for i in range(6)]
    walk += [(53500 + i * 3000, 144, 213) for i in range(4)]
    run("street", data, walk + keys(14, 68200, 1500))
    tavern = town + [(36500, 390, 155)]
    confirm = [(40100, 390, 155)] + keys(2, 43000, 1500) + keys(13, 53000, 1500)
    run("tavern-click", data, tavern + confirm)
    for row in (1, 2, 4):
        actions = keys(row, 40000, 850, DOWN) + keys(14, 45800, 1500)
        run(f"tavern-{row}", data, tavern + actions)


def wagers(run, source):
    # A drink costs one unit. Attempt a five-unit bet with one below,
    # exactly and one above the amount needed for the drink and full bet.
    for game, slot, balances in (
        ("dice", 3, (0, 1, 2, 9999)),
        ("cards", 4, (1, 2, 5, 6, 7)),
    ):
        for funds in balances:
            before, record = prepare(source("Actions"), slot)
            record[40:42] = funds.to_bytes(2, "little")
            actions = route(game, slot, {game: 5})
            name = f"{game}-{funds}"
            if funds == 1 or (game == "dice" and funds):
                run(name, before, actions)
                continue
            saved = run(name, before, actions, slot=slot)
            record = check_write(before, saved, slot)
            entry = 5 + 4 * slot
            day = 16 if funds == 0 else 11
            assert saved[entry : entry + 4] == bytes([65, 5, day, 14])
            expected = 0 if funds == 0 else funds - 1 + min(5, funds - 1)
            assert int.from_bytes(record[40:42], "little") == expected


def clinic(run, source):
    # Reach the doctor in Okazaki on foot. MAIN 12FE:BED6 tests health
    # at 20, 60 and 90. Below 90, the fee is half the deficit, rounded down.
    walk = resume(2) + [(25000, 103, 420), (26700, 540, 224), (30200, ENTER)]
    walk += [(36500 + i * 2300, 381, 222) for i in range(6)]
    cases = [(f"health-{hp}", hp, 300, 88, 0) for hp in (19, 20, 60, 61, 89, 90)]
    # A short delay changes the random draw for a fee waiver. Keep the
    # timing fixed on either side of the officer attribute check at 80.
    cases += [
        ("short", 60, 19, 80, 0),
        ("exact", 60, 20, 80, 0),
        ("decline", 60, 20, 80, 0),
        ("refused", 60, 19, 79, 180),
        ("waived", 60, 19, 80, 180),
    ]
    for name, health, funds, ability, delay in cases:
        before, record = prepare(source("Actions"), 2)
        record[OFFICERS + 59] = health
        record[OFFICERS + 53] = ability
        record[40:42] = funds.to_bytes(2, "little")
        actions = walk + [(62500 + delay, 304, 121)] + keys(2, 67900 + delay, 1500)
        answer = ESC if name == "decline" else ENTER
        actions += [(71000 + delay, ENTER), (72500 + delay, answer)] + keys(
            6, 74000 + delay, 1500
        )
        actions += [(83800 + delay, ESC)] + save(2, 87400 + delay)
        saved = run(name, before, actions, slot=2)
        after = check_write(before, saved, 2)
        treated = health < 90 and name not in ("short", "decline", "refused")
        fee = (100 - health) // 2 if treated and name != "waived" else 0
        assert saved[13:17] == bytes([65, 5, 12 if treated else 11, 14])
        assert after[OFFICERS + 59] == (100 if treated else health)
        assert int.from_bytes(after[40:42], "little") == funds - fee
        if name in ("exact", "waived"):
            run("reload-" + name, saved, inspect_save(2, name))


def endings(run, source):
    # MAIN 12FE:2659 checks the low nibble at faction +24 with no event
    # pending. MAIN itself must create END.STA and hand control to END.
    for level, rank, history in (
        (9, 1, 0x3FF),
        (10, 1, 0x3FF),
        (10, 8, 0x3FF),
        (10, 0, 0),
        (10, 8, 0),
        (10, 1, 0x155),
        (10, 8, 0x2AA),
    ):
        data, record = prepare(source("Actions"), 2, date=(65, 5, 29), rank=rank)
        assert record[21] == 255 and record[OFFICERS + 40] == 0
        record[FACTIONS + 24] = level
        record[24:26] = history.to_bytes(2, "little")
        if level == 9:
            run("below", data, resume(2) + keys(69, 25900, 1500))
        else:
            run(
                f"ending-{rank}-{history:x}",
                data,
                resume(2) + keys(342, 25900, 1500),
                ending=True,
            )


def check(exe, game, root):
    frames = {}
    for line in Path(__file__).with_suffix(".sha256").read_text().splitlines():
        name, time, digest = line.split()
        frames.setdefault(name, {})[int(time)] = digest

    def source(pack):
        return (root / pack / "SAVE.DAT").read_bytes()

    def group(test):
        # Each group has private assets. Restart the process and restore
        # all five slots before each replay, keeping its evidence separate.
        folder = root / test.__name__
        package_assets(game, folder)
        path = folder / "SAVE.DAT"
        status = folder / "end.sta"
        checked = []

        def run(name, data, actions, *, slot=None, ending=False, until=None):
            expected = frames[name]
            assert not status.exists()
            path.write_bytes(data)
            until = until or (550000 if ending else max(expected) + 100)
            trace = play(exe, folder, actions, expected, until, ending=ending)
            assert "rb save.dat" in trace and not status.exists(), name
            if ending:
                for marker in (
                    "wb+ end.sta ",
                    "exit 3 4c01",
                    "load 4",
                    "rb end.sta ",
                    "frame 39400 module 4 ",
                    "exit 4 4c00",
                    "exit 0 4c00",
                ):
                    _, found, trace = trace.partition(marker)
                    assert found, (name, marker)
            else:
                assert "end.sta" not in trace.lower()
                if name in ("save-exit", "june-audience-later"):
                    assert "exit 0 4c00" in trace.partition("exit 3 4c00")[2]
            saved = path.read_bytes()
            if slot is None:
                assert saved == data, name
            else:
                assert "rb+ SAVE.DAT" in trace, name
            output = folder / name
            output.mkdir()
            for item in (
                "replay.txt",
                "trace.txt",
                *(f"frame{t}.raw" for t in expected),
            ):
                (folder / item).rename(output / item)
            if (folder / "blocks.bin").exists():
                (folder / "blocks.bin").rename(output / "blocks.bin")
            if slot is not None:
                path.rename(output / path.name)
            checked.append(name)
            return saved

        test(run, source)
        return checked

    with ThreadPoolExecutor(max_workers=4) as pool:
        groups = pool.map(
            group, (field, endings, stories, meetings, clinic, visits, wagers, councils)
        )
        checked = [name for group_names in groups for name in group_names]
    assert sorted(checked) == sorted(frames)
    print(
        f"Verified {len(checked)} campaign replays and {sum(map(len, frames.values()))} frames"
    )
