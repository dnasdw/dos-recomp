"""Boot the original launcher and create an empty five-slot save file."""

import hashlib
import re

from common.replay import directory, replay

from ..generate import package_assets

ENTER = 28
ESC = 1
SAVE_SIZE = 25 + 5 * 24314
MENU = "515ab0bfed6d213b8ee2dccbfced69ba9c3fc709452146bd936f3dc09f41af90"


def play(exe, run, actions, frames, until, *, skip_at=10000, ending=False):
    events = [(t, "f", 0, 0, t) for t in frames]
    # Enter during the opening, then use keyboard or left mouse button.
    opening = [(skip_at, ENTER)] if skip_at is not None else []
    for t, *args in opening + actions:
        if len(args) == 1:
            key = args[0]
            events.extend([(t, "k", 0, 0, key), (t + 80, "k", 0, 0, key + 128)])
        else:
            x, y = args
            events.extend([(t, "m", x, y, 0), (t + 50, "m", x, y, 1), (t + 170, "m", x, y, 0)])
    events.append((until, "w", 0, 0, 0))
    script = "".join(f"{t} {op} {x} {y} {value}\n" for t, op, x, y, value in sorted(events))
    trace = replay(exe, run, script, timeout=180 if until > 260000 else 90)
    modules = "01234" if ending else "0123"
    assert re.findall(r"^\d+ load (\d+)", trace, re.MULTILINE) == list(modules), trace
    assert "failed" not in trace and "-> 0008" not in trace, trace
    assert "EMS allocate 4 pages for 2" in trace, trace
    assert re.search(r"OPL [1-9]\d* PCM 0 peak [1-9]", trace), trace
    for t, digest in frames.items():
        assert f"frame {t} module " in trace, trace
        actual = hashlib.sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()
        assert actual == digest, (t, actual)
    return trace


def openings(exe, game, work):
    # Compare the full scroll and a late skip against the same menu as the
    # early skip. Let the launcher switch from OPEN to MAIN on its own.
    scene = "b9e85040c0b335ff8c4c7029cee78840bb036b61639097bf919d075381e14775"
    full = {
        45000: "902e49b6002d1c797313ba44653499e57686c2e2a235d1c035f41925cf0b0a89",
        90000: scene,
        135000: "554aae2849b4e86278d685726b74e2f0ef91e217fe8ef2f612fad1d229f4d9c9",
        175000: "a1bd0f678b091e93ad0da603da91bdda4056e70d51407beea12f6e8a3ac2e0d7",
        210000: MENU,
    }
    for skip_at, frames in ((None, full), (102000, {90000: scene, 135000: MENU})):
        run = directory(work)
        package_assets(game, run)
        trace = play(exe, run, [], frames, max(frames) + 100, skip_at=skip_at)
        assert "frame 90000 module 2 " in trace
        assert f"frame {max(frames)} module 3 " in trace.partition("exit 2 4c24")[2]
    print("Verified full opening and late skip through the launcher to the main menu")


def check(exe, game, work):
    run = directory(work)
    package_assets(game, run)
    trace = play(
        exe,
        run,
        [(18000, 320, 177), (20000, ENTER)],
        {
            1000: "885349064b51878d0c4d010b8430bd4f99adf2fa85a9c304f8fd0679fa767cd3",
            5000: "6db11bce249886697a6b5e02d1470ec012e6803ab93b413e9a221e575aebdc8f",
            17000: MENU,
            21500: "b6b9b6f18979da5295f074f8ad8d8c91dda876ef9f18c04984cc4e3768574e0f",
        },
        22000,
    )
    assert "wb+ save.dat" in trace, trace
    data = (run / "save.dat").read_bytes()
    assert len(data) == SAVE_SIZE and data[:25] == bytes(25)
    print("Verified opening, FM playback, Chinese menu, keyboard, mouse and save creation")
    return run
