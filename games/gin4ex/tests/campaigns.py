"""Check strategic orders, save after encounters and resume in a new process."""

import hashlib
import re
import struct
import tempfile
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path

from common.dos import dos_file, word
from common.replay import directory, replay

from ..generate import package_assets
from . import smoke
from .checkpoints import MENUS, ORDER, SIZE, disk_slot, edit, repeat


def check(exe, game, work, pack):
    evidence = directory(work, "campaigns-")
    frames = {}
    for line in Path(__file__).with_suffix(".sha256").read_text().splitlines():
        name, time, digest = line.split()
        frames.setdefault(name, {})[int(time)] = digest

    def slot(index, player=None):
        data = (pack / f"G4XUSR{index:02}.DAT").read_bytes()
        if player is None:
            return data
        # Use a present officer, including commanders deployed away from home.
        assert data[0x1D92 + player * 34 + 3] == 0
        return edit(data, player=player)

    def play(
        name,
        before,
        clicks,
        modules="5",
        *,
        boot=smoke.BOOT,
        turn=None,
        extra=(),
        event_reads=None,
        reload=False,
    ):
        expected = frames[name]
        dest = evidence / name
        dest.mkdir()
        # Even a brief visit to the save screen can create another slot.
        # Start each process with just the files its load menu should list.
        with tempfile.TemporaryDirectory(dir=work) as tmp:
            run = Path(tmp)
            package_assets(game, run)
            path = run / "g4xusr00.dat"
            if before is not None:
                path.write_bytes(before)
                boot += smoke.click(6300, 200, 100)
            events = [(t, smoke.click(t, x, y)) for t, x, y in clicks]
            events.extend((t, f"{t} f 0 0 {t}\n") for t in expected)
            script = boot + "".join(e for _, e in sorted(events))
            trace = replay(exe, run, script, timeout=600 if name.startswith("fleets-") else 360)
            for file in ("trace.txt", "replay.txt", "blocks.bin"):
                if (run / file).exists():
                    (run / file).rename(dest / file)
            loaded = re.findall(r"^\d+ load (\d+)", trace, re.MULTILINE)
            assert loaded == ["12", "10", "11", "0", "1", "2", "3", "4", *modules], (
                name,
                loaded,
            )
            assert trace.count("exit 6 4c03") == modules.count("65"), name
            if event_reads is not None:
                assert trace.count("cd EVENT.MRG ") == event_reads, name
            for t, digest in expected.items():
                assert f"frame {t} module " in trace, (name, t)
                frame = dest / f"frame{t}.raw"
                (run / frame.name).rename(frame)
                actual = hashlib.sha256(frame.read_bytes()).hexdigest()
                assert actual == digest, (name, t, actual)
            if before is None:
                return
            assert trace.count("rb g4xusr00.dat \n") >= 2, name
            saved = path.read_bytes()
            if reload:
                assert (
                    disk_slot(dos_file(run, "$TRANSIT.TMP").read_bytes()) == before
                ), name
            if turn is None:
                assert "rb+ g4xusr00.dat " not in trace and saved == before, name
            else:
                assert trace.count("rb+ g4xusr00.dat ") == 1 and saved != before, name
                assert len(saved) == SIZE and word(saved, 0x32) == turn, name
                assert saved[4:6] == before[4:6] and saved[0x3A] == before[0x3A]
                path.rename(dest / path.name)
            for index in extra:
                other = run / f"g4xusr{index:02}.dat"
                assert f"wb+ {other.name} " in trace
                data = other.read_bytes()
                assert len(data) == SIZE and data[0x3B] == index
                # The time, slot index and menu label can differ between saves.
                assert (
                    data[4:0x3B] == saved[4:0x3B]
                    and data[0x3C:0x6E] == saved[0x3C:0x6E]
                )
                assert data[0x8C:] == saved[0x8C:]
                other.rename(dest / other.name)
            return saved

    groups = [
        openings,
        starts,
        menus,
        dates,
        outcomes,
        *(partial(encounter, i) for i in (4, 9, 10, 11, 12, 13)),
        *(partial(report, i) for i in range(4)),
        *(partial(duties, i) for i in range(4)),
        *(partial(fleets, i) for i in (4, 9, 10, 11, 12, 13)),
    ]
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(lambda test: test(play, slot), groups))
    assert {p.name for p in evidence.iterdir()} == set(frames)
    print(
        f"Verified {len(frames)} campaign replays and {sum(map(len, frames.values()))} frames in {evidence}"
    )


def save(t):
    return [(t, 610, 356), (t + 1500, 495, 338), (t + 3100, 210, 92)]


