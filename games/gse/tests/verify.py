"""Cold-start replays. Only the game's own load dialogs enter prepared states."""

import re
import struct
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path

from common.replay import replay

from . import smoke
from .smoke import advance, boot, click, depart, events, frame, load

CANCEL = [(300, 200, 2)]
SAVE = [(60, 214), (170, 104), (210, 130), (495, 200)]
FIELD = [(425, 52, 2)]
TURN = FIELD + [(466, 91)]
QUICK = FIELD + [(466, 172), (276, 241), (495, 200)]
UNIT = [(430, 56)]
PARTY = [(60, 54), (170, 80)]
PRIEST = [(60, 54), (170, 120)]
SPELL = [(60, 94), (188, 103), (180, 103)]
BUY = [(60, 134), (193, 184), (350, 182)]
SELL = [(60, 134), (193, 204), (350, 182)]


def clicks(points, start=14000, step=850):
    return [e for i, point in enumerate(points) for e in click(start + step * i, *point)]


def turns(start, count, span):
    inputs = []
    for t in range(start, start + span * count, span):
        inputs += clicks(TURN, t) + advance(t + 1800, t + span - 400, 490)
    return inputs


def word(data, offset):
    return struct.unpack_from("<H", data, offset)[0]


def edit(data, changes):
    for off, value in changes:
        struct.pack_into("<H", data, off, value)


def unit(n, field, value):
    return 254 + 175 * n + field, value


def position(layer, x, y, n=0):
    return [unit(n, 27, x), unit(n, 29, y), unit(n, 31, layer)]


def defeated(*units):
    # Match a defeated forest guard after an actual attack and quick save.
    fields = ((27, 0), (29, 0), (45, 0), (49, 0), (51, 6), (157, 0))
    return [unit(n, off, value) for n in units for off, value in fields]


