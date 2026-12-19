"""Start at the DOS entry, create a character and save through the town menu."""

import hashlib
import shutil
import struct

from common.replay import directory, replay


class Inputs:
    def __init__(self, ms):
        self.ms = ms
        self.lines = []

    def send(self, op, x, y, arg):
        self.lines.append(f"{self.ms} {op} {x} {y} {arg}\n")

    def click(self, x, y, button=1, hold=95, after=275):
        self.send("m", x, y, 0)
        self.ms += 50
        self.send("m", x, y, button)
        self.ms += hold
        self.send("m", x, y, 0)
        self.ms += after

    def frame(self, n):
        self.send("f", 0, 0, n)

    def __str__(self):
        return "".join(self.lines)


def prepare(game, work):
    run = directory(work)
    shutil.copytree(game, run, dirs_exist_ok=True)
    sound(run, 0, 0)
    return run


def sound(run, music, effects):
    path = run / "SNDSET.CFG"
    cfg = bytearray(path.read_bytes())
    cfg[0], cfg[4] = music, effects
    path.write_bytes(cfg)


def expect_frame(run, n, expected):
    digest = hashlib.sha256((run / f"frame{n}.raw").read_bytes()).hexdigest()
    assert digest.startswith(expected), (run, n, digest, expected)


def create():
    events = Inputs(21500)
    events.click(318, 276)
    events.ms = 25500
    for row, amount in enumerate((10, 5, 10, 10, 5, 5, 10, 5)):
        for _ in range(amount):
            events.click(364, 180 + row * 24, hold=25, after=25)
    events.ms += 300
    events.click(320, 378)
    events.click(268, 376)
    events.ms = 39000
    events.click(251, 359)
    events.click(225, 234)
    events.click(198, 153)
    events.ms = 42000
    events.frame(1)
    return events


def check(exe, game, work):
    run = prepare(game, work)
    trace = replay(exe, run, str(create()))
    assert "rb N/NOCOPY.DDT" in trace and "rb D/TOWN.PLT" in trace
    assert "rb+ USER0/LUNAHEAD.SAV" in trace
    assert (run / "USER0/LUNAHEAD.SAV").stat().st_size == 256
    character = (run / "USER0/LUNACHAR.SAV").read_bytes()
    assert struct.unpack_from("<I", character, 20) == (6460,)
    assert struct.unpack_from("<6H", character, 42) == (81, 73, 77, 81, 73, 77)
    assert len(list((run / "USER0").glob("*.SAV"))) == 13
    return run
