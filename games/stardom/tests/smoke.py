"""Play through the opening, title and first lines of a new game."""

import hashlib
import re
import struct

from common.replay import directory, replay

from ..generate import package_assets

TITLE = [
    (17000, 320, 180, 2),
    (21500, 302, 143), (21900, 180, 170), (22300, 400, 170), (22700, 154, 69),
    (31000, 320, 150),
]


def stage(game, work):
    run = directory(work)
    package_assets(game, run)
    (run / "INST.CFG").write_bytes(struct.pack("<3H", 1, 0x220, 5))
    return run


def play(exe, run, clicks, frames, *, opening=False, keyboard=False, exiting=False):
    events = []
    if keyboard:
        events = [(17000, "k", 0, 0, 1), (17080, "k", 0, 0, 129)]
        clicks = TITLE[1:] + clicks
    elif not opening:
        clicks = TITLE + clicks
    for action in clicks:
        if len(action) == 2:
            time, scan = action
            events.append((time, "k", 0, 0, scan))
            continue
        time, x, y, *button = action
        events.extend([
            (time - 50, "m", x, y, 0),
            (time + 10, "m", x, y, button[0] if button else 1),
            (time + 70, "m", x, y, 0),
        ])
    events.extend((t, "f", 0, 0, t) for t in frames)
    trace = replay(exe, run, "".join("%d %s %d %d %d\n" % e for e in sorted(events)), timeout=240)
    assert "load 1" in trace and "Error " not in trace, trace
    assert ("exit 4c00" in trace if exiting else "exit " not in trace), trace
    assert re.search(r"OPL [1-9]\d* PCM [1-9]\d* peak [1-9]", trace), trace
    for time, expected in frames.items():
        assert f"frame {time} module " in trace, trace
        actual = hashlib.sha256((run / f"frame{time}.raw").read_bytes()).hexdigest()
        assert actual == expected, (time, actual)
    return trace


def check(exe, game, work):
    run = stage(game, work)
    trace = play(exe, run, [(33000, 320, 289)], {
        32000: "678ecb61a4b136ad0dd635ceb76b94c39b2605ba891403726370945573fadacb",
        40000: "97bb0593cc84f9095dc4f4295daebd5720c926d6f1359b93b64e0660e6d16d55",
    }, keyboard=True)
    assert "wb+ STARSAVE.SSS" in trace and "rb STARDOM.EXE" in trace, trace
    assert (run / "STARSAVE.SSS").stat().st_size == 10780
    print("Verified opening, audio, RUN handoff, title and new game")
