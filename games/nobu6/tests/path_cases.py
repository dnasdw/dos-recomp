"""Compare the translated shell, drivers, EXEs and resolved LINK overlays."""

from common.tests.paths import AX, CX, DI, DS, DX, SI, put

COUNTS = {0: 86, 1: 574, 2: 1451, 3: 3256, 4: 47878, 5: 3493}
# Empty far callbacks in OPEN, MAIN and END.
RETURN = {3: 0x2F8C, 4: 0x1016, 5: 0x6BE}


def images(port, game):
    for (m, base, *_), data, roots in port.programs(game):
        yield m, base, data, *port.analyze(m, base, data, roots)


def setup(key, block, variant, state, ram):
    m, cs, ip = key
    ds = state[DS]
    if key == (0, 0x200, 0x815):
        # INT 65h reaches this service table only for AH=3..9.
        state[AX] = 0x300
    elif key == (1, 0x300, 0x1BE):
        # Chain the previous INT 66h vector to the driver's empty service.
        put(ram, cs, 0x110, 0x134, cs)
    elif m == 2:
        # Last row or plane of a GRPDRV blit.
        if ip == 0x27DA:
            state[AX] = 1
        if ip in (0x3F0A, 0x4256, 0x440C):
            state[CX] = 0x102
    elif key in ((3, 0xB00, 0xD2D3), (4, 0x1276, 0x475), (5, 0xB00, 0xC3CD)):
        state[DX] = 0
    elif m == 4 and cs == 0x6450 and ip in (0x688, 0x753, 0xF91):
        state[DI] = 0
    elif key == (4, 0x76EF, 0x203):
        state[DX] = 0
    elif key == (4, 0xA153, 0x411):
        state[SI] = 0
    elif m in RETURN and variant == "frame" and block.ops[-1].mnemonic == "call far":
        target = RETURN[m], 0xB00
        operand = block.ops[-1].op1
        if operand.seg == "ds" and operand.base in ("bx", "si", "di"):
            # Pattern-filled objects contain 0101h vtable pointers and indices.
            index = 0x101
            if any(op.mnemonic == "shl" for op in block.ops):
                index *= 4
            if key in ((4, 0x6450, 0x54B), (4, 0x6F3E, 0x1F40)):
                index = state[SI] * 4
            if key in ((4, 0x6450, 0x7C7), (4, 0x2636, 0x5B5A)):
                index = state[DI] * 4
            put(ram, ds, index + operand.disp, *target)
        elif key == (4, 0x2636, 0x1660):
            put(ram, ds, state[SI] + 0xCE, *target)
        elif m == 4 and cs == 0x1640 and ip in (0xEA79, 0xEAB4, 0xF045, 0xF080, 0xF4DA, 0xF83E):
            table = next(op.op2.disp for op in block.ops if op.mnemonic == "mov"
                         and str(op.op1) == "ax" and op.op2.seg == "ds")
            put(ram, ds, table, *target)
