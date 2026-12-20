"""Boot, load a battle, save, leave through the menus and reload."""

import hashlib
import re
import shutil

from common.replay import directory, replay as run_game


def stage(game, work):
    run = directory(work)
    for path in game.iterdir():
        if path.suffix.upper() in (".DAT", ".CGA", ".CMD", ".BND", ".FNT"):
            shutil.copyfile(path, run / path.name.upper())
    return run


def replay(exe, run, events):
    # KH_INIT returns on release of the Go button. Let KHOPEN play all
    # the way through before sending any title or campaign inputs.
    delay = 0
    lines = []
    for line in events.splitlines():
        ms, action = line.split(" ", 1)
        lines.append(f"{int(ms) + delay} {action}\n")
        if action == "m 390 263 0":
            delay = 65133
    return run_game(exe, run, "".join(lines), timeout=240)


def key(ms, scan):
    return f"{ms} k 0 0 {scan}\n{ms + 65} k 0 0 {scan + 128}\n"


def click(ms, x, y, button=1):
    return f"{ms} m {x} {y} {button}\n{ms + 80} m {x} {y} 0\n"


def frame(ms):
    return f"{ms} f 0 0 {ms}\n"


def check_frame(run, ms, expected):
    data = (run / f"frame{ms}.raw").read_bytes()
    digest = hashlib.sha256(data).hexdigest()[:16]
    assert len(data) == 640 * 400 * 4 and digest == expected, (run, ms, digest, expected)


GO = click(1000, 390, 263)
CONTINUE = GO + key(2000, 77) + key(2200, 28)


def load(slot=1):
    return CONTINUE + click(2600, 240, 139 + 16 * (slot - 1))


SYSTEM = load() + click(7500, 360, 164) + key(8050, 1)


def check(exe, game, work):
    run = stage(game, work)
    trace = run_game(exe, run, GO + frame(2000) + frame(24000) + frame(45000) + frame(90000))
    assert "rb KHOPEN.CMD " in trace and "rb OPEN.CGA " in trace and "rb SFM.BND " in trace
    for ms, digest in ((2000, "ec319b61588dd954"), (24000, "2d5ce8f43e190cd6"),
                       (45000, "e038e26d77cca9ec"), (90000, "e8269db5ca9c9592")):
        check_frame(run, ms, digest)
    source = (run / "GAME1.DAT").read_bytes()
    # Use the supplied first-turn battle and a different destination slot.
    events = (frame(900) + GO + frame(1900) + key(2000, 77) + key(2200, 28)
              + click(2600, 240, 139) + click(7500, 360, 164) + frame(7950)
              + key(8050, 1) + frame(8400) + click(8500, 380, 170)
              + click(8900, 352, 208) + click(9400, 398, 249)
              + key(10500, 1) + click(11500, 375, 211) + click(12100, 372, 121)
              + key(13100, 77) + key(13300, 77) + key(13500, 28)
              + frame(15000) + key(17500, 28) + frame(20000))
    trace = replay(exe, run, events)
    for ms, digest in ((900, "335621b628bfe80c"), (1900, "e8269db5ca9c9592"),
                       (7950, "77a32389c528197e"), (8400, "cd6d3a5a93e523e5"),
                       (15000, "752265bc8060a9a1")):
        check_frame(run, ms, digest)
    assert "KHEND.CMD" not in trace
    assert "exit 3 status 0" in trace and "rb+ GAME6.DAT" in trace
    assert (run / "GAME6.DAT").read_bytes() == source and len(source) == 3692
    audio = re.search(r"OPL (\d+) PCM \d+ peak (\d+)", trace)
    assert audio and min(map(int, audio.groups())) > 1000
    trace = replay(exe, run, load(6) + frame(8500))
    assert trace.count("rb GAME6.DAT") == 2 and "rb STAGE01.BND" in trace
    check_frame(run, 8500, "c233a32e0cd4ced9")
    print("Setup, title, battle, save, exit and cold reload passed.")
