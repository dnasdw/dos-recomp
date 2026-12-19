"""Save on the battlefield and reload after a cold start."""

from common import replay as runs
from . import campaign
from .smoke import START, click, frame, key, prepare

SAVE = (key(1760, 68) + click(1880, 155, 78) + click(2070, 105, 43)
        + key(2150, 30) + key(2170, 28) + click(2240, 212, 174))
LOAD = click(980, 160, 123) + click(1170, 100, 43) + click(1240, 212, 174)


def check(exe, game, work):
    run = runs.directory(work, "campaign-")
    prepare(game, run)
    trace = runs.replay(exe, run, START + "1740 f\n" + SAVE + "2380 q\n")
    if "exit 0 tick 2380" not in trace or "pcm=0 " in trace or "midi=0 " in trace:
        raise AssertionError(trace)
    frame(run, 1740, "79ce34decd98c1ca5a2e7d7de286468e6963a33c861e1f256d26a60a932ba170")
    data = (run / "savgame1.sav").read_bytes()
    if len(data) != 122333 or data[12:14] != b"a\0":
        raise AssertionError("Unexpected slot 1 contents")
    trace = runs.replay(exe, run, LOAD + "1850 f\n2350 q\n")
    if "exit 0 tick 2350" not in trace:
        raise AssertionError(trace)
    frame(run, 1850, "fe9e4edaf292cb097812c8b793d69d24dda1b615446ff627f2675bfa3832a468")
    campaign.check(exe, game, work)
    if runs.coverage_dir:
        from . import paths

        return paths.check(exe, game, runs.coverage_dir)
