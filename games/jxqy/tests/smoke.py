"""Launch TITLE and load an original save from the MAIN menu."""

import hashlib
import re
import shutil

from common.replay import directory, replay


def stage(game, work):
    run = directory(work, "jxqy-")
    shutil.copytree(game, run, dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.EXE", "*.BAT"))
    return run


def events(*actions):
    rows = []
    for action in actions:
        if isinstance(action, int):
            rows.append(f"{action} f 0 0 {action}")
        else:
            ms, key, *hold = action
            end = ms + (hold[0] if hold else 60)
            rows.extend([f"{ms} k 0 0 {key}", f"{end} k 0 0 {key + 128}"])
    return "\n".join(rows) + "\n"


def frame(run, ms):
    data = (run / f"frame{ms}.raw").read_bytes()
    assert len(data) == 320 * 200 * 4 and any(data), ms
    return hashlib.sha256(data).hexdigest()


INTRO = (4000, (14000, 1, 500), (21000, 28), 27000)
LOAD = (*INTRO, (28000, 80), (29000, 28), 30000, (31000, 28), 38000)


def smoke(exe, run):
    trace = replay(exe, run, events(*LOAD))
    assert "load 1" in trace and "rb save0.dat " in trace and "rb map.dat " in trace
    assert trace.count("CD play 4 ") == 1 and re.search(r"peak [1-9]", trace)
    assert frame(run, 4000) == "9010d37d2223168d39856dc3d2a77fcbcb4daf084e7d00898724fac8366d9c1c"
    assert frame(run, 27000) == "82b07215887bf05983e5554d735d50aab85047d4a294d35b5d1effb77f157a70"
    assert frame(run, 30000) == "73492a0e74a05409888b0dd54c738dd5c15bd43725d12c0b68db2f7817df0075"
    print("Loaded first slot", frame(run, 38000))


def check(exe, game, work):
    smoke(exe, stage(game, work))
