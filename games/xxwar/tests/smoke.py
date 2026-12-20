"""Load the shipped first slot, save to an empty fifth slot and restart."""

import hashlib
import re

from common.replay import directory, replay
from ..generate import package_assets

SKIP = range(1250, 5800, 430)
NEW = [(7500, 153, 103), (9300, 135, 147)]
CONTINUE = [(7500, 152, 121), (9300, 135, 147), (11600, 153, 118)]
SAVE = [(18500, 162, 153), (19700, 193, 124), (21000, 260, 156), (21500, 293, 156)]
EXIT = [(23500, 162, 153), (24700, 193, 153), (28400, 155, 159)]


def load(slot):
    y = 91 + 16 * slot
    return CONTINUE + [(13200, 260, y), (13700, 293, y)]


def play(exe, run, clicks, frames, *, intro=False, space=None):
    actions = [] if intro else [(t, "k 0 0 1") for t in SKIP]
    if space is not None:
        actions.append((space, "k 0 0 57"))
    for t, x, y, *args in clicks:
        button, duration = args or (1, 65)
        actions.extend([(t, f"m {x} {y} {button}"), (t + duration, f"m {x} {y} 0")])
    for t in frames:
        (run / f"frame{t}.raw").unlink(missing_ok=True)
        actions.append((t, f"f 0 0 {t}"))
    trace = replay(exe, run, "".join(f"{t} {op}\n" for t, op in sorted(actions)))
    for t, expected in frames.items():
        data = (run / f"frame{t}.raw").read_bytes()
        digest = hashlib.sha256(data).hexdigest()[:12]
        assert digest == expected, (t, digest, expected)
    audio = re.search(r"OPL (\d+) PCM (\d+) peak (\d+)", trace)
    assert audio and all(int(n) > 0 for n in audio.groups()), trace[-300:]
    assert "failed" not in trace and "console" not in trace, trace[-300:]
    return trace


def check(exe, game, work):
    run = directory(work)
    package_assets(game, run)
    slot = run / "WDATA-E.DAT"
    slot.unlink(missing_ok=True)
    trace = play(exe, run, load(0) + SAVE + EXIT, {
        7300: "312fa69a95a7", 18000: "6d4c00e166d1", 21400: "5007df49c538",
        22700: "5eec9a74f8e0", 28400: "a3dfe20d282a", 31100: "24a046dc04fe",
    })
    assert "wb+ WDATA-E.DAT" in trace and "exit 0 4c03" in trace
    assert slot.stat().st_size == 10320
    assert slot.read_bytes() == (run / "WDATA-A.DAT").read_bytes()
    trace = play(exe, run, load(4) + [(18600, 107, 128)], {
        18000: "9cdd8b6276bb", 19500: "f5b29e74a88d",
    })
    assert "rb WDATA-E.DAT" in trace
