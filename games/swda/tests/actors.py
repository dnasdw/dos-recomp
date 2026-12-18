"""Resume real actor scripts and trade at the pier on unmodified chapter data."""

from struct import pack_into

from common.dos import checked_file, word

from . import story
from .fixtures import (
    FILES,
    RESOURCES,
    expect,
    fields,
    fixture,
    play,
    save_keys,
    strengthen,
)
from .inventory import BAG, PIER, carry, taps


def resume(game, out, name, source, actor, event):
    run = fixture(game, out, name)
    state = bytearray(source)
    chapter = state[0x565:0x577].split(b"\0")[0].decode("ascii")
    script = checked_file(run, chapter, RESOURCES)[512:]
    maps = (run / "SAVE/MAPZ.ZA1").read_bytes()
    table = 512 + word(state, 0x51D)
    expect(word(maps, table - 6), word(state, 0x12), name)
    expect(actor % 2 == 0 and 0 < actor <= 2 * word(maps, table - 2), True, name)
    expect(word(maps, table + 24 * (actor // 2 - 1) + 18), event, name)
    expect(2 <= event < word(script, 2) and word(script, event) < len(script), True, name)
    pack_into("<H", state, 0x610, actor)
    (run / "SAVE/NAME.DA1").write_bytes(story.party_names(run, state))
    return run, state, chapter


def check(exe, game, out, states, case):
    entry, actor, event, party, modules, slot, expected, changes = case
    name = f"event-{entry}-{actor}" + (f"-{party}" if party else "")
    run, state, chapter = resume(game, out, name, states[entry], actor, event)
    if party == "long":
        for member in (0x11D, 0x1BC):
            pack_into("<HH", state, member + 0x2D, 3000, 3000)
        keys = story.dialogue(201000)
    elif party == "strong":
        strengthen(state)
        keys = story.dialogue(150000) + save_keys(133000)
    else:
        keys = story.dialogue(53000) + save_keys(32500)
    path = run / "SAVE/SAVE.ZA1"
    path.write_bytes(state)
    log = play(exe, run, keys, modules=modules)
    expect(f"rb {chapter} " in log, True, name)
    if (entry, actor) == (714, 40):
        # The dialogue ends in time for the book menu to overwrite slot one.
        for stem in FILES:
            expect(f"wb+ SAVE/{stem}1 " in log, True, name)
        expect(
            (run / "SAVE/MAPZ.ZA1").read_bytes(), (out / "seed/SAVE/MAPZ.ZA1").read_bytes(), name
        )
        pack_into("<H", state, 0x610, 0)
        state[0x590:0x592] = path.read_bytes()[0x590:0x592]
    expect(path.read_bytes(), state, name)
    if slot:
        result = (run / f"SAVE/SAVE.ZA{slot}").read_bytes()
        expect(len(result), FILES["SAVE.ZA"], name)
        expect(fields(result, 0x11B, 0x14A, 0x1E9, 0x518, 0x610), expected, name)
        story.map_changes(run, changes, slot)
    return f"{name} read {chapter} and loaded modules {modules}"


def trade(exe, game, out, seed, case):
    name, balance, key, item, proceeds = case
    run, state, chapter = resume(game, out, name, seed, 56, SHOP)
    carry(state, item)
    pack_into("<H", state, 0x11B, balance)
    path = run / "SAVE/SAVE.ZA1"
    path.write_bytes(state)
    keys = story.dialogue(36000) + taps(36500, [key, 28, 28, 28], 1100)
    keys += taps(45000, [29] * 4, 1080)
    if name == "cancel-buy":
        keys += taps(62000, [29] * 6, 940) + save_keys(47000)
        end = 89500
    else:
        keys += save_keys(35000)
        end = 76500
    log = play(exe, run, keys, until=end)
    expect(f"rb {chapter} " in log, True, name)
    expect(path.read_bytes(), state, name)
    actual = (run / "SAVE/SAVE.ZA5").read_bytes()
    pack_into("<H", state, 0x610, 0)
    pack_into("<H", state, 0x11B, balance + proceeds)
    if proceeds < 0:
        pack_into("<H", state, BAG + 10, 109)
    if proceeds > 0:
        pack_into("<6H", state, BAG, *PIER, 0)
    state[0x590:0x592] = actual[0x590:0x592]
    expect(actual, state, name)
    story.map_changes(run, {0x3B61: 176, 0x3B62: 69, 0x3B6F: 42, 0x3B73: 0})
    return f"{name} left {balance + proceeds} silver"


# Opening balance, menu key, additional item and expected change in silver.
TRADES = (
    ("cancel-buy", 50, 28, 0, -12),  # Buy once, then cancel the next purchase.
    ("buy-short", 11, 72, 0, 0),
    ("buy-exact", 12, 72, 0, -12),
    ("buy-spare", 13, 72, 0, -12),
    ("sell-herb", 50, 77, 0, 0),
    ("sell-gear", 50, 77, 110, 23),
    ("sell-relic", 50, 77, 255, 15),
    ("sell-monster", 50, 77, 314, 0),
    ("shop-cancel", 50, 29, 0, 0),
)

SHOP = 46

# Map entry, actor, script index, party variant, module sequence, slot,
# silver / HP / HP / map entry / pending actor, and changes to the MAPZ payload.
CASES = (
    (260, 36, 82, "long", "0123", "Q", (50, 3000, 3000, 260, 36), {0x8596: 84}),
    (774, 24, 144, "long", "0123", "Q", (50, 3000, 3000, 774, 0), {0xBDAB: 3}),
    (112, 16, 442, "", "012", "5", (50, 83, 100, 112, 0), {}),
    (112, 8, 304, "", "012", "5", (50, 83, 100, 112, 0), {0x3811: 52}),
    (212, 46, 220, "", "012", "5", (150, 83, 100, 212, 0), {0x6E82: 50, 0x6E94: 2}),
    (216, 6, 84, "", "012", "5", (50, 83, 100, 216, 0), {}),
    (216, 8, 86, "", "0123", "Q", (50, 83, 100, 216, 0), {}),
    (216, 8, 86, "strong", "01232", "5", (90, 9999, 9999, 216, 0), {}),
    (260, 2, 70, "", "012323", "Q", (50, 83, 100, 260, 2), {0x83F2: 8, 0x83FE: 72}),
    (
        260,
        2,
        70,
        "strong",
        "01232",
        "Q",
        (50, 10020, 10019, 260, 2),
        {0x83F2: 8, 0x83FE: 72, 0x841A: 1, 0x8482: 3, 0x849A: 4},
    ),
    (260, 36, 82, "", "01232", "Q", (50, 0, 0, 260, 36), {0x8596: 84}),
    (
        260,
        36,
        82,
        "strong",
        "01232",
        "Q",
        (150, 10020, 10019, 260, 36),
        {
            0x807B: 47,
            0x8080: 3,
            0x8093: 47,
            0x8096: 216,
            0x8097: 80,
            0x80B0: 4,
            0x80E0: 4,
            0x80F8: 1,
            0x8110: 1,
            0x8128: 0,
            0x84E2: 3,
            0x858A: 3,
            0x8596: 110,
            0x8612: 3,
        },
    ),
    (528, 2, 20, "", "012", "", (), {}),
    (714, 28, 182, "", "0123", "Q", (50, 83, 100, 714, 28), {0xF050: 184}),
    (714, 28, 182, "strong", "01232", "Q", (50, 10056, 10119, 714, 28), {0xED09: 3, 0xF050: 184}),
    (714, 30, 184, "", "012", "", (), {}),
    (714, 40, 8, "", "012", "", (), {}),
    (774, 24, 144, "", "0123", "Q", (50, 83, 100, 774, 0), {0xBDAB: 3}),
    (774, 24, 144, "strong", "01232", "Q", (50, 9999, 9999, 774, 0), {0xBDAB: 3}),
    (794, 10, 136, "", "012323", "Q", (50, 83, 100, 794, 0), {0xDAB8: 50, 0xDACA: 2}),
    (794, 10, 136, "strong", "01232", "Q", (144, 10020, 10019, 794, 0), {0xDAB8: 50, 0xDACA: 2}),
    (8, 10, 170, "", "012", "5", (50, 83, 100, 8, 0), {}),
    (8, 44, 124, "", "012", "5", (40, 83, 100, 8, 0), {0x3AD3: 3}),
    (8, 56, 46, "", "012", "", (), {}),
    (802, 26, 152, "", "0123232", "Q", (50, 0, 0, 802, 0), {0xE7B3: 50, 0xE7C5: 2}),
    (810, 34, 464, "", "01232", "Q", (50, 83, 100, 810, 0), {0xEC11: 254}),
    (818, 16, 220, "", "012", "", (), {}),
    (820, 12, 266, "", "01232", "Q", (50, 83, 100, 820, 0), {0xF78E: 3}),
)


# The bag has 50 words at 0399h and storage has 120 at 03FDh. RPG tests
# their last words at 6720h and 667Ah. Change one capacity at a time.
STORAGE = (
    ("deposit", 1, 0),
    ("deposit-last", 1, 119),
    ("deposit-full", 1, 120),
    ("deposit-herb", 0, 0),
    ("retrieve", 0, 1),
    ("retrieve-last", 49, 1),
    ("retrieve-full", 50, 1),
    ("retrieve-empty", 0, 0),
    ("merchant-down", 0, 0),
    ("merchant-up", 0, 0),
)


def storage(exe, game, out, states, case):
    name, bag, stored = case
    run, state, chapter = resume(game, out, name, states[818], 16, 220)
    for count, offset in ((bag, BAG), (stored, 0x3FD)):
        if count:
            pack_into(f"<{count}H", state, offset, *([110] * count))
    path = run / "SAVE/SAVE.ZA1"
    path.write_bytes(state)
    keys = taps(27100, [80, 80, 72, 28], 650) + taps(46800, [80, 72, 28], 680)
    if name.startswith("deposit"):
        seq = [80, 80, 28, 28, 28, 28]
    elif name.startswith("retrieve"):
        seq = [80, 80, 28, 28, 77, 28, 28]
    else:
        seq = [80, 28] if name == "merchant-down" else [80, 80, 72, 28]
    keys += taps(52000, seq, 1120) + taps(61700, [28] * 6, 1100) + taps(70000, [29] * 5, 1000)
    log = play(exe, run, keys, until=75200)
    expect(f"rb {chapter} " in log, True, name)
    expect(path.read_bytes(), state, name)
    return f"{name} matched the merchant menu"
