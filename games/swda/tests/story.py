"""Resume real chapter events from game-generated checkpoints."""

from struct import pack, pack_into

from common.dos import checked_file, word

from . import smoke
from .fixtures import FILES, RESOURCES, expect, fields, fixture, play, save_keys, script


def party_names(run, state):
    # NAME.DSK is missing in the supported installation. Supply all four rows
    # in NAME.DA1 using the game's own name editor font (RPG:1A61).
    font = checked_file(run, "CHAIN.DSK", RESOURCES)
    n = word(font, 0)
    glyphs = {}
    for i in range(n):
        start = 2 + n * 2 + i * 30
        glyphs[font[2 + i * 2 : 4 + i * 2]] = font[start : start + 30]
    names = ("輔子徹", "機關人", "紋錦", "鑄石子")
    codes = b"".join(state[p : p + 8] for p in (0x11D, 0x1BC, 0x25B, 0x2FA))
    pixels = b"".join(glyphs[c.encode("big5")] for name in names for c in name.ljust(4, "\u3000"))
    return pack("<H", 16) + codes + pixels


def checkpoint(exe, game, out, name, chapter, entry, actor, event):
    # Only the staging run has a modified chapter. Command 48 writes the map
    # and pending actor to disk before FIG begins. Stop before the first turn.
    stage = smoke.prepare(game, out, "prepare-" + name)
    checked_file(stage, "MAPA.EXE", RESOURCES)
    script(stage, "CHNA2.EXE", 0x278, [37, entry, 6, 48, actor, 0])
    log = smoke.play(exe, stage, smoke.new_game(), {22000: None}, scripted=True)
    expect("frame 22000 module 3 " in log, True, name + " checkpoint")
    run = fixture(game, out, name)
    checked_file(run, f"CHNA{chapter}.EXE", RESOURCES)
    state = (stage / "SAVE/SAVE.ZAQ").read_bytes()
    maps = (stage / "SAVE/MAPZ.ZAQ").read_bytes()
    expect(fields(state, 0x518, 0x610), (entry, actor), name)
    record = 512 + word(state, 0x51D) + (actor // 2 - 1) * 24
    expect(word(maps, record + 18), event, name + " event")
    for stem, data in (("SAVE.ZA", state), ("MAPZ.ZA", maps), ("NAME.DA", party_names(run, state))):
        expect(len(data), FILES[stem], stem)
        (run / f"SAVE/{stem}1").write_bytes(data)
    return run


def dialogue(stop, start=27000):
    return [(t, 28) for t in range(start, stop, 500)]


def map_changes(run, changes, slot="5"):
    # Offsets are relative to the MAPZ payload. Check every other byte too.
    expected = bytearray((run / "SAVE/MAPZ.ZA1").read_bytes())
    for offset, value in changes.items():
        expected[512 + offset] = value
    actual = (run / f"SAVE/MAPZ.ZA{slot}").read_bytes()
    if actual != expected:
        raise RuntimeError(f"{run.name}: unexpected map changes in slot {slot}")


def passage(exe, game, out):
    run = checkpoint(exe, game, out, "passage", 7, 0x1A4, 10, 0x98)
    play(exe, run, dialogue(51000) + save_keys(32500), until=75000)
    saved = (run / "SAVE/SAVE.ZA5").read_bytes()
    expect(fields(saved, 0x518, 0x5B0, 0x610), (0x1A4, 0x0400, 0), "passage flag 213")
    map_changes(run, {0x931F: 0x5C, 0x9351: 7, 0x9369: 7, 0x9381: 8, 0x9399: 3})
    return "CHNA7: Ximen Bao opens the passage, flag 213 and five map changes saved"


def inn(exe, game, out):
    run = checkpoint(exe, game, out, "inn", 13, 0x204, 12, 0xAE)
    play(exe, run, dialogue(83500) + save_keys(63500), until=106000)
    saved = (run / "SAVE/SAVE.ZA5").read_bytes()
    expect(
        fields(saved, 0x12, 0x518, 0x5B4, 0x602, 0x610), (0x20A0, 0x234, 0x1000, 1, 0), "inn exit"
    )
    map_changes(run, {0xD659: 1})
    return "CHNA13: Mozi and Guiguzi at Xuchang, returned outside and saved at entry 0234h"


def chamber(exe, game, out):
    run = checkpoint(exe, game, out, "chamber", 15, 0x2C6, 4, 0x64)
    # Walk up to the altar and press Space to start a second event.
    keys = dialogue(62000) + [(65500, 72, 450), (67500, 57, 200)] + dialogue(111500, 69000)
    log = play(exe, run, keys + save_keys(94500), until=135000)
    expect(log.count("rb CHNA15.EXE "), 2, "chamber events")
    map_changes(run, {0xE4B0: 3, 0xEE6E: 3, 0xEE7A: 0x58, 0xEE9E: 3, 0xEEAA: 0x8C, 0xEEC6: 2}, "Q")
    expect(any((run / f"SAVE/{stem}5").exists() for stem in FILES), False, "save prohibited")
    return "CHNA15: two altar events, six map changes and the no-save prompt"


def ending(exe, game, out):
    run = checkpoint(exe, game, out, "ending", 16, 0x370, 2, 6)
    path = run / "SAVE/SAVE.ZA1"
    state = bytearray(path.read_bytes())
    # The opening party has no late-game gear. Change only their combat stats.
    for member in (0x11D, 0x1BC):
        pack_into("<HH", state, member + 0x2D, 9999, 9999)
        pack_into("<HH", state, member + 0x0C, 3000, 1000)
        pack_into("<H", state, member + 0x5D, 500)
    path.write_bytes(state)
    log = play(exe, run, dialogue(558000), battle=True, until=565000)
    before, _, after = log.partition("return 3 434f")
    expect(before.count("rb CHNA16.EXE "), 1, "confrontation")
    expect(after.count("rb CHNA16.EXE "), 3, "aftermath and epilogue")
    result = (run / "SAVE/SAVE.ZAQ").read_bytes()
    expect(
        fields(result, 0x14A, 0x1E9, 0x518, 0x594, 0x610),
        (9749, 9749, 0x370, 0, 2),
        "final battle result",
    )
    # Actor one switches from 06h to 0Ah before the fight. Victory resumes
    # this actor and the two flag-31 branches lead to D0h and DAh.
    map_changes(run, {0xFC7A: 8, 0xFC86: 0xA}, "Q")
    tail = after.partition("frame 554000 module 2 ")[2]
    for marker in (
        "vector 08=f000:0008",
        "vector 09=f000:0009",
        "return 2 0008",
        "vector 61=f000:0061",
        "frame 565000 module 0 0200:00f2",
    ):
        _, found, tail = tail.partition(marker)
        expect(bool(found), True, "ending: " + marker)
    return "CHNA16: final battle, epilogue, credits, final card, coda and launcher exit"
