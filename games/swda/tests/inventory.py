"""Use, remove and exchange items through the pier inventory."""

from struct import pack_into, unpack_from

from common.dos import checked_file, word

from . import story
from .fixtures import FILES, expect, fields, fixture, play, save_keys

ITEMS = {"ITEM.EXE": "ac940e8a2f085075d473472d8480d0fc9c980d6d82f9afcb6b9978677a658de0"}
BAG = 0x399
PIER = (68, 69, 70, 71, 72)
MEMBERS = (0x11D, 0x1BC)
OPEN = [(27500, 28, 240), (29000, 77), (30500, 28)]


def taps(start, sequence, interval):
    return [(start + i * interval, key) for i, key in enumerate(sequence)]


def carry(state, item):
    expect(fields(state, *range(BAG, BAG + 12, 2)), (*PIER, 0), "pier inventory")
    if item:
        pack_into("<6H", state, BAG, item, *PIER)


def equipment(item, member, row, twice):
    keys = OPEN.copy()
    if not item:
        keys += taps(32700, [80] * 5, 530)  # An empty entry opens the removal screen.
    select = ([28, 28] if item else [28]) + ([77] if member else []) + [28]
    keys += taps(35900, select, 1100)
    keys += taps(41200, [80] * row + [28] * (2 if twice else 1), 780)
    return keys + taps(50900, [29] * 5, 1030) + save_keys(32000)


def exchange(run, state, item, member, row, twice, allowed):
    # RPG 0700:447A exchanges the two item words. At 44A8 it subtracts
    # the old modifiers, then adds the new ones. ITEM records have packed
    # signed words beginning at byte 13 after their individual offsets.
    data = checked_file(run, "ITEM.EXE", ITEMS)[512:]
    actor = MEMBERS[member]
    slot = actor + 0x10 + 2 * row
    old = word(state, slot)

    def modifiers(number):
        record = word(data, 4 + 2 * number)
        expect(word(data, record + 2), number, "item record")
        return unpack_from("<4h", data, record + 13)

    if not allowed:
        return
    if item == 255:
        pack_into("<H", state, 0x67B, 10000)
    if twice:
        return
    for offset, before, after in zip(
        (0x0C, 0x0E, 0x5D, 0x67), modifiers(old), modifiers(item), strict=True
    ):
        value = word(state, actor + offset) - before + after
        pack_into("<H", state, actor + offset, value)
    pack_into("<H", state, actor + 0x65, word(state, actor + 0x67))
    pack_into("<H", state, slot, item)
    if item == 159:
        state[actor + 0x27] = 0
    if not item:
        pack_into("<H", state, BAG + 10, old)
    elif old:
        pack_into("<H", state, BAG, old)
    else:
        pack_into("<6H", state, BAG, *PIER, 0)


def apply_item(state, item, cancelled):
    # The map party marks low HP in the character status byte on reload.
    # Values here are the results for 10/83 and 24/100 HP at the pier.
    hp1, hp2, maximum, stamina, magic, capacity = EFFECTS[item]
    pack_into("<HH", state, 0x14A, hp1, maximum)
    pack_into("<H", state, 0x1E9, hp2)
    pack_into("<HH", state, 0x152, stamina, stamina)
    pack_into("<HH", state, 0x172, magic, capacity)
    state[0x126] = 16 if hp1 == 10 else 0
    state[0x1C5] = 16 if hp2 == 24 else 0
    if not cancelled and item not in (176, 180, 264):
        pack_into("<6H", state, BAG, *PIER, 0)


def cases():
    for item, member, row, twice, allowed in GEAR:
        yield f"wear-{item}-{member}-{row}-{twice}", item, (member, row, twice, allowed)
    for item in EFFECTS:
        yield f"use-{item}", item, None
    yield "fruit-cancel", 26, None


