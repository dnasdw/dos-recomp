"""SWDA entry states for the path comparisons."""

from common.tests.paths import BP, DS, DX, ES, SI, DI, put

COUNTS = {0: 113, 1: 640, 2: 4656, 3: 4057}


def setup(key, block, variant, state, ram):
    module, cs, ip = key
    ds = state[DS]
    if module == 1:
        # MEO clears a 64K off-screen page, supplied by the allocator.
        put(ram, ds, 0x6B3, 0x5000)
        put(ram, ds, 0x3AD, 0x5000)
    elif module == 2:
        # RPG:029B reads an offset and a nonzero record width from its bank.
        put(ram, ds, 0x718B, 0x1000)
        put(ram, ds, 0x501, 0)
        put(ram, 0x5000, 0, 0x20, 0x20)
        put(ram, 0x5000, 0x20, 1, 8)
        if ip == 0x3291:
            put(ram, state[ES], state[DI], 0x2424)
        elif ip == 0x640F:
            put(ram, ds, state[SI], 0x2424)
        elif ip == 0x57A5:
            state[BP], state[DX] = 8, 1
    elif module == 3:
        # FIG divides the selected position relative to cell 011Dh.
        put(ram, ds, 0x22D1, 0)
        put(ram, ds, 0x2104, 0x1BC)
        put(ram, ds, 0x23AC, 0x1BD)

    # Supply the previous IRQ handler and a no-op far audio callback.
    if (module, ip) == (2, 0x6CE4):
        put(ram, cs, 0x6CE0, 0x14F7, 0x101F)
    elif (module, ip) == (3, 0x5D12):
        put(ram, cs, 0x5D0E, 0x14F5, 0xF22)
    elif (module, cs, ip) == (2, 0x1183, 0x3F6):
        put(ram, ds, 0x7919, 0x4E, cs)
    elif (module, cs, ip) == (3, 0x1086, 0x3F4):
        put(ram, ds, 0x4A89, 0x4C, cs)
