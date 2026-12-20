"""RICH3 entry states for the path comparisons."""

from common.dos import checked_file
from common.tests.paths import AX, CX, DS, SI, XMS, put

COUNTS = {0: 14523, 1: 3997}
MATH = {1: (0xC27, 0xBA0, 0xB5F), 0: (0x3013, 0xBA0, 0xB5F)}  # INT 34h..3Bh and segment override 3Ch.
SERVICES = {
    (0, 0x2E15, ip): XMS for ip in (
        0x1729, 0x1751, 0x1776, 0x181F, 0x1879, 0x18D6,
        0x192F, 0x1989, 0x19A6, 0x19C9, 0x1AA0, 0x1AF6,
    )
}


SERVICES.update({(1, 0x5CA, ip): XMS for ip in (0x1385, 0x13AD, 0x13D2, 0x147B, 0x158B)})


def images(port, game):
    data, _, _, sites = port.splash(game)
    yield 1, port.BASE, data, *port.analyze(1, port.BASE, data, sites)
    data, _, _, sites = port.unpack(checked_file(game, "RICH3.DAT", port.HASHES))
    yield 0, port.BASE, data, *port.analyze(0, port.BASE, data, sites)


def setup(key, block, variant, state, ram):
    if key == (1, 0x744, 0x978):
        put(ram, state[DS], 0x555, 0x40)  # SCREEN 8 page size.
        put(ram, state[DS], 0x742, 0x100)
    elif key == (1, 0x744, 0x13CE):
        put(ram, state[DS], state[SI], 0, 0x500)
    elif key == (1, 0x744, 0x3499):
        state[CX] = 0x349B
    elif key == (1, 0x744, 0x351F):
        put(ram, state[DS], 0x1BC, 0x4B)
    elif key == (1, 0xF6A, 0x260):
        state[AX] = 0x0800
    if key[0:2] == (1, 0x744) and key[2] in (0x3787, 0x3871, 0x387D, 0x3882, 0x3888):
        state[AX] = 2  # Nonempty BASIC heap move.
    if key == (0, 0x3388, 0x264):
        state[AX] = 0x0800  # Test the retrace bit.
    elif key == (0, 0x2A7E, 0x1260):
        put(ram, state[DS], state[SI], 0, 0x500)  # BASIC entry at offset 30h.
    elif key == (0, 0x2A7E, 0x22C3):
        state[CX] = 0x232C  # No-op error callback.
    elif key == (0, 0x2A7E, 0x2349):
        put(ram, state[DS], 0x163A, 0x5C7)  # Runtime screen restore.
