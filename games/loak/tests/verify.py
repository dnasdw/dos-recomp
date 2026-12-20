"""Isolated menu replays for the DOS/4GW port."""

import hashlib
import os
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from struct import unpack_from

from common import replay as runs
from common.dos import checked_file

from ..generate import package_assets
from .campaign import (
    HP, PLAYER, RELOAD, abilities, battles, consumables, continuations, finish, services, towns,
)
from .smoke import TITLE, frame

# Save format and intermission, item and skill tables used by the fixtures.
TABLES = {
    "LOAKUP.001": "4ca2fff2467dd22bf8eda4c237394e2be489c1b530e9c58ecdf749439653da6d",
    "LOAKUP.004": "3cdb82b3c29253db91239d707a54defb78b82245f2a6ce0a701f9d94d61697e6",
    "LOAKUP.006": "21f2f0d0eeb970cda82f6926296dc08d647252718f2200d143d33df2810282fd",
    "LOAKUP.013": "262c9c9a6d2c02f8c2b0a711c05cc7cb3c1d039690243405000febb690fe781c",
}
SAVES = {
    "UJ51.SAV": "55d2a6a65ce55dc12e7fe59de13b8bcc4b29ad3817faaf2a21f10dc43a9bec00",
    "UJ52.SAV": "d317b27a0898de58cd819baadc05596c007578c27733b71caa675a20dbef6062",
    "UJ53.SAV": "17ece402dd320d633c5e7293f162cbabe02f162f3579f93949789a2428930e47",
}


# Stage, turn, leader x/y and HP in the rotating auto-save.
AFTER = {
    "march-stage-109": (109, 4, 17, 47, 197),
    "town-102": (102, 10, 9, 34, 178),
    "push-deploy-102": (102, 10, 9, 34, 178),
    "push-stage-9": (9, 5, 21, 48, 80),
    "push-east": (101, 8, 14, 41, 88),
    "push-stage-109": (109, 3, 17, 47, 197),
    "push-stage-3": (3, 8, 25, 38, 120),
    "end-turn": (1, 2, 17, 47, 197),
    "heal": (1, 2, 17, 47, 160),
    "pursuit": (2, 7, 13, 44, 68),
    "forest": (3, 8, 25, 38, 120),
    "ambush": (9, 4, 21, 48, 147),
    "east-battle": (101, 3, 15, 37, 151),
    "siege": (131, 13, 17, 47, 197),
    "deploy-102": (102, 1, 16, 29, 196),
    "deploy-115": (115, 1, 23, 72, 196),
    "deploy-132": (132, 1, 12, 21, 196),
    "deploy-135": (135, 1, 11, 14, 196),
    "battle-102": (102, 3, 14, 19, 81),
    "battle-132": (132, 4, 21, 37, 196),
    "last-132": (132, 2, 12, 21, 196),
    "raid": (20, 3, 5, 42, 197),
    "wait": (1, 2, 17, 47, 197),
    "auto": (1, 2, 15, 44, 197),
    "victory": (2, 1, 20, 42, 203),
    "east": (101, 1, 16, 34, 196),
}


def copy_asset(src, dst):
    # Only link immutable assets from the private staging area.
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
    stage, turn = unpack_from("<II", data, 0x4D28)
    if name.startswith("stage-"):
        if stage != int(name[6:]):
            raise AssertionError(f"{name} entered {stage}")
        return
    x, y = unpack_from("<ii", data, PLAYER + 35)
    hp, = unpack_from("<H", data, PLAYER + HP)
    if name == "save":
        if len(data) != 23025 or (stage, turn, x, y, hp) != (1, 1, 17, 47, 197):
            raise AssertionError("Unexpected manual save")
    elif (stage, turn, x, y, hp) != AFTER[name]:
        raise AssertionError(f"{name} wrote {stage}, {turn}, {x}, {y}, {hp}")


def check(exe, game, work):
    for name in TABLES:
        checked_file(game, name, TABLES)
    root = runs.directory(work, "loak-")
    assets = root / "assets"
    package_assets(game, assets)
    saves = {name: checked_file(game / "SAVE", name, SAVES) for name in SAVES}
    manifest = Path(__file__).with_name("frames.txt").read_text(encoding="ascii")
    expected = {name: (track, digest) for name, track, digest in map(str.split, manifest.splitlines())}

    def play(case):
        dest = root / case.name
        shutil.copytree(assets, dest, copy_function=copy_asset)
        for slot, data in saves.items():
            if slot == "UJ51.SAV" and case.save is not None:
                data = case.save
            (dest / "SAVE" / slot).write_bytes(data)
        if case == RELOAD:
            shutil.copyfile(root / "save/SAVE/UJ01.SAV", dest / "SAVE/UJ01.SAV")
        trace = runs.replay(exe, dest, case.events(), timeout=600 if case.frames[-1] > 50000 else 300)
        track, digest = expected[case.name]
        stop = case.exit_tick or case.frames[-1] + 5
        if (f"exit 0 tick {stop}\n" not in trace or f"track={track} first=16" not in trace
                or "pcm=0 " in trace):
            raise AssertionError(f"{case.name} expected track {track}\n{trace[-240:]}")
        disc = {"west": 2, "west-intro": 2, "west-reload": 2, "disc-back": 1}.get(case.name)
        if disc and f"mounted={disc}\n" not in trace:
            raise AssertionError(f"{case.name} expected disc {disc}\n{trace[-240:]}")
        if case.name == "west":
            saved = (dest / "SAVE/UJ52.SAV").read_bytes()
            if unpack_from("<I", saved, 0x4DFD)[0] != 1:
                raise AssertionError("Western autosave lost the second disc number")
        h = hashlib.sha256()
        for t in case.frames:
            h.update((dest / f"frame{t}.bmp").read_bytes())
        if h.hexdigest() != digest:
            raise AssertionError(f"{case.name} frames {case.frames} changed: {h.hexdigest()}")
        if case.name == "town-save":
            data = (dest / "SAVE/UJ01.SAV").read_bytes()
            if len(data) != 21019 or unpack_from("<I", data, 0x4D24)[0] != 1:
                raise AssertionError("Expected a town save with an empty opposing roster")
        if case.name == "title-settings" and b"CDDA=OFF" not in (dest / "OCIV.CFG").read_bytes():
            raise AssertionError("Audio setting was not persisted")
        if case.name == "exit":
            frame(dest, 380, TITLE)
        if (case.name in AFTER or case.name == "save"
                or case.name.startswith("stage-") and case.name not in ("stage-61", "stage-122")):
            check_save(dest, case.name)
        print(f"Verified {case.name}", flush=True)

    def read(name):
        return (root / name / "SAVE/UJ52.SAV").read_bytes()

    src = saves["UJ52.SAV"]
    first = [*battles(src), *towns(src), *services(src), *abilities(src), *consumables(src)]
    with ThreadPoolExecutor(min(os.cpu_count() or 1, 9)) as pool:
        list(pool.map(play, first))
        follow = [RELOAD, *continuations(read)]
        list(pool.map(play, follow))
        last = list(finish(read))
        list(pool.map(play, last))
    if {c.name for c in first + follow + last} != expected.keys():
        raise AssertionError("Unexpected frame manifest entries")
    if runs.coverage_dir is not None:
        from . import paths

        runs.check_no_disc_prompt("loak", 0x446B40)
        return paths.check(exe, game, runs.coverage_dir, root)
