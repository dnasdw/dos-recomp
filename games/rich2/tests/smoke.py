"""Play the opening, save Taiwan, exit and load in a new process."""

import hashlib
import re
import shutil

from common.dos import dos_file
from common.replay import directory, replay

TITLE = (
    (500, 28), (1000, 28), (2000, 28),
    (8000, 101, 127), (8300, 101, 127), (8600, 101, 127),
    (13000, 28),
)
BOARD = TITLE + ((17000, 162, 155),)
SAVE = BOARD + ((28000, 251, 8), (28500, 278, 30), (29000, 265, 67))
LOAD = BOARD + ((28000, 251, 8), (28500, 278, 48), (29000, 265, 67))


def stage(game, work):
    run = directory(work)
    for path in game.iterdir():
        name = path.name.upper()
        if name in ("RUN.EXE", "256.PAT", "KATO.P", "SS.MUS") or name.endswith(
            (".PAK", ".PIX", ".PXX", ".RIX", ".VOC", ".YJA")
        ):
            shutil.copyfile(path, run / name)
    # SAVE_7..9 are the three original map templates. Never depend on
    # personal slots, even if the supplied installation contains saves.
    for i in range(1, 10):
        source = dos_file(game, f"SAVE_{max(7, i)}.DSK")
        shutil.copyfile(source, run / f"SAVE_{i}.DSK")
    return run


def play(exe, run, actions, frames, *, exiting=False):
    events = [(time, "f", 0, 0, time) for time in frames]
    for time, *args in actions:
        if len(args) == 1:
            events.append((time, "k", 0, 0, args[0]))
        else:
            x, y, *button = args
            events.extend(((time - 25, "m", x, y, 0),
                           (time, "m", x, y, button[0] if button else 1),
                           (time + 45, "m", x, y, 0)))
    trace = replay(exe, run, "".join("%d %s %d %d %d\n" % e for e in sorted(events)), timeout=240)
    assert "load 1" in trace and "failed" not in trace, trace
    assert ("exit 4c00" in trace if exiting else "exit " not in trace), trace
    assert re.search(r"OPL [1-9]\d* PCM [1-9]\d* peak [1-9]", trace), trace
    for time, expected in frames.items():
        assert f"frame {time} module " in trace, trace
        actual = hashlib.sha256((run / f"frame{time}.raw").read_bytes()).hexdigest()[:16]
        print(time, actual, flush=True)
        assert actual == expected, (time, actual, expected)
    return trace


def check(exe, game, work):
    run = stage(game, work)
    slot = run / "SAVE_1.DSK"
    initial = slot.read_bytes()
    trace = play(exe, run, SAVE + (
        (30000, 299, 8), (30500, 295, 119), (31000, 256, 117),
    ), {30000: "c50eaac3d3b90589", 31500: "dbe047f4be784048", 34000: "24a046dc04fefdb6"},
        exiting=True)
    assert "rb+ SAVE_1.DSK" in trace and "rb SAVE_7.DSK" in trace
    saved = slot.read_bytes()
    assert saved != initial and len(saved) == 5027 and saved[5:23] == initial[5:23]
    trace = play(exe, run, LOAD, {30000: "0388badf347878e6", 32000: "af3cc88abd8d6ef6"})
    assert "rb SAVE_1.DSK" in trace and slot.read_bytes() == saved
    return run
