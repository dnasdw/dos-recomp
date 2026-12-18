"""Replay walks and encounters on the map archive written by RPG."""

import shutil
from dataclasses import dataclass
from struct import pack_into

from common.dos import checked_file, word

from . import smoke
from .fixtures import FILES, RESOURCES, expect, fields, fixture, play, save_keys, script, strengthen

# Entry offsets in MAPZ, followed by the first direction of each walk.
WALKS = {
    112: ("down",),
    122: ("down",),
    150: ("right",),
    212: ("down",),
    260: ("down",),
    356: ("right",),
    528: (),
    588: ("left", "right"),
    714: ("down", "left"),
    746: ("up", "down"),
    774: ("left", "up"),
    796: ("down", "up"),
    806: ("down",),
    810: ("right",),
    840: (),
    880: ("down",),
}
TRAINED = {528: ("left",), 774: ("up",), 806: ("down", "left"), 810: ("right",)}
DIRECTIONS = {"up": (72, 80), "down": (80, 72), "left": (75, 77), "right": (77, 75)}

# Silver, current HP, maximum HP and XP for each member, then the map entry
# written by FIG. MAPZ entry 774 leads to 776 when walking left.
RESULTS = {
    "items-cancel": (50, 9968, 9999, 40, 9971, 9999, 50, 840),
    "items-down": (50, 0, 500, 40, 0, 500, 50, 840),
    "items-up": (50, 0, 500, 40, 0, 500, 50, 840),
    "limit-266": (50, 0, 266, 40, 0, 266, 50, 840),
    "limit-267": (50, 1, 267, 40, 1, 267, 50, 840),
    "orders-left": (50, 9784, 9999, 40, 9967, 9999, 50, 840),
    "orders-right": (50, 9985, 9999, 40, 9999, 9999, 50, 840),
    "orders-up": (50, 9985, 9999, 40, 9999, 9999, 50, 840),
    "pair-266-266": (50, 0, 500, 40, 0, 500, 50, 840),
    "pair-266-267": (50, 78, 500, 40, 1, 500, 50, 840),
    "pair-267-266": (50, 0, 500, 40, 0, 500, 50, 840),
    "pair-267-267": (50, 79, 500, 40, 1, 500, 50, 840),
    "reload-1": (50, 0, 500, 40, 0, 500, 50, 840),
    "reload-2": (50, 0, 500, 40, 0, 500, 50, 840),
    "trained-528-left": (50, 10010, 10010, 107, 10009, 10009, 117, 528),
    "trained-774-up": (230, 10020, 10020, 41, 10019, 10019, 41, 774),
    "trained-806-down": (250, 10020, 10020, 36, 10019, 10019, 36, 806),
    "trained-806-left": (250, 10020, 10020, 36, 10019, 10019, 36, 806),
    "trained-810-right": (930, 10031, 10031, 130, 10039, 10039, 120, 810),
    "walk-260-down": (50, 0, 83, 40, 0, 100, 50, 260),
    "walk-774-left": (50, 0, 83, 40, 0, 100, 50, 776),
    "walk-774-up": (50, 0, 83, 40, 0, 100, 50, 774),
    "walk-806-down": (50, 0, 83, 40, 0, 100, 50, 806),
    "walk-810-right": (50, 0, 83, 40, 0, 100, 50, 810),
    "walk-880-down": (50, 0, 83, 40, 0, 100, 50, 880),
}


def checkpoint(exe, game, out, entry, menu):
    name = f"prepare-{entry}-{'menu' if menu else 'battle'}"
    stage = smoke.prepare(game, out, name)
    checked_file(stage, "MAPA.EXE", RESOURCES)
    # Where the book menu is unavailable, command 48 writes the working
    # files before combat. None of this staging run counts as gameplay.
    program = [37, entry, 6]
    keys = smoke.new_game()
    if menu:
        keys += save_keys(first=True)
        tick = 41000
    else:
        program += [48, 2, 0]
        tick = 31000 if entry in (112, 840) else 22000
    script(stage, "CHNA2.EXE", 0x278, program)
    log = smoke.play(exe, stage, keys, {tick: None}, scripted=True)
    expect(f"frame {tick} module {2 if menu else 3} " in log, True, name)
    slot = "1" if menu else "Q"
    maps = (stage / f"SAVE/MAPZ.ZA{slot}").read_bytes()
    if maps != (out / "seed/SAVE/MAPZ.ZA1").read_bytes():
        raise RuntimeError(f"{name}: staging changed MAPZ")
    data = bytearray((stage / f"SAVE/SAVE.ZA{slot}").read_bytes())
    expect(len(data), FILES["SAVE.ZA"], name)
    record = 512 + word(maps, 512 + entry)
    map_id = word(maps, 512 + word(maps, record + 26))
    expect(fields(data, 0x12, 0x518, 0x610), (map_id, entry, 0 if menu else 2), name)
    if not menu:
        pack_into("<H", data, 0x610, 0)  # No script to resume on a walk.
    return bytes(data)


def prepare(exe, game, out, entry):
    menu = entry in (150, 212, 356, 528)
    data = checkpoint(exe, game, out, entry, menu)
    if entry in (212, 528):
        # Compare the two ways of reaching the same map. Preserve the
        # original menu save, including the different byte at 16h on 528.
        other = checkpoint(exe, game, out, entry, False)
        changes = [(i, a, b) for i, (a, b) in enumerate(zip(data, other)) if a != b]
        expect(changes, [(0x16, 1, 0)] if entry == 528 else [], f"entry {entry}")
    return data


