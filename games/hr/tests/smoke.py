"""Launch and start a new campaign without depending on existing saves."""

import hashlib
import re
import shutil

from common.replay import directory, replay


def prepare(game, work):
    run = directory(work)
    for path in game.iterdir():
        if path.is_file() and path.suffix.upper() in {
            ".PCX", ".15", ".BIN", ".GS", ".GRP", ".INF", ".MES", ".MID", ".MRG", ".PAT", ".PCM",
            ".PXS", ".PXZ", ".RGB", ".TBL", ".TXT", ".DAT", ".000", ".001", ".002", ".003", ".004",
        }:
            shutil.copyfile(path, run / path.name)
    return run


def click(t, x, y, button=1):
    return f"{t-25} m {x} {y} 0\n{t} m {x} {y} {button}\n{t+60} m {x} {y} 0\n"


def advance(t, count):
    return "".join(click(t + 500*i, 359, 223) for i in range(count))


TITLE = click(3500, 250, 200)
NEW = TITLE + click(5600, 313, 210)
LOAD = TITLE + click(5600, 313, 227)


def slot(n):
    return LOAD + click(6800, 300, 308 + 16*n)


def play(exe, run, events, frames):
    events += "".join(f"{t} f 0 0 {t}\n" for t in frames)
    lines = sorted(events.splitlines(), key=lambda s: int(s.split()[0]))
    # Each PSH invocation waits for a DOS character after drawing.
    slides = ("100 p 0 0 1\n150 K 0 0 28\n200 K 0 0 156\n"
              "300 p 0 0 2\n350 K 0 0 28\n")
    trace = replay(exe, run, slides + "\n".join(lines) + "\n")
    assert hashlib.sha256((run / "frame1.raw").read_bytes()).hexdigest().startswith("cb2b4157d0995059")
    assert hashlib.sha256((run / "frame2.raw").read_bytes()).hexdigest().startswith("fedbe96a876f47ef")
    assert "failed" not in trace, trace[-500:]
    assert re.search(r"peak [1-9]\d*\nMIDI [1-9]", trace), trace[-200:]
    for t in frames:
        assert f"frame {t} module " in trace, trace[-500:]
        data = (run / f"frame{t}.raw").read_bytes()
        assert len(data) == 640 * 480 * 4
        digest = hashlib.sha256(data).hexdigest()[:16]
        assert digest == frames[t], (run, t, digest)
        print(run.name, t, digest, flush=True)
    return trace


def check(exe, game, work):
    run = prepare(game, work)
    trace = play(exe, run, NEW, {
        3200: "414b12f900d5be72",  # Opening portrait
        5500: "ebd30694513e23fc",  # Title menu
        9300: "a97db2a9ce65e3ee",  # First conversation
    })
    assert "exit 1 4c00" in trace and "frame 9300 module 2" in trace
    assert "rb GMAP.PXS " in trace and "rb MAP" in trace
