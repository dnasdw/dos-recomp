"""Normal-input replays branching from an isolated third slot."""

import os
from concurrent.futures import ThreadPoolExecutor

from . import saves
from .frames import CHECKPOINTS
from .smoke import TITLE, play, stage

# Hosokawa has multiple corps, officers and trade options. The original
# one-castle start cannot open several of these order dialogs.
DEVELOP = [
    (26000, 25, 377), (27400, 61, 320), (31000, 72, 130), (34000, 244, 285),
    (35400, 218, 186), (36800, 161, 128), (40500, 296, 131), (41950, 180, 80),
    (43400, 75, 94), (44850, 320, 250),
]
ALLIANCE = [
    (26000, 169, 199), (27400, 61, 248), (31000, 73, 130), (34000, 338, 204),
    (35400, 72, 158), (41000, 230, 247), (42500, 265, 189), (44000, 70, 184),
    (45500, 236, 250), (47000, 219, 184), (48500, 74, 238), (50000, 294, 133),
    (51500, 175, 79), (53000, 75, 93), (54500, 320, 250),
    *((59500 + i * 1800, 320, 230) for i in range(9)),
    (81400, 280, 265), *((83250 + i * 1850, 320, 250) for i in range(5)),
]
TURN = [(26000, 303, 21), (28100, 280, 273)]
WINTER = TURN + [(55000 + i * 8500, 367, 258) for i in range(43)] + [
    (426000 + i * 4800, 320, 290 if i % 2 == 0 else 343) for i in range(18)
]
END = [(41000, 303, 20), (44200, 279, 273), (47400, 320, 293)]


def branches(saved, battle):
    # Full and one-vacancy ownership maps take opposite branches in MAIN.
    yield "unified", saves.unification(saved, complete=True), END + [(50700, 320, 250), (302000, 320, 227)]
    yield "vacant", saves.unification(saved, complete=False), END + [
        (t, 320, 250) for t in (50600, 53800, 57000)
    ]
    # Match the same initial deployment, then issue manual orders.
    for name, commands in (
        ("unit", [(70000, 20, 55), (71800, 565, 95), (74500, 434, 286)]),
        ("forces", [(70000, 56, 56)]),
        ("move", [(70000, 565, 95), (71800, 504, 177), (82500, 115, 52), (84300, 113, 64)]),
        ("rally", [(70000, 565, 95), (71800, 565, 95), (74500, 562, 115), (78600, 500, 111)]),
        ("retreat", [(70000, 565, 95), (71800, 565, 95), (74500, 562, 137)]),
    ):
        yield name, saved, battle + commands
    yield "capture", saves.expedition(saved), battle + [
        (78000, 320, 255), (81500, 81, 54), (85000, 80, 85),
        (486000, 359, 325), *((489100 + i * 3100, 320, 271) for i in range(7)),
    ]
    for year in (1534, 1539):
        yield f"winter-{year}", saves.campaign(saved, year=year, season=3), WINTER
    for year in (1542, 1552):
        next_year = [(320, 275)] * 3 + [(237, 285), (217, 226), (280, 261)] + [(320, 275)] * 4
        january = WINTER + [(524000 + i * 4050, x, y) for i, (x, y) in enumerate(next_year)]
        before = saves.campaign(saved, year=year, season=3)
        yield f"winter-{year}", before, january
        # Play both responses to the 1543 prompt. The 1553 campaign
        # leads to a different officer selection with the same inputs.
        for answer in ((362, 280) if year == 1542 else (362,)):
            points = [(answer, 253), (320, 266), (280, 272), (320, 291), (303, 21), (280, 273)]
            later = [(t, *points[j % len(points)]) for j, t in enumerate(range(588000, 1310000, 4400))]
            yield f"spring-{year + 1}-{answer}", before, january + later
    for season in (1, 2, 3):
        yield f"season-{season}", saves.campaign(saved, season=season), TURN + [(118000, 278, 261)]
    nanbu = saves.campaign(saved, clan=2)
    yield "abdication", nanbu, [(26000, 72, 199), (27400, 157, 248)]
    yield "marriage", nanbu, [(26000, 169, 199), (27400, 93, 248)]
    yield "nanbu-transfer", nanbu, [(26000, 55, 377), (27400, 157, 320)]
    yield "nanbu-audience", nanbu, [(26000, 87, 377), (27400, 61, 320)]
    for i, label in enumerate(("rulers", "corps", "castles", "officers", "treasures", "titles")):
        yield label, saves.campaign(saved, clan=42), [
            (26000, 207, 21), (27400, 126 + 32 * i, 73), (31100, 226, 245), (32500, 244, 184),
        ]

    def hosokawa(**changes):
        return saves.campaign(saved, clan=42, ready=True, **changes)

    for points in (4, 5, 6):
        yield f"points-{points}", hosokawa(points=points), DEVELOP
    for gold in (0, 1, 199, 200, 201):
        yield f"gold-{gold}", hosokawa(gold=gold), DEVELOP
    for gold in (1, 4800):
        yield f"alliance-{gold}", hosokawa(gold=gold), ALLIANCE
    for name, x in (("recruit", 61), ("train", 93)):
        yield name, hosokawa(), [
            (26000, 55, 377), (27400, x, 320), (31000, 72, 130),
            (34000, 245, 285), (35400, 218, 186), (36800, 75, 93),
        ]
    for name, x in (("buy", 61), ("sell", 93)):
        yield name, hosokawa(), [
            (26000, 137, 199), (27400, x, 248), (31000, 77, 138), (32600, 180, 75),
            (34200, 76, 170), (35800, 232, 261), (37400, 218, 192), (39000, 76, 94),
            (40600, 316, 265), (47000, 276, 259), (49000, 320, 250), (51000, 318, 270),
        ]
    for name, x in (("cede", 125), ("invite", 157), ("diplomacy", 189)):
        yield name, hosokawa(), [(26000, 169, 199), (27400, x, 248), (31000, 73, 130)]
    yield "loyalty", hosokawa(gold=99), [
        (26000, 72, 199), (27400, 125, 248), (34000, 76, 179), (40500, 251, 244),
        (41950, 218, 185), (43400, 155, 230), (48000, 160, 226), (49400, 200, 88),
        (50800, 72, 93), (59500, 294, 129), (60900, 170, 78), (62300, 73, 95), (63700, 320, 250),
    ]
    for name, clicks in ORDERS.items():
        yield name, hosokawa(), clicks


