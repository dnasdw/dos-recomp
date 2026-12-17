"""Replay the DOS launcher, animated title and notebook menu on isolated files."""

import hashlib
import re
import shutil

from common.replay import directory, replay

MENU = [(20, 28), (27000, 28)]
TITLE = "4667a2da8eeba7b41c227073649656e38ee699b9ced7995fdedd9e8ef2c44b33"
NOTEBOOKS = "b4204dee213325191796cc7656fa661269a93e4b8f7643b6589a6a890c8e42ee"


def prepare(game, work):
    run = directory(work)
    shutil.copytree(game, run, dirs_exist_ok=True)
    return run


def play(exe, run, actions, frames, *, end=None):
    events = [(t, f"f 0 0 {t}") for t in frames]
    if end:
        events.append((end, "m 0 0 0"))
    for t, *action in actions:
        if action[0] == "key":
            events.append((t, f"k 0 0 {action[1]}"))
        elif action[0] == "mouse":
            _, x, y, button = action
            events.append((t, f"m {x} {y} {button}"))
        elif len(action) == 1:
            key = action[0]
            events.extend([(t, f"k 0 0 {key}"), (t + 60, f"k 0 0 {key + 128}")])
        else:
            x, y = action[:2]
            button = action[2] if len(action) == 3 else 1
            events.extend([
                (t - 35, f"m {x} {y} 0"),
                (t, f"m {x} {y} {button}"),
                (t + 60, f"m {x} {y} 0"),
            ])
    text = "".join(f"{t} {event}\n" for t, event in sorted(events))
    trace = replay(exe, run, text)
    assert "failed" not in trace, trace
    for t, digest in frames.items():
        assert f"frame {t} module 1 " in trace, trace
        pixels = (run / f"frame{t}.raw").read_bytes()
        actual = hashlib.sha256(pixels).hexdigest()
        assert len(pixels) == 640 * 480 * 4 and actual == digest, (t, actual)
    return trace


def check(exe, game, work):
    run = prepare(game, work)
    trace = play(exe, run, MENU, {26000: TITLE, 30000: NOTEBOOKS})
    for marker in ("vector 21=0200:01c6", "vector 10=8ac4:1b6a", "EMS allocate 4",
                   "rb font.16", "rb start.mes", "rb m01.m", "rb start1.mes", "rb selwaku.gp4"):
        assert marker in trace, trace
    audio = re.search(r"OPL (\d+) PCM 0 peak (\d+)", trace)
    assert audio and int(audio[1]) > 1000 and int(audio[2]) > 0, trace