@dataclass(frozen=True)
class Route:
    name: str
    entry: int
    direction: str
    keys: list
    stats: tuple = ()
    health: tuple = ()
    reload: int = 0


def presses(start, commands, until):
    keys = [(start + 750 * i, key) for i, key in enumerate(commands)]
    keys.extend((t, 28) for t in range(start + len(commands) * 750, until - 100, 750))
    return keys


def coast():
    # The same rightward walk from 0348h reaches a shell enemy. Repeat
    # the action menu commands, then attempt escape or return to attack.
    right = [80, 28, 77, 28]
    left = [80, 28, 75, 28]
    up = [80, 28, 72, 28]
    trained = (9999, 1000)
    weak = (500, 30)
    for label, commands, end in (
        ("right", right * 12, 115000),
        ("up", up * 6 + right * 16, 175000),
        ("left", left * 9 + right * 16, 175000),
    ):
        keys = [(55000, 28)] + presses(55500, commands, end)
        yield Route(f"orders-{label}", 840, "right", keys, trained)

    keys = presses(55000, [], 58800) + presses(58700, [], 73150) + presses(73500, right, 128000)
    for hp in (266, 267):
        yield Route(f"limit-{hp}", 840, "right", keys, (hp, 30))
        for partner in (266, 267):
            yield Route(f"pair-{hp}-{partner}", 840, "right", keys, weak, (hp, partner))

    # Navigate the item list in both directions and cancel. A defeat
    # brings up the game's slot picker, where we can choose another map.
    prefix = [(55000, 28)] + presses(55500, left * 12 + right * 16, 104000)
    prefix = [k for k in prefix if k[0] < 103450]
    cancel = prefix + presses(104000, [29, 29] + right * 26, 212100)
    yield Route("items-cancel", 840, "right", cancel, trained)
    for slot in (1, 2):
        keys = [k for k in cancel if k[0] < 114400]
        choice = [77] * (slot - 1) + [28, 75, 28]
        keys += [(117000 + j * 900, key) for j, key in enumerate(choice)]
        yield Route(f"reload-{slot}", 840, "right", keys, weak, reload=slot)

    base = [(55000, 28)] + presses(55500, left * 12 + right * 16, 175000)
    keys = [k for k in base if k[0] < 142450] + presses(143000, [72, 28] * 52, 251100)
    yield Route("items-up", 840, "right", keys, weak)
    keys = prefix + presses(104000, right * 26, 212100)
    keys = [k for k in keys if k[0] < 176450] + presses(177000, [29, 29] + [72, 28] * 25, 216100)
    yield Route("items-down", 840, "right", keys, weak)


def cases():
    for label, routes, stats in (("walk", WALKS, ()), ("trained", TRAINED, (9999, 1000))):
        for entry, directions in routes.items():
            for direction in directions:
                cancel = direction == "left" and entry in (528, 774, 806)
                until = 110000 if cancel else 103000 if stats else 86500
                keys = [(51000, 29), (51650, 29)] if cancel else []
                keys += presses(55000, [], 58800) + presses(58700, [], until)
                yield Route(f"{label}-{entry}-{direction}", entry, direction, keys, stats)
    yield from coast()


def check(exe, game, out, data, route):
    run = fixture(game, out, route.name)
    state = bytearray(data)
    if route.stats:
        strengthen(state, *route.stats)
    if route.health:
        for offset, hp in zip((0x14A, 0x1E9), route.health, strict=True):
            pack_into("<H", state, offset, hp)
    (run / "SAVE/SAVE.ZA1").write_bytes(state)
    if route.reload == 2:
        for stem in FILES:
            shutil.copyfile(out / f"seed/SAVE/{stem}1", run / f"SAVE/{stem}2")
    moves = DIRECTIONS[route.direction]
    walk = [(31500 + 2100 * i, moves[i % 2], 1890) for i in range(8)]
    result = RESULTS.get(route.name)
    log = play(exe, run, walk + route.keys, battle=bool(result))
    expect("rb SAVE/SAVE.ZA1 " in log, True, route.name)
    expect((run / "SAVE/SAVE.ZA1").read_bytes() == state, True, route.name)
    if result:
        saved = (run / "SAVE/SAVE.ZAQ").read_bytes()
        actual = fields(saved, 0x11B, 0x14A, 0x14C, 0x156, 0x1E9, 0x1EB, 0x1F5, 0x518, 0x610)
        expect(actual, (*result, 0), route.name)
        if result[1] == result[4] == 0:
            tail = log.partition("return 3 434f")[2]
            slot = route.reload or 1
            for stem in FILES:
                expect(f"rb SAVE/{stem}{slot} " in tail, True, route.name)
            if route.reload:
                music = "RI066" if slot == 1 else "RI057"
                loaded = tail.partition(f"rb SAVE/MAPZ.ZA{slot} ")[2]
                expect(f"rb RX/{music}.RIX " in loaded, True, route.name)
    return f"{route.name}: map entry {route.entry}, {'battle and return to RPG' if result else 'walk'}"
