"""Boot without saves through the title menu."""

import hashlib
import re

from common import replay

from ..generate import package_assets

TITLE = "844fac99f07f6965ade43882d4711a943fbe666da063c5766b73c9db0c3558a4"


def check(exe, game, work):
    dest = replay.directory(work)
    package_assets(game, dest)
    trace = replay.replay(exe, dest, "450 f\n455 q\n")
    if "exit 0 tick 455" not in trace or not re.search(
        r"audio peak=[1-9]\d* pcm=[1-9]\d* midi=0 plays=1 track=2", trace
    ):
        raise AssertionError(trace)
    if hashlib.sha256((dest / "frame450.bmp").read_bytes()).hexdigest() != TITLE:
        raise AssertionError("Title menu changed")
    print("Verified title menu, digital sound and music")