def resume(play, name, saved, modules, turn=None):
    # Check the complete reconstructed save before advancing the clock.
    play("restart-" + name, saved, [], reload=True)
    actions = [(9200, 590, 378)] + repeat(10100, 93, 1250) + save(131000)
    play("follow-" + name, saved, actions, modules, turn=turn)


def report(i, play, slot):
    actions = [(9200, 590, 378)] + repeat(10100, 93, 1250) + save(128000)
    name = f"advance-{i}"
    saved = play(
        name,
        slot(i),
        actions,
        ("565", "5", "565", "5")[i],
        turn=(196, 154, 272, 195)[i],
        event_reads=(0, 1, 1, 4)[i],
    )
    if i == 1:
        assert saved[0x3F] == 43
    elif i == 2:
        assert saved[0x40] == 0xFF
    elif i == 3:
        assert word(saved, 0x44) == 205
    resume(play, name, saved, "5" if i == 1 else "565", (197, 155, 273, 196)[i])


def dates(play, slot):
    # Hold inputs constant around each event. The saved counter is relative
    # for the coup and an absolute turn for the other two events.
    for i, offset, reads in [
        (1, 0x42, (1, 1, 0)),
        (2, 0x40, (0, 1, 0)),
        (3, 0x44, (4, 0, 0)),
    ]:
        for delta, count in enumerate(reads):
            data = bytearray(slot(i))
            if i == 2:
                data[offset] = delta
            else:
                struct.pack_into("<H", data, offset, word(data, 0x32) + delta)
            actions = [(9200, 590, 378)] + repeat(10100, 37, 1250)
            play(
                f"event-{i}-{delta}",
                data,
                actions,
                "565" if i == 2 and delta == 1 else "5",
                event_reads=count,
            )


def openings(play, slot):
    for t in (120000, 260000, 480000):
        play(f"opening-{t}", None, [(t, 260, 160)], "", boot=smoke.click(900, 315, 178))


def starts(play, slot):
    # Vary the officer sort field before selecting the first row. Some
    # officers require a fleet choice and leave the roster screen active.
    def choose(t):
        return [
            (t, 222, 77),
            (t + 1450, 467, 279),
            (t + 3250, 172, 325),
            (t + 5150, 509, 370),
            (t + 8950, 430, 261),
        ]

    new = (6200, 123, 313)
    allied = (8970, 140, 54)
    play("alliance-8", None, [new, (7700, 272, 239), allied] + choose(9850))
    for side, field, modules in [
        (0, 0, ""),
        (0, 2, "5"),
        (0, 11, "5"),
        (1, 5, ""),
        (1, 6, ""),
    ]:
        actions = [new, (7700, 272, 159)]
        if side:
            actions.append(allied)
        actions += [(10100, 505, 48)] + repeat(11600, max(0, field - 5), 520, 525, 190)
        actions += [(15500, 467, 84 + min(field, 5) * 20)] + choose(17650)
        play(f"sort-{side}-{field}", None, actions, modules)

    settings = [
        new,
        (7700, 80, 316),
        (9000, 275, 138),
        (9900, 291, 186),
        (10900, 365, 267),
        (12000, 288, 215),
        (13000, 465, 268),
        (15100, 272, 99),
    ]
    play(
        "settings",
        None,
        settings + choose(17250) + [(31500, 455, 383)] + repeat(33500, 17, 2800),
        "56",
    )


def menus(play, slot):
    # Use the same map selection and confirmation clicks after each command.
    choices = {
        90: {
            "planning": [331],
            "personnel": [331],
            "staff": [307, 331],
            "bases": [331, 357, 380],
            "special": [357],
        },
        129: {
            "planning": [331, 357],
            "personnel": [281, 307, 331],
            "staff": [281, 307, 331],
            "finance": [281, 331, 357],
            "special": [307, 331, 357],
            "tax": [357],
            "system": [331, 380],
        },
    }
    coords = {name: pos for name, pos, *_ in MENUS}
    for player, commands in choices.items():
        for menu, rows in commands.items():
            for y in rows:
                clicks = [
                    (9200, *coords[menu]),
                    (10600, 486, y),
                    (12400, 393, 59),
                    (13700, 376, 190),
                    (15200, 453, 378),
                    (16600, 494, 199),
                    (18200, 530, 246),
                    (19900, 466, 375),
                ]
                extra = (5, 8) if (menu, y) == ("system", 331) else ()
                play(f"{menu}-{player}-{y}", slot(0, player), clicks, extra=extra)


def duties(i, play, slot):
    officers = (
        (18, 55, 59, 64, 75, 82, 95, 119, 123, 129),
        (53, 103),
        (1, 102, 105),
        (7,),
    )
    for player in officers[i]:
        encounter = i == 0 and player in (18, 55, 59, 64, 75, 82, 95)
        actions = [(9200, 590, 378)] + repeat(10100, 54, 1250)
        play(
            f"duty-{i}-{player}", slot(i, player), actions, "565" if encounter else "5"
        )


