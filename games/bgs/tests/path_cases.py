"""Initial DOS states for compiled basic-block paths."""

from common.tests.paths import AX, BP, BX, DI, DS, DX, EFLAGS, ES, SI, SP, SS, XMS, put
from ..generate import ROOTS

COUNTS = {
    0: 61, 1: 1128, 2: 1858, 3: 938, 4: 101, 5: 1693, 6: 1215, 7: 4123,
    8: 8597, 9: 1827, 10: 8423, 11: 1397, 12: 982,
}
SERVICES = {(0, 0x200, 0x2CD): XMS}
SERVICES.update({(2, 0x7BC, ip): XMS for ip in (0x41, 0x6A, 0x88, 0xB7)})
for module, cs, alloc in (
    (5, 0x229A, 0x40), (6, 0x22D6, 0x43), (7, 0x2E06, 0x40),
    (8, 0x3A6D, 0x46), (9, 0x248B, 0x3E), (10, 0x3A49, 0x48), (11, 0x2216, 0x42),
):
    for delta in (0, 0x31, 0x67):
        if module != 10 or delta != 0x31:
            SERVICES[module, cs, alloc + delta] = XMS


EXTRA = {
    "branches": [
        *((0, 0x200, ip) for ip in (0x19F, 0x1E4, 0x229, 0x26E, 0x1B3, 0x1F8, 0x23D, 0x282)),
        (1, 0x260, 0x215), (2, 0x260, 0x215), (3, 0xC00, 0x248),
        (4, 0xE50, 0x72F), (5, 0x2011, 0x65),
    ]
}


def setup(key, block, variant, state, ram):
    module, cs, ip = key
    if module in (1, 2) and cs == 0x260 and ip in (0x1800, 0x1836):
        # int86x writes PUSH BP / INT n / POP BP / RETF at BP-14.
        bp, ss = state[BP], state[SS]
        put(ram, ss, bp - 4, bp - 14, ss)
        put(ram, ss, bp - 14, 0xCD55, 0x5D10, 0x00CB)

    bp, ss, ds = state[BP], state[SS], state[DS]
    if module == 0:
        # DOS can reject EXEC or report an unexpected child status.
        if ip in (0x19F, 0x1E4, 0x229, 0x26E):
            state[EFLAGS] |= 1
        elif ip in (0x1B3, 0x1F8, 0x23D, 0x282):
            state[BX] = 1
    elif key == (1, 0x57E, 0x50A):
        # FLI chunk size includes its four-byte length field.
        put(ram, ss, bp - 8, 0, ds, 0x400, ds)
        put(ram, ds, 0x400, 12)
        put(ram, ss, bp + 6, 0, state[ES])
    elif key == (1, 0x57E, 0x58E):
        state[DI] = 248
        put(ram, ss, bp + 6, 0, ds, 0, state[ES])
    elif module == 2 and cs == 0x260 and ip in (0x41, 0x6D, 0x75, 0x81, 0x99, 0x196D):
        # The Borland startup code stores DGROUP before clearing its BSS.
        put(ram, 0x260, 0x291, 0x837)
    elif module == 4:
        if cs == 0xC1C and ip in (0xC3, 0xFD):
            state[SI] = state[ES]
        if cs == 0xE50 and ip == 0x72F:
            # Seven command-tail bytes supplied by BGS.COM to SHL.
            start = state[ES] * 16 + 0x82
            ram[start:start+7] = ram[0x155E0:0x155E7]
    elif module in (5, 11) and cs == 0x2000 and ip == (0xF1 if module == 5 else 0xF8):
        put(ram, ss, state[SP], 0x57, cs)
    elif key == (5, 0x2011, 0x65):
        state[DX] = 15
    elif key == (5, 0x2011, 0xFD):
        put(ram, ss, bp + 2, 0x78, cs)
    elif key == (7, 0x2000, 0x7905):
        # Item zero, ten gold per unit, fifty gold on hand.
        state[AX] = 0
        put(ram, ss, bp - 14, 0)
        put(ram, ds, 0x7AC, 10)
        put(ram, ds, 0x972, 50, 0)
        put(ram, ds, 0x1E, state[ES])
    elif key in ((8, 0x2000, 0xB633), (10, 0x2000, 0xB3F5)):
        put(ram, ss, bp - 32, 0)
        put(ram, ds, 0x36, state[ES])
        put(ram, state[ES], 0x3CCC + 0x30, 10)
        put(ram, ds, 0xF6, 50, 0)

    # Supply an earlier guest handler for chained interrupts. ICATCH hooks
    # IRQ0 after the music driver. The other hooks use a PUSHF/far CALL too.
    if 5 <= module <= 11 and block.ops[-1].mnemonic == "call far" and any(
        op.mnemonic == "pushf" for op in block.ops
    ) and (cs, ip) in ROOTS[module]:
        segment, offset = ROOTS[module][-1 if module == 6 else 3]
        if cs != segment:
            dgroup = {5: 0x27C2, 6: 0x2611, 7: 0x332E, 8: 0x3F95,
                      9: 0x29B2, 10: 0x3F71, 11: 0x273E}[module]
            put(ram, dgroup, block.ops[-1].op1.disp & 0xFFFF, offset, segment)

    # Nonzero CRT initialization record types select a far callback.
    if module in (1, 2, 3) and ip in (0x215, 0x256, 0x248, 0x289):
        state[DX] = 0x100
        put(ram, state[ES], 0x100, 1, 0x32D if module == 3 else 0x2FF, cs)
