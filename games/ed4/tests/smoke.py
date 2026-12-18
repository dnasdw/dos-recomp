"""Start the original publisher logo, menu and opening on a clean disc copy."""

import hashlib
import re

from common.replay import directory, replay

from ..generate import package_assets
from .saves import encode


def prepare(game, work):
    run = directory(work, "ed4-")
    package_assets(game, run)
    return run


def key(t, scan, duration=80):
    return f"{t} k 0 0 {scan}\n{t + duration} k 0 0 {scan + 128}\n"


def frame(t):
    return f"{t} f 0 0 {t}\n"


def keys(start, scans, step=500):
    return "".join(key(start + step * i, scan) for i, scan in enumerate(scans))


def resume(exe, run, record, events, *, saving=False):
    slot = run / "SAVE/ED4_S99_.DAT"
    slot.write_bytes(encode(record))
    trace = replay(exe, run, key(15500, 28) + frame(22000) + events, timeout=180)
    assert trace.splitlines().count("rb SAVE/ED4_S99_.DAT ") == 2 and "overlay 5 " in trace
    # Continue consumes the suspend. Only an explicit save creates a new one.
    assert slot.exists() == saving
    if saving:
        assert "wb+ SAVE/ED4_S99_.DAT " in trace and "exit 5 4c00" in trace
    return trace


def check_frame(run, trace, time, module, digest):
    assert f"frame {time} module {module} " in trace, trace[-600:]
    actual = hashlib.sha256((run / f"frame{time}.raw").read_bytes()).hexdigest()
    assert actual == digest, (time, actual)


BOOT = frame(3000) + frame(15000) + key(15500, 0x1C) + frame(45000)


def opening(run, trace):
    assert "CD 58 tracks, 333219 sectors" in trace
    assert re.findall(r"^\d+ load (\d+)", trace, re.M) == ["8", "0", "1", "2"]
    assert "CD play 4 at 25351 length 6405" in trace
    assert "CD play 2 at 185 length 10474" in trace
    assert re.search(r"PCM [1-9]\d* peak [1-9]", trace)
    check_frame(run, trace, 3000, 8, "386e01d49027f4538d611a6aef9fe2a7b7eca053449047f6ccda4a8f549ff8c0")
    check_frame(run, trace, 15000, 4, "3efa38648513387cf480b908802e31c25e1b3608c362d25d2230006b8b32ab91")
    check_frame(run, trace, 45000, 6, "e5fd7ec055dcbb6389cc09ab2ddac87960367cad780574cadef198436e382f00")


def check(exe, game, work):
    run = prepare(game, work)
    opening(run, replay(exe, run, BOOT))
    print("Verified the publisher logo, title menu, CD playback and opening")
