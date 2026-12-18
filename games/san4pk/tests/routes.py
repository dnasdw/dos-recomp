"""Long opening, officer registration, campaign starts and Nanpi siege replays."""

import struct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import smoke
from .orders import SLOT_SIZE, command, save
from .scenarios import CITIES, DEPLOY, END_TURN, LOAD, last_turn, plot


def repeat(t, count, delay, x=380, y=310):
    return [(t + delay * i, x, y) for i in range(count)]


def name_entry(row):
    # Select a name by stroke count and accept January 1 and age 20.
    actions = [
        (13000, 410, 209),
        (14900, 318, row),
        (16700, 415, 171),
        (19500, 364, 219),
        (21500, 350, 218),
        (23700, 386, 218),
        (25700, 548, 196),
        (27700, 545, 193),
        (30700, 416, 317),
    ]
    return actions


def register(row, female, portrait=156):
    actions = name_entry(row) + [
        (35700, 464, 325),
        (37900, 464, 325),
        (40100, 464, 325),
        (42400, 234, 356 if female else 334),
    ]
    # Spread every bonus point evenly across the five abilities.
    points = 90 if female else 70
    actions += [(44600 + i * 210, 258, 212 + i % 5 * 24) for i in range(points)]
    t = 44600 + points * 210
    actions += [(t + 1200, 405, 280), (t + 3100, 391, 314), (t + 5000, 260, 171)]
    if not female:
        actions.append((t + 7500, portrait, 257 if portrait == 244 else 193))
    return actions + [
        (t + 10100, 418, 316),
        (t + 12300, 408, 317),
        (t + 14600, 382, 173),
        (t + 16700, 413, 317),
        (t + 18800, 406, 174),
    ]


def officers(run, data, army):
    for row, female, portrait, name in (
        (199, False, 156, "ruler"),
        (199, True, 0, "ruler-alt"),
        (227, True, 0, "officer"),
        (199, False, 239, "portrait-used"),
        (199, False, 244, "portrait-label"),
    ):
        run(
            name,
            data,
            register(row, female, portrait),
            roster=68 if female else 69 if portrait == 156 else None,
        )
    for x in (100, 410):
        run(
            f"date-{x}",
            data,
            name_entry(199)
            + [
                (32900, x, 210),
                (35100, 416, 316),
                (37600, 399, 312),
                (39800, 410, 316),
            ],
        )
    february = name_entry(199) + [
        (32900, 478, 265),
        (35700, 464, 325),
        (37900, 464, 325),
        (40100, 464, 325),
    ]
    run(
        "birthday",
        data,
        february
        + [(42400, 410, 301), (45100, 466, 325), (47400, 410, 301), (49500, 407, 297)],
    )
    for y, x in ((199, 110), (227, 110), (227, 258)):
        actions = [
            (13000, 410, 209),
            (14900, 394, y),
            (16700, 415, 171),
            (19500, x, 171),
            (21500, x, 84),
            (23700, 258, 214),
            (25700, 283, 35),
            (27700, 391, 303),
        ]
        run(f"roster-{y}-{x}", data, actions)


def starts(run, data, army):
    # The first selection in each row is a different historical ruler.
    # In some scenarios the opening reports intercept the save command.
    dates = {1: (189, 12), 2: (194, 11), 4: (208, 9), 6: (235, 2), 9: (225, 1)}
    for number, column in [(n, 0) for n in range(1, 10)] + [
        (n, 1) for n in (2, 5, 6, 9)
    ]:
        name = f"start-{number}-{column}"
        actions = [
            (13000, 410, 170),
            (14800, 390, 226 + (number - 1) * 20),
            (16900, 504 if column else 427, 117),
            (17800, 680, 50),
            (19000, 514, 144),
        ]
        actions += repeat(26000, 4, 2500, 400, 302) + save(37400)
        writing = number in dates and (number != 9 or column == 1)
        saved = run(name, data, actions, write=writing)
        if writing:
            assert saved[:3] == saved[16:19] == struct.pack("<HB", *dates[number])
            assert saved[5] == number and saved[0x9C8E + column] == 1
            run("resume-" + name, saved, LOAD + END_TURN + repeat(30000, 26, 2300))


def politics(run, data, army):
    for month in (3, 4, 5, 7):
        run(
            f"court-{month}",
            plot(data, month),
            LOAD + END_TURN + repeat(29000, 36, 1900),
        )
    for faction in (1, 9):
        run(
            f"feb-{faction}",
            last_turn(data, faction, 190, 1),
            LOAD + END_TURN + repeat(29000, 36, 1900),
        )
    for month in (6, 9, 12):
        run(
            f"season-{month}",
            last_turn(data, 7, 190, month),
            LOAD + END_TURN + repeat(29000, 17, 2000),
        )


def news(run, data, army):
    for faction, year in (
        (0, 190),
        (0, 194),
        (0, 196),
        (3, 190),
        (7, 192),
        (7, 193),
        (7, 194),
    ):
        campaign = last_turn(data, faction, year, 12)
        campaign[CITIES[10] + 29] = 10
        run(
            f"news-{faction}-{year}",
            campaign,
            LOAD + END_TURN + repeat(29000, 20, 2200),
        )


