"""Smoke replay for the Chinese floppy release."""

from hashlib import sha256
import re
from shutil import copyfile

from common.replay import directory, replay


def stage(game, work):
    run = directory(work)
    for path in game.iterdir():
        if path.suffix.upper() in {".HNM", ".HSQ", ".SAL", ".16P", ".BIN"}:
            copyfile(path, run / path.name.upper())
    return run


def events(*actions):
    """A timestamp takes a frame, a pair presses a key, a triple clicks."""
    lines = []
    for action in actions:
        if isinstance(action, int):
            lines.append((action, f"f 0 0 {action}"))
        elif len(action) == 2:
            t, scan = action
            lines += [(t, f"k 0 0 {scan}"), (t + 80, f"k 0 0 {scan + 128}")]
        else:
            t, x, y = action
            lines += [(t - 80, f"m {x} {y} 0"), (t, f"m {x} {y} 1"), (t + 80, f"m {x} {y} 0")]
    return "".join(f"{t} {op}\n" for t, op in sorted(lines))


def frame(run, when, expected):
    pixels = (run / f"frame{when}.raw").read_bytes()
    digest = sha256(pixels).hexdigest()
    assert len(pixels) == 320 * 200 * 4 and digest == expected, (run, when, digest)


def check(exe, game, work):
    run = stage(game, work)
    # Skip the introduction, open the book, turn a page, return to the palace.
    logo = "120 p 0 0 120\n1500 p 0 0 1500\n"
    trace = replay(exe, run, logo + events(1000, (2000, 1), 4300, (4900, 50, 162), 6300,
                                    (7000, 45, 174), 8900, (9200, 274, 175), 10500))
    assert "rb LOGO.HNM" in trace and "frame 1500 module 3" in trace
    frame(run, 120, "aa624de9a23f7fc588dc3b1fa315763993db9693e8283127b7a7bab04c8ff381")
    frame(run, 1500, "7768fbe00184e9b1255b02be352679231d0c0d19fe5893d463c39626c236b59f")
    assert "rb dune386.hsq" in trace and "rb dunesdb.hsq" in trace
    assert "rb sd2.hsq" in trace and "failed" not in trace
    sound = re.search(r"OPL (\d+) PCM (\d+) peak (\d+)", trace)
    assert sound and int(sound[1]) > 1000 and int(sound[2]) > 20000 and int(sound[3]) > 0
    frame(run, 1000, "7268136ce5292c7034ffac33183e1508dc7750142ae5d119c886029e76cd057f")
    frame(run, 4300, "b43e7e14e0efa528898c7dd13432d58f6c7240b932b317852aa65ef9cfcd483c")
    frame(run, 8900, "c4ba56adf0f202a2bcd45d54ce9f377e0d05c886e8e78fa8e1bf6a81e7a49308")
    frame(run, 10500, "f49ed9b88c2b0ec619e215e54d96d033a1c03165a683ce7209803428c3699feb")
