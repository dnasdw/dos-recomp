"""Cold starts, camp management, tactical maps, battles and the ending."""

import re
import struct
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from . import smoke
from .smoke import boot, click, events, expect, frame, prepare, replay


def load(slot=0):
    return boot() + click(20100, 320, 215) + click(21700, 320, 195 + 20 * slot) + click(23000, 300, 282)


def depart():
    return load() + click(29400, 50, 143) + click(30500, 360, 141)


def advance(start, end):
    result = []
    for ms in range(start, end, 425):
        result += [(ms, "m", 328, 132, 1), (ms + 55, "m", 328, 132, 0)]
    return result


def clicks(start, points, interval=750):
    return [event for i, point in enumerate(points) for event in click(start + interval * i, *point)]


def seed(run, chapter, changes, king=0):
    # Derive the supplied first slot from its KING template so later play
    # cannot change the fixtures. The last 62 bytes are outside a user slot.
    data = bytearray((run / f"KING0{king}.TBL").read_bytes()[:6664])
    if king:
        struct.pack_into("<HBB", data, 0xAA, 2013, 28, 11)
    else:
        first_slot(data)
    struct.pack_into("<H", data, 2, chapter)
    for offset, value in changes:
        struct.pack_into("<H", data, offset, value)
    (run / "USER00.TBL").write_bytes(data)
    for slot in ("USER01.TBL", "USER02.TBL"):
        (run / slot).write_bytes(bytes(len(data)))


def first_slot(data):
    struct.pack_into("<HBBHHH", data, 0xAA, 2013, 28, 11, 14, 57, 40)
    struct.pack_into("<H", data, 0xB4, 4)
    struct.pack_into("<HH", data, 0xDA, 4, 1)
    struct.pack_into("<6H", data, 0x133, 23, 21, 20, 22, 24, 17)
    struct.pack_into("<4H", data, 0x147, 23, 21, 24, 20)
    assert sha256(data).hexdigest() == "4bc61c877b85404da4fba789a54068a50c8f7ed3145685244df1903624cea913"


@dataclass
class Route:
    name: str
    inputs: list
    frames: tuple
    chapter: int = 0
    changes: tuple = ()
    markers: tuple = ()
    special: bool = False
    king: int = 0
    script: str = ""


def camp():
    yield Route("story", boot() + click(20100, 330, 235) + advance(21000, 60000),
                (23000, 32000, 56000), markers=("exit 5 status 00", "frame 56000 module 9"))
    for hero in range(4):
        start = boot() + clicks(20100, [(320, 195), (320, 130 + 20 * hero), (280, 263)], 1600)
        start += advance(24500, 31000) + clicks(32700, [(300, 341), (300, 194)])
        yield Route(f"hero-{hero}", start, (40400,),
                    markers=(f"rb KING0{hero}.TBL", "wb+ SAVEUSER.TMP", "frame 40400 module 7"))

    def menu(points):
        return load() + clicks(29400, points)

    yield Route("save", menu([(55, 165), (160, 82), (286, 217), (316, 167)]),
                (34500,), markers=("wb+ USER01.TBL",))
    yield Route("exit", menu([(50, 164), (150, 122), (292, 158)]), (30600,),
                markers=("exit 7 status 01", "exit 4 status 03", "exit 0 status 03"))
    party = [(50, 44), (238, 60)]
    merchant = [(50, 44), (230, 80)]
    for name, points in (
        ("abilities", party + [(125, 95), (503, 343), (480, 364)]),
        ("training", party + [(120, 135), (300, 170), (296, 158), (230, 85), (284, 162)]),
        ("prices", party + [(120, 155)]),
        ("trade", merchant + [(120, 175), (170, 235), (320, 145), (280, 165)]),
        ("equipment", merchant + [(119, 135), (165, 81), (316, 178), (165, 81), (205, 104), (295, 181)]),
        ("research", [(50, 44), (230, 120), (120, 232), (156, 95), (178, 96), (180, 96), (336, 236), (314, 182)]),
        ("spells", [(50, 84), (166, 85)]),
        ("inventory", [(50, 104), (165, 88)]),
    ):
        yield Route(name, menu(points), (29400 + len(points) * 750,))
    wizard = [(50, 44), (230, 120)]
    for level in (9, 10):
        # Character records have a stride of 171 bytes.
        promote = wizard + [(120, 265), (166, 63), (270, 155), (305, 165)]
        yield Route(f"promotion-{level}", menu(promote), (32100, 35100),
                    changes=((0x11F + 3 * 171, level),))
    yield Route("dismiss", menu(wizard + [(120, 286), (338, 169), (321, 165)]), (34500,))
    yield Route("research-progress", menu(wizard + [(120, 232), (164, 115), (167, 81),
                                                     (250, 136), (312, 190)]), (35600,))
    yield Route("armour", menu(merchant + [(120, 135), (154, 80), (153, 101), (203, 94),
                                          (280, 141)]), (32800, 35000))
    yield Route("spell-slot", menu(party + [(120, 115), (170, 103), (215, 110),
                                          (280, 135), (253, 211)]), (33100, 35400))
    # KING03's sword master can forge material 56 into a sword.
    for gold in (11999, 12000):
        craft = menu(party + [(120, 194), (202, 62), (365, 236), (270, 164), (325, 191)])
        yield Route(f"forge-{gold}", craft, (32100, 32800, 34200, 36800),
                    changes=((0x11F, 20), (0x165E + 2 * 56, 1), (0xA6, gold)), king=3)
    yield Route("music", menu([(50, 165), (160, 103)]), (31200,))
    yield Route("commission", menu([(48, 124), (220, 212)]), (31800,), 1)
    # One fireball costs 100. At 99 the quantity stays at zero.
    for gold in (99, 100, 101):
        order = [(50, 64), (168, 83), (200, 83), (250, 94), (242, 160), (292, 192)]
        yield Route(f"fireball-{gold}", menu(order), (32300, 35000), changes=((0xA6, gold),))
    yield Route("max-order", menu([(50, 64), (168, 83), (200, 83), (205, 160), (244, 160),
                                  (292, 192)]), (35000,))


