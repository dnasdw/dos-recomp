"""Taikou entry states for the path comparisons."""

from common.tests.paths import AX, DS, mz_images, put

COUNTS = {0: 62, 1: 686, 2: 1946, 3: 27147, 4: 2112}


def images(port, game):
    for m, base, data, code, heads in mz_images(port, game):
        # The transparent blitter copies a two-byte operation from the
        # mode table into three empty slots before dispatching a scanline.
        blit = (0, 0, 0x273A, 0x802, 0xD0)[m]
        if blit:
            data = bytearray(data)
            for ip in (blit, blit + 11, blit + 22):
                assert data[ip:ip+2] == b"\0\0"
                data[ip:ip+2] = data[blit+26:blit+28]
        yield m, base, data, code, heads


def setup(key, block, variant, state, ram):
    if key == (3, 0x2170, 0x1B6F):
        state[AX] = 2  # Both AL and the quotient 10 / AL must be nonzero.
    if key in ((3, 0x500, 0x9757), (3, 0x500, 0x9F7E)):
        put(ram, state[DS], 0xCFC8, 0, 100)  # Nonempty slider range.
    if key == (4, 0x500, 0x6521):
        put(ram, state[DS], 0x430, 0x1B36, 0x500)  # END's RETF callback.
    if variant == "frame" and key == (3, 0x2170, 0x9BD5):
        put(ram, state[DS], 0xBE32, 0)
        put(ram, state[DS], 0x3D, 0)
