"""Compare normal launches and menu-loaded saves on isolated media."""

import hashlib
import os
import re
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common import replay
from common.dos import checked_file
from ..generate import package_assets
from .campaign import cases, events, load
from .extended import battles, journeys, menus
from .saves import FIXTURES, place_at_herbs, prepare, validate

FRAMES = {name: digest for digest, name in (
    line.split() for line in Path(__file__).with_name("frames.sha256").read_text(encoding="ascii").splitlines()
)}


def copy_asset(src, dst):
    # Only immutable files in the suite's private copy may share storage.
    if Path(src).suffix.upper() != ".CFG":
        try:
            return os.link(src, dst)
        except OSError:
            pass
    return shutil.copyfile(src, dst)


def capture(exe, dest, name, script, frames, expect="", *, exit_tick=None, sound=None):
    # Both menu exit and the end credits return 40 from the DOS cleanup path.
    status, tick = (40, exit_tick) if exit_tick else (0, frames[-1] + 3)
    trace = replay.replay(exe, dest, script, timeout=240, expected_exit=status)
    pcm = "0" if sound in (3, 4) else r"[1-9]\d*"
    if f"exit {status} tick {tick}\n" not in trace or not re.search(
        rf"audio peak=[1-9]\d* pcm={pcm} midi=0 plays=[1-9]\d* track=\d+ first=2", trace
    ):
        raise AssertionError(f"{name}: {trace[-500:]}")
    if expect and expect not in trace.split(f"{frames[-1]} f pc=")[-1]:
        raise AssertionError(f"{name} expected {expect!r}, got {trace[-180:]}")
    # The save records the request before the game validates the mounted disc.
    if name == "story_disc" and "map=12 x=130 y=35 dir=0 size=160,150 disc=1" not in trace:
        raise AssertionError("Expected disc one before stepping onto event 87")
    disc = {"load1": 2, "change_disc": 2, "disc_back": 1, "defeat": 1, "story_disc": 2}.get(name)
    if disc and f"mounted={disc}\n" not in trace:
        raise AssertionError(f"{name} expected disc {disc}, got {trace[-180:]}")
    digest = hashlib.sha256()
    for tick in frames:
        digest.update((dest / f"frame{tick}.bmp").read_bytes())
    if digest.hexdigest() != FRAMES[name]:
        raise AssertionError(f"Frame mismatch for {name} in {dest}: {digest.hexdigest()}")


def check(exe, game, work):
    root = replay.directory(work, "suite-")
    assets = root / "assets"
    package_assets(game, assets)
    originals = {name: checked_file(game, name, FIXTURES) for name in FIXTURES}

    def run(case):
        dest = root / case.name
        shutil.copytree(assets, dest, copy_function=copy_asset)
        if case.slot is not None or case.name == "master":
            for name, data in originals.items():
                (dest / name).write_bytes(data)
        if case.slot is not None:
            if case.source:
                for file in ("SAVEHEAD.DAT", "SHK3-4.SAV"):
                    shutil.copyfile(root / case.source / file, dest / file)
            prepare(dest / f"SHK3-{case.slot}.SAV", case,
                    party=originals["SHK3-4.SAV"] if case.late_party else None)
        if case.sound is not None:
            config = dest / "SETUP.CFG"
            settings = bytearray(config.read_bytes())
            settings[0] = case.sound
            config.write_bytes(settings)
        capture(exe, dest, case.name, case.script(), case.frames, case.expect,
                exit_tick=case.exit_tick, sound=case.sound)
        if case.save_map is not None:
            validate(dest / "SHK3-4.SAV", case.save_map)
        if case.name in ("overwrite", "master"):
            file = "SHK3-4.SAV"
            if validate(dest / file) == originals[file]:
                raise AssertionError("No save written")
            # Slot four now belongs to disc one. Start another process, keeping
            # the previous trace and hit map for diagnosis.
            for filename in ("trace.txt", "replay.txt", "blocks.bin"):
                if (dest / filename).exists():
                    (dest / filename).rename(dest / ("write-" + filename))
            seq = load(4)
            if case.name == "master":
                place_at_herbs(dest / file)
                frames = (2010, 2480, 3650, 5330, 8450, 11000)
                seq += [(1820, "up+42"), (2150, "space+12*550")]
                capture(exe, dest, "herbs", events(seq, frames), frames, "map=16 x=13 y=40 ")
            else:
                frames = (1400, 1750, 2160)
                capture(exe, dest, "restart", events(seq, frames), frames, "map=11 x=9 y=108 ")

    with ThreadPoolExecutor(max_workers=5) as pool:
        launches = [*cases(), *battles(), *menus()]
        batches = [launches, *journeys()]
        names = [case.name for batch in batches for case in batch] + ["restart", "herbs"]
        if len(set(names)) != len(names) or set(names) != FRAMES.keys():
            raise AssertionError(f"Duplicate case or frame list mismatch: {set(names) ^ FRAMES.keys()}")
        for batch in batches:
            list(pool.map(run, batch))
    print(f"Verified {len(names)} gameplay replays")
    if replay.coverage_dir is not None:
        from . import paths

        replay.check_no_disc_prompt("shk3", 0x404E2F)
        return paths.check(exe, game, replay.coverage_dir)
