"""Original DOS instruction comparisons for each translated program."""

from common.tests.paths import AX, BX, CX, DS, SI, SP, SS, REGS, Runner as PathRunner, put

COUNTS = {0: 1197, 1: 9625, 2: 915, 3: 687, 4: 530}

# The renderer rewrites just the displacement of CALL at 06B1:4D1E.
DRAW = (1, 0x6B1, 0x4CF1)
MUTABLE = {DRAW: (0x4D1F - DRAW[2], 0x4D21 - DRAW[2])}
EXTRA = {"draw": [DRAW]}


def setup(key, block, variant, state, ram):
    m, cs, ip = key
    if variant == "draw":
        put(ram, cs, 0x4D1F, 0x4DA2 - 0x4D21)
    if m in (2, 3):
        put(ram, cs, 0x178A if m == 2 else 0x1A11, 0xA000)
        if ip in (0xA58, 0xA76, 0xEE1, 0xF0D, 0x91F, 0x92E, 0x93D):
            state[BX] = 0xA000
    if m == 0:
        put(ram, 0x200, 0x23A1, 0xE000)  # EMS page frame
        put(ram, 0x200, 0x4EFC, 0xA000)  # VGA drawing page
    if key[0] == 1:
        put(ram, 0x6B1, 0x5760, 5)  # Five windows to compact on close.
        if cs == 0x6B1:
            # Window rectangle, scroll range and tile positions in a 96-wide map.
            put(ram, cs, 0x6E0F, 0, 192, 0, 160)
            put(ram, cs, 0x8D8C, 96)
            put(ram, cs, 0xEAF3, 1)
            if ip == 0x6B7C:
                put(ram, state[SS], state[SP] + 4, 0x5540)
            if ip == 0x9780:
                put(ram, state[DS], 8, 0x810)
            if ip in (0x989A, 0x98D2):
                put(ram, state[SS], state[SP], 0x810)
            if ip == 0x9AE9:
                state[SI] = 0x810
            if ip == 0xA908:
                put(ram, cs, 0xABBE, 0x810)
        if ip in (0xAAD9, 0x2F66):
            state[BX] = 0x810
        if cs == 0x16B1:
            # Move a two-word entry up the display list.
            put(ram, cs, 0x3712, 0x3740, 0, 2)
            put(ram, cs, 0x8835, 1)
            if ip == 0x782C:
                state[CX] = 0x302
        if cs == 0x2586:
            put(ram, cs, 1, 0x4B, 0x16B1)  # Previous timer.
    if key in ((1, 0x6B1, 0x17B), (1, 0x6B1, 0x165)):
        state[AX] = 0xE000 if key[2] == 0x17B else 0x6800


class Runner(PathRunner):
    def execute(self, key, block):
        if not super().execute(key, block):
            return False
        # After comparing the interrupt requests, supply the resident
        # handlers' return segment to both sides of a continuing path.
        if self.log in ([0x10089], [0x1008A]):
            self.state[AX] = 0xE000 if self.log[0] == 0x10089 else 0x6800
            self.uc.reg_write(REGS[AX], self.state[AX])
        return True
