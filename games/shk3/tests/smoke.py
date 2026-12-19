"""Start a new game from an empty save directory."""

from common import replay
from ..generate import package_assets
from .campaign import cases
from .verify import capture


def check(exe, game, work):
    dest = replay.directory(work)
    package_assets(game, dest)
    start = next(cases())
    capture(exe, dest, start.name, start.script(), start.frames, "map=16 x=58 y=63 ")
    print("Verified title, new game, PCM and CD audio")