TRAINED = tuple((off, 99) for off in (0x133, 0x135, 0x137, 0x13B, 0x147, 0x149, 0x14B, 0x14D))
VETERAN = TRAINED + ((0x129, 500), (0x12B, 500))
END_TURN = [(145, 190, 2), (160, 133)]
DEPLOY = [(145, 190), (150, 203), (240, 111), (440, 245)]


def turns(start, stop):
    result = []
    for t in range(start, stop, 16000):
        result += clicks(t, END_TURN) + advance(t + 2000, t + 14200)
    return result


def battle(points=()):
    return depart() + advance(36000, 49000) + clicks(51600, points)


def battles():
    for name, y in (("map", 145), ("items", 168), ("roster", 184), ("options", 208)):
        yield Route(name, battle([(145, 190, 2), (160, y)]), (54900,), 1)
    yield Route("retreat", battle([(145, 190, 2), (160, 225), (300, 191)]), (60800,), 1,
                markers=("exit 8 status 01", "frame 60800 module 7"))
    for gold in (100, 101):
        prayer = battle([(145, 190), (150, 222), (270, 191), (350, 212)])
        yield Route(f"donate-{gold}", prayer, (54300, 60500), 1, ((0xA6, gold),))
    yield Route("resurrect", battle([(145, 190), (150, 222), (270, 174)]), (55000,), 1)
    yield Route("hold", battle(DEPLOY + [(145, 190, 2), (160, 126)]) + advance(63000, 96000),
                (61700, 91000), 1)
    move = battle(DEPLOY + [(191, 325)] * 2)
    ambush = move + clicks(60000, END_TURN)
    counter = clicks(77000, [(191, 325), (181, 245), (201, 214)]) + click(80300, 207, 365)
    yield Route("archer", ambush + counter, (63900, 68500, 84900, 91700), 1,
                markers=("rb ANIME.PAC", "rb psg02.pc8"))
    # Enter the same encounter with high attack and defence to force a kill
    # and the experience threshold during the enemy's turn.
    yield Route("level-up", ambush + advance(74000, 87000), (73000, 88000), 1,
                VETERAN)
    caster = battle(DEPLOY[:2] + [(241, 166), (440, 245), (170, 288), (170, 288)])
    for name, y in (("fire", 202), ("ice", 222)):
        attack = clicks(88800, [(172, 292), (155, 263), (206, y), (206, 320)])
        yield Route(name, caster + clicks(64000, END_TURN) + attack, (90700, 93400, 98000), 1,
                    markers=("rb FSPELL00.SPZ", "rb MSYMBOL.SPZ"))

    defeat = move + turns(60000, 202000)
    yield Route("defeat", defeat, (95000, 148000, 217000), 1,
                markers=("exit 8 status 03", "frame 217000 module 9"))
    # Advance the campaign index, retaining the complete scenario table.
    for chapter in (3, 4, 7, 8, 12, 13):
        yield Route(f"chapter-{chapter}", battle() + advance(52000, 76000), (77200,), chapter)
    ship = battle([(227, 271), (234, 285), (243, 102), (440, 245), (194, 301), (194, 301)])
    ship += turns(60000, 169000)
    # Carry the same veteran deployment into three different encounters.
    for chapter in (7, 8, 13):
        yield Route(f"veteran-{chapter}", move + turns(60000, 263000),
                    (81000, 119000, 198000, 277000), chapter, VETERAN)
    for chapter in (4, 11):
        yield Route(f"advance-{chapter}", move + turns(60000, 450000),
                    (162000, 258000, 377000, 461000), chapter, VETERAN)
    yield Route("ship", ship, (81000, 127000, 175000), 10,
                VETERAN)
    final = battle([(495, 303), (501, 318), (250, 106), (440, 245), (447, 302), (447, 302)])
    yield Route("final-map", final + clicks(60600, [(355, 201, 2), (355, 144)]),
                (54500, 68200), 14)
    yield Route("credits", battle() + advance(53000, 155000), (51000, 119000, 155000), 14,
                markers=("exit 8 status 04", "exit 11 status 00", "rb GSSRCLST.SCC",
                         "frame 155000 module 10"), special=True)


