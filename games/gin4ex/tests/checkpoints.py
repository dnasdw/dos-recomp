"""Create loadable DOS slots and replay late events, fleet orders and both outcomes."""

import hashlib
import itertools
import re
import shutil
import struct
from pathlib import Path

from common.dos import dos_file, word
from common.replay import directory, replay, stage_binary

from ..generate import package_assets
from . import smoke

SIZE = 0x19234
# The DOS loader rearranges whole tables when copying a disk slot into the
# transit file. These are transit offsets in disk order, including the backup
# copies of the officers, systems, planets and fleets.
TABLES = (
    0,
    0x18A32,
    0x2FA,
    0x16C6,
    0xA79A,
    0xB702,
    0x46DA,
    0x1276A,
    0x1279A,
    0x1837A,
    0x1C4,
    0x2ED0,
    0x11802,
    0xE782,
    0x773A,
)


def disk_slot(transit):
    assert len(transit) >= SIZE
    bounds = sorted((*TABLES, SIZE))
    parts = {lo: transit[lo:hi] for lo, hi in itertools.pairwise(bounds)}
    return b"".join(parts[i] for i in TABLES)


def capture(exe, run, number, *, alliance=False):
    script = smoke.scenario(number)
    if alliance:
        # Select the Alliance chief of staff in the original roster.
        script = smoke.BOOT + "".join(
            smoke.click(*event)
            for event in [
                (6200, 123, 313),
                (7700, 272, 159),
                (8970, 140, 54),
                (9850, 210, 80),
                (11300, 467, 279),
                (13100, 172, 325),
                (15000, 509, 370),
                (18800, 430, 261),
            ]
        )
    trace = replay(exe, run, script + "22000 f 0 0 3\n")
    assert "frame 3 module 5 " in trace
    data = disk_slot(dos_file(run, "$TRANSIT.TMP").read_bytes())
    assert word(data, 4) == number - 1
    return data


def edit(source, *, player=None, event=None, coup=False):
    data = bytearray(source)
    if player is not None:
        assert data[0x1D92 + player * 34] == player
        data[0x3A] = player
    if event is not None:
        # Absolute story dates use the turn counter. The coup uses a countdown.
        struct.pack_into("<H", data, event, word(data, 0x32))
    if coup:
        data[0x40] = 1
    return data


def fall(source, capital):
    # Transfer only the capital system and its three planets. Leave victory
    # flags, the previous-turn tables and the launcher's exit codes untouched.
    data = bytearray(source)
    system = word(data, 0x12) + capital * 68
    assert data[system : system + 2] == bytes([capital, capital])
    data[system + 1] = 1 - capital
    planets = data[system + 6 : system + 9]
    assert len(set(planets)) == 3
    for index in planets:
        planet = word(data, 0x16) + index * 128
        assert data[planet : planet + 3] == bytes([index, capital, capital])
        data[planet + 1] = 1 - capital
    assert sum(x != y for x, y in zip(source, data)) == 4
    return data


def repeat(start, count, gap, x=454, y=383):
    return [(start + i * gap, x, y) for i in range(count)]


def check_roster(exe, run, pack, count):
    # Exercise the shipped slot order, including the four rows below the fold.
    # Stop just after EXEC, before the next turn changes the transit data.
    for i in range(count):
        name = f"G4XUSR{i:02}.DAT"
        shutil.copyfile(pack / name, run / name.lower())
    for i in range(count):
        scroll = max(0, i - 9)
        when = 6300 + 1100 * scroll
        script = smoke.BOOT
        for j in range(scroll):
            script += smoke.click(6300 + 1100 * j, 573, 279)
        script += smoke.click(when, 200, 100 + 20 * (i - scroll))
        trace = replay(exe, run, script + f"{when + 1200} w 0 0 0\n")
        name = f"G4XUSR{i:02}.DAT"
        assert trace.count(f"rb {name.lower()} \n") == 2 and "load 5\n" in trace
        transit = dos_file(run, "$TRANSIT.TMP").read_bytes()
        assert disk_slot(transit) == (pack / name).read_bytes(), name


# Each strategy probe selects a menu, then a command or sort column.
MENUS = [
    ("economy", (520, 284), (180, 378), (478, 379)),
    ("systems", (520, 307), (562, 102), (290, 79)),
    ("fleets", (520, 333), (290, 79)),
    ("officers", (520, 359), (550, 79)),
    ("personal", (520, 380)),
    ("planning", (569, 283), (498, 331)),
    ("personnel", (616, 283)),
    ("staff", (569, 310), (490, 333), (269, 75)),
    ("bases", (612, 310)),
    ("finance", (568, 332), (481, 333)),
    ("special", (618, 332)),
    ("tax", (570, 358), (490, 337), (377, 110), (355, 192)),
    ("system", (618, 358)),
]
ORDER = [
    (9400, 455, 383),
    (13000, 612, 249),
    *repeat(15000, 5, 1250, 595, 377),
    (21700, 230, 198),
]
TACTICS = [
    ("move", 205),
    ("attack", 230),
    ("standby", 252),
    ("route", 275),
    ("actions", 322),
    ("formation", 345),
    ("intel", 368),
    ("withdraw", None),
]


