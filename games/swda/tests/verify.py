"""Build every fixture from a new game, then follow the real save and EXEC paths."""

import hashlib
import re
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from struct import pack, pack_into

from common.dos import checked_file, word

from . import actors, commands, inventory, menus, reference, routes, rules, smoke, story
from .fixtures import FILES, RESOURCES, expect, fields, fixture, play, save_keys, script
from .frames import FRAMES


def make_seed(exe, game, out):
    run = smoke.prepare(game, out, "seed")
    checked_file(run, "MAPA.EXE", RESOURCES)
    # Replace the long opening event with the map-transfer and redraw commands.
    # All four save components are produced by the game's own save menu.
    script(run, "CHNA2.EXE", 0x278, [37, 8, 6])
    keys = smoke.new_game() + save_keys(first=True)
    smoke.play(exe, run, keys, {**FRAMES["seed"], 40000: None}, scripted=True)
    for stem, size in FILES.items():
        expect((run / f"SAVE/{stem}1").stat().st_size, size, stem)
    data = (run / "SAVE/SAVE.ZA1").read_bytes()
    expect(fields(data, 0x12, 0x11B, 0x518, 0x610), (0x200C, 50, 8, 0), "pier seed")
    return data


def map_record(data):
    entry = 512 + word(data, 512 + 8)
    record = 512 + word(data, entry + 26)
    expect(fields(data, record, record + 2, record + 6 + 18), (0x200C, 0, 0x34), "pier map")
    return record


def leave(exe, game, out, confirm):
    run = fixture(game, out, "exit" if confirm else "cancel")
    keys = [(27500, 28, 240), (29000, 72, 200), (30500, 28)]
    keys.extend((32000 + i * 450, 80) for i in range(7))
    keys.extend([(35500, 28), (37000, 75 if confirm else 77), (38500, 28)])
    log = play(exe, run, keys, until=40000)
    # MEO also restores IRQ 9 during boot. Only inspect the response to this prompt.
    after = log.partition("frame 36400 module 2 ")[2]
    restored = re.findall(r"^vector (.*)$", after, re.MULTILINE)
    vectors = ["08=f000:0008", "09=f000:0009", "61=f000:0061"]
    expect(restored, vectors if confirm else [], run.name)
    final = "module 0 0200:00f2" if confirm else "module 2 "
    expect(f"frame 40000 {final}" in after, True, "launcher exit")
    return "Restored three vectors and exited through SWDA" if confirm else "Exit cancelled in RPG"


def round_trip(exe, game, out):
    run = fixture(game, out, "reload")
    log = play(
        exe,
        run,
        save_keys()
        + [
            (43000, 28, 240),
            (44000, 72),
            (45000, 28),
            (46000, 80),
            (46500, 80),
            (47000, 28),
            (48500, 75),
            (49000, 28),
            (49500, 75),
            (50000, 28),
        ],
    )
    for stem in FILES:
        name = f"SAVE/{stem}5"
        saved = (run / name).read_bytes()
        original = (run / f"SAVE/{stem}1").read_bytes()
        if f"rb {name} " not in log.partition(f"wb+ {name} ")[2]:
            raise RuntimeError(f"Save or reload failed for {name}")
        # RPG:4DD9 adds the DOS hundredths counter to the random index.
        if stem == "SAVE.ZA":
            saved = saved[:0x590] + saved[0x592:]
            original = original[:0x590] + original[0x592:]
        if saved != original:
            raise RuntimeError(f"Unexpected changes in {name}")
    return "All four slot components preserved across save and reload except the RNG word"


def price(exe, game, out, amount):
    run = fixture(game, out, f"price-{amount}")
    path = run / "SAVE/SAVE.ZA1"
    data = bytearray(path.read_bytes())
    pack_into("<H", data, 0x11B, amount)
    pack_into("<H", data, 0x610, 2)  # Resume the first actor's event.
    path.write_bytes(data)
    # Command 15 debits on success and replaces the active event stream.
    # Flags 15 and 16 straddle a word. Only the paid branch transfers maps.
    script(run, "CHNA1.EXE", 0x34, [15, 50, 0x36, 9, 15, 1], [9, 16, 1, 37, 0x16, 6])
    log = play(exe, run, save_keys(), until=41000, scripted=True)
    expect(log.count("rb CHNA1.EXE "), 1 if amount == 49 else 2, run.name)
    saved = (run / "SAVE/SAVE.ZA5").read_bytes()
    expected = (0x200C, 49, 1, 0, 0) if amount == 49 else (0x2012, 0, 0, 0x8000, 0)
    expect(fields(saved, 0x12, 0x11B, 0x596, 0x598, 0x610), expected, run.name)
    return f"{amount} silver: balance {expected[1]}, map {expected[0]:04x}"