def campaigns():
    for king, story in enumerate(("300", "100", "000"), 1):
        yield Route(f"campaign-{story}", depart() + advance(36000, 88000), (84000,),
                    king=king, script=story)

    # Select the first commission in each chapter via the camp, without
    # changing the save's roster of available commissions.
    arena = load() + clicks(29400, [(48, 124), (220, 192)])
    arena += clicks(32100, [(315, 174), (304, 190), (50, 143), (350, 142)]) + advance(38600, 64200)
    for chapter, script in ((1, "405"), (5, "400")):
        yield Route(f"request-{chapter}", arena, (67000,), chapter, script=script)
    team = TRAINED + tuple((off + 171, x) for off, x in TRAINED)
    duel = arena + turns(70000, 122000)
    for name, y in (("reward", 210), ("challenge", 230)):
        result = duel + advance(134000, 157000) + click(158000, 320, y) + advance(159000, 197000)
        checks = ("exit 8 status 02", "frame 180000 module 7") if y == 210 else ("frame 180000 module 8",)
        yield Route(name, result, (157000, 180000), 7, team, checks, script="451")
    cup = arena + clicks(68500, [(194, 174), (198, 195), (241, 108), (440, 245), (258, 177), (258, 177)])
    cup += turns(75900, 188000)
    yield Route("tournament", cup, (83000, 118000, 204000), 9,
                VETERAN + ((0x11F, 32),), script="404")


