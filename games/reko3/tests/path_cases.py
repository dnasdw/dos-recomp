"""REKO3 driver and overlay entry states for DOS comparisons."""

from common.tests.paths import AX, BP, CX, DI, DS, SI, SP, SS, mz_images, put

COUNTS = {0: 126, 1: 581, 2: 1451, 3: 204, 4: 3250, 5: 15101, 6: 3284}


def images(port, game):
    for m, base, data, code, heads in mz_images(port, game):
        if m == 3:
            # TF-DED patches the divisor in MOV BX,imm16 from the image header.
            data = bytearray(data)
            put(data, 0, 0x577, 80)
        yield m, base, data, code, heads


def setup(key, block, variant, state, ram):
    m, cs, ip = key
    if m == 0:
        # INT 18h carries the graphics driver entry six bytes past its vector.
        put(ram, 0, 0x60, 0x100, 0x6000)
        put(ram, 0x6000, 0x106, 0x768, cs)
    elif m == 1 and ip == 0x1C0:
        put(ram, cs, 0x110, 0x136, cs)
    elif m == 2:
        # Finish a single row/plane on entry to each GRPDRV inner loop.
        if ip == 0x27DA:
            state[AX] = 1
        elif ip in (0x31AC, 0x4272, 0x4C09, 0x505F):
            state[CX] = 1
        elif ip in (0x3F0A, 0x4256, 0x440C):
            state[CX] = 0x102
    elif m == 5:
        if (cs, ip) == (0xB00, 0x211C):
            # TF-SSC restores the saved SS:SP before returning to its caller.
            put(ram, cs, 0x1B86, state[SS], state[SP])
        elif (cs, ip) in ((0x17F6, 0xBAE), (0x17F6, 0xBD3)):
            put(ram, state[DS], state[DI] + 0x20, 0)
        elif (cs, ip) == (0x27F2, 0x973A):
            put(ram, state[SS], state[BP] - 1, 0)
            put(ram, state[SS], state[BP] - 0x17, 0xFF)
        elif (cs, ip) == (0x27F2, 0xBB5A):
            state[SI] = 1
        elif (cs, ip) == (0x37F0, 0x1AE3):
            state[SI], state[DI] = 0x10, 0
