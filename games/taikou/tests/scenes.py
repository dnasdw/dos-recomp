"""Build playable, isolated save sets and test the sampled routes from cold starts."""

import random
import shutil
from pathlib import Path

from common.replay import directory, stage_binary

from ..generate import package_assets
from .smoke import ENTER, ESC, SAVE_SIZE, play

RECORD = 24314
OFFICERS = 0x0B4A
STRIDE = 71
# Freeze this draw so a failure can be reproduced with the same saves and inputs.
SAMPLE = 1103922735
WRITERS = ("ninja", "dice", "cards")
# Event, stage, date (year relative to 1500), number of council inputs.
STORIES = {
    "okehazama": (0, 5, (60, 5, 17), 42),
    "sunomata": (1, 1, (66, 5, 10), 34),
    "kanegasaki": (2, 1, (70, 4, 10), 38),
    "anegawa": (3, 1, (70, 6, 10), 34),
    "hiei": (4, 1, (71, 9, 10), 39),
    "azuchi": (7, 0, (76, 5, 10), 0),
}


def sample():
    rng = random.Random(SAMPLE)
    stories = sorted(rng.sample(list(STORIES), 5), key=STORIES.get)
    actions = rng.sample(["inn", "gossip", "ninja", "info"], 3)
    stakes = dict(zip(("dice", "cards"), rng.sample(range(2, 8), 2), strict=True))
    return stories, actions + list(stakes), stakes


def recall_armies(record):
    # The formatted scenario already has Imagawa's army in the field. Its
    # attacks would produce unrelated siege messages after changing the year.
    for pos in range(OFFICERS + STRIDE, OFFICERS + 241 * STRIDE, STRIDE):
        if not any(record[pos + 63 : pos + 65]):
            continue
        home = record[pos + 20 : pos + 24]
        record[pos + 16 : pos + 20] = record[pos + 24 : pos + 28] = home
        record[pos + 61 : pos + 68] = bytes(7)  # Orders, forces and morale
        record[pos + 69] = 0  # Army membership


def fixture(seed, name):
    record = bytearray(seed)
    event, stage, date, _ = STORIES.get(name, (255, 0, (65, 5, 10), 0))
    if event != 0:
        recall_armies(record)
    record[2:5] = bytes(date)
    record[14] = 255
    record[18] = 0x80 if name in STORIES else 0  # Summoned to council
    record[21:23] = bytes([event, stage])
    record[24:26] = ((1 << min(event, 10)) - 1).to_bytes(2, "little")
    # Distinct balances make it easy to detect loading or saving the wrong slot.
    funds = {"info": 100, "ninja": 200, "gossip": 300, "dice": 1000, "cards": 1200}
    record[40:42] = funds.get(name, 10).to_bytes(2, "little")
    return record


def save_set(seed, names):
    records = [fixture(seed, name) for name in names]
    header = bytes([1] * len(records)).ljust(5, b"\0")
    for record in records:
        header += record[2:5] + bytes([17])  # Owari
    result = header.ljust(25, b"\0") + b"".join(records) + seed * (5 - len(records))
    assert len(result) == SAVE_SIZE
    return result


def keys(count, start, step, key=ENTER):
    return [(start + step * i, key) for i in range(count)]


def save(slot, t):
    return [
        (t, 345, 420),
        (t + 1600, 345, 271),
        (t + 3200, 312, 144 + slot * 32),
        (t + 4800, ENTER),
    ]


def resume(slot):
    return [(18000, 320, 142), (20000, 312, 176 + slot * 32)]


def route(name, slot, stakes):
    actions = resume(slot)
    if name == "azuchi":
        return actions + keys(6, 27500, 2000)
    if name in STORIES:
        # Select Nobunaga's residence, Kiyosu, and attend the council.
        return (
            actions
            + [(25000, 145, 420)]
            + keys(2, 26500, 1100)
            + keys(STORIES[name][3], 30900, 1300)
        )
    if name == "info":
        return actions + [(25000, 224, 420), (26900, 238, 287)] + keys(2, 29100, 2400)
    if name == "ninja":
        return actions + [(25000, 345, 420), (26800, 345, 304), (31900, ESC)] + save(slot, 35000)
    # Travel to Okazaki, then enter the inn or tavern.
    actions += [(25000, 103, 420), (26700, 540, 224), (30200, ENTER)]
    if name == "gossip":
        return actions + [(36500, 310, 185)] + keys(10, 40000, 1500)
    assert name in stakes
    actions += [(36500, 390, 155)] + keys(6, 40000, 1500)
    if name == "dice":
        actions += keys(5, 49000, 1500)
        start = 57000
    else:
        actions += [(49000, 360, 104), (52500, 495, 82)]
        start = 56000
    actions += [(start + 500 * i, 447, 178) for i in range(stakes[name] - 1)]
    actions += [(59000, 384, 226)]
    if name == "dice":
        actions += keys(17, 61200, 1500) + keys(4, 89000, 1500)
        actions += [(95100, 495, 104), (97600, ENTER)]
        actions += [(100000, ESC), (101900, ENTER)]
        leave = 104500
    else:
        actions += keys(12, 61000, 1500) + keys(2, 80100, 1600, ESC)
        leave = 83300
    actions += [(leave, ESC), (leave + 1700, 517, 416), (leave + 3800, ENTER), (leave + 7000, ESC)]
    return actions + save(slot, leave + 9000)


