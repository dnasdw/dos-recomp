"""DOS comparison fixtures for the driver, Borland CRT and battle data."""

from common.tests.paths import AX, BP, BX, CX, DS, ES, SP, SS, put

COUNTS = {0: 1196, 1: 1108, 2: 10774, 3: 1114, 4: 2738}
# Also exercise the other successor once its predecessor has already been covered.
EXTRA = {"dispatch": [(2, 0xAAF, 0x956), (2, 0x1DF1, 0x39CD),
                      (2, 0x1DF1, 0x592E), (3, 0x826, 0x1FF8)]}
SWITCHES = {
    (1, 0x823, 0x44): 0x8D,
    (2, 0x147E, 0x5FC): 0x6DB,
    (2, 0x1B76, 0x368): 0x455,
    (2, 0x1C9C, 0x39B): 0x41C,
    (3, 0x7B6, 0x4B): 0x94,
}
# DS, atexit count, empty cleanup function, far initializer.
CRT = {
    1: (0xD76, 0x4D2, 0x1EFB, 0x2541),
    2: (0x45A1, 0x532, 0x44E7, 0x5AB1),
    3: (0xB1B, 0xB2, 0x14F7, 0x1910),
}


def setup(key, block, variant, state, ram):
    module, cs, ip = key
    ss, bp = state[SS], state[BP]
    if key in ((2, 0x1DF1, 0x5943), (3, 0x826, 0x200D)):
        # int86x writes PUSH BP / INT 21h / POP BP / RETF on the stack.
        put(ram, ss, bp - 4, bp - 14, ss)
        put(ram, ss, bp - 14, 0xCD55, 0x5D21, 0xCB)
    if variant not in ("frame", "dispatch"):
        return
    if module == 4:
        if ip == 0x3C44:
            # Provide a far-return stub for the XMS entry.
            put(ram, cs, 0x36BA, 0x350, cs)
        if ip in (0x2663, 0x3628, 0x5391, 0x53C0):
            put(ram, ss, state[SP] + (6 if ip == 0x53C0 else 4), bp)
        return
    if module == 0:
        if ip in (0x1765, 0x17CB):
            state[DS] = cs
            state[BX] = 0x4203
        return
    if key in SWITCHES:
        state[BX] = SWITCHES[key]
    ds, count, cleanup, init = CRT[module]
    if str(block.ops[-1]) == "call far word es:[bx+0x2]" and cs in (0x859, 0x1DF1, 0x826):
        put(ram, state[ES], 2, init, cs)
    if key in ((1, 0x859, 0x1F16), (2, 0x1DF1, 0x4502), (3, 0x826, 0x1512)):
        put(ram, ds, count, 1, cleanup, cs)
    # POPA must restore the frame pointer consumed by LEAVE.
    if block.ops[-1].mnemonic in ("ret", "retf"):
        sp = state[SP]
        for op in block.ops:
            if op.mnemonic == "popa":
                put(ram, ss, sp + 4, bp)
                break
            if op.mnemonic in ("pop", "popf"):
                sp += 2
    if key in ((2, 0x1DF1, 0x592E), (3, 0x826, 0x1FF8)):
        state[AX] = 0x25
    if key == (2, 0x1DF1, 0x39CD):
        put(ram, cs, 0x3784, 2)  # XMS transfer dispatch
    if key == (2, 0x1DF1, 0x1F9F):
        state[CX] = 0x100
    # Nonzero maximum, current value and divisor in combat calculations.
    if cs == 0xAAF and ip in (0x91C, 0x95E):
        put(ram, 0x25C6, 0xFB, 100, 50, 7)
    if key == (2, 0xAAF, 0xCAE):
        put(ram, ss, bp - 14, 0, state[DS])
        put(ram, state[DS], 8, 50, 100)
    if cs == 0x17E9 and ip in (0x2CF4, 0x2CFC):
        put(ram, ss, bp - 16, 0, state[DS])
        put(ram, state[DS], 6, 4)
        put(ram, ss, bp + 14, 0, state[ES])
