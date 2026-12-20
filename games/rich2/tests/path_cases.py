"""Check paths through the original, relocated SS and RUN programs."""

from common.tests.paths import AX, BP, BX, CX, DS, SI, SS, put

COUNTS = {0: 4494, 1: 15920}
MATH = {0: (0xCB9, 0xBA0, 0xB5F), 1: (0x2932, 0xBA0, 0xB5F)}


def images(port, game):
    for module in range(2):
        (data, _, _), sites = port.unpack(game, module)
        yield module, port.BASE, data, *port.analyze(module, port.BASE, data, sites)


def setup(key, block, variant, state, ram):
    module, cs, ip = key
    if key == (1, 0x359E, 0xD3B):
        put(ram, state[SS], state[BP] + 12, 11025)  # Sound Blaster sample rate
    if cs != (0x628, 0x21BE)[module]:
        return
    # The BASIC heap mover requires a nonzero paragraph count. An empty
    # self-copy would decrement zero to FFFFh before REP MOVSW.
    if ip - 0xCCE * module in (0x45C5, 0x4757, 0x4763, 0x476C):
        state[AX] = 2
    if ip == (0xF96, 0x2592)[module]:
        put(ram, state[DS], state[SI], 0, 0x500)  # BASIC module entry
    elif ip == (0x4343, 0x24CF)[module]:
        put(ram, state[DS], (0x68E, 0x27E8)[module], (0x39E, 0x740)[module])
    elif ip == 0x4AB5 and module:
        state[BX] = 1  # Last digit before the decimal point
    elif ip == (0x42BD, 0x2449)[module]:
        state[CX] = ip + 2  # QuickBASIC error continuation
