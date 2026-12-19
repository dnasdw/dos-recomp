"""Inputs for the DOS mouse callback. Menus recenter after each motion."""

from hashlib import sha256

from common.replay import directory, replay
from ..generate import package_assets


def stage(game, work, name="smoke"):
    run = directory(work, f"nana2-{name}-")
    package_assets(game, run)
    return run


def click(t, x=320, y=200, button=1, duration=120):
    return [(t - 55, "m", x, y, 0), (t, "m", x, y, button),
            (t + duration, "m", x, y, 0)]


def move(t, x=320, y=245):
    return [(t, "m", x, y, 0)]


def menu(t, steps):
    return [event for i in range(steps) for event in move(t + i * 100)]


def events(inputs, frames):
    shots = [(t, "f", 0, 0, t) for t in frames]
    return "".join("%d %s %d %d %d\n" % event for event in sorted(inputs + shots))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def title():
    return click(10500, duration=150) + click(20500, duration=150)


def load():
    return title() + move(23000) + click(23300) + click(24100) + click(24900)


def check(exe, game, work):
    run = stage(game, work)
    assert digest(run / "N2TMR.DAT") == "35f151424ef268b0e9d10db422b967d5db851fafdaeadda02a35e2061b6d0794"
    trace = replay(exe, run, events(title() + click(22500), [10000, 26000]))
    assert "vector 08=0300:0118" in trace and "vector 0f=6097:03b1" in trace
    # The driver requests 38,014 bytes from the DSP, but DMA is limited to
    # the 1,601 samples in 079.EFC. At 8 kHz these last 9,950 mixer frames.
    assert "rb D.DL1" in trace and "rb effect/079.efc" in trace
    assert " PCM 9950 peak " in trace, trace[-300:]
    assert digest(run / "frame10000.raw") == "4cf69b870507c2b7b5bc5f0b64aef828a10aa5ca32f7376f872a8df7121fae8b"
