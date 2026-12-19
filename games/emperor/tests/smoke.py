"""Skip the film by right clicking, then enter the difficulty dialog."""

import hashlib
import struct

from common import replay as runs

from ..generate import package_assets

BOOT = "100 m 315 250 2\n130 m 315 250 0\n"
MENU = "b08156218c38af81f21bbaf9071dbde6cea7dfefdcd7b6c74d4a89e56aceeb31"
DIFFICULTY = "cc90b2009046419a3966c75678a924f0dac467ed644f05692054cc886e537757"


def click(t, x, y, button=1):
    return f"{t-4} m {x} {y} 0\n{t} m {x} {y} {button}\n{t+5} m {x} {y} 0\n"


def frame(run, t, expected):
    actual = hashlib.sha256((run / f"frame{t}.bmp").read_bytes()).hexdigest()
    if actual != expected:
        raise AssertionError(f"Frame {t} in {run}: {actual}")


def prepare(game, work):
    run = runs.directory(work, "emperor-")
    package_assets(game, run)
    return run


def title(run):
    """Compare the actual planar display to the first FLC byte-run frame."""
    flc = (run / "TITLE.FLC").read_bytes()
    offset, = struct.unpack_from("<I", flc, 80)
    _, kind, chunks = struct.unpack_from("<IHH", flc, offset)
    if kind != 0xF1FA:
        raise AssertionError("Missing title frame")
    pos = offset + 16
    for _ in range(chunks):
        size, kind = struct.unpack_from("<IH", flc, pos)
        if kind == 15:
            break
        pos += size
    else:
        raise AssertionError("Missing title byte runs")
    pos += 6
    bmp = (run / "frame100.bmp").read_bytes()
    start, = struct.unpack_from("<I", bmp, 10)
    if struct.unpack_from("<IIHH", bmp, 18) != (640, 480, 1, 24):
        raise AssertionError("Unexpected title display format")
    # The DAC is fading. Each original index must still map to exactly one
    # colour, and all sixteen colours must be distinct.
    palette = {}
    for y in range(480):
        row = bytearray()
        pos += 1  # obsolete packet count
        while len(row) < 640:
            count, = struct.unpack_from("b", flc, pos)
            pos += 1
            if count > 0:
                row.extend(flc[pos:pos + 1] * count)
                pos += 1
            elif count < 0:
                row.extend(flc[pos:pos - count])
                pos -= count
            else:
                raise AssertionError("Empty FLC run")
        if len(row) != 640:
            raise AssertionError("Invalid title row")
        pixel = start + (479 - y) * 640 * 3
        for x, index in enumerate(row):
            rgb = bmp[pixel:pixel + 3]
            if palette.setdefault(index, rgb) != rgb:
                raise AssertionError(f"Title pixel mismatch at {x}, {y}")
            pixel += 3
    if set(palette) != set(range(16)) or len(set(palette.values())) != 16:
        raise AssertionError("Title palette collapsed")


def check(exe, game, work):
    run = prepare(game, work)
    runs.replay(exe, run, "100 f\n" + BOOT + "280 f\n" + click(290, 345, 375) + "370 f\n372 q\n")
    title(run)
    frame(run, 280, MENU)
    frame(run, 370, DIFFICULTY)
