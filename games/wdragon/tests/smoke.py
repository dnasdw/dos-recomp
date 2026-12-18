"""Follow START.BAT through the chapter and ruler menus."""

import hashlib
import re
import shutil

from common.replay import directory, replay


def click(time, x, y, button=1):
    return (f"{time} m {x} {y} 0\n{time+60} m {x} {y} {button}\n"
            f"{time+140} m {x} {y} 0\n")


START = click(5100, 500, 240) + click(8100, 300, 240, 2)


def select_ruler(chapter=0, ruler=0):
    return (START + click(11000, 310, 173) + click(12000, 315, 150 + 48 * chapter)
            + click(13000, 230, 126 + ruler * 16) + click(13500, 230, 126 + ruler * 16))


def campaign(chapter=0, ruler=0):
    return select_ruler(chapter, ruler) + click(14100, 350, 280)


def stage(game, work):
    run = directory(work)
    for src in game.iterdir():
        if src.is_file() and src.suffix.upper() in {'.DAT', '.MAP', '.SCH', '.MDL', '.MCH', '.BRG', '.O'}:
            shutil.copyfile(src, run / src.name.upper())
    return run


def check(exe, game, work):
    run = stage(game, work)
    trace = replay(exe, run, campaign() + '18000 f 0 0 1\n')
    assert re.findall(r'load (\d+)', trace) == list('0421356')
    assert re.search(r'OPL [1-9]\d* PCM 0 peak [1-9]', trace)
    assert 'rb SINARIO.DAT' in trace
    assert hashlib.sha256((run / 'frame1.raw').read_bytes()).hexdigest() == (
        '4292f21a2556cd75ea3984102cd163050bfadff3d7df3adacc372a5997fa7318'
    )
