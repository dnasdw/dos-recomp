"""Boot through the DOS shell and start a 1534 campaign."""

import hashlib
import re

from common.replay import directory, replay

from ..generate import package_assets

TITLE = [(10500, 320, 180)]
LOAD = TITLE + [(12000, 320, 252)]
NEW = TITLE + [(12000, 320, 234), (13500, 320, 234)]
START = NEW + [(18300, 380, 82), (20400, 280, 420), (22800, 378, 73)]


def stage(game, work):
    run = directory(work)
    package_assets(game, run)
    return run


def play(exe, run, clicks, frames, *, keys=(2000,), victory=False, stop=None):
    events = [(t, "f", 0, 0, t) for t in frames]
    if stop:
        events.append((stop, "w", 0, 0, 0))
    for t in keys:
        events.extend([(t, "k", 0, 0, 28), (t + 50, "k", 0, 0, 156)])
    for t, x, y in clicks:
        events.extend([(t - 50, "m", x, y, 0), (t, "m", x, y, 1), (t + 80, "m", x, y, 0)])
    script = "".join("%d %s %d %d %d\n" % event for event in sorted(events))
    trace = replay(exe, run, script, timeout=420)
    if victory:
        expected = "0123452"
    elif stop:
        expected = "012342"
    else:
        expected = "01234" if keys else "0123"
    assert re.findall(r"^\d+ load (\d+)", trace, re.M) == list(expected), trace
    assert "failed" not in trace.replace("rb+ SAVEDAT.NB6 failed", ""), trace
    assert re.search(r"OPL [1-9]\d* PCM 0 peak [1-9]", trace), trace
    for t in frames:
        assert f"frame {t} module " in trace, trace
        digest = hashlib.sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()
        assert digest == frames[t], (run, t, digest)
    return trace


OPENING = {
    500: "f059e3cb6dd88d7dcbeb62067fbdf0b769598eb4c508fa57ebfe01ccb58b138a",
    10000: "4f0bdf71ecfe79118d9a975a5f12a6ab4e28cf0f37ec8ab1d2aa87870401a3d7",
    11300: "fddc77bc9273209ff988f0ab28dd0c4a8126a5fe8ae9835c9c94495aa901ddf8",
    17000: "2342adb4d76f93434e3b13f50154d58483a80b1ba96fc58480b17b9fcc64d098",
    19900: "2b634c420ebf23dc253efbeaaf023bc2a715ca1bb167376f2c7ce9dfdcd4f8e2",
    22000: "124ee5b4458b0b1ddbdd6ee82307887cfc9508aa83bf207b6c9f9186f03b2ab1",
    29000: "e2ee2b51f915970e4dfa5d068f864af97548cf080991f128b25d4f9bd0879ece",
}


def check(exe, game, work):
    trace = play(exe, stage(game, work), START, OPENING)
    assert "rb SNDATA.NB6" in trace and "rb TAIKI.NB6" in trace
    print("Verified opening, FM output, title menu and 1534 campaign start")
