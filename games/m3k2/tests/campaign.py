"""Exercise scenario saves via the title menu. All offsets are file offsets."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import struct
import tempfile

from common import replay
from ..generate import package_assets
from .smoke import click, digest, skip


def read(buf, offset):
    return struct.unpack_from("<i", buf, offset)[0]


def put(buf, offset, *values):
    struct.pack_into(f"<{len(values)}i", buf, offset, *values)


def station(buf, town, lord, *, recruit=False):
    """Keep the city, ruler and officer ownership fields in sync."""
    city = 976 + 124 * town
    officer = 976 + 124 * read(buf, 36)
    ruler = 80 + lord * 224
    assert read(buf, city + 12) == -1
    owner = -1 if recruit else lord
    unit = next(j for j in range(94)
                if struct.unpack_from("<ii", buf, officer + j * 60 + 8) == (owner, -1))
    put(buf, officer + unit * 60 + 8, lord, town)
    put(buf, city + 12, lord, 2, 1, 5000, 6000)
    put(buf, city + 100, unit)
    put(buf, ruler + 20, read(buf, ruler + 20) + 1)
    if not recruit:
        put(buf, ruler + 24, read(buf, ruler + 24) - 1)


def move(buf, x, y, direction):
    put(buf, 256, x, y)
    put(buf, 272, direction)
    put(buf, 300, y * 96 + x)


def cases(seeds, patched):
    """Yield name, prepared slot, ordinary clicks and absolute frame number."""
    def seed(chapter=1):
        return bytearray(seeds[chapter - 1])

    def clicks(*steps):
        return "".join(click(t if patched else t - 50, *args) for t, *args in steps)

    roll = (560, 543, 274)
    pause = (515, 300, 220, 2)
    for chapter in (4, 2, 3, 1):
        # CPU control, richer treasuries and later calendar thresholds.
        buf = seed(chapter)
        put(buf, 40, 1)
        put(buf, 4, (120, 180, 300, 360)[chapter - 1])
        for k in range(4):
            put(buf, 88 + k * 224, 88000, 45000)
        stop = (12000, 35000, 35000, 50000)[chapter - 1] if patched else 35000
        yield f"late-{chapter}", buf, "", stop
        # The 1.07 installation lacks SFA-2.ISV. Stop before a duel
        # requests it, and check the board after the intervening AI turns.
        if patched and chapter in (2, 3, 4):
            yield f"treasury-{chapter}", buf, "", {2: 79500, 3: 71700, 4: 103500}[chapter]
    for chapter in range(1, 5):
        buf = seed(chapter)
        put(buf, 40, 1)
        stop = (10000 if patched and chapter == 2 else
                15000 if not patched and chapter == 3 else 30000)
        yield f"cpu-{chapter}", buf, "", stop
        if patched and chapter in (2, 3):
            yield f"autoplay-{chapter}", buf, "", 12320 if chapter == 2 else 65500

    for day in (359, 360):
        buf = seed()
        put(buf, 4, day)
        put(buf, 32, 1)
        put(buf, 40, 1)
        yield f"year-{day}", buf, "", 1900

    for lord in range(2):
        buf = seed()
        for town in range(18):
            station(buf, town, lord, recruit=True)
        yield f"united-{lord}", buf, "", 530
        buf = seed()
        for k in range(4):
            if k != lord:
                put(buf, 264 + k * 224, 0)
        put(buf, 32, lord)
        yield f"survivor-{lord}", buf, "", 530

    for cash in (1199, 1200, 1201):
        buf = seed()
        station(buf, 9, 1)
        put(buf, 88, cash)
        yield f"toll-{cash}", buf, clicks(roll, (990, 230, 211)), 1300

    for k, name in enumerate(("duel", "field", "siege"), 1):
        buf = seed()
        station(buf, 9, 1)
        events = clicks(roll, (990, 230, 211 + 29 * k), (1120, 149, 218), (1200, 411, 154))
        yield name, buf, events, 1820
    for k, name in enumerate(("garrison", "troops", "funds", "leave")):
        buf = seed()
        station(buf, 9, 0)
        yield name, buf, clicks(roll, (990, 402, (255, 292, 330, 367)[k])), 1180

    for k, name in enumerate(("adviser", "arms", "machines", "officers", "cities", "alliance")):
        buf = seed()
        put(buf, 112, 4)
        put(buf, 136, 2, 7, 10, 12, 15, 20, 22, 26, 28, 31)
        put(buf, 176, 3, 6, 14, 22, 28)
        put(buf, 216, 0, 1, 4, 6, 8)
        events = clicks(pause, (590, 36, 440), (680, 61 + 57 * k, 368), (810, 90, 187))
        yield name, buf, events, 1000

    for name, chapter, position, target in (
        ("tavern", 1, (35, 51, 0), (86, 205)),
        ("bank", 1, (35, 56, 0), (178, 204)),
        ("equipment", 1, (41, 61, 1), (76, 213)),
        ("market", 1, (35, 47, 0), (84, 197)),
        ("casino", 2, (48, 53, 0), (158, 310)),
        ("books", 2, (53, 27, 3), (86, 234)),
        ("horses", 2, (64, 39, 2), (130, 247)),
    ):
        buf = seed(chapter)
        move(buf, *position)
        yield name, buf, clicks(roll, (1300, *target), (1450, 330, 192)), 1720

    # Give one strategy to the same adviser. Select a nearby opponent or
    # a city on the map, keeping the terrain and original event data intact.
    for method in range(30):
        buf = seed()
        put(buf, 112, 4)
        put(buf, 136, method)
        if 10 <= method <= 20:
            put(buf, 480, 35, 59)
            put(buf, 524, 59 * 96 + 35)
            put(buf, 360, 3, 7, 8)
            target = (285, 183)
        else:
            move(buf, 38, 61, 1)
            station(buf, 13, 0 if method < 10 or method == 29 else 1)
            target = (352, 212)
        events = clicks(pause, (620, 500, 310), (735, 235, 270), (900, *target),
                        (1070, 93, 203), (1190, 235, 269))
        yield f"method-{method:02}", buf, events, 1300

    # The remaining strategy cards are offered by an encounter or by
    # another player's plan. Check both sides of the duel confirmation.
    for method in (30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 44):
        buf = seed(2 if method == 44 else 1)
        put(buf, 112, 4)
        put(buf, 336, 22)
        if 39 <= method <= 41:
            put(buf, 360, method)
            put(buf, 136, 16)
            put(buf, 480, 35, 59)
            put(buf, 524, 59 * 96 + 35)
            events = clicks(pause, (620, 500, 310), (735, 235, 270), (900, 285, 183),
                            (1070, 235, 310), (1260, 235, 310))
        else:
            if method == 44:
                move(buf, 48, 53, 0)
            else:
                station(buf, 9, 1)
            put(buf, 360 if method in (31, 33, 35, 36) else 136, method)
            mode = 1 if method in (30, 31) else 2 if method == 32 else 3
            events = clicks(roll, (990, 230, 211 + mode * 29), (1120, 149, 218),
                            (1200, 411, 154), (1380, 235, 310), (1550, 235, 310))
        yield f"react-{method}", buf, events, 2190

    # Resolve a final-chapter victory for each ruler through the title
    # loader. The first active turn belongs to the only surviving lord.
    for lord in range(4):
        buf = seed(4)
        put(buf, 32, lord)
        for k in range(4):
            put(buf, 40 + k * 4, int(k != lord))
            put(buf, 264 + k * 224, int(k == lord))
        if lord == 0:
            advance = clicks((670, 320, 270))
            advance += clicks(*[(t, 320, 270) for t in range(5200, 6600, 150)])
            yield "credits", buf, advance, 12000
        yield f"victory-{lord}", buf, clicks((670, 320, 270)), 1120

    # Terrain comes from the hundreds digit of the city's road tile.
    for index, position in ((10, (53, 61, 3)), (13, (35, 56, 2)), (6, (38, 35, 1))):
        buf = seed()
        move(buf, *position)
        station(buf, index, 1)
        events = clicks(roll, (990, 230, 269), (1120, 149, 218), (1200, 411, 154))
        yield f"terrain-{index}", buf, events, 1820

    yield "reload", seed(), clicks(pause, (590, 618, 442), (690, 212, 142), (790, 280, 190)), 910
    yield "card", seed(), clicks(pause, (590, 36, 440), (680, 232, 368), (810, 50, 90)), 1120
    # The moat price for Yinping is 2298, paid by the ruler.
    for cash in (2297, 2298, 2299, 18000):
        buf = seed()
        station(buf, 9, 0)
        put(buf, 88, cash)
        events = clicks(roll, (990, 48, 335), (1160, 213, 253))
        if cash == 18000:
            events += clicks((1360, 48, 335), (1520, 215, 251))
        yield f"moat-{cash}", buf, events, 1620

    for chapter in range(1, 5):
        buf = seed(chapter)
        put(buf, 40, 1)
        for k in range(4):
            put(buf, 136 + 224 * k, 42, 43, 37, 38, 40, 41, 29, 34, 35, 44)
        yield f"counter-{chapter}", buf, "", 9500


def play(exe, game, work, patched, case):
    name, buf, events, tick = case
    title = 420 if patched else 370
    load = skip(title) + click(title, 454, 135) + click(title + 40, 462, 195)
    # Keep the evidence without retaining another 35 MB per replay.
    with tempfile.TemporaryDirectory(dir=work, prefix=name + "-") as temp:
        dest = Path(temp)
        package_assets(game, dest)
        (dest / "M3K2.S01").write_bytes(buf)
        script = load + events + f"{tick} f\n{tick + 5} q\n"
        try:
            trace = replay.replay(exe, dest, script, timeout=900 if tick > 60000 else 420)
        finally:
            for filename in ("replay.txt", "trace.txt", f"frame{tick}.bmp", "blocks.bin"):
                if (dest / filename).is_file():
                    (dest / filename).replace(work / f"{name}-{filename}")
    if f"exit 0 tick {tick + 5}" not in trace:
        raise AssertionError(f"{name}: {trace[-250:]}")
    return digest(work / f"{name}-frame{tick}.bmp")


def check(exe, game, work, seeds, patched):
    path = Path(__file__).with_name("campaign107.txt" if patched else "campaign102.txt")
    expected = dict(line.split() for line in path.read_text("ascii").splitlines())

    evidence = replay.directory(work, "campaign-")

    def run(case):
        name = case[0]
        if play(exe, game, evidence, patched, case) != expected[name]:
            raise AssertionError(f"Changed campaign frame for {name}")

    routes = list(cases(seeds, patched))
    if set(expected) != {case[0] for case in routes}:
        raise AssertionError("Campaign inventory changed")
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(run, routes))
    print(f"Verified {len(routes)} campaign replays")
