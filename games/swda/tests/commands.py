"""Battle menu items, spells and insufficient magic at the pier."""

from struct import pack_into

from common.dos import word

from .fixtures import FILES, expect, fields, fixture, play, strengthen
from .inventory import BAG, carry, taps


def approach():
    keys = [(31500 + 2100 * n, 80 if n % 2 else 72, 1890) for n in range(8)]
    return keys + taps(55000, [28] * 5, 750)


def commands(spell, target, retry, boosted):
    keys = approach()
    if spell:
        keys += [(58700, 75)] + taps(60300, [28] * 10, 750)
        keys += taps(68500, [29, 29], 800) + taps(70600, [28] * 37, 700)
        end = 98000
    else:
        seq = [77, 28, 28] + ([77] if target else []) + [28] * 3
        keys += taps(58700, seq, 800)
        keys += [(t, 28) for t in range(58700 + 800 * len(seq), 95300, 750)]
        end = 96000
    # Some commands leave a second target prompt open. Back out and
    # finish the encounter using the default attack.
    if retry:
        keys = [k for k in keys if k[0] < 70900]
        keys += taps(71200, [29] * 4, 800) + taps(75000, [28] * 55, 780)
        end = 120000
    if boosted:
        keys = [k for k in keys if k[0] < 74900]
        keys += taps(75200, [29] * 4, 840) + taps(79700, [28] * 48, 750)
        end = 118000
    return keys, end


RELICS = {230: 60, 232: 60, 233: 60, 235: 50, 237: 50, 239: 60, 241: 60}


def relics(exe, game, out, first, record):
    name = f"relic-{first}"
    run = fixture(game, out, name)
    path = run / "SAVE/SAVE.ZA1"
    state = bytearray(path.read_bytes())
    # FIG 0700:0BE5 and 0BF5 check both equipped relic words for command 5.
    for actor in (0x11D, 0x1BC):
        pack_into("<HH", state, actor + 0x1E, first, first + 1)
    path.write_bytes(state)
    maps = enable_encounter(run, record)
    keys = approach() + [(58700, 80)] + taps(61600, [28] * 9, 800)
    keys += taps(69800, [29] * 4, 790) + taps(73600, [28] * 48, 800)
    play(exe, run, keys, battle=True, until=113000)
    expect(path.read_bytes(), state, name)
    expect((run / "SAVE/MAPZ.ZA1").read_bytes(), maps, name)
    result = (run / "SAVE/SAVE.ZAQ").read_bytes()
    expect(fields(result, 0x13B, 0x13D), (first, first + 1), name)
    expect(
        fields(result, 0x11B, 0x14A, 0x156, 0x1E9, 0x1F5), (RELICS[first], 61, 55, 100, 65), name
    )
    return f"{name} returned to the pier with {RELICS[first]} silver"


def enable_encounter(run, record):
    path = run / "SAVE/MAPZ.ZA1"
    maps = bytearray(path.read_bytes())
    pack_into("<H", maps, record + 2, 1)
    path.write_bytes(maps)
    return maps


def check(exe, game, out, case, record):
    name, spell, item, points, target, retry, expected = case
    run = fixture(game, out, name)
    source = run / "SAVE/SAVE.ZA1"
    state = bytearray(source.read_bytes())
    if spell:
        state[0x18A] = spell
        pack_into("<H", state, 0x14A, 49)
        pack_into("<H", state, 0x1E9, 60)
    else:
        carry(state, item)
        if target:
            pack_into("<H", state, 0x1E9, 25)
    if points:
        for offset in (0x152, 0x172):
            pack_into("<HH", state, offset, points, max(points, word(state, offset + 2)))
    source.write_bytes(state)
    path = run / "SAVE/MAPZ.ZA1"
    maps = enable_encounter(run, record)
    keys, end = commands(spell, target, retry, item and points)
    play(exe, run, keys, battle=True, until=end)
    expect(source.read_bytes(), state, name)
    expect(path.read_bytes(), maps, name)
    result = (run / "SAVE/SAVE.ZAQ").read_bytes()
    expect(len(result), FILES["SAVE.ZA"], name)
    expect(fields(result, 0x518, 0x610), (8, 0), name)
    expect(fields(result, 0x11B, 0x14A, 0x156, 0x1E9, 0x1F5, 0x152, 0x172, BAG), expected, name)
    return f"{name} returned to RPG with {expected[1]} and {expected[3]} HP"


