"""Compare native paths in each image against its relocated DOS instructions."""

from common.tests.paths import AX, BP, BX, DI, DS, ES, SI, SS, put

COUNTS = {0: 63, 1: 636, 2: 1706, 3: 30688, 4: 2035}


def images(port, game):
    for (m, base, data, _, _), sites in port.prepare(game):
        yield m, base, data, *port.analyze(m, base, data, sites)


def setup(key, block, variant, state, ram):
    m, cs, ip = key
    if key == (4, 0x900, 0x3321):
        # Remaining rows of a 16-row strip, targeting the scratch segment.
        put(ram, state[SS], state[BP] + 0x12, state[ES], 8)
    if m != 3:
        return
    if (cs, ip) == (0x900, 0x2D39):
        state[AX] = 0x3E80  # First scanline of the lower page.
    elif (cs, ip) == (0x900, 0x7B58):
        state[SI] = 2
        put(ram, state[SS], state[BP] - 4, 4)
    elif (cs, ip) == (0x900, 0x569A):
        put(ram, state[DS], state[BX] + 0x10, 0x539E, cs)
    elif (cs, ip) == (0x900, 0x56D2):
        put(ram, state[DS], state[SI] + 0x14, 0x539E, cs)
    elif (cs, ip) in {
        (0x18F1, 0x7146), (0x18F1, 0xF765), (0x28B5, 0x6E7C),
        (0x28B5, 0x9698), (0x381B, 0x3A0A),
    }:
        # Use the relocated DGROUP tables, with a valid callback index.
        state[DS], state[AX], state[DI] = 0x5495, 0, 1
        put(ram, state[DS], 0x2706, 0)
        put(ram, state[DS], 0xA9E7, 0)
