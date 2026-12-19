"""Boot without saves through the opening movie and title menu."""

import hashlib
import re

from common import replay
from ..generate import package_assets

TITLE = "436c1fd4d9504671e36db4289e315a861859fb860f149652663e7424252eb5bd"


def check(exe, game, work):
    dest = replay.directory(work)
    package_assets(game, dest)
    trace = replay.replay(exe, dest, "700 k 28 1\n704 k 28 0\n725 f\n730 q\n")
    if "exit 0 tick 730" not in trace or not re.search(
        r"audio peak=[1-9]\d* pcm=[1-9]\d* midi=[1-9]\d*", trace
    ):
        raise AssertionError(trace)
    if hashlib.sha256((dest / "frame725.bmp").read_bytes()).hexdigest() != TITLE:
        raise AssertionError("Title menu changed")
    print("Verified title menu, digital sound and music")
