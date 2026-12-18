"""Replay a new game using isolated DOS resources."""

import hashlib
import re
import shutil

from common.replay import directory, replay

MENU = [(4000, 1), (9200, 320, 220), (11200, 28), (12600, 28)]
NEW = MENU + [(14000, 2), (14500, 28), (15800, 2), (16300, 28)]


def prepare(game, work):
    run = directory(work)
    for src in game.iterdir():
        if src.suffix.upper() in {".DAT", ".16P", ".NPK", ".CIM", ".SAV"}:
            shutil.copyfile(src, run / src.name.upper())
    return run


def play(exe, run, actions, frames, *, until=0, modules="0123", ending=False, timeout=180):
    events = [(t, "f", 0, 0, t) for t in frames]
    for t, *args in actions:
        if len(args) == 1:
            key, = args
            events.extend([(t, "k", 0, 0, key), (t + 80, "k", 0, 0, key + 128)])
        else:
            x, y = args
            events.extend([(t, "m", x, y, 0), (t + 50, "m", x, y, 1), (t + 170, "m", x, y, 0)])
    if until:
        events.append((until, "w", 0, 0, 0))
    if ending:
        events.append((0, "e", 0, 0, 1))
    script = "".join(f"{t} {op} {x} {y} {arg}\n" for t, op, x, y, arg in sorted(events))
    trace = replay(exe, run, script, timeout=timeout, special=ending)
    assert re.findall(r"^\d+ load (\d+)", trace, re.MULTILINE) == list(modules), trace
    assert re.search(r"OPL [1-9]\d* PCM 0 peak [1-9]", trace), trace
    for t, digest in frames.items():
        actual = hashlib.sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()
        assert actual == digest, (t, actual)
    return trace


def check(exe, game, work):
    run = prepare(game, work)
    trace = play(exe, run, NEW + [(17800, 2), (18300, 28)], {
        3000: "b0ed9840c53e6479f4b7143e4ce4f4dc0a5fff835d0523af85440c772d4ea0c0",
        15200: "a9bffb2efbcceedcfc1be4f0bed8497d8be8732ff92253b4a6d630b57973127f",
        19300: "928febbe7d7dd881575bddaa72d257d0c38647de871d76d174ab9f23a487a3b5",
    })
    assert "rb SNDATA1B.CIM" in trace and "EMS allocate" in trace, trace
    print("Verified the intro, FM audio, scenario menu and 189 map")
