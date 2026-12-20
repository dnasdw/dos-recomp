"""Compare the resident programs and the statically placed overlays."""

from common.tests.paths import BP, BX, ES, SP, SS, put

COUNTS = {0: 69, 1: 3139, 2: 20525, 3: 3494}


def setup(key, block, variant, state, ram):
    module, cs, ip = key
    if not module:
        return
    # Return-only callback in the Borland startup segment.
    callback = (0x147, 0x200)
    if cs == 0x200 and ip in (0x210, 0x251):
        put(ram, state[ES], state[BX] + 2, *callback)
    elif cs == 0x200 and ip == (0, 0x3F9, 0x4A3, 0x3F9)[module]:
        # One atexit record.
        put(ram, (0, 0x2265, 0x54FF, 0x249F)[module], 0xAE, 1, *callback)
    elif cs == (0, 0x1063, 0x1A1B, 0x11BF)[module] and block.ops[-1].mnemonic == "call far":
        # Indirect CTMIDI calls take the normal far frame, including CS.
        ds = (0, 0x193E, 0x3F14, 0x1B78)[module]
        put(ram, ds, (0, 0x1BC, 0x1C2, 0x1C4)[module], *callback)
    elif cs == 0x200 and ip == (0, 0x5D85, 0x7312, 0x5DCF)[module]:
        # Exception cleanup reconstructs SS:SP, EFLAGS and the far return.
        put(ram, state[SS], state[BP] - 0x8E, state[SP], 0, state[SS])
        put(ram, state[SS], state[BP] - 0x92, 0x202, 0)
        put(ram, state[SS], state[BP] - 0x9A, callback[0], 0, callback[1])
    elif key == (2, 0x200, 0x4D77):
        state[BX] = 0x51D7
    elif (cs, ip) in ((0xFED, 0x4AF), (0x1D47, 0x4BB), (0x1148, 0x4B7)):
        state[BX] = 1  # Final byte of the cursor shift loop.
    elif len(block.ops) > 1 and block.ops[-1].mnemonic == "retf" and block.ops[-2].mnemonic == "leave":
        # Graphics functions save a second BP after establishing their frame.
        for n, op in enumerate(block.ops):
            if op.mnemonic == "pop" and str(op.op1) == "bp":
                put(ram, state[SS], state[SP] + 2 * n, state[BP])
                put(ram, state[SS], state[BP] + 2, *callback)
                break
