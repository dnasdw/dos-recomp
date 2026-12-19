"""Initial DOS states for compiled-path comparisons."""

from common.tests.paths import DS, put

COUNTS = {0: 15, 1: 410, 2: 4001, 3: 3894, 4: 1104}


def setup(key, block, variant, state, ram):
    module = key[0]
    ds = state[DS]
    # Simulate the allocated offscreen segments for the full-page clears.
    if module == 1:
        put(ram, ds, 0x6AF, 0x5000)
        put(ram, ds, 0x3A9, 0x5000)
    elif module == 4:
        put(ram, ds, 0x9FF, 0x5000)
        put(ram, ds, 0x6F9, 0x5000)
        put(ram, ds, 0xD, 0x6000)
        put(ram, ds, 0x10, 0x5000)
    elif module == 3:
        # FIG uses a party record pointer, then divides its offset by 159.
        put(ram, ds, 0x313A, 0)
        put(ram, ds, 0x2F2B, 0x106)
