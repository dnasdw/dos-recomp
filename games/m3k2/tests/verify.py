"""Create four fresh saves, then restart and play the opening turns."""

import re
import shutil
from pathlib import Path

from common import replay
from common.dos import dos_file
from ..generate import executable, package_assets
from . import campaign, paths, resources, smoke
from .smoke import click, digest, skip


def routes(patched):
    # Use the menu timings of each release. The story takes two clicks in 1.07.
    if patched:
        save = (
            click(1050, 302, 240) + click(1200, 302, 240)
            + click(1400, 265, 220, 2) + click(1470, 618, 444)
            + click(1530, 300, 140) + click(1590, 283, 188)
        )
        turns = (
            click(970, 220, 295) + click(1100, 400, 255),
            "",
            click(970, 256, 295),
            click(980, 203, 203) + click(1070, 292, 247),
        )
    else:
        save = (
            click(700, 302, 240) + click(800, 265, 220, 2)
            + click(850, 618, 444) + click(900, 300, 140) + click(950, 283, 188)
        )
        turns = (
            click(806, 220, 295) + click(915, 400, 255),
            "",
            click(806, 256, 295),
            click(900, 203, 203) + click(960, 292, 247),
        )
    return save, turns


SAMPLE = "4699c8453acc90df46ce75128353a01681a84106c1a0cfe31a56449f52478bc1"


def check(exe, game, work):
    smoke.check(exe, game, work)
    patched = executable(game) == "M3K2.EXE"
    checkpoints = "checkpoints107.txt" if patched else "checkpoints.txt"
    save, turns = routes(patched)
    title = 420 if patched else 370
    intro = skip(title)
    roll = intro + click(title, 454, 135) + click(title + 40, 462, 195) + click(title + 140, 543, 274)
    checks = {}
    for line in Path(__file__).with_name(checkpoints).read_text("ascii").splitlines():
        route, name, expected = line.split()
        checks.setdefault(route, {})[name] = expected

    def run(route, events, slot=None):
        dest = replay.directory(work, route + "-")
        package_assets(game, dest)
        if slot:
            shutil.copyfile(slot, dest / "M3K2.S01")
        ticks = [int(t) for t in checks[route] if t.isdigit()]
        stop = max(ticks) + 6
        lines = events.splitlines() + [f"{t} f" for t in ticks] + [f"{stop} q"]
        lines.sort(key=lambda line: int(line.split()[0]))
        trace = replay.replay(exe, dest, "\n".join(lines) + "\n")
        if f"exit 0 tick {stop}" not in trace:
            raise AssertionError(trace)
        if (slot or route.startswith("save")) and not re.search(r"nonzero=[1-9]", trace):
            raise AssertionError(f"No digital effects during {route}")
        for name, expected in checks[route].items():
            path = dest / (f"frame{name}.bmp" if name.isdigit() else name)
            if digest(path) != expected:
                raise AssertionError(f"Changed {route} checkpoint {path}")
        return dest

    run("movie", "")
    run("heroes", intro + click(title, 455, 318))
    seeds = []
    for n, turn in enumerate(turns, 1):
        start = intro + click(title, 450, 148 + 30 * n) + click(title + 50, 440, 435)
        saved = run(f"save{n}", start + save)
        seeds.append((saved / "m3k2.s01").read_bytes())
        run(f"load{n}", roll + turn, saved / "m3k2.s01")

    sample = dos_file(game, "M3K2.S01")
    if sample.is_file() and digest(sample) == SAMPLE:
        run("sample", roll, sample)
    else:
        print("Skipped optional original slot 1 (different or missing)")
    campaign.check(exe, game, work, seeds, patched)
    if replay.coverage_dir:
        resources.report(game, replay.coverage_dir)
        return paths.check(exe, game, replay.coverage_dir)
