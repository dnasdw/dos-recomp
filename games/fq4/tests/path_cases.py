"""FQ4 setup, XMS calls, font opens and the exit path."""

from common.tests.paths import CX, DS, DX, SP, SS, XMS, put

COUNTS = {0: 815, 1: 812, 2: 13187}
SERVICES = {
    **{(1, 0x200, ip): XMS for ip in (0x34E, 0x380, 0x3A6, 0x3DA)},
    **{(2, 0xA59, ip): XMS for ip in (0xF974, 0xF99E, 0xF9BC, 0xF9DA, 0xF9F5, 0xFA04, 0xFA13)},
}
EXTRA = {"far": [(0, 0x200, 0x244), (0, 0x200, 0x285)], "exit": [(2, 0xA59, 0xF90E)]}


def images(port, game):
    for m, base, data, _, _ in port.images(game):
        code, heads = port.analyze(m, base, data)
        if m:
            # Match the port's documented read-only font-open policy.
            pos = 0x42F if m == 1 else (0xA59 - base) * 16 + 0xFA5C
            data = bytearray(data)
            assert data[pos-1:pos+1] == b"\xB0\x02"
            data[pos] = 0
        yield m, base, data, code, heads


def setup(key, block, variant, state, ram):
    if variant == "far":
        state[DX] = 0x100  # Nonzero initializer type selects a far call.
    elif variant == "exit":
        put(ram, state[SS], state[SP] + 4, 0x20C6, 0xA59)
    elif key == (1, 0x5FF, 0x81B):
        state[CX] = 0x68  # First music driver command.
    elif key[0:2] == (2, 0x1A58) and key[2] in (0x70E6, 0x755E, 0x7991, 0x7BE3, 0x7E93, 0x8098):
        put(ram, state[DS], 0xA9F6, 0x80)  # Release the input wait.
    elif key == (2, 0x1A58, 0x2AFE):
        # SS:7000 is the output, so keep the return address elsewhere.
        state[SP] = 0x7100
        put(ram, state[SS], state[SP], 0x103)