def field_menu(exe, game, out, name, direction, times):
    run = fixture(game, out, name)
    slot = run / "SAVE/SAVE.ZA1"
    before = slot.read_bytes()
    keys = [(27500, 28, 240), (29000, direction)]
    keys.extend((t, 28) for t in times)
    play(exe, run, keys)
    expect(slot.read_bytes(), before, name)
    return f"Pier menu checked: {name}"


# First-turn menu path and both party members' final HP. Ctrl backs out
# of the unusable herb prompt and the item list before the normal attack.
ORDERS = {
    "herb-cancel": ((77, 28, 80, 28, 28, 29, 29), (83, 82)),
    "defend": ((80, 28, 28), (61, 100)),
    "escape-failed": ((80, 28, 77), (44, 85)),
    "repair": ((75, 28, 80, 28, 77, 28), (61, 100)),
}


# Initial HP pair and the resulting silver, first HP, first XP and second HP.
DEFENCE = {
    (23, 100): (60, 1, 55, 100),
    (22, 100): (60, 0, 40, 84),
    (22, 17): (60, 0, 40, 1),
    (22, 16): (50, 0, 40, 0),
}


def encounter(exe, game, out, enabled, hp=100, *, heal=False, order=None, defence=None):
    name = "encounter" if enabled else "safe"
    if defence:
        order = "defend"
        name = f"defend-{defence[0]}-{defence[1]}"
    elif order:
        name = order
    elif heal:
        name = "healing"
    elif hp != 100:
        name = f"encounter-{hp}"
    run = fixture(game, out, name)
    # Only change current HP. Keep the same local encounter, RNG and walk.
    state = run / "SAVE/SAVE.ZA1"
    slot = bytearray(state.read_bytes())
    expect(fields(slot, 0x1E9, 0x1EB), (100, 100), name)
    if defence:
        expect(fields(slot, 0x14A, 0x1E9), (83, 100), name)
        pack_into("<H", slot, 0x14A, defence[0])
        hp = defence[1]
    pack_into("<H", slot, 0x1E9, hp)
    state.write_bytes(slot)
    path = run / "SAVE/MAPZ.ZA1"
    data = bytearray(path.read_bytes())
    pack_into("<H", data, map_record(data) + 2, int(enabled))
    path.write_bytes(data)
    keys = [(31500 + 2100 * n, 80 if n % 2 else 72, 1890) for n in range(8)]
    if order:
        sequence, (first, remaining) = ORDERS[order]
        keys.extend((t, 28) for t in range(55000, 58700, 750))
        keys.extend((58700 + i * 800, key) for i, key in enumerate(sequence))
        keys.extend((t, 28) for t in range(58700 + len(sequence) * 800, 86500, 750))
    elif heal:
        # Choose magic instead of attacking on the first turn. Confirm
        # Healing and the first party member, then fight to the map return.
        keys.extend((t, 28) for t in range(55000, 58700, 750))
        keys.append((58700, 75))
        keys.extend((60300 + i * 750, 28) for i in range(21))
    elif enabled:
        keys.extend((t, 28) for t in range(55000, 73001, 750))
    play(exe, run, keys, battle=enabled)
    result = run / "SAVE/SAVE.ZAQ"
    expect(result.exists(), enabled, run.name)
    if not enabled:
        return "Encounter switch off: same walk, no battle"
    if defence:
        expected = (*DEFENCE[defence], 0)
    else:
        if not order:
            first, remaining = (61, hp) if heal else (83, hp - 18)
        # The first member's reward changes when the second member falls.
        expected = (60, first, 70 if hp == 18 else 55, remaining, 0)
    expect(fields(result.read_bytes(), 0x11B, 0x14A, 0x156, 0x1E9, 0x610), expected, name)
    expect(state.read_bytes() == slot, True, name)
    return f"{name} ended with {expected[0]} silver and {expected[1]}/{expected[3]} HP"


