"""Boot SAN486 and check the transition from the opening into a new campaign."""

import hashlib
import re
import shutil

from common.dos import dos_file
from common.replay import directory, replay

from ..generate import package_assets

NEW = [
    (13000, 410, 170),  # New game
    (14800, 390, 226),  # 189
    (16900, 590, 240),  # Liu Bei
    (17800, 680, 50),
    (19000, 514, 144),
]


def stage(game, run):
    package_assets(game, run)
    shutil.copyfile(dos_file(game, "NBDATA.S4"), run / "NBDATA.S4")
    (run / "SWAPFILE.S4").write_bytes(bytes(200000))
    (run / "SAVEDAT.S4").write_bytes(bytes(456750))


def prepare(game, work):
    run = directory(work)
    stage(game, run)
    return run


def play(exe, run, clicks, frames, *, shutdown=False, ending=False, keys=(3000, 8300)):
    # Enter during OPEN and again at MAIN's keyboard prompt.
    events = [(t, "f", 0, 0, t) for t in frames]
    for t in keys:
        events += [(t, "k", 0, 0, 28), (t + 50, "k", 0, 0, 156)]
    for t, x, y in clicks:
        events += [(t - 50, "m", x, y, 0), (t, "m", x, y, 1), (t + 75, "m", x, y, 0)]
    if shutdown:
        events.append((35000, "w", 0, 0, 0))
    script = "".join(f"{t} {op} {x} {y} {v}\n" for t, op, x, y, v in sorted(events))
    trace = replay(exe, run, script, timeout=180 if max(frames) > 300000 else 90)
    expected = "0123452" if ending else "012342" if shutdown else "01234"
    assert re.findall(r"^\d+ load (\d+)", trace, re.MULTILINE) == list(expected), trace
    # The optional AVG driver is absent on this release.
    assert "failed" not in trace.replace("rb AVGDRV$$ failed", ""), trace
    assert "mouse 1 0480:574c" in trace
    # MAIN allocates EMS only after the second Enter dismisses its prompt.
    if len(keys) == 1:
        assert "EMS allocate" not in trace
    else:
        assert "EMS allocate 4 pages for 8" in trace
    assert re.search(r"OPL [1-9]\d* PCM 0 peak [1-9]", trace), trace
    for t, digest in frames.items():
        assert f"frame {t} module " in trace, trace
        actual = hashlib.sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()
        assert actual == digest, (t, actual)
    return trace


START = {
    500: "59b85a7fd290ef91b3d2164f82c27c6095ea1ac807a0681c5f350188bc47d96b",
    8000: "74ba4d60d41e06d2469e31f35ea3a23ff423f05da7560cc74a01dd2ed4d8cc32",
    12500: "31e07a9f7e287ac01c3015e4b70493bf9d85e95fd73b5e94ddec5d538eff08fd",
    17500: "fa0e3b248df5c376afc4269309d872420e501029ebdfe4ec1a6e87743784cf67",
    30000: "a559dfed401f88a6dbfc2168419a9f64a80347d1b480e18e6adc668d84d3a93c",
}


def check(exe, game, work):
    play(exe, prepare(game, work), NEW, START)
    print("Verified OPEN, FM audio, the main menu and Liu Bei's first turn")