# Name, spell, item, initial points (zero keeps the seed), second target,
# cancel and retry, then silver, HP/XP for each member, stamina, MP and bag head.
CASES = (
    ("item-12-target", 0, 12, 0, True, True, (60, 83, 55, 7, 65, 35, 36, 12)),
    ("item-184", 0, 184, 0, False, True, (60, 83, 55, 82, 65, 35, 36, 184)),
    ("item-211-target", 0, 211, 0, True, True, (60, 61, 55, 25, 65, 35, 11, 68)),
    ("magic-69-200", 69, 0, 200, False, True, (60, 49, 55, 42, 65, 200, 200, 68)),
    ("item-12", 0, 12, 0, False, False, (60, 61, 55, 100, 65, 35, 36, 68)),
    ("item-182", 0, 182, 0, False, False, (60, 83, 55, 100, 65, 35, 16, 68)),
    ("item-183", 0, 183, 0, False, False, (60, 61, 55, 100, 65, 35, 11, 68)),
    ("item-185", 0, 185, 0, False, False, (60, 83, 55, 100, 65, 35, 16, 68)),
    ("item-186", 0, 186, 0, False, False, (60, 61, 55, 100, 65, 35, 16, 68)),
    ("item-188", 0, 188, 0, False, False, (60, 69, 55, 100, 65, 35, 8, 68)),
    ("item-193", 0, 193, 0, False, False, (60, 61, 55, 100, 65, 35, 31, 68)),
    ("item-195", 0, 195, 0, False, False, (50, 83, 40, 100, 50, 35, 36, 195)),
    ("item-204", 0, 204, 0, False, False, (60, 83, 55, 100, 65, 35, 16, 68)),
    ("item-205", 0, 205, 0, False, False, (60, 61, 55, 100, 65, 35, 21, 68)),
    ("item-206", 0, 206, 0, False, False, (60, 61, 55, 100, 65, 35, 16, 68)),
    ("item-209", 0, 209, 0, False, False, (60, 66, 55, 100, 65, 35, 0, 68)),
    ("item-229", 0, 229, 0, False, False, (60, 61, 55, 100, 65, 35, 31, 68)),
    ("item-27", 0, 27, 0, False, False, (60, 61, 55, 100, 65, 35, 36, 68)),
    ("item-271", 0, 271, 0, False, False, (60, 66, 55, 100, 65, 35, 36, 271)),
    ("item-39", 0, 39, 0, False, False, (60, 61, 55, 100, 65, 35, 36, 68)),
    ("item-60", 0, 60, 0, False, False, (60, 61, 55, 100, 65, 35, 36, 68)),
    ("item-195-boost", 0, 195, 200, False, False, (50, 83, 40, 100, 50, 200, 200, 195)),
    ("magic-40-79", 40, 0, 79, False, True, (60, 49, 55, 42, 65, 79, 79, 68)),
    ("magic-40-80", 40, 0, 80, False, True, (60, 27, 55, 60, 65, 80, 0, 68)),
    ("magic-40-81", 40, 0, 81, False, True, (60, 27, 55, 60, 65, 81, 1, 68)),
    ("magic-119-200", 119, 0, 200, False, False, (60, 32, 55, 44, 65, 185, 200, 68)),
    ("magic-14-200", 14, 0, 200, False, False, (60, 27, 55, 47, 65, 200, 100, 68)),
    ("magic-15-200", 15, 0, 200, False, False, (60, 42, 55, 60, 65, 162, 200, 68)),
    ("magic-18-200", 18, 0, 200, False, False, (60, 27, 55, 60, 65, 160, 200, 68)),
    ("magic-3-200", 3, 0, 200, False, False, (60, 49, 55, 60, 65, 180, 200, 68)),
    ("magic-32-200", 32, 0, 200, False, False, (60, 27, 55, 60, 65, 200, 185, 68)),
    ("magic-57-200", 57, 0, 200, False, False, (60, 27, 55, 60, 65, 200, 200, 68)),
    ("magic-58-200", 58, 0, 200, False, False, (60, 27, 55, 60, 65, 200, 200, 68)),
    ("magic-71-200", 71, 0, 200, False, False, (60, 49, 55, 60, 65, 200, 174, 68)),
    ("magic-84-200", 84, 0, 200, False, False, (60, 49, 55, 60, 65, 75, 200, 68)),
)


