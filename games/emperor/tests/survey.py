"""Replay normal starts from the slot written by the new-reign test."""

import hashlib
import os
import struct
import threading
from concurrent.futures import ThreadPoolExecutor

from common import replay as runs
from common.dos import dos_file

from .routes import ROUTES
from .smoke import BOOT, prepare

# Only the fixed layout produced by verify.reign is edited. The game's
# variable length officer list makes offsets in other saves unreliable.
DATE = 15696
REGIONS = 3545
REGION_SIZE = 370


def position(seed, *, month=0, period=0, phase=0, age=20, life=None,
             activity=0, audience=0, popularity=None, project=None,
             frontier=False, stats=(), due=None, medicine=None, rating=None,
             notice=0, balance=None, treasury=None):
    slot = bytearray(seed)
    slot[7:10] = slot[DATE:DATE + 3] = bytes((0, month, period))
    slot[DATE + 3] = phase
    slot[24] = age
    slot[25] = notice
    if treasury is not None:
        struct.pack_into("<I", slot, 66, treasury)
    if balance is not None:
        struct.pack_into("<i", slot, 72, balance)
    if life is not None:
        struct.pack_into("<H", slot, 28, life)
    for offset, value in stats:
        struct.pack_into("<H", slot, offset, value)
    slot[70] = activity
    if popularity is not None:
        slot[16481] = popularity
    slot[16486] = audience
    if project is not None:
        slot[REGIONS + 242 + 2 * project] = 1
    if frontier:
        # A hostile neighbour in the second month. The game recalculates
        # military power and rolls for invasion at 00470987.
        struct.pack_into("<H", slot, REGIONS + REGION_SIZE * 15 + 178, 0)
    if rating is not None:
        struct.pack_into("<4H", slot, 34, *([rating] * 4))
    if due:
        # Countdown matrix at 004BC530. On the next period a value of 2
        # expires, 3 decrements and 100 stays locked (0040368B).
        row, column, ticks = due
        slot[15830 + 7 * row + column] = ticks
    if medicine:
        # First completed recipe. The mixer at 0045FC90 consumes the
        # selected ingredients and stores their flags and effect number.
        mask, effect = medicine
        flags = bytes(int(bool(mask & (128 >> i))) for i in range(8))
        slot[15036:15048] = bytes((0, 1, 1)) + flags + bytes((effect,))
        slot[16483:16485] = bytes((1, 1))
        for i, used in enumerate(flags):
            if used:
                slot[15020 + 2 * i] = 0
    return slot


def replay_cases(exe, game, work, seed):
    local = threading.local()
    if runs.coverage_dir:
        keys = (runs.coverage_dir / "blocks.txt").read_text(encoding="ascii").splitlines()
        indices = {int(key.split()[1], 16): i for i, key in enumerate(keys)}

    def check(case):
        name, changes, events, tick, digest = case
        if not hasattr(local, "folder"):
            local.folder = prepare(game, work)
        folder = local.folder
        save = position(seed, **changes)
        (folder / "KING1.SAV").write_bytes(save)
        target = folder / f"frame{tick}.bmp"
        target.unlink(missing_ok=True)
        trace = runs.replay(exe, folder, BOOT + events + f"{tick} f\n{tick+2} q\n")
        if not target.exists():
            raise AssertionError(f"{name} failed to reach frame {tick} in {folder}")
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        if not actual.startswith(digest):
            raise AssertionError(f"{name} at {tick} in {folder}: {actual}")
        target.replace(folder / f"{name}.bmp")
        if runs.coverage_dir and name.startswith("rating-"):
            # The game can already be showing the credits at the checkpoint.
            # Also require the matching branch of the rating calculation.
            level = changes["rating"] // 100
            branch = (0x486E84, 0x486E6B, 0x486E32, 0x486DF4, 0x486DA3, 0x486DB6)[level]
            if not (folder / "blocks.bin").read_bytes()[indices[branch]]:
                raise AssertionError(f"{name} skipped {branch:08x}")
        if dos_file(folder, "KING1.SAV").read_bytes() != save:
            raise AssertionError(f"{name} modified its input slot")
        if runs.coverage_dir and "due" in changes:
            ticks = changes["due"][2]
            hits = (folder / "blocks.bin").read_bytes()
            if hits[indices[0x404F20]] != (ticks == 2) or hits[indices[0x4036AC]] != (ticks == 3):
                raise AssertionError(f"{name} countdown dispatch changed")
        if name.startswith(("calendar-", "project-", "due-")):
            month = changes.get("month", 0) + 1
            if f"date {month//12} {month%12} 0 phase 0 " not in trace:
                raise AssertionError(f"{name} did not advance the calendar")

    if len({r[0] for r in ROUTES}) != len(ROUTES):
        raise AssertionError("Duplicate Emperor replay name")
    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 1)) as pool:
        list(pool.map(check, ROUTES))
    print(f"Verified {len(ROUTES)} additional slot-one replays")
