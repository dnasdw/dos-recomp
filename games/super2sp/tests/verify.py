"""Menu-loaded gameplay. Compare compiled blocks separately."""

import hashlib
import os
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from struct import unpack_from

from common import replay as runs
from common.dos import checked_file

from ..generate import package_assets
from .campaign import Case, ENEMY, HP, OPENING, PLAYER, RELOAD, battle_cases, continuations, skip, town_cases
from .smoke import TITLE, frame

SAVES = {
    "UJ51.SAV": "3d8f1859f17a6dd302883f83f549dc15651da8b1c0438d0a8effc763bbddab23",
    "UJ52.SAV": "9b4922ee84d3ff383a63b69457d0b0baddfcc03d190cf070e6a58662ac915d66",
    "UJ53.SAV": "2622046a7569e36b467029088d7016b2fe0d987091ac287aaa8249767d8d4eff",
}
# Turn, leader coordinates, HP, experience in the game's rotating save.
AFTER = {
    "patrol-2": (96, 12, 38, 0, 58),
    "patrol-72": (9, 8, 34, 136, 62),
    "auto": (2, 13, 33, 148, 0),
    "end-turn": (2, 15, 26, 148, 0),
    "weak": (2, 14, 24, 23, 0),
    "kill": (2, 14, 27, 148, 15),
    "six-turns": (6, 12, 47, 159, 44),
    "nine-turns": (9, 11, 41, 169, 11),
}


def copy_asset(src, dst):
    # Link immutable files from an isolated staging area only.
    if Path(src).suffix != ".CFG":
        try:
            os.link(src, dst)
            return
        except OSError:
            pass
    shutil.copyfile(src, dst)


def check_save(dest, name):
    slot = 1 if name == "save" else 52
    data = (dest / "SAVE" / f"UJ{slot:02}.SAV").read_bytes()
    if name == "save":
        if len(data) != 9344 or unpack_from("<iii", data, 0x1AD) != (0, 71, 1):
            raise AssertionError("Manual save did not preserve the battle")
    if name in AFTER:
        actual = (unpack_from("<I", data, 0x1B5)[0], *unpack_from("<ii", data, PLAYER + 35),
                  unpack_from("<H", data, PLAYER + HP)[0], unpack_from("<H", data, PLAYER + 275)[0])
        if actual != AFTER[name]:
            raise AssertionError(f"{name} turn save {actual}")
    if name == "kill" and (data[ENEMY + 51] != 0xA0 or unpack_from("<H", data, ENEMY + HP)[0]):
        raise AssertionError("Enemy survived the adjacent attack")


def check(exe, game, work):
    root = runs.directory(work, "super2sp-")
    assets = root / "assets"
    package_assets(game, assets)
    saves = {name: checked_file(game / "SAVE", name, SAVES) for name in SAVES}
    manifest = Path(__file__).with_name("frames.txt").read_text(encoding="ascii")
    expected = {name: (track, digest) for name, track, digest in map(str.split, manifest.splitlines())}

    def stage(name, save=None):
        dest = root / name
        shutil.copytree(assets, dest, copy_function=copy_asset)
        for slot, data in saves.items():
            if slot == "UJ51.SAV" and save is not None:
                data = save
            (dest / "SAVE" / slot).write_bytes(data)
        return dest

    opening = stage("opening")
    start = Case("opening", OPENING + skip(1480, 6700), (760, 6800))
    trace = runs.replay(exe, opening, start.replay())
    if "exit 0 tick 6805" not in trace or "track=16 first=17" not in trace or "pcm=0 " in trace:
        raise AssertionError(trace[-500:])
    frame(opening, 760, TITLE)
    frame(opening, 6800, "03b1ca6c68ebae48bfd8a5bbff6f444351d1c4083d12719a82ea2fc3bbcd53a6")

    def play(case):
        dest = root / "save" if case == RELOAD else stage(case.name, case.save)
        rc = 32 if case.exit_tick else 0
        timeout = 720 if case.frames[-1] > 50000 else 300
        trace = runs.replay(exe, dest, case.replay(), timeout=timeout, expected_exit=rc)
        track, digest = expected[case.name]
        audio = f"track={track} first=17"
        if case.name == "disc2":
            audio += " mounted=2"
        elif case.name == "disc-back":
            audio = f"plays=3 {audio} mounted=1"
        stop = case.exit_tick or case.frames[-1] + 5
        if case.name == "battle-music" and "midi=4566 " not in trace:
            raise AssertionError("Unexpected MIDI event count after switching music")
        if f"exit {rc} tick {stop}\n" not in trace or audio not in trace or "pcm=0 " in trace:
            raise AssertionError(f"{case.name} expected {audio}\n{trace[-240:]}")
        h = hashlib.sha256()
        for t in case.frames:
            h.update((dest / f"frame{t}.bmp").read_bytes())
        if h.hexdigest() != digest:
            raise AssertionError(f"{case.name} frames {case.frames} changed: {h.hexdigest()}")
        if case.name in AFTER or case.name == "save":
            check_save(dest, case.name)
        print(f"Verified {case.name}", flush=True)

    def read(name, stage_id):
        data = (root / name / "SAVE" / "UJ52.SAV").read_bytes()
        if unpack_from("<iii", data, 0x1AD) != (0, stage_id, 1):
            raise AssertionError(f"{name} did not enter stage {stage_id}")
        return data

    src = saves["UJ52.SAV"]
    first = [*battle_cases(src), *town_cases(src)]
    with ThreadPoolExecutor(min(os.cpu_count() or 1, 10)) as pool:
        list(pool.map(play, first))
        follow = [RELOAD, *continuations(read)]
        list(pool.map(play, follow))
    if {c.name for c in first + follow} != expected.keys():
        raise AssertionError("Unexpected frame manifest entries")
    if runs.coverage_dir is not None:
        from . import paths

        runs.check_no_disc_prompt("super2sp", 0x442E1E)
        return paths.check(exe, game, runs.coverage_dir)