# Entry, level, first command time, full bag, expected captured item,
# then silver, HP and XP in the post-battle working file.
CAPTURES = (
    (260, 10, 55500, False, 0, (230, 10009, 7, 10009, 17)),
    (260, 11, 55500, False, 0, (230, 10010, 7, 10009, 17)),
    (260, 12, 55500, False, 0, (230, 10010, 7, 10009, 17)),
    (260, 22, 55500, False, 0, (230, 10020, 7, 10009, 17)),
    (260, 23, 55500, False, 542, (230, 10022, 7, 10009, 17)),
    (260, 24, 55500, False, 542, (230, 10025, 7, 10009, 17)),
    (260, 30, 55500, False, 542, (230, 10013, 7, 10009, 17)),
    (260, 30, 55500, True, 0, (230, 10013, 7, 10009, 17)),
    (840, 45, 55500, False, 538, (250, 10021, 242, 10019, 96)),
    (840, 45, 58700, False, 0, (250, 10021, 242, 10019, 96)),
)


def capture(exe, game, out, states, case):
    entry, level, when, full, caught, expected = case
    name = f"capture-{entry}-{level}-{when}" + ("-full" if full else "")
    run = fixture(game, out, name)
    state = bytearray(states[entry])
    strengthen(state)
    # FIG 20BC uses the same unlock bit as field refinement. At 0EE4 it
    # tests the last bag word before comparing levels and target HP.
    state[0x4F8] = 0
    pack_into("<H", state, 0x14E, level)
    if full:
        pack_into("<50H", state, BAG, *([110] * 50))
    path = run / "SAVE/SAVE.ZA1"
    path.write_bytes(state)
    moves = (80, 72) if entry == 260 else (77, 75)
    keys = [(31500 + 2100 * i, moves[i % 2], 1890) for i in range(8)]
    keys += taps(55000, [28] * ((when - 55000) // 750), 750)
    keys += taps(when, [80, 28, 72, 28], 1060) + taps(when + 5200, [28] * 12, 800)
    keys += taps(when + 15900, [29] * 3, 780) + taps(when + 19800, [28] * 70, 780)
    play(exe, run, keys, battle=True, until=when + 75000)
    expect(path.read_bytes(), state, name)
    saved = (run / "SAVE/SAVE.ZAQ").read_bytes()
    expect(fields(saved, 0x11B, 0x14A, 0x156, 0x1E9, 0x1F5), expected, name)
    if caught:
        pack_into("<H", state, BAG + 10, caught)
        if entry == 260:
            pack_into("<H", state, BAG + 12, 48)  # Loot follows the captured monster.
    expect(saved[BAG:0x3FD], state[BAG:0x3FD], name)
    return f"{name} matched the full bag and both party members"


def action(exe, game, out, record, key):
    name = f"pier-action-{key}"
    run = fixture(game, out, name)
    state = bytearray((run / "SAVE/SAVE.ZA1").read_bytes())
    state[0x4F8] = 0
    if key == 77:
        pack_into("<H", state, 0x14E, 30)
    (run / "SAVE/SAVE.ZA1").write_bytes(state)
    enable_encounter(run, record)
    keys = approach() + taps(58700, [80, 28, key, 28], 1060)
    keys += taps(63900, [28] * 12, 800) + taps(74600, [29] * 3, 780) + taps(78500, [28] * 49, 780)
    play(exe, run, keys, battle=True, until=118000)
    saved = (run / "SAVE/SAVE.ZAQ").read_bytes()
    expected = (60, 61, 55, 100, 65) if key == 72 else (50, 83, 40, 100, 50)
    expect(fields(saved, 0x11B, 0x14A, 0x156, 0x1E9, 0x1F5), expected, name)
    expect(saved[BAG:0x3FD], state[BAG:0x3FD], name)
    return f"{name} returned to the pier with an unchanged bag"