def check(exe, game, work, saved):
    # Keep the first twelve roster positions stable and fill the two
    # remaining slots with the rest of the battle scenarios.
    battles = (10, 7, 9, 2, 5)
    run = smoke.prepare(game, work)
    pack = directory(work, "checkpoints-")
    package_assets(game, pack)
    stage_binary(exe, pack)
    sources = {n: capture(exe, run, n) for n in sorted({1, 3, 4, 6, *battles})}
    allied = capture(exe, run, 4, alliance=True)
    slots = {}
    baselines = Path(__file__).with_suffix(".sha256").read_text(encoding="ascii")
    expected = {
        file: digest
        for digest, file in (line.split() for line in baselines.splitlines())
    }

    def slot(label, data):
        data = bytearray(data)
        # The load menu shows the name field separately from the player ID.
        data[0x6E:0x8C] = label.encode("big5").ljust(30, b"\0")
        assert len(data) == SIZE and len(slots) < 14
        (pack / f"G4XUSR{len(slots):02}.DAT").write_bytes(data)
        slots[label] = data
        return data

    evidence = run / "checks"
    evidence.mkdir()

    def play(name, data, clicks, frames, modules, *, until=None):
        # Reload each checkpoint in a new process. Keep a named copy of each
        # replay, trace and frame so a failure can be inspected independently.
        path = run / "g4xusr00.dat"
        path.write_bytes(data)
        events = [(t, smoke.click(t, x, y)) for t, x, y in clicks]
        events.extend((t, f"{t} f 0 0 {t}\n") for t in frames)
        if until:
            events.append((until, f"{until} w 0 0 0\n"))
        script = (
            smoke.BOOT
            + smoke.click(6300, 200, 100)
            + "".join(e for _, e in sorted(events))
        )
        (evidence / f"{name}.replay").write_text(script, encoding="ascii")
        trace = replay(exe, run, script)
        (evidence / f"{name}.log").write_text(trace, encoding="utf-8")
        assert path.read_bytes() == data and trace.count("rb g4xusr00.dat \n") >= 2
        loaded = [int(x) for x in re.findall(r"^\d+ load (\d+)", trace, re.MULTILINE)]
        assert loaded == [12, 10, 11, 0, 1, 2, 3, 4, *modules], (name, loaded)
        for t in frames:
            assert f"frame {t} module " in trace, (name, t)
            file = run / f"frame{t}.raw"
            dest = evidence / f"{name}-{t}.raw"
            file.replace(dest)
            actual = hashlib.sha256(dest.read_bytes()).hexdigest()
            assert actual == expected.pop(dest.name), (name, t, actual)
        print(f"Verified {name}", flush=True)
        return trace

    ordinary = slot("戰略選單", saved)
    emperor = slot("皇帝駕崩", edit(sources[3], event=0x42))
    coup = slot("救國軍事會議", edit(sources[6], player=81, coup=True))
    fortress = slot("要塞作戰", edit(sources[4], player=81, event=0x44))
    commander = slot("迪亞馬特指揮", edit(sources[1], player=82))
    empire_win = slot("帝國勝利", fall(saved, 1))
    empire_loss = slot("帝國敗北", fall(saved, 0))
    alliance_win = slot("同盟勝利", fall(allied, 0))
    alliance_loss = slot("同盟敗北", fall(allied, 1))
    advance = [(9200, 590, 378)]
    turn = advance + repeat(10100, 13, 700)
    for name, data, frames in [
        ("kaiser", emperor, [12800]),
        ("coup", coup, [18400]),
        ("fortress", fortress, [42000, 68000]),
    ]:
        tr = play(name, data, turn, frames, [5])
        assert "cd EVENT.MRG " in tr
    # Continue through the meetings and reports until the strategic map
    # returns. Keep the common confirmation clicks identical in all slots.
    for name, data, frames in [
        ("briefing", ordinary, [24500, 71600]),
        ("succession", emperor, [24500, 47500, 71600, 111500]),
        ("fortress-report", fortress, [71600, 111500]),
    ]:
        clicks = advance + [a for a in repeat(10100, 76, 1350, 595, 377) if a[0] < frames[-1]]
        trace = play(name, data, clicks, frames, [5])
        if data is not ordinary:
            assert "cd EVENT.MRG " in trace

    control = play("before", sources[3], turn, [12800], [5])
    assert "cd EVENT.MRG " not in control
    encounters = {}
    for n in battles:
        data = slot(f"劇本{n:02}會戰", edit(sources[n], player=81))
        encounters[n] = data
        tr = play(f"battle{n}", data, [(9200, 455, 383)], [9000, 15500], [5, 6])
        assert "exit 5 4c04" in tr
    for name, *coords in MENUS:
        clicks = [
            (t, x, y)
            for t, (x, y) in zip((9200, 10600, 12500, 13700), coords, strict=False)
        ]
        frames = [13900 if len(coords) == 3 else 11900]
        if name == "tax":
            frames = [13200, 14600]
        play(name, ordinary, clicks, frames, [5])
    # Select a strategy command and its submenu. The same follow-up
    # clicks select a star system on the map or a row on the active panel.
    for name, x, y, row in [
        ("fleet-costs", 570, 333, 281),
        ("fleet-plan", 570, 333, 307),
        ("formation-edit", 570, 309, 307),
        ("objectives", 570, 283, 380),
        ("settings", 615, 358, 357),
        ("fleet-number", 570, 309, 357),
        ("budget", 570, 333, 357),
        ("load-list", 615, 358, 307),
        ("security", 615, 333, 307),
        ("funds", 570, 358, 281),
        ("music", 615, 358, 281),
        ("appointment", 615, 283, 357),
    ]:
        clicks = [
            (9200, x, y), (10600, 486, row), (12400, 393, 59),
            (13700, 376, 190), (15200, 453, 378),
        ]
        play(name, ordinary, clicks, [11450, 16050], [5])
    for name, y in TACTICS:
        if name == "withdraw":
            clicks = [(9400, 455, 383), (13000, 589, 23)]
            frames = [14300]
        else:
            clicks = ORDER + [(23000, 254, y)]
            frames = [24000]
            if name == "move":
                clicks += [
                    (24400, 182, 201),
                    (25700, 116, 201),
                    (27500, 182, 201),
                    (29100, 217, 324),
                    (31000, 347, 170),
                ]
                frames += [25100, 30000, 41000, 46000]
        play(name, commander, clicks, frames, [5, 6])
    # Select the flagship from Intel and cancel a withdrawal request.
    play("flagship", commander, ORDER + [(23000, 254, 368), (26000, 230, 197)], [27500], [5, 6])
    cancel = [ORDER[0], (13000, 589, 23), (15100, 585, 23)]
    play("cancel-withdrawal", commander, cancel, [32000], [5, 6])

    # Give the first fleet a combat destination. Confirm the order, advance
    # the battle messages and acknowledge the second turn's progress report.
    combat = ORDER + [
        (23000, 254, 230), (24800, 182, 201), (26200, 116, 201),
        (29000, 217, 324), (31900, 245, 373),
    ]
    combat += repeat(34000, 34, 2700, 595, 377) + [(147000, 410, 241)]
    play("combat", commander, combat, [145000, 165000], [5, 6])

    # A commander's assignment determines whether the tactical map stays
    # active. Compare the same orders across encounters and both sides.
    for n, player, frames, modules in [
        (7, 81, [21400, 47000, 96000, 165000], [5, 6, 5]),
        (7, 1, [21000, 53000, 165000], [5, 6, 5]),
        (9, 81, [21400, 23900, 30200], [5, 6]),
        (2, 81, [23900, 47000, 165000], [5, 6]),
        (2, 82, [21000, 53000, 165000], [5, 6, 5]),
        (5, 81, [23900, 47000], [5, 6]),
    ]:
        orders = [event for event in combat if event[0] < frames[-1]]
        data = edit(encounters[n], player=player)
        play(f"orders-{n}-{player}", data, orders, frames, modules)

    end = advance + repeat(10400, 9, 1150) + repeat(21100, 12, 1150)
    for name, data, clicks, frame in [
        ("empire-loss", empire_loss, end, 30200),
        ("alliance-loss", alliance_loss, advance + repeat(10100, 18, 700), 19800),
    ]:
        tr = play(name, data, clicks, [frame], [5, 7, 2])
        assert "exit 5 4c05" in tr and "exit 7 4c01" in tr
        assert "rb $transit.tmp " in tr.split("exec g4xgover.exe")[1]
    # Both victories must reach the appropriate credits and exit the
    # launcher. A final wait keeps running after the last visible frame.
    for name, data, clicks, frames, ending in [
        (
            "alliance-win",
            alliance_win,
            repeat(45000, 68, 1600, 598, 377),
            [94500, 158000, 290000],
            "freeend.ag4",
        ),
        (
            "empire-win",
            empire_win,
            end + repeat(35000, 56, 1800, 598, 377),
            [79900, 145000, 290000],
            "empend.ag4",
        ),
    ]:
        tr = play(name, data, clicks, frames, [5, 8, 9], until=400000)
        assert (
            "exit 5 4c06" in tr
            and "rb $transit.tmp " in tr.split("exec g4xcmpl.exe")[1]
        )
        assert f"cd {ending} \n" in tr
        assert all(code in tr for code in ("exit 8 4c00", "exit 9 4c00", "exit 0 4c00"))
    assert not expected, expected
    check_roster(exe, run, pack, len(slots))
    print(f"Verified {len(slots)} loadable saves in {pack} with evidence in {evidence}")
    return pack
