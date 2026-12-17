"""Compare the DOS launcher and the image it prepares with both dispatchers."""

from common.tests.paths import DS, SI, XMS, put
from ..generate import MAIN, SOUND, XMS_CALLS

COUNTS = {0: 28, 1: 3381}
SERVICES = {(1, MAIN, ip): XMS for ip in XMS_CALLS}


def setup(key, block, variant, state, ram):
    if key == (1, SOUND, 0x27E):
        ram[SOUND * 16 + 0x127] = 1  # Sixteenth tick chains to the saved BIOS vector.
    elif key == (1, SOUND, 0x5E2):
        put(ram, SOUND, 0x12E, 384)  # Ticks per quarter note in M01.M.
        at = state[DS] * 16 + state[SI]
        ram[at:at+3] = (500000).to_bytes(3, "big")
    elif key in ((1, SOUND, 0x855), (1, SOUND, 0x12B2)):
        ram[state[DS] * 16 + state[SI]] = 0xF7  # End of SysEx.


def images(port, game):
    shell, main = port.images(game)
    for m, base, data, _, _ in (shell, main):
        if m:
            data = port.loaded_image(shell[2], data)
        yield m, base, data, *port.analyze(m, base, data)
