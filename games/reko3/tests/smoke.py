"""Replay the original shell and a new campaign in a directory without DOS binaries."""

import hashlib
import re
import shutil

from common.replay import directory, replay

MENU = "74f6d9b8cdc2b4800e58b212632dcc6e1ba43168d1e2a32b085ffe7379fb7ea2"
NEW_GAME = [(1300, 315, 188)]
OPENING = {
    1000: MENU,
    2100: "a57c57669c506fc1e480c23e07ab834089d3830d9a8672e3f4a08aa9b1171aaf",
    8000: "afa6aba298f4278206a7ce0805b59f725af8f69a7bb0efebdc1c618da643f7c3",
}


def prepare(game, work):
    run = directory(work)
    for path in game.iterdir():
        name = path.name.upper()
        if path.is_file() and (name.endswith(".R3") or name == "ZIKU.16P"):
            shutil.copyfile(path, run / name)
    return run


def play(exe, run, clicks, frames, loads="01235", until=None):
    events = [(500, "k", 0, 0, 28), (580, "k", 0, 0, 156)]
    for t, x, y, *button in clicks:
        mask = button[0] if button else 1
        events.extend([(t, "m", x, y, 0), (t + 50, "m", x, y, mask), (t + 170, "m", x, y, 0)])
    events.extend((t, "f", 0, 0, t) for t in frames)
    if until:
        events.append((until, "w", 0, 0, 0))
    script = "".join(f"{t} {op} {x} {y} {arg}\n" for t, op, x, y, arg in sorted(events))
    trace = replay(exe, run, script)
    assert re.findall(r"^\d+ load (\d+)", trace, re.MULTILINE) == list(loads), trace
    assert re.search(r"OPL [1-9]\d* PCM 0 peak [1-9]", trace), trace
    for line in trace.splitlines():
        if line.endswith("failed"):
            assert re.fullmatch(r"rb MSAVE[0-4]\.R3S failed", line), line
    for t, digest in frames.items():
        assert f"frame {t} module " in trace, trace
        actual = hashlib.sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()
        assert actual == digest, (t, actual)
    return trace


def check(exe, game, work):
    play(exe, prepare(game, work), NEW_GAME, OPENING)
    print("Verified resident drivers, keyboard, menu, mouse, prologue and FM audio")
