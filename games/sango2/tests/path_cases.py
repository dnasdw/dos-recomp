"""Feed aligned driver images and synchronous XMS calls to the DOS path checker."""

from common.tests.paths import (
    AX, BP, BX, CX, DS, DX, EFLAGS, ES, SS, XMS, Runner as PathRunner, put,
)

RUNTIME = (0x332, 0xCA8, 0xD91, 0xC61, 0x6EC, 0xC6E, 0x334C, 0x2044, 0xD67, 0x80F)

COUNTS = dict(enumerate((711, 3084, 3483, 2795, 871, 1980, 16793, 8639, 2650, 1159)))
SERVICES = {(0, 0x28D, ip): XMS for ip in (0x41, 0x78, 0xAE, 0x122, 0x19A, 0x1C4)}


def images(port, game):
    for module, base, data, _, _ in port.images(game):
        yield module, base, *port.prepare(module, base, data)


class Runner(PathRunner):
    def reference(self, key, block):
        # XOR leaves AF undefined. The CPU test copies FLAGS into BX and CX.
        # Start it independently when an earlier instruction left AF set.
        m, cs, ip = key
        if cs == RUNTIME[m] and ip == 0xB1 and self.state[EFLAGS] & 0x10:
            return False
        return super().reference(key, block)


def setup(key, block, variant, state, ram):
    module, cs, ip = key
    if module in (1, 2) and cs == 0x600:
        # Source and destination of the two full-screen Move operations.
        put(ram, state[DS], 0xB918, 0, 0x5000, 0, 0x6000)
    if module == 8 and cs == 0x600:
        put(ram, state[DS], 0x910C, 0, 0x5000)
        put(ram, state[DS], 0x56B4, 0, 0x6000)
        if ip == 0x1F2:
            state[AX], state[DX] = 0, 0x5000
    if key == (8, 0xD67, 0xFA8):
        state[CX] = 1
    if ip == 0x8A and block.raw.startswith(b"\xf7\xd0\xf7\xd2"):
        # Delay calibration divides the complemented counter by 55.
        state[DX] = 0xFFFF
    if cs == RUNTIME[module] and ip == 0x178:
        state[ES], state[BX] = cs, 0xD6
    if ip in (0xAC8, 0xAE0) and block.raw.startswith(b"\xb8\x1a\x00\xf7"):
        put(ram, state[SS], state[BP] - 0x104, 0)
        put(ram, state[DS], block.ops[3].op2.disp & 0xFFFF, 0xBB if module == 3 else 0xA3, cs)
    if ip in (0x20F, 0x23C) and module in (1, 2, 3, 5, 6, 7):
        # The filter reads the driver's resolution and aspect ratio.
        put(ram, cs, 0x75, 0x200, state[DS])
        put(ram, state[DS], 0x202, 319, 199, 319, 199, 9000, 7000)
