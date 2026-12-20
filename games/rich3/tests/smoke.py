"""Start a game on a clean copy and save Sun Xiaomei's opening turn."""

import hashlib
import re
import struct

from common.replay import directory, replay

from ..generate import package_assets

START = [(600, 135, 292), (1450, 70, 113), (1750, 450, 355)]


def play(exe, run, clicks, frames, until, *, keys=(), missing=(), right_clicks=()):
    events = [(t, "f", 0, 0, t) for t in frames]
    events.extend((t, "k", 0, 0, scan) for t, scan in keys)
    for button, points in ((1, clicks), (2, right_clicks)):
        for t, x, y in points:
            events.extend(
                [(t - 60, "m", x, y, 0), (t, "m", x, y, button), (t + 80, "m", x, y, 0)]
            )
    events.append((until, "w", 0, 0, 0))
    intro = "9400 p 0 0 94001\n9500 K 0 0 28\n"
    trace = replay(
        exe,
        run,
        intro + "".join(f"{t} {op} {x} {y} {arg}\n" for t, op, x, y, arg in sorted(events)),
        timeout=max(90, until // 5000),
    )
    failures = tuple(line for line in trace.splitlines() if "failed" in line)
    assert failures == ("rb SS16.PVS failed", "rb MARK.PVS failed", *missing), failures
    assert "RUN C:\\RICH3.EXE" in trace
    assert hashlib.sha256((run / "frame94001.raw").read_bytes()).hexdigest() == (
        "0bb486a90671dbb877c90569ccc89aac15dd6e0756213196e90e3a544bf49a49"
    )
    assert "exit 4cff" not in trace, trace
    assert re.search(r"OPL [1-9]\d* PCM \d+ peak [1-9]", trace), trace
    for t, digest in frames.items():
        assert f"frame {t} module 0 " in trace, trace
        actual = hashlib.sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()
        assert actual == digest, (t, actual)
    return trace


def check(exe, game, work):
    run = directory(work)
    package_assets(game, run)
    # Use the supplied release's FM and Sound Blaster settings even after a
    # player has changed the settings in their own copy.
    (run / "SETUP.DAT").write_bytes(struct.pack("<4H", 1, 1, 5, 0x220))
    trace = play(
        exe,
        run,
        START + [(3100, 600, 29), (4100, 486, 167), (4800, 165, 255)],
        {
            500: "740e4c9cbd24214255418d35913be45105923105f8e87513b4cb2a705dda8b98",
            1350: "b280387140934f096992414734d765013898c47bb7cb650561d02093ad1f7037",
            2600: "5fac34e39e145add1dd683b9fb7d6f1fed6d5882276076111352c7ba6e7758cb",
        },
        5900,
        # Alt and Tab down, then both releases on focus loss. The game
        # must return from IRQ1 and still accept the mouse clicks to save.
        keys=[(2670, 56), (2700, 15), (2740, 143), (2740, 184)],
    )
    assert "wb+ 1.SAV" in trace, trace
    saved = (run / "1.SAV").read_bytes()
    assert len(saved) == 21786 and struct.unpack_from("<II", saved, 0x4C) == (
        100000,
        100000,
    )
    print(
        "Verified title, player selection, starting board, Alt+Tab keys, FM audio and first save"
    )
    return run
