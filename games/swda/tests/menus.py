"""Menu navigation, monster cards and paired ingredients."""

from struct import pack_into

from . import smoke, story
from .fixtures import FILES, expect, fixture, play, save_keys
from .frames import FRAMES
from .inventory import BAG, OPEN, PIER, carry, equipment, taps


def screens():
    for key in (72, 80):
        yield f"palette-{key}", sorted(smoke.title()[:6] + [(1915, key, 200)])
    start = smoke.title() + [(13200, 72), (14500, 28)]
    star = start + taps(20200, [77] * 8 + [28], 930)
    star += taps(30400, [80, 72, 75, 77, 28, 29, 28], 750)
    yield "name-star", star + taps(39000, [1, 28, 1], 850)
    yield "name-edit", start + taps(18100, [28, 77, 80, 75, 28, 29, 28, 1], 900)
    for key in (72, 73, 77, 80, 81):
        keys = start + ([(18100, 28)] if key == 80 else [])
        keys += taps(20200, [key] * 4, 680) + taps(23900, [28] * 6, 730)
        yield f"name-{key}", keys + taps(29700, [1, 28, 1], 880)


def start_screen(exe, game, out, case):
    name, keys = case
    run = smoke.prepare(game, out, name)
    end = (
        9750
        if name.startswith("palette")
        else {"name-edit": 45000, "name-star": 43000}.get(name, 34000)
    )
    log = smoke.play(exe, run, keys, {end: None, **FRAMES[name]})
    expect("return 1 544d" in log, True, name)
    return f"{name} matched the menu frame"


def menus():
    for row in (0, 1, 4, 5, 6):
        seq = [80, 28, 80, 28, 29, 28] if row == 0 else [28, 72, 80, 77, 75, 28]
        yield f"book-row-{row}", 0, book(row, seq), 56200
    for key, label, seq in (
        (80, "status-pages", [73, 81]),
        (80, "status-back", [29]),
        (75, "spell-select", [77, 28, 80, 28]),
        (75, "spell-back", [29]),
        (72, "book-down", [80, 28, 28, 28]),
        (72, "book-pages", [73, 81]),
    ):
        keys = [(27500, 28, 240), (29000, key)] + taps(30500, [28] * (2 if key == 80 else 1), 1300)
        yield label, 0, keys + taps(35800, seq, 720), 43000
    yield "spell-confirm", 0, [(27500, 28, 240), (29000, 75)] + taps(30500, [28] * 6, 950), 40100
    yield "gear-304", 304, equipment(304, 0, 7, False), 73000
    for item, member, row in ((124, 1, 3), (44, 0, 2)):
        keys = OPEN + taps(35900, [28, 28] + ([77] if member else []) + [28], 1100)
        keys += taps(41000, [80] * row + [28, 28], 740) + taps(51200, [29] * 6, 1000)
        yield f"gear-{item}", item, keys + save_keys(33000), 74700


def menu(exe, game, out, case):
    name, item, keys, end = case
    run = fixture(game, out, name)
    path = run / "SAVE/SAVE.ZA1"
    state = bytearray(path.read_bytes())
    if item:
        carry(state, item)
        path.write_bytes(state)
    play(exe, run, keys, until=end)
    expect(path.read_bytes(), state, name)
    return f"{name} matched the menu frame"


def book(row, seq):
    keys = [(27500, 28, 240), (29000, 72), (30500, 28)]
    keys += taps(32000, [80] * row + [28], 820)
    return keys + taps(41000, seq, 960) + taps(50500, [29] * 5, 850)


def reload_slot(exe, game, out, mode):
    name = f"book-{mode}"
    run = fixture(game, out, name)
    folder = run / "SAVE"
    for stem in FILES:
        if mode == "empty" or (mode == "partial" and stem == "NAME.DA"):
            continue
        part = bytearray((folder / (stem + "1")).read_bytes())
        if stem == "SAVE.ZA":
            pack_into("<H", part, 0x11B, 142)
        if mode == "short" and stem == "MAPZ.ZA":
            part.pop()
        (folder / (stem + "2")).write_bytes(part)

    keys = book(2, [77, 28, 80, 28, 28, 28]) + save_keys(35000)
    log = play(exe, run, keys, until=75500)
    complete = mode == "complete"
    expect("cancel incomplete book slot 2" in log, not complete, name)
    for stem in FILES:
        if stem != "SAVE.ZA":  # The preview attempts a party read even for an empty slot.
            expect(f"rb SAVE/{stem}2 " in log, complete, name)
        original = (out / "seed/SAVE" / (stem + "1")).read_bytes()
        expect((folder / (stem + "1")).read_bytes(), original, name)
        saved = (folder / (stem + "5")).read_bytes()
        expected = bytearray(original)
        if stem == "SAVE.ZA":
            if complete:
                pack_into("<H", expected, 0x11B, 142)
            expected[0x590:0x592] = saved[0x590:0x592]
        expect(saved, expected, name)
    return f"{name} saved the expected party and map in slot five"


# The pier starts with refinement disabled. RPG 0700:6227 sets the menu
# mask and 3B9A tests bit zero for the fourth command. Keep a locked control.
PAIRS = (
    (314, 315, 0),
    (314, 314, 458),
    (60, 5, 458),
    (110, 95, 458),
    (110, 95, None),  # Cancel the confirmation after selecting both ingredients.
    (314, 68, 0),
    (68, 314, 0),
    (314, 499, 0),
)
ACTIONS = ((314, 80), (314, 75), (314, 77), (462, 77), (221, 72), (314, 72))


def bag(exe, game, out, case):
    first, second, *product = case
    name = f"merge-{first}-{second}" if product else f"action-{first}-{second}"
    if product == [None]:
        name = "cancel-refine"
    run = fixture(game, out, name)
    path = run / "SAVE/SAVE.ZA1"
    state = bytearray(path.read_bytes())
    if product:
        expect(state[0x4F8], 1, name)
        state[0x4F8] = 0
        items = (first, second, *PIER)
        keys = OPEN + taps(34400, [28, 80, 28], 1000) + taps(39000, [28, 28, 28, 80, 28, 28], 1100)
        if product[0] is None:
            keys += taps(45600, [28] * 4, 1100) + taps(50600, [29] * 6, 900)
            keys += taps(62000, [29] * 6, 940) + save_keys(47000)
            end = 89500
        else:
            keys += taps(56000, [28, 28], 1200) + taps(60700, [29] * 6, 900) + save_keys(46000)
            end = 87500
        result = (product[0], *PIER, 0) if product[0] else items
    else:
        items = (first, 95, 60, *PIER)
        keys = OPEN + taps(34400, [28, second, 28], 1000)
        keys += taps(38500, [77, 28, 28] if case == (314, 72) else [28] * 6, 880)
        keys += taps(45000, [29] * 6, 850) + save_keys(32000)
        end = 73400
        result = (60, *PIER, 0, 0) if case == (221, 72) else items
    pack_into(f"<{len(items)}H", state, BAG, *items)
    path.write_bytes(state)
    play(exe, run, keys, until=end)
    expect(path.read_bytes(), state, name)
    actual = (run / "SAVE/SAVE.ZA5").read_bytes()
    pack_into(f"<{len(result)}H", state, BAG, *result)
    state[0x590:0x592] = actual[0x590:0x592]
    expect(actual, state, name)
    story.map_changes(run, {})
    return f"{name} left {result[0]} at the head of the bag"
