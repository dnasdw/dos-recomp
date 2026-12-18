"""SAN486 driver loops, object callbacks and overlay entry states."""

from common.tests.paths import AX, BP, BX, CX, DS, ES, SI, SS, put

COUNTS = {0: 92, 1: 686, 2: 1600, 3: 3053, 4: 51166, 5: 3990}
EXTRA = {"failed": [(5, 0xE73, 0x37B7)]}
# Empty far callbacks in OPEN, MAIN and END.
RETURN = {3: 0x1222, 4: 0x394E, 5: 0x1400}


def images(port, game):
    for (m, base, *_), data, roots in port.programs(game):
        yield m, base, data, *port.analyze(m, base, data, roots)


def setup(key, block, variant, state, ram):
    m, _cs, ip = key
    ds, ss, bp = state[DS], state[SS], state[BP]
    if m == 2:
        # Finish one plane/row of a GRP600C graphics operation.
        if ip == 0x2A01:
            state[AX] = 1
        elif ip in (0x43CD, 0x4D5E, 0x51A5):
            state[CX] = 1
        elif ip in (0x407D, 0x43B1, 0x4567):
            state[CX] = 0x102
    elif variant == "failed":
        state[AX] = 0
    elif key == (4, 0x1BDE, 0xE03F):
        state[SI] = 4
        put(ram, ss, bp - 2, 16)
    elif key == (4, 0x8C74, 0x6E82):
        put(ram, ds, 0xAC26, state[ES])
        put(ram, state[ES], 0x31E, 10, 20, 30, 40)
    elif m in RETURN and variant == "frame" and block.ops[-1].mnemonic == "call far":
        target = RETURN[m], 0xB00
        operand = block.ops[-1].op1
        if key in ((3, 0xE54, 0x5804), (4, 0x1BDE, 0x6740), (5, 0xE73, 0x7B20)):
            put(ram, ss, bp + 6, 0x400)
            put(ram, ds, 0x400, 0x500)
            put(ram, ds, 0x500, *target)
        elif key == (4, 0x2BD2, 0x24E5):
            state[AX] = 0
        elif key == (4, 0x85F9, 0x5D40):
            state[SI] = 0
        elif key == (5, 0xE73, 0xF4):
            put(ram, ds, 0x20E4, 0x400)
            put(ram, ds, 0x400, 0)
        elif operand.seg == "ds" and operand.base in ("bx", "si", "di"):
            # A pattern-filled object has a 0101h virtual table pointer.
            put(ram, ds, 0x101 + operand.disp, *target)
        elif key == (4, 0xF91, 0x14EE):
            put(ram, ss, bp - 0x22, *target)
        elif key == (4, 0x2BD2, 0xDC6):
            put(ram, ds, state[BX] + 5, *target)
