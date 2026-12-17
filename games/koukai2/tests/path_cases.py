"""KOUKAI2 callback tables, drawing parameters and exit continuations."""

from common.tests.paths import BP, DI, DS, SI, SP, SS, mz_images as images, put

COUNTS = {0: 63, 1: 633, 2: 2792, 3: 20910, 4: 2289}
# Each error handler closes the same set of files and then spins. Start
# with the last file already closed, at the real POP BX / RETF epilogue.
EXTRA = {
    "open": [(2, 0x500, 0x8745)],
    "main": [(3, 0x14EA, 0x624F)],
    "main2": [(3, 0x14EA, 0x624F)],
}


def setup(key, block, variant, state, ram):
    m, cs, ip = key
    if variant in EXTRA:
        resume = {"open": 0x8638, "main": 0x132C, "main2": 0x73B6}[variant]
        put(ram, state[SS], state[SP] + 2, resume, cs)
    elif m == 2 and ip == 0x62CB:
        state[SI] = 0
        put(ram, state[DS], 0x920, 80)  # Nonzero interpolation span.
    elif m == 3:
        if cs == 0x14EA and ip == 0x3F7E:
            put(ram, state[SS], state[BP] - 6, 4)
        elif cs == 0x14EA and ip in (0x587D, 0x58A2):
            put(ram, state[DS], 0xBD86, 0)
            put(ram, state[DS], 0xBDA4, 80)
        elif cs == 0x14EA and ip in (0x47A7, 0x48CC):
            put(ram, state[DS], 0xA160, 0x823, 0x500)
        elif cs == 0x24D9 and ip == 0x130B:
            state[DI] = 0
            put(ram, state[DS], 0xAA2A, 0x823, 0x500)
        elif (cs, ip) in {
            (0x500, 0xB8EC), (0x14EA, 0x4F96), (0x14EA, 0x7214),
            (0x14EA, 0xB9EF), (0x14EA, 0xBA9D), (0x24D9, 0x76BD),
            (0x24D9, 0xD6F8), (0x24D9, 0xDAF6), (0x24D9, 0xDFF1),
        }:
            # Use the relocated callback addresses in MAIN's original DGROUP.
            state[DS], state[DI] = 0x3D15, 0
            put(ram, state[DS], 0xBD94, 0)
    elif m == 4 and ip == 0x1635:
        put(ram, state[DS], 0xE00, 0x58A, cs)