def check_save(name, slot, before, after, stakes):
    if name not in WRITERS:
        assert after == before, name
        return
    # The resume and save menus have different row origins. Verify the actual
    # destination in both the slot directory and the record area.
    start = 25 + slot * RECORD
    end = start + RECORD
    entry = 5 + slot * 4
    assert len(after) == SAVE_SIZE
    assert before[:entry] == after[:entry] and before[entry + 4 : start] == after[entry + 4 : start]
    assert before[end:] == after[end:]
    old, new = before[start:end], after[start:end]
    if name == "ninja":
        assert old[0] ^ new[0] == 0x20 and not new[0] & 0x20
        assert before[:25] == after[:25]
        return
    # The game stores money in units of 100 mon. One drink precedes each game.
    delta = stakes[name] * (-1 if name == "dice" else 1)
    initial = int.from_bytes(old[40:42], "little")
    balance = int.from_bytes(new[40:42], "little")
    assert balance == initial - 1 + delta, (name, initial, balance)
    assert after[entry : entry + 4] == new[2:5] + bytes([14]) == bytes([65, 5, 11, 14])


def inspect_save(slot, name):
    return resume(slot) + [
        (25000, 345, 420),
        (26900, 345, 304 if name == "ninja" else 366),
        (30600, ESC),
    ]


def reload_save(exe, run, name, slot, frames):
    # Re-open the same slot in a new process. Inspect funds on the status
    # panel or toggle reports back on without saving that change.
    path = run / "SAVE.DAT"
    saved = path.read_bytes()
    actions = inspect_save(slot, name)
    trace = play(exe, run, actions, frames, 33000)
    assert "rb save.dat" in trace and path.read_bytes() == saved


def battlefield(exe, root, pack, slot, frames):
    # Replay Okehazama from the same council, changing the first field order.
    # Keep the first command menu as a common control before branching.
    orders = {
        "inspect": [(88000, 144, 376), (91500, 324, 217)] + keys(20, 94000, 1400),
        "challenge": [
            (88000, 144, 392), (91500, 140, 376), (94500, 427, 237),
            (97000, ENTER), (99300, ENTER),
        ],
        "retreat": [
            (88000, 144, 408), (91500, 144, 360), (94500, 317, 218),
        ] + keys(22, 97500, 1500),
        "rally": [(88000, 144, 359), (91500, 144, 359)] + keys(20, 94000, 1400),
    }
    for name, clicks in orders.items():
        run = root / name
        shutil.copytree(pack, run)
        expected = {86500: frames["okehazama"][86500], **frames.pop(name)}
        trace = play(exe, run, route("okehazama", slot, {}) + clicks, expected, max(expected) + 100)
        assert "rb save.dat" in trace and "rb hex.put" in trace
        assert (run / "SAVE.DAT").read_bytes() == (pack / "SAVE.DAT").read_bytes()


def calendar(exe, root, pack, slot, frames):
    # Set the same departure date in the directory and the Owari record.
    # Mid-month travel is uninterrupted. At month end a messenger intervenes.
    entry, start = 5 + slot * 4, 25 + slot * RECORD
    for name, month, day, arrival in [
        ("mid-month", 5, 10, (65, 5, 22)),
        ("april-27", 4, 27, (65, 5, 2)),
        ("april-28", 4, 28, (65, 5, 2)),
        ("new-year", 12, 27, (66, 1, 2)),
    ]:
        run = root / name
        shutil.copytree(pack, run)
        path = run / "SAVE.DAT"
        before = bytearray(path.read_bytes())
        before[entry : entry + 3] = before[start + 2 : start + 5] = bytes((65, month, day))
        path.write_bytes(before)
        actions = [(18000, 320, 142), (20000, 312, 176 + slot * 32), (25000, 184, 420)]
        actions += keys(9, 30900, 1300) + [(43000, ESC)] + save(slot, 45900)
        trace = play(exe, run, actions, frames.pop(name), 53900)
        assert "rb save.dat" in trace
        after = path.read_bytes()
        assert after[entry : entry + 4] == bytes((*arrival, 17))
        assert after[start + 2 : start + 5] == bytes(arrival)
        assert before[:entry] == after[:entry]
        assert before[entry + 4 : start] == after[entry + 4 : start]
        assert before[start + RECORD :] == after[start + RECORD :]


