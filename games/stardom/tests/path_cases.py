"""Compare translated paths with the relocated DOS instructions."""

from common.tests.paths import CX, DS, SI, put

COUNTS = {0: 12320, 1: 13200}
MATH = {0: (0x35DA, 0xBA0, 0xB5F), 1: (0x373C, 0xBA0, 0xB5F)}


def images(port, game):
    for module in range(2):
        (data, _, _), sites = port.unpack(game, module)
        yield module, port.BASE, data, *port.analyze(module, port.BASE, data, sites)


def setup(key, block, variant, state, ram):
    module, cs, ip = key
    if cs != (0x2E69, 0x2FC2)[module]:
        return
    shift = module * 0x1B0
    if ip == (0x1042, 0x1036)[module]:
        put(ram, state[DS], 0x1D26 + shift, 256)  # EGA memory in KiB
        put(ram, state[DS], 0x1A2F + shift, 128)  # page size
    elif ip == (0x1EE8, 0x1F7A)[module]:
        put(ram, state[DS], state[SI], 0, 0x500)  # BASIC entry at offset 30h
    elif ip == (0x5095, 0x5127)[module]:
        state[CX] = (0x5097, 0x5129)[module]  # error continuation
    elif ip == (0x511B, 0x51AD)[module]:
        put(ram, state[DS], 0x1692 + shift, 0x5C7)  # runtime exit