def check(exe, game, out, case):
    name, item, gear = case
    cancelled = name == "fruit-cancel"
    run = fixture(game, out, name)
    path = run / "SAVE/SAVE.ZA1"
    state = bytearray(path.read_bytes())
    carry(state, item)
    if gear:
        member, row, twice, allowed = gear
        keys = equipment(item, member, row, twice)
        end = 73000
    else:
        pack_into("<H", state, 0x14A, 10)
        pack_into("<H", state, 0x1E9, 24)
        keys = OPEN + taps(34500, [28, 28], 1100)
        confirm = item in (26, 264) and not cancelled
        keys += taps(37400, [28, 28] if confirm else [28], 1250)
        keys += taps(44500, [29] * 6, 860) + save_keys(31700)
        end = 73500

    path.write_bytes(state)
    log = play(exe, run, keys, until=end)
    expect("rb ITEM.EXE " in log and "wb+ SAVE/SAVE.ZA5 " in log, True, name)
    actual = (run / "SAVE/SAVE.ZA5").read_bytes()
    expect(len(actual), FILES["SAVE.ZA"], name)
    # Item 26 opens the save menu itself. Confirming it consumes the
    # fruit and writes all four components before the normal slot-five save.
    if item == 26 and not cancelled:
        for stem in FILES:
            expect(f"wb+ SAVE/{stem}1 " in log, True, name)
        expect(path.read_bytes(), actual, name)
    else:
        expect("wb+ SAVE/SAVE.ZA1 " in log, False, name)
        expect(path.read_bytes(), state, name)
    for stem in ("NAME.DA", "BOOK.ZA"):
        expect((run / f"SAVE/{stem}5").read_bytes(), (run / f"SAVE/{stem}1").read_bytes(), name)
    if gear:
        exchange(run, state, item, member, row, twice, allowed)
    else:
        apply_item(state, item, cancelled)
    if item == 181:
        expect(fields(actual, 0x12, 0x518, 0x610), (0xE00A, 12, 0), name)
        expect("rb RX/RI047.RIX " in log, True, name)
        story.map_changes(run, {0x37D5: 8, 0x37ED: 8, 0x3B63: 0, 0x3DBD: 32})
        expect(actual[0x11B:0x3FD], state[0x11B:0x3FD], name)
    else:
        story.map_changes(run, {})
        # Slot five refreshes the clock-derived random index.
        state[0x590:0x592] = actual[0x590:0x592]
        changes = [hex(i) for i, (a, b) in enumerate(zip(actual, state, strict=True)) if a != b]
        expect(changes, [], name)
    return f"{name}: slot five inventory and party verified"


# Item ID, party member, equipment row, second press, permitted change.
GEAR = (
    (0, 0, 0, 0, True),
    (0, 0, 1, 0, True),
    (0, 0, 2, 0, True),
    (0, 0, 3, 0, True),
    (0, 1, 0, 0, False),
    (0, 1, 2, 0, False),
    (110, 0, 0, 0, True),
    (110, 1, 0, 0, False),
    (136, 1, 0, 0, True),
    (95, 0, 1, 0, True),
    (159, 1, 1, 0, True),
    (74, 0, 2, 0, True),
    (74, 1, 2, 0, False),
    (74, 0, 0, 0, False),
    (152, 1, 2, 0, True),
    (124, 0, 3, 0, True),
    (165, 1, 3, 0, True),
    (172, 1, 4, 0, True),
    (221, 0, 4, 0, True),
    (255, 0, 7, 0, True),
    (255, 1, 7, 0, True),
    (74, 0, 2, 1, True),
    (110, 0, 0, 1, True),
    (255, 1, 7, 1, True),
    (44, 0, 4, 0, False),
)

# HP for both actors, first maximum HP, stamina, magic and maximum magic.
EFFECTS = {
    5: (10, 24, 83, 35, 36, 36),
    10: (10, 24, 83, 35, 36, 36),
    12: (10, 24, 83, 35, 36, 36),
    25: (83, 24, 83, 45, 36, 36),
    26: (10, 24, 83, 35, 36, 36),
    29: (93, 24, 93, 35, 36, 36),
    51: (83, 24, 83, 35, 36, 36),
    57: (83, 24, 83, 35, 36, 36),
    60: (83, 100, 83, 35, 36, 36),
    176: (10, 24, 83, 35, 36, 36),
    180: (10, 24, 83, 35, 36, 36),
    181: (10, 24, 83, 35, 36, 36),
    211: (83, 24, 83, 35, 11, 36),
    212: (10, 24, 83, 35, 29, 36),
    213: (61, 82, 83, 35, 36, 36),
    214: (83, 100, 83, 35, 36, 36),
    260: (83, 24, 83, 35, 46, 46),
    264: (10, 24, 83, 35, 36, 36),
}
