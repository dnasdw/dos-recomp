"""Exercise the original launcher, title and new-game sequence."""

import hashlib
import shutil

from common.replay import directory, replay


def copy_game(game, work):
    run = directory(work, "hio2-")
    shutil.copytree(game, run, dirs_exist_ok=True)
    return run


def click(ms, x, y, button=1):
    return f"{ms-40} m {x} {y} 0\n{ms} m {x} {y} {button}\n{ms+90} m {x} {y} 0\n"


def key(ms, scan):
    return f"{ms} k 0 0 {scan}\n{ms+100} k 0 0 {scan+128}\n"


def frame(ms):
    return f"{ms} f 0 0 {ms}\n"


def check(exe, game, work):
    run = copy_game(game, work)
    events = frame(14200) + click(14500, 300, 166) + key(15500, 1) + frame(17000)
    trace = replay(exe, run, events)
    assert "rb VIS.EXE " in trace and "rb MP01.HMF " in trace
    for ms, expected in (
        (14200, "09cd4685d8a60cfb3a5b602d948930c7f759c6f4d5bedf3113f7076e31e87bc2"),
        (17000, "3dddebac0490de88866146ee5e6ee4674bf16e963b5249494baaea3493048c7c"),
    ):
        assert hashlib.sha256((run / f"frame{ms}.raw").read_bytes()).hexdigest() == expected, ms
    return run