def city(run, data, army):
    for x, y in ((681, 38), (681, 73), (755, 106), (719, 106), (755, 38)):
        actions = [
            (21300, x, y),
            (23500, 437, 276),
            (25400, 508, 136),
            (27500, 361, 197),
            (29500, 380, 241),
        ]
        run(f"map-{x}-{y}", army, LOAD + actions)
    training = LOAD + command(541, 653)
    run(
        "duration", army, training + [(37500, 245, 66), (39200, 400, 295)] + save(47100)
    )
    cancelled = run(
        "cancel",
        army,
        training + [(37500, 60, 134), (39300, 285, 64)] + save(43500),
        write=True,
    )
    assert cancelled[CITIES[5] : CITIES[5] + 87] == army[CITIES[5] : CITIES[5] + 87]
    run("levy-info", army, LOAD + command(541, 616) + [(37500, 680, 73)] + save(47100))
    run(
        "production",
        army,
        LOAD
        + command(541, 690)
        + [(37500, 610, 180), (39300, 412, 264), (41000, 460, 323)]
        + save(43500),
        write=True,
    )
    for title, menu, column in (("donate", 576, 653), ("trade", 681, 630)):
        run(
            title,
            army,
            LOAD
            + command(menu, column)
            + [(37500, 420, 326), (39200, 405, 297)]
            + save(47100),
        )


def battle(run, data, army):
    for troops, grain in ((0, 9700), (200, 9700), (365, 1)):
        b = bytearray(army)
        struct.pack_into("<HH", b, CITIES[4] + 19, grain, troops)
        actions = (
            LOAD + DEPLOY + [(57500, 450, 85), (60500, 190, 483), (65000, 171, 483)]
        )
        actions += repeat(109000, 37, 5200, 401, 300)
        if troops == 200:
            # Assign soldiers to Guan Yu and confirm the siege deployment.
            actions += [
                (318000, 616, 265),
                (321000, 311, 325),
                (324000, 465, 326),
                (327000, 616, 211),
            ]
            actions += repeat(331000, 17, 2400, 400, 315)
        run(f"siege-{troops}", b, actions)
    low = bytearray(army)
    struct.pack_into("<H", low, CITIES[4] + 19, 2000)
    actions = LOAD + DEPLOY + [(57500, 450, 85), (60500, 190, 483), (65000, 171, 483)]
    run("low-grain", low, actions + repeat(87000, 30, 2900, 405, 300))
    day_two = (
        LOAD
        + DEPLOY
        + [
            (57500, 190, 483),
            (59400, 254, 454),
            (61000, 298, 453),
            (74000, 254, 454),
            (76800, 255, 419),
        ]
    )
    for x in (151, 274):
        actions = (
            day_two
            + [(80800, x, 255), (84200, 277, 329)]
            + repeat(95500, 47, 1800, 360, 305)
        )
        run(f"attack-{x}", army, actions)


def opening(run, data, army):
    # Allow the opening to play for over six minutes, then stop at
    # MAIN's keyboard prompt, before loading a save.
    run("late", data, [(372400, 403, 161)], keys=(367000,))
    run("menu", data, [(13000, 410, 249)])


def check(exe, game, root, data, army):
    frames = {}
    for line in Path(__file__).with_suffix(".sha256").read_text().splitlines():
        name, time, digest = line.split()
        frames.setdefault(name, {})[int(time)] = digest

    def group(test):
        folder = root / test.__name__
        smoke.stage(game, folder)
        slot = folder / "SAVEDAT.S4"
        officers_file = folder / "NBDATA.S4"
        original = officers_file.read_bytes()
        seen = []

        def run(name, before, actions, *, write=False, roster=None, keys=(3000, 8300)):
            slot.write_bytes(before)
            officers_file.write_bytes(original)
            (folder / "SWAPFILE.S4").write_bytes(bytes(200000))
            expected = frames[name]
            trace = smoke.play(exe, folder, actions, expected, keys=keys)
            if actions[:2] == LOAD:
                assert "rb SAVEDAT.S4" in trace, name
            if name == "late":
                assert "frame 357000 module 3 " in trace
                assert "frame 375300 module 4 " in trace.partition("exit 3 4c00")[2]
            saved = slot.read_bytes()
            if write:
                assert "rb+ SAVEDAT.S4" in trace and saved != before, name
                assert saved[SLOT_SIZE:] == before[SLOT_SIZE:]
            else:
                assert saved == before, name
            updated = officers_file.read_bytes()
            if roster is None:
                assert updated == original, name
            else:
                assert "rb+ NBDATA.S4" in trace
                # The supplied officer file has its first slot in use.
                # The second officer has a 20-byte record and a 30-byte name table entry.
                assert (
                    updated[:20] == original[:20]
                    and updated[40:2190] == original[40:2190]
                )
                assert updated[2220:] == original[2220:]
                assert updated[22:27] == bytes([roster] * 5) and updated[
                    27:29
                ] == bytes([1, 1])
                assert updated[2190:2192] != original[2190:2192]
            evidence = folder / name
            evidence.mkdir()
            for item in (
                "replay.txt",
                "trace.txt",
                *(f"frame{t}.raw" for t in expected),
            ):
                (folder / item).rename(evidence / item)
            if (folder / "blocks.bin").exists():
                (folder / "blocks.bin").rename(evidence / "blocks.bin")
            if write:
                slot.rename(evidence / slot.name)
            if roster is not None:
                officers_file.rename(evidence / officers_file.name)
            seen.append(name)
            return saved

        test(run, data, army)
        return seen

    with ThreadPoolExecutor(max_workers=5) as pool:
        groups = pool.map(
            group, (battle, starts, opening, officers, politics, city, news)
        )
        seen = [name for names in groups for name in names]
    assert sorted(seen) == sorted(frames)
    print(
        f"Verified {len(seen)} additional replays and {sum(map(len, frames.values()))} frames"
    )
