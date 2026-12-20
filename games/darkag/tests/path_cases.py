"""DARKAG display buffers, font calls and overlay continuations."""

from common.tests.paths import BP, BX, DI, DS, ES, SP, SS, XMS, put

COUNTS = {0: 159, 1: 10873, 2: 435, 3: 390, 4: 1365}
SERVICES = {(0, 0x200, ip): XMS for ip in (0x1E3, 0x4C9, 0x53B)}
EXTRA = {"overlay": [(1, 0x172C, 0x2015)], "ending": [(3, 0x3381, 0x2D9)]}


def setup(key, block, variant, state, ram):
    if key[0] == 4:
        # Publisher CRT far init/exit callback and BLASTER option table.
        if key[1:] in ((0x200, 0x222), (0x200, 0x263)):
            state[BX] = 0x100
            put(ram, state[ES], 0x102, 0x16A, 0x200)
        if key[1:] == (0x46F, 0xAF):
            state[BX] = 0x133
        return
    ss, sp = state[SS], state[SP]
    if key[0] == 1:
        # The display page and ASV output buffer live in expanded memory.
        put(ram, ss, 0x3F50, 0xD000)
    if variant == "overlay":
        put(ram, ss, sp, 0x38AB, 0x172C, state[DS])
    elif variant == "ending":
        put(ram, ss, sp, 0x129)
    elif key == (1, 0x746, 0xD4E7):
        state[DI] = 0xA9A
    elif key == (1, 0x172C, 0x3353):
        put(ram, ss, sp + 4, state[BP])  # POPA restores BP before LEAVE.
