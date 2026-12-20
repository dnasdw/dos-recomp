"""Compare each compiled dispatcher with the relocated DOS instructions."""

from common.tests.paths import (
    BP, BX, DI, DS, DX, ES, FLAGS, SI, SS, Runner as PathRunner, defined_flags, put,
)
from ..generate import MATH as VECTORS

COUNTS = dict(enumerate((13877, 2711, 3092, 1982, 3216, 716, 722)))
MATH = {m: (cs, 0x2152, 0x2152) for m, (cs, _) in VECTORS.items()}


def images(port, game):
    for m, base, data, _, _, sites in port.images(game):
        yield m, base, data, *port.analyze(m, base, data, sites)


class Runner(PathRunner):
    def math_operand(self, op, cs, ss, sp):
        # Like PUSHF, INT saves the preceding operation's undefined flags.
        # Compare the rest of the interrupt frame and all defined bits.
        self.pushed.append((ss * 16 + ((sp - 2) & 0xffff), FLAGS & ~defined_flags(self.ops[:-1])))
        return super().math_operand(op, cs, ss, sp)


def setup(key, block, variant, state, ram):
    m, cs, ip = key
    # Borland startup caches DGROUP before clearing the BSS.
    if m <= 4 and cs == (0x6000 if m else 0x500):
        put(ram, cs, 0x28B if m else 0x291, state[DS])
    if m <= 4:
        # Keep the two full-screen buffers clear of the guest code and stack.
        offset = (0x1A47, 0x98, 0x98, 0x96, 0x98)[m]
        put(ram, state[DS], offset, 0, 0x4000, 0, 0x5000)
    # Explicit far initializer and terminator calls read the selected record.
    if (not m and key[1:] in ((0x500, 0x222), (0x500, 0x263))) or (
        1 <= m <= 4 and cs == 0x6000 and ip in (0x21E, 0x25F)
    ):
        put(ram, state[ES], state[BX] + 2, (0x210E, 0x2544, 0x2C9D, 0x3418, 0x42A6)[m], cs)
    if key == (0, 0x500, 0x46FB):
        state[BX] = 0x4716
    # The bar renderer divides by the caller's scale and number of cells.
    if key == (0, 0x1E0A, 0x3C0):
        put(ram, state[DS], 0x3C2C, 100)
    if key == (0, 0x207C, 0x5C5E):
        put(ram, state[DS], state[SI] + 0x2C5B, 100)
    if m in VECTORS and cs == VECTORS[m][0]:
        # Last shift iteration, normalized divisor and valid instruction indices.
        if ip in (0x159, 0x176):
            state[DI] = 1
        if ip == 0x1B05:
            state[DX] = 0x4000
        if ip in (0x500, 0x56A, 0x5CD, 0x636):
            put(ram, state[SS], state[BP] - 14, 0x9000)
            if ip == 0x500:
                state[DI] = 0xFFFF
            if ip == 0x5CD:
                state[SI] = 0xFFFF
        if ip in (0x22EB, 0x230F):
            state[BP] = 0
        if ip == 0x2704:
            state[BX] = 0xFFE6
    # Chain through a compiled timer handler in this same program.
    timers = {3: (0x25DD, 0x250E, 0xAEA), 4: (0x2CD9, 0x2C0A, 0xE54),
              5: (0x1689, 0x15BA, 0x261), 6: (0x169F, 0x15D0, 0x277)}
    if m in timers and ip == timers[m][0]:
        put(ram, cs, timers[m][1], timers[m][2], cs)