def travel(exe, root, pack, slot, frames):
    # Start each trip with the same Owari record and balance. Inspect
    # the map and roster before comparing travel on foot and by town.
    load = [(18000, 320, 142), (20000, 312, 176 + slot * 32)]
    info = [(25000, 223, 420)]
    routes = {
        "provinces": info + [(26700, 231, 280)] + keys(3, 29400, 1500),
        "castles": info + [(26700, 231, 316)] + keys(3, 29400, 1500),
        "officers": info + [(26700, 231, 383), (28700, 164, 149)] + keys(2, 30600, 2200),
        "kyoto": [
            (25000, 103, 420), (26700, 540, 294), (30200, ENTER), (36900, 308, 147),
        ] + keys(4, 40200, 1500),
        "journey": [(25000, 184, 420)] + [(27300 + i * 1800, 316, 392) for i in range(5)],
    }
    # Replay Owari without the council summons. Keep confirmation timing
    # fixed when comparing visits, information panels and system settings.
    for name, x, y in (
        ("audience", 145, 273),
        ("visit", 264, 273),
        ("factions", 224, 273),
        ("rank", 224, 365),
        ("territory", 224, 303),
        ("speed", 345, 335),
        ("village", 65, 390),
        ("mode", 345, 365),
    ):
        routes[name] = [(25000, x, 420), (26800, x, y)] + keys(16, 29900, 1500)
    for name, clicks in routes.items():
        run = root / name
        shutil.copytree(pack, run)
        expected = frames.pop(name)
        trace = play(exe, run, load + clicks, expected, max(expected) + 100)
        assert "rb save.dat" in trace and "rb MAP.DAT" in trace
        assert (run / "SAVE.DAT").read_bytes() == (pack / "SAVE.DAT").read_bytes()


def check(exe, game, work, saved):
    assert len(saved) == SAVE_SIZE and saved[:5] == bytes([1, 0, 0, 0, 1])
    # Use the game's own post-messenger save from save_and_restart.
    seed = saved[-RECORD:]
    assert seed[21:23] == bytes([0, 5])
    frames = {}
    for line in Path(__file__).with_suffix(".sha256").read_text().splitlines():
        name, time, digest = line.split()
        frames.setdefault(name, {})[int(time)] = digest

    stories, activities, stakes = sample()
    root = directory(work, "scenes-")
    # Include the remaining council as an extra control outside the draw.
    groups = {"Story": stories, "Actions": activities, "Sunomata": ["sunomata"]}
    expected = [name for names in groups.values() for name in names]
    frame_count = sum(map(len, frames.values()))
    for group, names in groups.items():
        pack = root / group
        package_assets(game, pack)
        data = save_set(seed, names)
        for slot, name in enumerate(names):
            run = root / ("test-" + name)
            shutil.copytree(pack, run)
            path = run / "SAVE.DAT"
            path.write_bytes(data)
            actions = route(name, slot, stakes)
            until = max(max(frames[name]), actions[-1][0]) + 1000
            trace = play(exe, run, actions, frames[name], until)
            assert "rb save.dat" in trace
            if name in ("okehazama", "anegawa"):
                assert "rb UNIT.PUT" in trace and "rb hex.put" in trace
            if name in ("azuchi", "kanegasaki", "hiei"):
                assert "rb ev_pic.dat" in trace
            if name == "dice":
                assert "rb SAIKORO.PUT" in trace
            check_save(name, slot, data, path.read_bytes(), stakes)
            if name in WRITERS:
                restart = root / ("reload-" + name)
                shutil.copytree(pack, restart)
                shutil.copy(path, restart)
                reload_save(exe, restart, name, slot, frames["reload-" + name])
            print(f"Verified {group} slot {slot + 1} ({name})", flush=True)
        # Hand off untouched copies. Each destructive replay used a different directory.
        (pack / "SAVE.DAT").write_bytes(data)
        stage_binary(exe, pack)
    calendar(exe, root, root / "Actions", activities.index("gossip"), frames)
    travel(exe, root, root / "Actions", activities.index("gossip"), frames)
    battlefield(exe, root, root / "Story", stories.index("okehazama"), frames)
    assert sorted(frames) == sorted(expected + ["reload-" + name for name in WRITERS])
    print(f"Verified {frame_count} scene frames with sample seed {SAMPLE}")
    return root
