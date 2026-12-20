"""DOS reference comparisons for DUNEPRG and the two HSQ drivers."""

from common.tests.paths import BP, BX, CX, DI, DS, DX, ES, SI, put

COUNTS = {0: 8803, 1: 1561, 2: 445, 3: 290}
# The introduction sets the resource number in MOV AX,imm16 before CALL CB0D.
MUTABLE = {(0, 0x200, 0xA2): (3, 5), (0, 0x200, 0xCB0D): (1, 2)}
EXTRA = {"exit": [(0, 0x200, 0xA2)], "reset": [(0, 0x200, 0xF2DC)]}


def setup(key, block, variant, state, ram):
    module, cs, ip = key
    if module == 3 and ip == 0xBCB:
        # Copy a three-pixel span on the last line before returning.
        state[BP], state[BX] = 1, 1
    if module == 1:
        # Remaining palette entries after SCASB cannot exceed the run start.
        if ip in (0xAF6, 0xAF7):
            state[BX], state[CX] = 8, 2
        if ip == 0xFD2:
            state[BP], state[BX] = 16, 1  # One odd-width row.
        if ip == 0x2519:
            state[DX] = 0x1001  # Nonzero number of fade steps.
    if module != 0:
        return
    if variant == "exit":
        put(ram, cs, 0xA5, 0x1F0)
    elif variant == "reset":
        put(ram, state[DS], 0xF3A6, 0xFF)
        put(ram, state[DS], 0xF38B, 0xFF)
    elif ip == 0x205:
        state[SI] = 1  # First credit.
    elif ip == 0x1CBB:
        state[BP] = 0x316A
    elif ip in (0x736C, 0x7437):
        state[BP], state[DX] = 320, 0xFFFE
    elif ip == 0x7807:
        # Step CMP and LOOPNZ separately to retain the carry flag in Unicorn.
        state[CX] = 1
        block.single_step = True
    elif ip == 0xD5E9:
        put(ram, state[ES], state[SI], 0xFF)
    elif ip == 0xE6A6:
        state[CX] = 100
    elif ip == 0xEE9E:
        put(ram, state[ES], state[DI], 0x8000)