def fleets(i, play, slot):
    # Entries give the active officer and the sequence of strategy (5)
    # and tactical (6) programs. The same click can dismiss an AI report
    # or open an order panel when the player has command.
    orders = {
        4: [
            ("report", 1, "565"),
            ("report", 81, "56"),
            ("attack", 0, "56"),
            ("attack", 8, "56"),
            ("attack", 149, "56"),
        ],
        9: [("report", 2, "565656565"), ("attack", 155, "565")],
        10: [("report", 1, "565"), ("attack", 35, "565")],
        11: [("attack", 0, "56"), ("attack", 136, "56")],
        12: [("report", 1, "565"), ("attack", 36, "56")],
        13: [
            ("attack", 29, "56"),
            ("attack", 156, "56"),
            ("formation", 81, "56"),
            ("formation", 147, "56"),
            ("formation", 156, "56"),
        ],
    }
    for command, player, modules in orders[i]:
        if command == "report":
            actions = [ORDER[0]] + repeat(13100, 50, 2750)
        else:
            row = 230 if command == "attack" else 345
            actions = ORDER + [
                (23000, 254, row),
                (24800, 182, 201),
                (26200, 116, 201),
                (29000, 217, 324),
                (31900, 245, 373),
            ]
            actions += repeat(34000, 34, 2700, 595, 377) + [(147000, 410, 241)]
        play(f"{command}-{i}-{player}", slot(i, player), actions, modules)


def outcomes(play, slot):
    advance = [(9200, 590, 378)] + repeat(10400, 9, 1150) + repeat(21100, 12, 1150)
    for player in (55, 81):
        play(
            f"victory-{player}",
            slot(5, player),
            advance + repeat(35000, 56, 1800, 598, 377),
            "589",
        )
    for player, modules in [(1, "572"), (81, "5"), (82, "57")]:
        play(f"defeat-{player}", slot(6, player), advance, modules)


def encounter(i, play, slot):
    actions = [ORDER[0], (13000, 589, 23), (14500, 612, 249)]
    actions += repeat(17000, 52, 2400) + repeat(149000, 5, 1800, 455, 383)
    actions += save(165000) + [(170100, 290, 220), (171800, 454, 383)]
    name = f"withdraw-{i}"
    data = slot(i)
    if i == 9:
        # Scenario 10 launches three encounters. The third needs a fleet
        # order before the turn report can appear.
        play(name, data, actions, "565656")
        play(
            "extended-9",
            data,
            actions + repeat(175000, 80, 2500) + save(380000),
            "565656",
        )
        for x in (360, 430, 509, 612):
            order = [(175000, x, 249 if x == 612 else 89)]
            if x != 612:
                order += [(177000, 496, 183), (179000, 566, 249)]
            order += repeat(181000, 6, 1450, 611, 249) + [
                (194000, 589, 23),
                (196000, 612, 249),
            ]
            order += repeat(199000, 84, 2600)
            play(f"third-{x}", data, actions + order + save(426000), "565656")
            if x != 509:
                continue
            for button in (345, 410):
                follow = [(429000, button, 240)]
                if button == 345:
                    follow += [
                        (432000, 499, 89),
                        (434000, 568, 247),
                        (436000, 609, 249),
                    ]
                follow += [(441000, 589, 23), (443000, 612, 249)]
                follow += combat_turns(445000, 712000)
                follow += combat_turns(722000, 1501000)
                play(
                    f"later-{button}",
                    data,
                    actions + order + follow + save(1510000),
                    "565656",
                )
                # Stay in the encounter rather than opening the save panel.
                # The second order brings two more fleets into battle.
                modules = "5656565" if button == 345 else "56565656565"
                later = combat_turns(1515000, 2275000) + save(2280000)
                play(f"fleets-{button}", data, actions + order + follow + later, modules)
        return
    if i == 11:
        # In scenario 9 the same inputs leave the battle in progress.
        play(name, data, actions, "56")
        actions += repeat(175000, 80, 2500) + save(380000)
        name = "extended"
    saved = play(
        name, data, actions, "565", turn=word(data, 0x32), extra=() if i == 11 else (6,)
    )
    resume(
        play,
        name,
        saved,
        {4: "5", 10: "565", 11: "56", 12: "56", 13: "5"}[i],
        384 if i == 10 else None,
    )


def combat_turns(start, end):
    actions = []
    for t in range(start, end, 9600):
        actions += [
            (t, 454, 383),
            (t + 2400, 410, 241),
            (t + 4800, 612, 249),
            (t + 7200, 595, 377),
        ]
    return actions