class Session:
    def __init__(self, exe, game, work, digests):
        self.exe = exe
        self.run = smoke.prepare(game, work)
        self.data = self.run / "DATA"
        self.digests = digests

    def seed(self, changes=(), hero=None):
        path = self.data / "USER01.DAT"
        source = path if hero is None else self.run / f"TBL/STORY{hero:02}.TBL"
        data = bytearray(source.read_bytes())
        assert len(data) == 7904
        edit(data, changes)
        path.write_bytes(data)

    def play(self, name, inputs, times, *markers, reset=True):
        if reset:
            smoke.reset_settings(self.run)
        trace = replay(self.exe, self.run, events(inputs + list(map(frame, times))), timeout=240)
        for marker in markers:
            assert marker in trace, (name, marker, self.run)
        for ms in times:
            key = f"{name}-{ms}"
            digest = sha256((self.run / f"frame{ms}.raw").read_bytes()).hexdigest()
            assert digest == self.digests[key], (key, digest, self.run)
        return trace

    def resume(self, name, changes, inputs, times, *markers, flag=None):
        # USER11 holds battle units. USER12 holds flags and the scenario,
        # including its own instruction pointer. Leave the program intact.
        path = self.data / "USER11.DAT"
        data = bytearray(path.read_bytes())
        assert len(data) == 52568
        edit(data, changes)
        path.write_bytes(data)
        state = self.data / "USER12.DAT"
        assert state.stat().st_size == 29566
        if flag is not None:
            flags = bytearray(state.read_bytes())
            flags[0x402 + flag // 8] |= 0x80 >> (flag % 8)
            state.write_bytes(flags)
        return self.play(name, boot() + load(11) + inputs, times, "exit 9 status 05", *markers)


def story(s, hero):
    inputs = clicks([(320, 180), (322, 145 + 20 * hero), (492, 122)], 12000, 750)
    s.play(f"new-{hero}", boot() + inputs + advance(16700, 86500), (16000, 87000),
           "exit 9 status 01", f"rb src/GSOP{hero}.SCC", "exit 12 status 05")


def capture(s, hero, chapter):
    table = (s.run / "TBL/SCEENTRY.TBL").read_bytes()
    filename = table[49 * chapter + 39:49 * chapter + 48].decode("ascii")
    s.seed([(2, chapter)], hero)
    inputs = boot() + load() + depart() + advance(16600, 62000, 320) + clicks(QUICK, 63500)
    s.play(f"chapter-{chapter}", inputs, (25000, 67600), f"rb src/{filename}",
           "wb+ data/USER11.DAT", "wb+ data/USER12.DAT")


def next_turn(end=59000, start=17800, step=295):
    return clicks(TURN, 15700) + advance(start, end, step)


def interlude(s, chapter):
    capture(s, 0, chapter)
    if chapter == 9:
        s.resume("va", defeated(39), next_turn(145000), (28000, 64000, 145000),
                 "exit 12 status 06", "frame 145000 module 11", flag=11)
    else:
        # The map redraw finishes after the field menu has already closed.
        overview = clicks(FIELD + [(466, 110)], 15800)
        overview += clicks([(592, 19), (592, 19), (566, 20), (310, 143), (322, 168, 2)], 19100, 1190)
        s.resume("overview", [], overview, (18600, 21800, 26500))
        s.resume("vb", defeated(38, *range(57, 68)), next_turn(122000), (29000, 68000, 122000),
                 "exit 12 status 07", "frame 122000 module 11")


def ending(s, hero):
    capture(s, hero, (25, 31, 37, 43, 49, 55, 61, 97)[hero])
    # Approach the last objective, then save again after the boss appears.
    arrivals = {
        0: position(4, 20, 66) + defeated(39, *range(44, 65)),
        2: position(2, 22, 2) + defeated(*range(39, 47), 55, 56, 57),
        3: position(3, 17, 56) + defeated(*range(39, 47), *range(48, 54)),
    }
    if hero in arrivals:
        s.resume(f"approach-{hero}", arrivals[hero], next_turn() + clicks(QUICK, 61400),
                 (25200, 66000), "wb+ data/USER12.DAT")
    if hero == 5:
        # Bring the neutral character within speaking range. GS049 sets the
        # transformation flag itself after this conversation.
        inputs = clicks([(269, 253), (290, 352), (297, 255)], 15800)
        inputs += advance(19200, 37000, 305) + clicks(QUICK, 38800)
        s.resume("approach-5", position(0, 18, 30, 38), inputs, (19300, 28200, 43000),
                 "rb tbl/NPC.TBL", "wb+ data/USER12.DAT")
        assert (s.data / "USER12.DAT").read_bytes()[0x402] & 0x40
    if hero == 0:
        for stage, boss, stop, save, end in (("a", 40, 65000, 66400, 72000),
                                              ("b", 38, 137000, 138000, 143000)):
            s.resume("boss-" + stage, defeated(boss), next_turn(stop, 17900) + clicks(QUICK, save),
                     (34000, end), "wb+ data/USER12.DAT")
    objectives = ((38,), (49,), (38,), (38,), (42, 43, 44, 47, 48, 49, 50, 51, 55, 56, 61, 62),
                  (39,), range(38, 55), range(38, 62))
    inputs = next_turn()
    if hero == 0:
        inputs = next_turn(800000, 17900, 325)
    elif hero in (2, 3):
        inputs = next_turn(95000, 17900)
    elif hero in (4, 7):
        inputs = next_turn(76500, 17800, 300)
    stop = inputs[-1][0] + 500
    scene = (26000, 47000, 47000, 65000, 26000, 26000, 30000, 40000)[hero]
    s.resume(f"end-{hero}", defeated(*objectives[hero]), inputs, (scene, stop),
             f"exit 12 status {hero + 8:02x}", f"frame {scene} module {16 + hero} ",
             f"frame {stop} module 9 ")
    if hero == 0:
        # The completed campaign unlocks the eighth title entry across boots.
        assert word((s.run / "GAME.ENV").read_bytes(), 22) == 1
        prologue(s)


def prologue(s):
    keys = clicks([(320, 180), (322, 285), (492, 122)], 12000, 750)
    s.play("unlocked", keys + advance(16700, 86000), (13200, 18000, 87000),
           "rb src/GSOP7.SCC", "exit 12 status 05", "frame 87000 module 11", reset=False)


def forest():
    return boot() + load() + depart() + advance(17300, 26300)


def battle(s, name, points):
    inputs = forest() + clicks(points, 27000)
    s.play(name, inputs, (26700 + len(points) * 850,), "rb src/GS030.SCC")


def skirmish(s, name):
    s.play("quick-" + name, forest() + clicks(QUICK, 27000), (33500,), "wb+ data/USER12.DAT")
    if name == "herbs":
        changes = position(1, 29, 7) + position(1, 27, 4, 1) + position(1, 30, 2, 2)
        inputs = turns(15700, 4, 6500) + advance(42300, 58000)
        s.resume(name, changes, inputs, (32400, 58000), "exit 12 status 02")
        data = (s.data / "SAVEUSER.TMP").read_bytes()
        assert word(data, 2) == 34 and word(data, 0xA6) == 2000
    else:
        changes = [unit(38, 27, 26), unit(38, 29, 5), unit(38, 45, 1)]
        attack = [(442, 91), (390, 111), (382, 155), (424, 88)]
        inputs = clicks(attack, 15800) + clicks(QUICK, 30200)
        s.resume(name, changes, inputs, (20800, 34900), "wb+ data/USER12.DAT")
        data = (s.data / "USER11.DAT").read_bytes()
        assert all(word(data, off) == value for off, value in defeated(38))


def camp(s, name, points, changes=(), hero=None):
    s.seed(changes, hero)
    s.play(name, boot() + load() + clicks(points), (13800 + 850 * len(points),), "exit 9 status 02")


def purchase(s, kind, gold, cost, points, field, before, after):
    s.seed([(0xA6, gold)])
    name = f"{kind}-{gold}"
    route = points + CANCEL * 5 + SAVE
    s.play(name, boot() + load() + clicks(route), (13800 + 850 * len(points), 13800 + 850 * len(route)),
           "wb+ DATA/USER02.DAT")
    saved = (s.data / "USER02.DAT").read_bytes()
    assert word(saved, 0xA6) == (gold - cost if gold >= cost else gold), name
    assert word(saved, field) == (after if gold >= cost else before), name
    if kind == "train" and gold == cost:
        tmp = s.data / "SAVEUSER.TMP"
        tmp.unlink()
        s.play("reload", boot() + load(2), (13800,), "frame 13800 module 11")
        assert tmp.read_bytes() == saved


def mission(s, chapter, hero):
    # The additional two words of each campaign record list commissions.
    # Assign the opening party a job at chapter one, which is also the
    # scenario index the original defeat handler restores for this party.
    if 62 <= chapter < 92:
        s.seed([(2, 1), (12, chapter)], 0)
        start = clicks([(60, 154), (213, 147), (377, 151)])
    else:
        s.seed([(2, chapter)], hero)
        start = depart()
    table = (s.run / "TBL/SCEENTRY.TBL").read_bytes()
    script = table[49 * chapter + 39:49 * chapter + 48].decode("ascii")
    inputs = boot() + load() + start + advance(16600, 53500, 305)
    inputs += clicks(TURN, 55200) + advance(57400, 73200, 350)
    trace = s.play(f"mission-{chapter}", inputs, (73500,), f"rb src/{script}")
    if chapter == 64:
        # The name starts with two Shift-JIS glyphs missing from the Big5 font.
        assert "XMS move 1:10e6ae length 30 status a4" in trace
    if chapter == 74:
        assert "exit 12 status 03" in trace and "frame 73500 module 11" in trace


def monster(s, name, actions, gold):
    path = s.data / "USER01.DAT"
    data = bytearray(path.read_bytes())
    # Use a complete slime record from the game's monster table.
    offset = 254 + 175 * 29
    data[offset:offset + 175] = (s.run / "TBL/CHR01.TBL").read_bytes()[:175]
    edit(data, [(0xA6, gold)])
    path.write_bytes(data)
    camp(s, name, [(60, 74), (163, 76)] + actions)


def encounter(s, name, changes, actions, times, markers):
    inputs = actions if len(actions[0]) == 5 else clicks(actions, 15800) + advance(38000, 51000)
    trace = s.resume(name, changes, inputs, times, *markers)
    if "rb pat/BG.PAT" in markers:
        assert re.search(r"PCM [1-9]\d* peak [1-9]", trace), name


def tactics(s):
    s.play("tactics", forest() + clicks(QUICK, 27000), (33500,), "wb+ data/USER12.DAT")
    snapshot = {p: p.read_bytes() for p in (s.data / "USER11.DAT", s.data / "USER12.DAT",
                                           s.data / "SAVEUSER.TMP")}
    for args in encounters(s.run):
        for path, data in snapshot.items():
            path.write_bytes(data)
        encounter(s, *args)


def encounters(run):
    full = FIELD + [(466, 172), (302, 181), (320, 260)]
    attack = [(442, 91), (390, 111), (382, 155), (424, 88)]
    for hp in (1, 80):
        yield (f"duel-{hp}", position(0, 26, 5, 38) + [unit(38, 45, hp)], full + attack,
               (26000, 32000), ("rb pat/BG.PAT",))
    # The fighter gains 31 EXP for this attack. Level 2 starts at 50.
    for exp in (18, 19, 20):
        changes = position(0, 26, 5, 38) + [unit(38, 45, 1), unit(0, 35, exp)]
        inputs = clicks(attack, 15800) + advance(21700, 29700)
        yield f"combat-exp-{exp}", changes, inputs, (19900, 21100), ()
    for spell, profession in ((391, 38), (393, 38), (413, 20)):
        changes = position(0, 26, 4, 38) + [
            unit(2, 99, spell), unit(2, 111, 8), unit(2, 21, profession),
            unit(2, 33, 14), unit(2, 47, 220), unit(2, 49, 220),
        ]
        inputs = clicks(full + UNIT + [(380, 101), (412, 56), (424, 72)], 15800)
        yield (f"summon-{spell}", changes, inputs + advance(38500, 56500),
               (26600, 29300, 33200), ("rb pat/BG.PAT", "rb btl/FSPELL"))
    for spell in (350, 359, 368, 395):
        changes = position(0, 26, 4, 38)
        if spell != 395:
            # A mage can use the three elemental schools. A priest can cast Flash.
            changes += [unit(2, 21, 9), unit(2, 37, 43), unit(2, 99, spell), unit(2, 111, 20)]
        yield (f"cast-{spell}", changes, full + UNIT + [(380, 101), (412, 56), (424, 72)],
               (25600, 28000, 31500), ("rb pat/BG.PAT",))
    injured = [unit(2, 45, 20)]
    yield "heal", injured, UNIT + [(380, 101), (412, 76), (430, 56)], (21800,), ("rb MDP/PCM",)
    yield ("herb", injured, UNIT + [(380, 160), (380, 183), (340, 127), (430, 56)],
           (22200,), ("rb MDP/PCM09.PC8",))
    yield "pan", [], UNIT + [(380, 101), (412, 56), (326, 394), (334, 194), (330, 6),
                              (434, 57)], (22900,), ()
    yield ("medicines", [(0xBBD8 + i * 2, 1) for i in range(2, 26)],
           UNIT + [(380, 160), (380, 183), (222, 289), (222, 289), (222, 175), (222, 130)],
           (24600,), ())
    yield ("antidote", [unit(2, 51, 1)], UNIT + [(380, 160), (380, 183), (340, 148), (426, 56)],
           (22400,), ("rb MDP/PCM09.PC8",))
    yield ("courage", [(0xBBD8 + 18 * 2, 1)], UNIT + [(380, 160), (380, 183), (340, 186), (426, 56)],
           (22400,), ("rb MDP/PCM09.PC8",))
    yield "skills", [], UNIT + [(380, 180), (456, 354), (459, 365)], (21300,), ()
    yield "walk", [], UNIT + [(380, 61), (410, 52), (412, 72)], (21800,), ()
    gear = UNIT + [(380, 160)]
    yield "remove-armour", [], gear + [(380, 203), (298, 185), (427, 206)], (21600,), ()
    yield ("robe", [(0xBBD8 + 2 * 240, 2)],
           gear + [(380, 203), (240, 185), (421, 206), (240, 185), (253, 173)], (23900,), ())
    yield "no-helm", [], gear + [(380, 203), (238, 205)], (20200,), ()
    yield ("equip-flash", [(0xBBD8 + 2 * 395, 2)],
           gear + [(380, 223), (440, 310), (235, 103), (511, 143), (500, 205)], (22500,), ())
    yield "inspect", [], [(442, 91), (390, 210), (424, 88), (425, 352)], (20000,), ()

    # Headquarters scans reserve slots 29..37. Free the landing tile on
    # the second attempt and verify the change in the resulting map.
    hq = [(417, 35), (426, 68)]
    yield "no-reserve", [], hq + [(178, 112)], (17700, 19400), ()
    slime = (run / "TBL/CHR01.TBL").read_bytes()[:175]
    reserve = [unit(29, off, word(slime, off)) for off in range(0, 174, 2)]
    reserve += [unit(29, 157, 2), unit(29, 41, 0)]
    for name, space in (("occupied", []), ("deploy", position(0, 23, 4, 2))):
        yield name, reserve + space, hq + [(228, 126), (441, 262)], (18800, 20600), ()

    # The wolf in slot 40 has a negotiation rating. Compare both answers
    # to its request for a black crystal and the other two commands.
    wolf = position(0, 25, 5, 40) + [unit(40, 45, 1), unit(40, 49, 1)]
    for name, y, reply, changes in (
        ("ignore", 134, 226, []), ("empty", 134, 205, []), ("offer", 134, 205, [(0xBBD8 + 55 * 2, 1)]),
        ("threat", 154, 201, []), ("persuade", 174, 201, []),
        ("veteran", 154, 201, [unit(0, 33, 16), unit(0, 63, 70)]),
    ):
        inputs = clicks([(442, 91), (390, 169), (409, 85), (458, y)], 15800)
        inputs += click(22800, 328, reply) + advance(24300, 36000, 550)
        yield name, wolf + changes, inputs, (20100, 23800, 32100), ("rb btl/GCHR70.TBZ",)

    # GS030 village. Scroll the map down, select the leader on the village
    # tile, then choose Talk. The clinic has three different price checks.
    town = click(15800, 280, 390) + click(15990, 320, 190) + clicks([(280, 320), (295, 367)], 18100)
    village = position(0, 17, 24)
    for y, field, value, price in ((284, 51, 1, 200), (303, 45, 40, 50), (324, 49, 5, 70)):
        keys = town + clicks([(161, 158), (281, 307), (135, y), (249, 316)], 19800)
        for gold in (price - 1, price):
            yield f"clinic-{gold}", village + [unit(0, field, value), (0xA6, gold)], keys, (22900,), ()
    for y, gold in ((282, 499), (282, 500), (303, 1000)):
        goods = [(161, 139), (281, 307), (135, y), (200, 128)]
        if y == 282:
            goods.append((300, 195))
        goods += [(236, 246), (225, 306), (344, 232)]
        yield f"goods-{gold}", village + [(0xA6, gold)], town + clicks(goods, 19800), (26700,), ()
    sell = [(161, 139), (281, 307), (135, 303), (200, 128)]
    for name, quantity in (
        ("digits", [(181, 245), (202, 245), (222, 245), (242, 245), (181, 288), (202, 288),
                    (222, 288), (242, 288), (235, 306)]),
        ("maximum", [(200, 307), (181, 287), (201, 288), (222, 288), (242, 288), (201, 246),
                     (224, 246), (244, 246), (235, 305), (344, 232)]),
    ):
        yield (name, village + [(0xBBD8, 2500)], town + clicks(sell + quantity, 19800),
               (27600, 31700), ())
    yield "rumour", village, town + clicks([(161, 198), (172, 194)], 19800), (21800,), ()


def tavern(s):
    capture(s, 0, 1)
    points = [(475, 27), (386, 220), (158, 177), (297, 311), (156, 155), (260, 315),
              (156, 177), (144, 205), (260, 315)]
    s.resume("tavern", position(0, 29, 1), clicks(points, 15800), (18200, 21400, 22800, 24600))


def advanced():
    yield tavern,
    for hero, chapters in enumerate(((3, 8, 12, 14, 17, 21, 24), (30,), (), (39, 40, 41),
                                     (45, 47), (53,), (57,), (93, 94, 95))):
        for chapter in chapters:
            yield mission, chapter, hero
    for chapter in (62, 64, 69, 74, 75, 82, 85, 90):
        yield mission, chapter, 0
    for gold in (499, 500, 501):
        yield monster, f"tonic-{gold}", [(151, 166), (186, 72), (348, 145)], gold
    yield monster, "release", [(151, 186), (390, 180)], 1000
    yield monster, "rename", [(151, 206), (356, 168), (438, 85)], 1000
    yield monster, "pet-gear", [(151, 146), (162, 98)], 1000
    yield monster, "pet-stats", [(151, 126)], 1000
    stock = [(0x1AF8 + 2 * i, 3) for i in (70, 100, 200, 221, 300, 395, 396)]
    yield camp, "boots", PARTY + [(155, 148), (147, 90), (150, 162), (240, 178)], stock
    yield camp, "scroll", PRIEST + [(155, 185), (147, 110), (165, 93), (209, 201), (259, 200)], stock
    yield camp, "weapons", [(60, 114), (188, 76), (330, 88)], stock
    yield camp, "armour", [(60, 114), (188, 95), (330, 88)], stock
    yield camp, "level", PARTY + [(155, 168), (368, 227), (320, 210)], [(0x121, 95)]
    for level in (1, 30):
        yield (camp, f"trade-{level}", PARTY + [(155, 188), (173, 115), (371, 183)],
               [(0xB6, 3), unit(0, 21, 28), unit(0, 33, level)])
    smith = [unit(0, 21, 18), unit(0, 33, 25)]
    yield camp, "forge", PARTY + [(155, 228), (250, 74), (375, 252)], smith + [(0x1AF8 + 112, 2)]
    yield camp, "remove", PARTY + [(155, 148), (147, 90), (150, 110), (190, 155)], stock
    yield camp, "talents", PARTY + [(155, 128), (455, 350), (465, 367)]
    yield camp, "progress", PRIEST + [(155, 247), (190, 182), (170, 119), (190, 109)]
    yield (camp, "change-armour", PARTY + [(155, 148), (147, 90), (150, 110), (225, 205)],
           [(0x1AF8 + i * 2, 2) for i in range(220, 247)])
    yield camp, "reset-party", [(60, 194), (240, 300), (390, 151), (155, 85), (203, 278)]
    for gold in (499, 500, 501):
        actions = PRIEST + [(155, 247), (190, 203), (310, 210), (203, 214), (402, 244)]
        yield camp, f"study-{gold}", actions, [(0xA6, gold)]


def promote(s):
    s.seed([unit(0, 21, 18), unit(0, 33, 25)])
    inputs = boot() + load() + clicks(PARTY + [(155, 248)]) + click(20200, 337, 252)
    s.play("promote", inputs, (19600, 23700), "rb PLZ/GDATA24.PLZ")


def roster(s, formation):
    # Build a party longer than the nine visible rows using intact records.
    path = s.data / "USER01.DAT"
    data = bytearray(path.read_bytes())
    slot = 4
    for hero, count in ((0, 3), (1, 6), (3, 3)):
        source = (s.run / f"TBL/STORY{hero:02}.TBL").read_bytes()
        begin = 254 + slot * 175
        data[begin:begin + count * 175] = source[254:254 + count * 175]
        slot += count
    path.write_bytes(data)
    if formation == "scroll":
        camp(s, "scroll-lineup", [(60, 194)] + [(79, 236)] * 3 + [(78, 100), (79, 145), (79, 205)])
    elif formation == "reorder":
        camp(s, "reorder", [(60, 194), (98, 236), (168, 198), (252, 302), (399, 142)])
    else:
        camp(s, "scroll-roster", [(60, 54)] + [(125, 236)] * 3 +
             [(125, 80), (125, 175), (125, 222), (125, 84)])


def routes():
    for view in ("scroll", "reorder", "party"):
        yield roster, view
    yield tactics,
    yield promote,
    yield from advanced()
    for hero in range(8):
        yield ending, hero
    for chapter in (9, 15):
        yield interlude, chapter
    for hero in range(7):
        yield story, hero
    yield skirmish, "herbs"
    yield skirmish, "strike"
    for kind, cost, points, field, before, after in (
        ("buy", 100, BUY + [(350, 182), (395, 235), (387, 295), (495, 278)], 0x1AF8, 10, 11),
        ("sell", -50, SELL + [(395, 244), (394, 310), (495, 280)], 0x1AF8, 10, 9),
        ("spell", 100, SPELL + [(277, 145), (272, 208), (344, 225)], 0x1DB4, 0, 1),
        ("train", 200, PARTY + [(155, 168), (368, 227), (320, 210)], 0x121, 0, 15),
    ):
        for gold in (cost - 1, cost, cost + 1) if cost > 0 else (1000,):
            yield purchase, kind, gold, cost, points, field, before, after
    for name, points in {
        "equipment": PARTY + [(155, 148), (147, 90), (150, 110)],
        "stats": PARTY + [(155, 128), (479, 345)],
        "magic": PRIEST + [(155, 166), (462, 364)],
        "prices": PARTY + [(155, 188)],
        "priest-train": PRIEST + [(155, 208), (190, 143), (392, 227)],
        "bag": [(60, 114), (180, 114), (342, 95)],
        "monsters": [(60, 74)],
        "commission": [(60, 154)],
        "lineup": [(60, 194), (425, 104)],
        "options": [(60, 214), (170, 124), (291, 220), (286, 240), (320, 260)],
        "load": [(60, 214), (170, 84), (186, 110), (495, 200)],
        "return": [(60, 214), (170, 144), (344, 179), (314, 212)],
    }.items():
        yield camp, name, points
    for name, points in {
        "retreat": FIELD + [(466, 190), (320, 200)],
        "map": FIELD + [(466, 110)],
        "roster": FIELD + [(466, 150), (176, 125)],
        "quick-load": QUICK + [(350, 240), (495, 200)],
        "move": UNIT + [(380, 61), (434, 83)],
        "cast": UNIT + [(380, 101), (412, 56), (430, 56)],
        "focus": UNIT + [(380, 120)],
        "use": UNIT + [(380, 160), (380, 183)],
        "wear": UNIT + [(380, 160), (380, 203)],
        "assign": UNIT + [(380, 160), (380, 223)],
        "details": UNIT + [(380, 180)],
        "speak": UNIT + [(380, 200)],
    }.items():
        yield battle, name, points
    for y in (118, 138, 158):
        yield battle, f"inventory-{y}", FIELD + [(466, 130), (470, y)]


def check(exe, game, work):
    smoke.check(exe, game, work)
    lines = Path(__file__).with_name("frames.txt").read_text(encoding="ascii").splitlines()
    digests = dict(line.split() for line in lines)
    s = Session(exe, game, work, digests)
    s.play("opening", boot() + click(12000, 320, 220), (17600, 59000, 135000), "frame 135000 module 9")
    s.play("quit", boot() + click(12000, 320, 240) + click(15000, 320, 240), (),
           "EMS cleanup 31 status 83", "exit 6 status 03")
    s.play("defeat", forest() + turns(27000, 10, 18000), (59000, 207000), "exit 12 status 03")

    def run_route(args):
        route, *params = args
        route(Session(exe, game, work, digests), *params)

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(run_route, routes()))
