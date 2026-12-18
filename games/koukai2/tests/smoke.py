"""Exercise the original launcher, music driver, intro and Chinese main menu."""

import hashlib
import re
import shutil

from common.replay import directory, replay

BOOT = [(6000, 1), (10000, 28)]  # Escape in OPEN, then Enter at MAIN's prompt.
MENU = {
    5000: "6fd0eeb289479e16e581ceb61fef927aede3b4bc102e0924f1666767d0d5443c",
    9000: "a4ee0b87577aff10cf8104ae0eada21067a06e0aa5d922a4da426dd0ba867150",
    12500: "358c3fe6e4abc0af8d740eb4e989afe07eb44628157194a2cdb945fd28703aaa",
}


def prepare(game, work):
    run = directory(work)
    copy_resources(game, run)
    return run


def copy_resources(game, run):
    extensions = {".LZW", ".MML", ".PAT", ".MES", ".DAT", ".PUT", ".TBL"}
    for path in game.iterdir():
        name = path.name.upper()
        if path.is_file() and path.suffix.upper() in extensions and name != "KOUKAI2.DAT":
            shutil.copyfile(path, run / name)


def play(exe, run, actions, frames, until, *, ending=False):
    events = [(t, "f", 0, 0, t) for t in frames]
    for t, *args in actions:
        if len(args) == 1:
            key = args[0]
            events.extend([(t, "k", 0, 0, key), (t + 80, "k", 0, 0, key + 128)])
        else:
            x, y = args
            events.extend([(t, "m", x, y, 0), (t + 50, "m", x, y, 1), (t + 170, "m", x, y, 0)])
    events.append((until, "w", 0, 0, 0))
    script = "".join(f"{t} {op} {x} {y} {value}\n" for t, op, x, y, value in sorted(events))
    trace = replay(exe, run, script, timeout=180 if ending else 90)
    modules = "01234" if ending else "0123"
    assert re.findall(r"^\d+ load (\d+)", trace, re.MULTILINE) == list(modules), trace
    assert "failed" not in trace.replace("rb KOUKAI2.DAT failed", ""), trace
    assert re.search(r"OPL [1-9]\d* PCM 0 peak [1-9]", trace), trace
    for t, digest in frames.items():
        assert f"frame {t} module " in trace, trace
        actual = hashlib.sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()
        assert actual == digest, (t, actual)
    return trace


def check(exe, game, work):
    run = prepare(game, work)
    trace = play(exe, run, BOOT + [(13000, 321, 207), (14500, 28), (16000, 28)], MENU, 20000)
    assert "exit 3 4c00" in trace and "exit 0 4c00" in trace, trace
    assert "vector 08=f000:0008" in trace, trace
    print("Verified intro, keyboard, mouse, FM playback and launcher exit")
