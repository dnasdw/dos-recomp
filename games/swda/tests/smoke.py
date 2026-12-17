"""Deterministic new game from an empty SAVE directory."""

import hashlib
import re
import shutil

from common.replay import directory, replay

# Capture the title, both menu selections, opening text, courtyard and dialogue.
FRAMES = {
    9900: "36a1603646f6469943e73c2552d93f4ede9bb545fffcd86e57d01b4da1afaf59",
    12500: "8281a60c53de6cc711cec67c8efe59c0016276a385ac5117de86185584782391",
    13800: "09d75ed99cc712509665aeb8f45eaeb4570cd9c34ff6226df935d10dc21492da",
    24500: "2b2fa26233de24db08b33f07a4093fc7bd54387d1f5e8ae7b3fddfa2d2a6307e",
    26000: "0e27346c41e3e3ccca99c8ca4eb90580d659c7705cee603fb5284935e6d066cd",
    40000: "b4b69264b98fee0b91573ff505aa9bda3c7f55e4135c6c1c2c7b5d449bcb7eab",
}


def prepare(game, work, name=None):
    if name:
        run = work / name
        run.mkdir()
    else:
        run = directory(work)
    for path in game.iterdir():
        name = path.name.upper()
        if name in ("BA", "RX", "VC") and path.is_dir():
            shutil.copytree(path, run / name)
        elif path.is_file() and path.suffix.upper() in (".LSK", ".RSK", ".DSK", ".EXE", ".TXT"):
            shutil.copyfile(path, run / name)
    (run / "SAVE").mkdir()
    (run / "SETUP.SAV").write_bytes(b"522000000\r\n")
    return run


def play(exe, run, keys, frames, *, scripted=False):
    events = [(t, "f", t) for t in frames]
    for t, key, *duration in keys:
        events.extend([(t, "k", key), (t + (duration or [60])[0], "k", key + 128)])
    events = "".join(f"{t} {op} 0 0 {arg}\n" for t, op, arg in sorted(events))
    log = replay(exe, run, events, special=scripted)
    for t, digest in frames.items():
        raw = (run / f"frame{t}.raw").read_bytes()
        if digest and hashlib.sha256(raw).hexdigest() != digest:
            raise RuntimeError(f"{run.name}: unexpected frame at {t} ms")
    return log


def title():
    return [(t, 28) for t in (1500, 2400, 3400, 4500, 5700, 6800, 11000)]


def new_game():
    return title() + [(13200, 72), (14500, 28), (18000, 1)]


def check(exe, game, work, *, name=None):
    run = prepare(game, work, name)
    keys = new_game()
    keys.extend((t, 28) for t in range(28000, 50000, 650))
    log = play(exe, run, keys, {55: None, **FRAMES, 50000: None})
    if re.findall(r"^\d+ load (\d+)$", log, re.MULTILINE) != ["0", "1", "2"]:
        raise RuntimeError("Launcher did not run MEO and RPG")
    if "rb VC/SP096.VOC " not in log or not re.search(r"OPL [1-9]\d+ PCM \d{5,} peak [1-9]", log):
        raise RuntimeError("Expected music and speech during the opening")
    print(f"New game passed with {len(FRAMES)} verified frames and OPL/PCM audio")
    return run
