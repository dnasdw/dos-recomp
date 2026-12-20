"""Extra starts using the original menus and one isolated book per run."""

import hashlib
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common.replay import directory

from .saves import funds, prepare, tables
from .smoke import BOOK, DOWN, ENTER, ESC, RIGHT, TITLE, UP, fresh, play, repeat

# One key per interval, with periods for pauses in dialogues and fades.
SCAN = dict(e=ENTER, x=ESC, u=UP, d=DOWN, r=RIGHT, l=75, s=31, L=38, i=23, q=16)
SCAN["-"] = 12
LOAD = sorted(BOOK + [(19500, DOWN)]) + repeat(20500, UP, 2, 500) + repeat(21500, ENTER, 3, 500)


def keys(text, interval=450, start=24000):
    return [(start + i * interval, SCAN[k]) for i, k in enumerate(text) if k != "."]


def cases(book, ds):
    # TITLE's second and third commands delete and copy a record respectively.
    for action, text in (("erase", "dedeudeexxx"), ("copy", "ueedeexxx")):
        yield action, book, TITLE + keys(text, 550, 19000), [21180, 23380]

    # Leave the palace, cross the bridge and face the innkeeper. The price
    # is 5 gold per party member, including the two recruits in slot two.
    inn = LOAD + keys("d" * 31 + "r" * 8 + "d" * 5 + "r" * 5 + "u" * 12 + "ee", 300)
    for gold in (14, 15, 16):
        confirm = [(43400, ENTER), (44300, ENTER)]
        yield f"inn-{gold}", funds(book, gold), inn + confirm, [42800, 43800 if gold == 14 else 47100]
    yield "decline", book, inn + [(43500, DOWN), (44300, ENTER)], [43800, 45000]

    # A different highest completed event chooses a new recovery scene.
    # Retain the branches that added coverage in the 18..349 event survey.
    for flag in (
        18, 21, 25, 30, 31, 48, 49, 51, 56, 57, 64, 70, 72, 76, 78, 82, 84, 90,
        93, 95, 100, 119, 120, 121, 122, 123, 124, 134, 135, 143, 145, 148, 150,
        157, 164, 165, 175, 176, 220, 221, 222, 227, 228, 230, 234, 235, 240, 241,
        247, 265, 276, 284, 285, 286, 297, 314, 316, 321, 322, 323, 329, 330,
    ):
        # Event 135 also expects the earlier NPC changes.
        extra = (120, 125, 127) if flag == 135 else ()
        data = prepare(book, ds, flag, level=min(55, (flag + 4) // 5), points=4,
                       items=(76, 80), extra=extra)
        if flag == 330:
            yield "ending", data, LOAD + keys("eeeee.eex.ddd", 500) + [(261000, ENTER)], [
                30000, 185000, 260000, 263000,
            ]
        else:
            yield f"event-{flag}", data, LOAD + keys("eeeee.eex.ddd"), [23500, 26100, 29700]

    # Party order, adviser, inventory actions, field strategies and formations.
    party = prepare(book, ds, 18)
    for name, commands in (
        ("order", "eddeeedeexe"), ("adviser", "eddedeedeeee"),
        ("use", "eddddeeedeede"), ("give", "eddddedeede"),
        ("equip", "eddddeddeede"), ("discard", "eddddedddede"),
        ("heal", "euueeeeeee"), ("formation", "euuedeeeee"),
    ):
        events = keys(commands, 380)
        yield name, party, LOAD + events, [27020, events[-1][0] + 360]

    yield "level-cap", prepare(book, ds, 18, level=54), LOAD + keys("-----iiiiissseeeLLLedexxxqqq"), [
        30280, 33880, 36580,
    ]
    # Walk through the gate and over the bridge to the cave at (290, 150).
    late = prepare(book, ds, 321)
    road = LOAD + keys("d" * 63 + "r" * 17, 340)
    yield "cave-exit", late, road + keys("l" * 25 + "eedeexxxx", 340, 51200), [51200, 58700, 67500]
    encounter = road + repeat(51200, RIGHT, 18, 340)
    yield "cave-battle", late, encounter + keys("re" + "e" * 29, 500, 58000), [
        51200, 60100, 65900, 72000,
    ]

    for name, text in (("cave-item", "dded" + "e" * 27), ("cave-retreat", "rdeee....rddddexxx")):
        yield name, late, encounter + keys(text, 500, 58000), [57500, 63000, 72000]
    for flag in (73, 145, 276):
        yield f"travel-{flag}", prepare(book, ds, flag), LOAD + repeat(24000, DOWN, 58, 340), [
            32500, 38500, 44500,
        ]
    hall = keys("d" * 31 + "r" * 13 + "uuuul" + "u" * 6 + "eeeee", 300)
    yield "hall", book, LOAD + hall, [41800, 46700]

    # Hit-test five different rows with DOS mouse press and release events.
    for row in (1, 2, 3, 4, 6):
        clicks = []
        for x, y, t, button in (
            (282, 10 + row * 18, 24000, 1), (282, 10 + row * 18, 24800, 1),
            (18, 175, 25700, 1), (212, 130, 27000, 2), (122, 108, 27800, 1),
        ):
            clicks += [(t, (x, y, 0)), (t + 50, (x, y, button)), (t + 200, (x, y, 0))]
        yield f"mouse-{row}", book, LOAD + clicks, [24500, 25200, 26200, 29000]

    for item in (4, 16):
        bare = prepare(book, ds, 18, equipped=False, items=(item, 51, 61, 70))
        yield f"weapon-{item}", bare, LOAD + keys("eddddeddeeeedee"), [28000, 29200]
    for item in (80, 82, 91, 93, 107, 109, 118, 130):
        inventory = prepare(book, ds, 18, items=(item,))
        yield f"item-{item}", inventory, LOAD + keys("eddddeeeeeeexxx"), [27900, 28950, 30700]
    for index in (0, 4, 5):
        command = "eue" + "d" * index + "e.e.edexeeexx"
        yield f"setting-{index}", book, LOAD + keys(command, 500), [26900 + index * 500, 31000 + index * 500]
    yield "quick-load", book, LOAD + keys("LLLeeexxx", 650), [25930, 29830]

    # The highest fire tactic requires eight points. Compare both sides of
    # the check before the next general chooses an action.
    for points in (7, 8, 9):
        data = prepare(book, ds, 275, points=points)
        yield f"fire-{points}", data, LOAD + keys("e..de" + "e" * 17, 600, 25000), [28400, 31000, 38000]

    fight = prepare(book, ds, 275)
    for name, commands in (
        ("retreat", "rde"), ("inspect", "rdde"), ("water", "dede"),
        ("rocks", "dedde"), ("array", "derde"), ("plan", "dered"),
        ("other", "derdde"), ("medicine", "ddee"), ("line", "derddedd"), ("reverse", "derdeu"),
    ):
        yield name, fight, LOAD + keys("e.." + commands + "e" * 38, 600, 25000), [29400, 33800, 45600]

    for difficulty in range(1, 5):
        data = prepare(book, ds, 275, difficulty=difficulty)
        yield f"difficulty-{difficulty}", data, LOAD + keys("e..re" + "e" * 25, 400, 25000), [
            29700, 34000,
        ]
    # Continue the late battle through the next command prompt and
    # another round of attacks. Start with the same flag as attack-320.
    yield "siege-320", prepare(book, ds, 320), LOAD + keys("e...re" + "e" * 300, 400, 25000), [
        31800, 51000, 86700, 148000,
    ]
    # Change commands after the siege. Follow the party across the
    # battlefield and through the map commands that resume after combat.
    for flag in (221, 271, 320):
        orders = keys("e...re" + "e" * 300 + "edeeeeeree" * 62, 400, 25000)
        yield f"orders-{flag}", prepare(book, ds, flag), LOAD + orders, [155000, 246000, 309000, 396000]
    for flag in (221, 246, 271, 275, 320):
        data = prepare(book, ds, flag)
        yield f"attack-{flag}", data, LOAD + keys("e...re" + "e" * 85, 400, 25000), [29700, 42000, 61000]


def check(exe, game, work, book):
    runs = directory(work, "saves-")
    ds = tables(game)

    def test(case):
        name, data, inputs, times = case
        run = fresh(game, runs, name)
        save = run / "SAVEFILE"
        save.write_bytes(data)
        log = play(exe, run, inputs, dict.fromkeys(times))
        if "video 09" in log or " failed" in log:
            raise RuntimeError(f"{name}: Pascal error or missing resource")
        result = save.read_bytes()
        if name in ("copy", "erase"):
            expected = bytearray(book)
            if name == "copy":
                expected[6:12] = book[:6]
                expected[1536:3036] = book[36:1536]
            else:
                expected[6:12] = bytes((0, 0, 1, 0, 1, 0))
                expected[1536:3036] = bytes(1500)
            if result != expected:
                raise RuntimeError(f"{name}: unexpected book contents")
        if name == "ending" and not re.search(r" load 8\n.* load 9\n", log, re.S):
            raise RuntimeError("MAIN did not run both ending programs")
        if name == "cave-battle" and " load 7\n" not in log:
            raise RuntimeError("Expected the cave encounter")
        digest = hashlib.sha256()
        for t in times:
            digest.update((run / f"frame{t}.raw").read_bytes())
        return name, digest.hexdigest()

    # Store one digest over all inspected frames of each route.
    manifest = Path(__file__).with_name("frames.sha256")
    expected = {name: digest for digest, name in
                (line.split() for line in manifest.read_text(encoding="ascii").splitlines())}
    with ThreadPoolExecutor(max_workers=8) as pool:
        for name, digest in pool.map(test, cases(book, ds)):
            if expected.pop(name) != digest:
                raise RuntimeError(f"Frame mismatch on {name} in {runs}")
    if expected:
        raise RuntimeError(f"Missing routes: {sorted(expected)}")