def village():
    road = battle(DEPLOY + [(151, 133)] * 2) + clicks(60600, END_TURN)
    yield Route("field-abilities", road + clicks(68500, [(151, 133), (140, 218), (479, 370)]),
                (72100,), 1)
    tools = [(151, 133), (140, 196)]
    for name, y in (("sword", 155), ("armour", 175)):
        equip = tools + [(150, 231), (237, y), (280, 153), (311, 180)]
        yield Route(f"field-{name}", road + clicks(68500, equip), (71400, 74600), 1)
    medicine = tools + [(150, 210), (192, 210), (151, 133)]
    yield Route("field-cure", road + clicks(68500, medicine), (71400, 72900), 1, ((0x131, 1),))
    yield Route("strategy", road + clicks(68500, [(151, 133), (140, 173)]), (71600,), 1)
    town = road + clicks(68500, [(151, 133), (140, 116), (151, 100), (151, 100)])
    yield Route("villager", town + click(75300, 110, 120), (73900, 76200), 1)
    yield Route("treasure", town + clicks(76000, [(338, 352), (330, 227), (453, 352), (453, 352)])
                + click(82400, 453, 352), (83900,), 1)
    walk = town + clicks(76000, [(338, 352), (330, 227), (369, 171), (369, 171)])
    walk += click(82400, 369, 171) + clicks(85900, [(338, 352, 2), (340, 275)])
    walk += click(92300, 369, 171)
    yield Route("field-gear", walk + clicks(93600, [(369, 230), (360, 270), (295, 161)]),
                (93100, 96100), 1)
    places = walk + click(93600, 369, 276)
    yield Route("field-item", walk + clicks(93600, [(369, 230), (360, 250), (380, 221), (351, 196)]),
                (96100, 99400), 1)

    def visit(y, points):
        return places + click(95800, 382, y) + clicks(100100, points)

    for name, action in (
        ("buy", [(195, 168), (174, 166), (250, 166), (215, 211), (210, 278)]),
        ("sell", [(195, 186), (162, 186), (173, 278), (211, 278)]),
    ):
        yield Route(name, visit(275, action) + click(106000, 294, 273), (99500, 105400, 108300),
                    1, markers=("rb SHOP00.PLZ",))
    yield Route("tavern", visit(315, [(210, 192)]), (103300,), 1)
    for gold in (1899, 1900, 1901):
        recruit = visit(315, [(210, 215), (191, 269), (310, 296), (271, 258)])
        yield Route(f"recruit-{gold}", recruit, (103500, 108300), 1, ((0xA6, gold),))
    # Poison, then try to pay the doctor with exactly the fee and one more.
    for gold in (200, 201):
        clinic = visit(296, [(203, 190), (299, 228)])
        yield Route(f"clinic-{gold}", clinic, (99500, 105400), 1, ((0x131, 1), (0xA6, gold)))


def run_route(exe, game, work, route):
    run = prepare(game, work)
    seed(run, route.chapter, route.changes, route.king)
    if route.special:
        # No in-battle saves. Isolate the shell's ending handoff by moving
        # the final scenario's own return command ahead of the battles.
        script = run / "GSSRC214.SCC"
        data = script.read_bytes()
        assert data[-4:] == bytes.fromhex("17000400")
        script.write_bytes(data[-4:] + data[4:])
    inputs = route.inputs + [frame(t) for t in route.frames]
    trace = replay(exe, run, events(inputs), timeout=240, special=route.special)
    for marker in route.markers:
        assert marker in trace, (route.name, marker)
    if route.name == "reward":
        assert struct.unpack_from("<I", (run / "SAVEUSER.TMP").read_bytes(), 0xA6)[0] == 44960
    if route.script:
        assert f"rb GSSRC{route.script}.SCC" in trace, route.name
    elif route.chapter and route.name != "commission":
        assert f"rb GSSRC{200 + route.chapter}.SCC" in trace, route.name
    if route.name == "save":
        saved = (run / "USER01.TBL").read_bytes()
        assert len(saved) == 6664 and saved != (run / "USER00.TBL").read_bytes()
        (run / "SAVEUSER.TMP").unlink()
        trace = replay(exe, run, events(load(1) + [frame(28600)]))
        assert "frame 28600 module 7" in trace
        assert saved == (run / "SAVEUSER.TMP").read_bytes()
    return run


def check(exe, game, work):
    smoke.check(exe, game, work)
    run = prepare(game, work)
    seed(run, 0, ())
    inputs = depart() + advance(36000, 87000) + [frame(34000), frame(87000)]
    trace = replay(exe, run, events(inputs))
    assert "exit 7 status 02" in trace and "rb GSSRC200.SCC" in trace
    # Each play command precedes the DMA address. A stale address can
    # produce a few frames of noise and still pass a nonzero PCM check.
    assert trace.count("PCM 480be 523\n") == 155
    assert re.search(r"PCM 362855 peak [1-9]\d*\nMIDI [1-9]", trace), trace[-300:]
    expect(run, 34000, "8f6529608067202ca309fcafd5841f9038829e34410d8621b8578c96cf81640c")
    expect(run, 87000, "d6dc6d93fc83e998fad3cb6fe53b3654044199fb505387dd0d915106d3375f27")

    records = Path(__file__).with_name("frames.txt").read_text(encoding="ascii")
    digests = {key: digest for key, digest in (line.split() for line in records.splitlines())}

    def check_route(route):
        run = run_route(exe, game, work, route)
        for t in route.frames:
            expect(run, t, digests[f"{route.name}-{t}"])

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(check_route, [*camp(), *battles(), *campaigns(), *village()]))