ORDERS = {
    "appointment": [(26000, 104, 199), (27400, 61, 248), (34000, 60, 225)],
    "rename": [(26000, 104, 199), (27400, 157, 248), (34000, 60, 225)],
    "relief": [(26000, 25, 377), (27400, 157, 320), (31000, 72, 130), (34000, 245, 285),
               (35400, 218, 186), (36800, 161, 128), (40500, 296, 131), (41950, 180, 80), (43400, 75, 94)],
    "formation": [(26000, 55, 377), (27400, 125, 320), (31000, 270, 286)],
    "distribute": [(26000, 104, 199), (27400, 93, 248), (34000, 481, 313)],
    "reassign": [(26000, 104, 199), (27400, 189, 248), (31000, 42, 200),
                 (34000, 261, 247), (35400, 218, 185), (36800, 75, 93)],
    "merge": [(26000, 104, 199), (27400, 125, 248), (31000, 70, 130), (34000, 232, 259),
              (35400, 218, 190), (36800, 76, 157), (40500, 252, 282), (41950, 217, 190), (43400, 73, 94)],
    "transport": [(26000, 137, 199), (27400, 125, 248), (31000, 78, 140)],
    "levy": [(26000, 137, 199), (27400, 157, 248), (31000, 180, 180)],
    "audience": [(26000, 87, 377), (27400, 61, 320), (31000, 272, 310), (34000, 245, 250), (35400, 218, 196)],
    "meeting": [(26000, 39, 199), (27400, 93, 248), (31000, 340, 198), (34000, 182, 146), (40500, 196, 188)],
    "education": [(26000, 39, 199), (27400, 61, 248), (31000, 65, 130),
                  (34000, 246, 263), (35400, 218, 186), (36800, 69, 156),
                  (40500, 243, 267), (41950, 216, 186), (43400, 76, 185)],
    "exile": [(26000, 72, 199), (27400, 221, 248), (31000, 337, 198), (34000, 240, 264),
              (35400, 218, 185), (36800, 77, 93)],
    "plot": [(26000, 201, 199), (27400, 93, 248), (31000, 65, 130), (34000, 338, 182), (35400, 68, 156)],
    "spy": [(26000, 201, 199), (27400, 61, 248), (31000, 75, 130), (34000, 251, 263),
            (35400, 218, 185), (36800, 68, 160), (40500, 240, 260), (41950, 216, 188),
            (43400, 75, 190), (48000, 196, 257), (49400, 226, 186), (50800, 76, 186),
            (52200, 325, 223), (53600, 214, 185), (55000, 78, 214)],
}