def battle_fixture(game, out, name, selector):
    run = fixture(game, out, name)
    path = run / "SAVE/SAVE.ZA1"
    data = bytearray(path.read_bytes())
    pack_into("<H", data, 0x610, 2)
    path.write_bytes(data)
    path = run / "SAVE/MAPZ.ZA1"
    data = bytearray(path.read_bytes())
    pack_into("<H", data, map_record(data) + 6 + 24 + 18, 0x36)
    path.write_bytes(data)
    # The selector is a byte offset into the ORC.EXE word table.
    # Zero selects the local encounter. The first six words are not battles.
    script(run, "CHNA1.EXE", 0x34, [48, 4, selector], [9, 16, 1, 37, 0x16, 6])
    return run


def fight(exe, game, out, selector, hp):
    run = battle_fixture(game, out, f"fight-{selector}", selector)
    keys = [(t, 28) for t in range(30500, 64000, 600)]
    log = play(exe, run, keys, battle=True, scripted=True)
    result = (run / "SAVE/SAVE.ZAQ").read_bytes()
    expect(fields(result, 0x14A, 0x1E9, 0x610), (*hp, 4), run.name)
    background = 6 if selector == 30 else 2
    expect(f"rb BA/BA{background:02}.RSK " in log, True, run.name)
    return f"Battle {selector}: party HP {hp}"


def status(exe, game, out):
    run = fixture(game, out, "status")
    keys = [(27500, 28, 240), (29000, 80)] + [(t, 28) for t in range(33700, 38500, 700)]
    log = play(exe, run, keys)
    expect("rb ME01.RSK " in log, True, run.name)
    return "Pier menu opened from slot one"


def resume(exe, game, out):
    run = battle_fixture(game, out, "resume", 0)
    # Command 48 abandons the RPG stack. The next EXEC must dispatch actor
    # two, clear the pending event and persist its flag and destination.
    keys = [(t, 28) for t in range(30500, 44800, 750)]
    log = play(exe, run, keys + save_keys(24000), battle=True, scripted=True)
    expect(log.partition("return 3 434f")[2].count("rb CHNA1.EXE "), 1, run.name)
    result = (run / "SAVE/SAVE.ZAQ").read_bytes()
    saved = (run / "SAVE/SAVE.ZA5").read_bytes()
    expect(fields(result, 0x12, 0x11B, 0x14A, 0x598, 0x610), (0x200C, 60, 64, 0, 4), "FIG")
    expect(fields(saved, 0x12, 0x11B, 0x14A, 0x598, 0x610), (0x2012, 60, 64, 0x8000, 0), "RPG")
    return "Scripted battle: actor two resumed once, flag 16 set, 64 HP retained"


def report(out, results):
    page = [
        """<!doctype html><html lang="en"><meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>SWDA verification</title><style>
        body{font:16px/1.5 system-ui;max-width:1080px;margin:auto;padding:20px}
        section{display:flex;gap:16px;flex-wrap:wrap;margin-top:8px}
        img{display:block;max-width:100%}nav{display:flex;gap:12px;flex-wrap:wrap}
        </style><h1>SWDA verification</h1>
        <a href="rules.csv">DOS comparisons</a> · <a href="passed.txt">Results</a>"""
    ]
    scenes = {"opening": smoke.FRAMES, **FRAMES}
    page.append("<nav>" + "".join(f'<a href="#{name}">{name}</a>' for name in scenes) + "</nav>")
    page.extend(f"<p>{result}</p>" for result in results[1:])
    for name, frames in scenes.items():
        page.append(
            f'<h2 id="{name}">{name}</h2><a href="{name}/trace.txt">Trace</a> · '
            f'<a href="{name}/replay.txt">Replay</a>'
        )
        if (out / f"prepare-{name}").is_dir():
            page.append(
                f' · <a href="prepare-{name}/trace.txt">Checkpoint trace</a>'
                f' · <a href="{name}/SAVE/">Test saves</a>'
            )
        page.append("<section>")
        for t in frames:
            stem = f"{name}/frame{t}"
            pixels = (out / f"{stem}.raw").read_bytes()
            header = pack("<2sIII", b"BM", 54 + len(pixels), 0, 54)
            header += pack("<IiiHH", 40, 320, -200, 1, 32) + bytes(24)
            (out / f"{stem}.bmp").write_bytes(header + pixels)
            page.append(f'<div><img src="{stem}.bmp" alt="{name}">{t} ms</div>')
        page.append("</section>")
    (out / "index.html").write_text("\n".join(page) + "</html>", encoding="utf-8")
    (out / "passed.txt").write_text("\n".join(results) + "\n", encoding="utf-8")


