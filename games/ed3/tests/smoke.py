"""Start the original publisher logo, menu and opening on a clean disc copy."""

import hashlib
import re

from common.replay import directory, replay

from ..generate import package_assets


def prepare(game, work):
    run = directory(work, "ed3-")
    package_assets(game, run)
    return run


def key(t, scan, duration=80):
    return f"{t} k 0 0 {scan}\n{t + duration} k 0 0 {scan + 128}\n"


def frame(t):
    return f"{t} f 0 0 {t}\n"


def check_frame(run, trace, time, module, digest):
    assert f"frame {time} module {module} " in trace, trace[-600:]
    actual = hashlib.sha256((run / f"frame{time}.raw").read_bytes()).hexdigest()
    assert actual == digest, (time, actual)


BOOT = frame(3000) + frame(15100) + key(15500, 0x1C) + frame(45000)
MENU = "5a11842ff0dc77e5f07fb65c1c5074787d58ef566b83370151b3981e824685ff"


def opening(run, trace):
    assert "CD 67 tracks, 329267 sectors" in trace
    assert re.findall(r"^\d+ load (\d+)", trace, re.M) == ["7", "0", "1", "2"]
    assert "CD play 3 at 2410 length 4900" in trace
    assert "CD play 64 at 283992 length 24580" in trace
    assert re.search(r"PCM [1-9]\d* peak [1-9]", trace)
    check_frame(run, trace, 3000, 7, "386e01d49027f4538d611a6aef9fe2a7b7eca053449047f6ccda4a8f549ff8c0")
    check_frame(run, trace, 15100, 4, MENU)
    check_frame(run, trace, 45000, 5, "200ffa59bf4c5744d62aef489a691b90b4efc1969fb31ce3cdab62176827e734")


def check(exe, game, work):
    run = prepare(game, work)
    opening(run, replay(exe, run, BOOT))
    print("Verified the publisher logo, title menu, CD playback and opening")