def alternatives(saved, battle):
    # Revisit the small UI and order branches left after the main survey.
    for x in (110, 143, 175, 239):
        yield f"map-{x}", saved, [(26000, x, 20)]
    for x, y in ((72, 189), (72, 93), (39, 93), (169, 125)):
        yield f"nanbu-{x}-{y}", saves.campaign(saved, clan=2), [(26000, x, 199), (27400, y, 248)]
    for x, y in ((55, 189), (25, 125), (25, 189)):
        yield f"town-{x}-{y}", saves.campaign(saved, clan=2), [(26000, x, 377), (27400, y, 320)]
    for i, point in enumerate(((583, 319), (401, 306), (311, 345), (151, 166), (319, 223))):
        yield f"detail-{i}", saves.campaign(saved, clan=42), [
            (26000, 207, 21), (27400, 126 + i * 32, 73), (31100, 226, 245),
            (32500, 244, 184), (36900, *point),
        ]
    for y in (74, 96):
        yield f"skill-{y}", saved, battle + [(70000, 565, 95), (71800, 565, 95), (74500, 562, y)]
    yield "enemy", saved, battle + [(70000, 20, 55), (71800, 168, 177)]
    yield "field-cancel", saved, battle + [(70000, 167, 55)]
    purchase = [(26000, 137, 199), (27400, 61, 248)]
    merchant = saves.campaign(saved, clan=42, ready=True)
    yield "trade-item", merchant, purchase + [(31000, 109, 136)]
    yield "trade-refusal", merchant, purchase + [
        (34000, 152, 139), (35400, 70, 184), (40500, 231, 265), (41950, 216, 185), (43400, 75, 93),
    ]
    yield "trade-short", saves.campaign(saved, clan=42, ready=True, gold=13), purchase + [
        (31000, 77, 138), (32600, 180, 75), (34200, 76, 170), (35800, 232, 261),
        (37400, 218, 192), (39000, 76, 94), (40600, 316, 265), (47100, 281, 264), (48800, 320, 245),
    ]
    yield "harvest", saves.campaign(saved, season=2), TURN + [
        *((55000 + i * 8400, 367, 258) for i in range(18)),
        *((208000 + i * 6000, 320, 290) for i in range(8)),
    ]
    yield "daughter", saves.campaign(saved, season=3), WINTER + [
        (520000, 279, 258), (523800, 324, 246), (527600, 322, 282),
    ]


def check(exe, game, work, saved, resume, battle):
    def run_case(case):
        name, data, commands = case
        run = stage(game, work)
        save = run / "SAVEDAT.NB6"
        save.write_bytes(data)
        if name.startswith("scenario-"):
            year = int(name.split("-")[1])
            y = {1560: 255, 1571: 274}[year]
            # The game writes the later scenario over slot three itself.
            play(exe, run, TITLE + [
                (12000, 320, 234), (13500, 320, y), (18300, 380, 108), (20400, 280, 420),
                (22800, 378, 73), (135000, 271, 23), (137000, 121, 73), (139000, 311, 243),
                (141000, 270, 162), (143000, 270, 162),
            ], CHECKPOINTS[f"start-{year}"])
            data = save.read_bytes()
            assert data[saves.SLOT] == year - 1454 and data[347] == year - 1454
        trace = play(exe, run, resume + commands, CHECKPOINTS[name],
                     victory=name == "unified", stop=335000 if name == "unified" else None)
        if name == "unified":
            assert "exit 4 4c00" in trace and "exit 5 4c00" in trace and "exit 0 " in trace
        assert save.read_bytes() == data, name

    deployment = battle[len(resume):-2]
    cases = list(branches(saved, deployment))
    cases.extend(alternatives(saved, deployment))
    cases += [(f"scenario-{year}", saved, TURN) for year in (1560, 1571)]
    assert {name for name, *_ in cases} | {"start-1560", "start-1571"} == CHECKPOINTS.keys()
    # Long seasonal replays first. Each process owns a separate directory.
    cases.sort(key=lambda c: max(CHECKPOINTS[c[0]]), reverse=True)
    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 1)) as pool:
        list(pool.map(run_case, cases))
    print(f"Verified {len(cases)} campaign branches including the transition to END")
