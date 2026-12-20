"""Replay against isolated assets, then compare every compiled block on coverage builds."""

import hashlib
import os
import shutil
import struct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common import replay
from common.dos import dos_file
from ..generate import package_assets
from . import smoke
from .campaign import ATTACK_ITEMS, cases, events


# SM is the raw region starting at 0044A39C. MA contains world records.
# Match the original fields before writing a single paired-test variable.
CHANGES = {
    "low-health": [(0x760D, 16, 1)],
    "heal-24": [(0x760D, 16, 24)],
    "heal-25": [(0x760D, 16, 25)],
    "combine-24": [(0xA80D, 3, 24)],
    "combine-25": [(0xA80D, 3, 25)],
    # High word is the current research tier, low word is progress.
    "research-18": [(0x139F5, 0x20000, 0x20012)],
    "research-19": [(0x139F5, 0x20000, 0x20013)],
    "umbrella-99": [(0x12302, 113, 99)],
    "umbrella-100": [(0x12302, 113, 100)],
    # Battle copies the five party members' attack and defence arrays at 41F3BA.
    "victory": [(0x131F5, 9, 60), (0x13205, 11, 75), (0x13209, 6, 25), (0x13219, 9, 25)],
}


def prepare(dest, name):
    if name in CHANGES or name in ATTACK_ITEMS:
        path = dest / "SAVE/SM2.SAV"
        data = bytearray(path.read_bytes())
        if len(data) != 80429:
            raise ValueError("Unexpected SM2.SAV size")
        for offset, old, value in CHANGES.get(name, ()):
            if struct.unpack_from("<I", data, offset)[0] != old:
                raise ValueError(f"Unexpected SM2.SAV field at {offset:x}")
            struct.pack_into("<I", data, offset, value)
        if name in ATTACK_ITEMS:
            # Slot 2 has no attack items. Insert one row before the equipment
            # header, moving the matching ID and quantity arrays together.
            # ID 96 pads the second column. Preserve the sentinel at index 293.
            item = ATTACK_ITEMS[name]
            for base, header, pair in ((0x12339, 101, (item, 96)), (0x127D1, 0, (1, 0))):
                start = base + 6 * 4
                end = base + 33 * 4
                if struct.unpack_from("<I", data, start)[0] != header or any(data[end:end + 8]):
                    raise ValueError("Unexpected SM2.SAV inventory layout")
                data[start + 8:end + 8] = data[start:end]
                struct.pack_into("<II", data, start, *pair)
        path.write_bytes(data)
    settings = {"movie": {7: "1"}, "mouse-irq": {10: "0"}, "silent": {9: "1", 11: "1", 12: "1"}}
    if name in settings:
        path = dest / "SETUP.SAV"
        data = bytearray(path.read_bytes())
        for index, value in settings[name].items():
            data[index] = ord(value)
        path.write_bytes(data)


def check(exe, game, work):
    smoke.check(exe, game, work)
    root = replay.directory(work, "verify-")
    expected = dict(line.split() for line in Path(__file__).with_name("frames.txt").read_text().splitlines())
    original = dos_file(game, "SAVE")

    # Share only read-only resources from a private copy. Each replay writes
    # its own settings and save files, including the cold restart pair.
    assets = root / "assets"
    package_assets(game, assets)

    def copy_asset(src, dst):
        if Path(src).name != "SETUP.SAV":
            try:
                return os.link(src, dst)
            except OSError:
                pass
        return shutil.copyfile(src, dst)

    restart = {"reload": "save", "reload-ten": "save-ten"}

    def verify(case):
        name, commands, frames = case
        dest = root / restart.get(name, name)
        if name not in restart:
            shutil.copytree(assets, dest, copy_function=copy_asset)
            for i in range(1, 5):
                for prefix in ("MA", "SM"):
                    file = f"{prefix}{i}.SAV"
                    shutil.copyfile(dos_file(original, file), dest / "SAVE" / file)
            prepare(dest, name.removesuffix("-follow").removesuffix("-orders"))
        rc, end = (9, 2310) if name == "exit" else (0, frames[-1] + 5)
        script = events(commands, frames, quit_tick=2400 if name == "exit" else None)
        trace = replay.replay(exe, dest, script, timeout=150, expected_exit=rc)
        if f"exit {rc} tick {end}\n" not in trace:
            raise AssertionError(trace[-300:])
        if name == "silent" and "audio peak=0 pcm=0 midi=0" not in trace:
            raise AssertionError("Audio disabled in setup but still playing")
        if name in restart.values():
            slot = "A" if name == "save-ten" else "2"
            for prefix, size in (("SM", 80429), ("MA", 323828)):
                file = f"{prefix}{slot}.SAV"
                data = (dest / "SAVE" / file).read_bytes()
                if len(data) != size or data == dos_file(original, f"{prefix}2.SAV").read_bytes():
                    raise AssertionError(f"Failed to save {file}")
        digest = hashlib.sha256()
        for tick in frames:
            digest.update((dest / f"frame{tick}.bmp").read_bytes())
        if digest.hexdigest() != expected[name]:
            raise AssertionError(f"{name} frames {frames} changed: {digest.hexdigest()}")
        print(f"Verified {name}", flush=True)

    tests = list(cases())
    if len(tests) != len(expected) or {name for name, _, _ in tests} != set(expected):
        raise AssertionError("TunTown replay cases and frame manifest differ")
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(verify, [case for case in tests if case[0] not in restart]))
    for case in tests:
        if case[0] in restart:
            verify(case)
    if replay.coverage_dir is not None:
        from . import paths

        return paths.check(exe, game, replay.coverage_dir)
