"""Cold start through the sound selector and the first field conversation."""

import hashlib

from common import replay
from games.orfd.generate import package_assets

KEYS = dict(u=72, d=80, l=75, r=77, z=44, x=45, e=1, s=57, a=28, w=42)
TITLE = [(1300, "z"), (3000, "z")]


def stage(game, work):
    run = replay.directory(work, "orfd-")
    package_assets(game, run)
    return run


def play(exe, run, actions, frames, **options):
    events = [(ms, "f", ms) for ms in frames]
    for ms, keys, *timing in actions:
        delay = timing[0] if timing else 200
        hold = timing[1] if len(timing) > 1 else 70
        for key in keys:
            code = KEYS[key]
            events.extend([(ms, "k", code), (ms + hold, "k", code + 128)])
            ms += delay
    script = "".join(f"{t} {op} 0 0 {v}\n" for t, op, v in sorted(events))
    trace = replay.replay(exe, run, script, **options)
    for ms, prefix in frames.items():
        assert f"frame {ms} module " in trace, (ms, trace[-300:])
        digest = hashlib.sha256((run / f"frame{ms}.raw").read_bytes()).hexdigest()
        assert digest.startswith(prefix), (ms, digest)
    return trace


def start(exe, run):
    trace = play(exe, run, TITLE + [(5500, "z"), (9900, "z" * 12, 600, 120)], {
        1100: "5449971b5fcf",
        2900: "8f39f4729c46",
        5300: "d693c4309f2f",
        12600: "405eb5979574",
        17500: "a60ff5c0169e",
    })
    assert "CD play 102656 + 7392" in trace and "CD play 62222 + 9616" in trace
    assert "frame 17500 module 2" in trace


def check(exe, game, work):
    start(exe, stage(game, work))