def check(exe, game, work):
    out = Path(tempfile.mkdtemp(prefix="verify-", dir=work))
    print(f"Evidence: {out}", flush=True)
    opening = smoke.check(exe, game, out, name="opening")
    if (opening / "frame55.raw").read_bytes() != reference.first_frame(game):
        raise RuntimeError("Native MEO board differs from DOS")
    seed = make_seed(exe, game, out)
    driver = exe.with_name("swda_rules" + exe.suffix)
    results = [hashlib.sha256(exe.read_bytes()).hexdigest(), "DOS and native MEO boards match"]
    record = map_record((out / "seed/SAVE/MAPZ.ZA1").read_bytes())
    with ThreadPoolExecutor(max_workers=6) as pool:
        jobs = [
            pool.submit(story.ending, exe, game, out),
            pool.submit(rules.check, driver, game, out, seed),
            pool.submit(round_trip, exe, game, out),
            pool.submit(resume, exe, game, out),
            pool.submit(status, exe, game, out),
            pool.submit(field_menu, exe, game, out, "herbs", 77, (30400, 32000, 33700)),
            pool.submit(field_menu, exe, game, out, "field-magic", 75, range(30400, 36500, 1400)),
            pool.submit(encounter, exe, game, out, True, heal=True),
            pool.submit(fight, exe, game, out, 12, (67, 100)),
            pool.submit(fight, exe, game, out, 14, (45, 100)),
            pool.submit(fight, exe, game, out, 30, (0, 0)),
        ]
        jobs.extend(
            pool.submit(case, exe, game, out) for case in (story.passage, story.inn, story.chamber)
        )
        jobs.extend(pool.submit(leave, exe, game, out, flag) for flag in (False, True))
        jobs.extend(pool.submit(price, exe, game, out, n) for n in (49, 50))
        jobs.extend(pool.submit(encounter, exe, game, out, flag) for flag in (False, True))
        jobs.extend(pool.submit(encounter, exe, game, out, True, hp) for hp in (18, 19))
        jobs.extend(pool.submit(encounter, exe, game, out, True, defence=pair) for pair in DEFENCE)
        jobs.extend(pool.submit(encounter, exe, game, out, True, order=name) for name in ORDERS)
        for check_case, cases in (
            (inventory.check, inventory.cases()),
            (menus.start_screen, menus.screens()),
            (menus.menu, menus.menus()),
            (menus.bag, menus.PAIRS + menus.ACTIONS),
        ):
            jobs.extend(pool.submit(check_case, exe, game, out, case) for case in cases)
        jobs.extend(
            pool.submit(commands.check, exe, game, out, case, record) for case in commands.CASES
        )
        jobs.extend(
            pool.submit(commands.relics, exe, game, out, i, record) for i in commands.RELICS
        )
        jobs.extend(pool.submit(commands.action, exe, game, out, record, key) for key in (72, 77))
        jobs.extend(pool.submit(actors.trade, exe, game, out, seed, case) for case in actors.TRADES)
        for mode in ("empty", "partial", "short", "complete"):
            jobs.append(pool.submit(menus.reload_slot, exe, game, out, mode))
        results.extend(job.result() for job in jobs)
        entries = set(routes.WALKS) | {entry for entry, *_ in actors.CASES if entry != 8}
        pending = {i: pool.submit(routes.prepare, exe, game, out, i) for i in sorted(entries)}
        states = {i: job.result() for i, job in pending.items()}
        states[8] = seed
        jobs = [
            pool.submit(routes.check, exe, game, out, states[case.entry], case)
            for case in routes.cases()
        ]
        jobs.extend(
            pool.submit(actors.check, exe, game, out, states, case) for case in actors.CASES
        )
        jobs.extend(
            pool.submit(actors.storage, exe, game, out, states, case) for case in actors.STORAGE
        )
        jobs.extend(
            pool.submit(commands.capture, exe, game, out, states, case)
            for case in commands.CAPTURES
        )
        results.extend(job.result() for job in jobs)
    results.append(f"{len(smoke.FRAMES) + sum(map(len, FRAMES.values()))} verified frames")
    report(out, results)
    print(*results, sep="\n")
    print(f"Verified in {out}")
