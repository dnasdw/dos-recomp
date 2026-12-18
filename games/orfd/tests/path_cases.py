"""Check the emitted APPARE dispatchers against the relocated DOS instructions."""

from common.tests.paths import AX, BP, BX, DI, DS, SI, SP, SS, put
from common.tests.paths import mz_images as images

COUNTS = {0: 540, 1: 684, 2: 8265, 3: 6900, 4: 1772, 5: 1176, 6: 809, 7: 355}


def setup(key, block, variant, state, ram):
    module, cs, ip = key
    if module == 0 and cs == 0x244:
        # Font and sample copies use a 16 KiB EMS page, outside APPARE.
        put(ram, state[SS], state[BP] - 4, 0xE000)
    if key == (0, 0x2F7, 0x20D):
        state[BX] = 60  # timer frequency
    if (cs, ip) in ((0x314A, 0xC5), (0x2107, 0x301D)):
        put(ram, state[SS], state[BP] - 4, 12)
    if (cs, ip) in ((0x2107, 0x224F), (0x29D6, 0x2492)):
        # Two sprites at distinct X coordinates for slope interpolation.
        state[SI] = 0
        put(ram, state[SS], state[SP] + 4, 0)
        put(ram, state[DS], 0x9D28, 1)
        put(ram, state[DS], 0x9E1A, 12, 16)
        put(ram, state[DS], 0x9E9E, 24, 24)
    if block.ops[0].mnemonic == "ror" and str(block.ops[0].op1) == "ah":
        state[AX] = 0x201
    sparse = {(0x2092, 0xF71): 0xFF0, (0x2996, 0x5F47): 0x5F6C,
              (0x1A20, 0xFF0): 0x10B5}
    if (cs, ip) in sparse:
        state[BX] = sparse[cs, ip]
    last = block.ops[-1]
    if variant == "frame" and last.mnemonic == "call far" and last.op1.base == "bx":
        # Select the first descriptor, including calls that recompute BX.
        state[SI] = state[DI] = 0
        if module == 5:
            put(ram, state[DS], 0x3B4, 0)
            put(ram, state[DS], 0x1F1C, 0)
        elif module == 4 and last.op1.disp == 0x20:
            put(ram, state[DS], 0x1FA2, 0)
        elif module == 3 and last.op1.disp == 0x465C:
            put(ram, state[DS], 0xD604, 0)
        elif (module == 3 and last.op1.disp != 10) or (
                module == 4 and last.op1.disp >= 0x28):
            state[DS] = {3: 0x337E, 4: 0x1F30}[module]
