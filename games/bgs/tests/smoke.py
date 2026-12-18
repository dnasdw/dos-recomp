"""Replay the original launcher and both title screens on an isolated copy."""

import shutil
from hashlib import sha256

from common.replay import directory, replay


def click(ms, x, y, button=1):
    return [(ms - 240, "m", x, y, 0), (ms, "m", x, y, button), (ms + 55, "m", x, y, 0)]


def frame(ms):
    return (ms, "f", 0, 0, ms)


def events(inputs):
    return "".join("%d %s %d %d %d\n" % event for event in sorted(inputs))


def boot():
    result = []
    for ms in range(6000, 15000, 600):
        result += [(ms, "m", 30, 376, 1), (ms + 55, "m", 30, 376, 0)]
    return result + [(18000, "k", 0, 0, 1), (18045, "k", 0, 0, 129)]


def prepare(game, work):
    run = directory(work, "bgs-")
    shutil.copytree(game, run, dirs_exist_ok=True)
    return run


def expect(run, ms, digest):
    actual = sha256((run / f"frame{ms}.raw").read_bytes()).hexdigest()
    assert actual == digest, (ms, actual)


def check(exe, game, work):
    run = prepare(game, work)
    trace = replay(exe, run, events(boot() + [frame(3200), frame(12200), frame(19400)]))
    assert "exit 2 status af" in trace and "frame 19400 module 9" in trace
    expect(run, 3200, "cf192d7a2eafa6e37f5f111494a0c0ffd6ce1e7a781f637eb8b0f36202d92343")
    expect(run, 12200, "b72a36a7becdec18c876f581f3ec1601c53d2836c878f12596eee2c256869abe")
    expect(run, 19400, "619c6c8f87e392be30e5a9354dcf26951a8d2bf663179a10fee4c2f6a3b7424e")
