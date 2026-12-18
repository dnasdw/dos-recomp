"""Expected dispatcher inventory, including the two resident COM images."""

from common.tests.paths import AX, BX, CX, DS, DX, ES, SP, SS, put

COUNTS = {0: 46, 1: 1148, 2: 40, 3: 289, 4: 546, 5: 393, 6: 6801, 7: 292, 8: 189}


EXTRA = {"dispatch": [
    (0, 0x200, 0x1E0), (1, 0x300, 0x244), (1, 0x300, 0x285), (2, 0x270, 0x2C),
    (3, 0x1300, 0x930), (3, 0x1300, 0x943), (4, 0x1400, 0x244), (4, 0x1400, 0x285),
    (5, 0x1400, 0xEEB), (8, 0x1400, 0x728),
]}


def setup(key, block, variant, state, ram):
    if key in ((3, 0x1300, 0x73F), (3, 0x1300, 0x3CA)):
        # The timer restores the interrupted stack before chaining to INT 1Ch.
        put(ram, state[SS], state[SP] + 16, 0x202)
        put(ram, 0x1300, 0x982, state[SS], 0x7100)
        put(ram, state[SS], 0x7100, 0x930)
        put(ram, 0x1300, 0xB62, 0x97A, 0x1300)
    m, cs, ip = key
    if m == 6:
        # Map workspace, text escape, list dimensions and sprite width.
        put(ram, cs, 0x9872, 0x4000)
        if ip == 0x85D:
            state[AX] = 0x5C31
        if ip in (0x8638, 0x8639):
            put(ram, cs, 0x81BE, 0x0A0C)
            put(ram, cs, 0x81B4, 0x40)
        if ip == 0xD55B:
            state[BX] = 1
        if ip in (0xF2B4, 0xF2AE, 0xF2A8):
            state[CX] = 0x1010
    if m == 7 and ip == 0x71:
        state[CX] = 16
    if variant == "dispatch":
        dispatch(m, cs, ip, state, ram)


def dispatch(m, cs, ip, state, ram):
    if m == 0 and ip == 0x1E0:
        state[BX], state[DS] = 5, cs  # exit command
    if m in (1, 4) and ip in (0x244, 0x285):
        ram[state[ES]*16 + state[DX]] = 1  # far CRT entry
    if m == 2 and ip == 0x2C:
        state[AX] = 0x5000
    if m == 3:
        if ip in (0x930, 0x943):
            ram[cs*16 + (0xB6A if ip == 0x930 else 0xB6B)] = 1
    if (m, ip) in ((5, 0xEEB), (8, 0x728)):
        state[CX] = 0xA440  # double-byte character
