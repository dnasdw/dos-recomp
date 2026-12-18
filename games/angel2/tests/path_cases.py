"""Angel II launcher, writable operands and hardware interrupt frames."""

from common.tests.paths import DS, SP, SS, put

COUNTS = {
    0: 8, 1: 156, 21: 1714, 23: 2000, 25: 1844, 27: 1932,
    29: 11208, 33: 1497, 35: 1307, 37: 1779, 44: 1009, 46: 1157,
}

# The unpacked overlay is available before GO executes. Check the original
# CALL frames at the skipped unpacker and the native overlay load request.
SERVICES = {(1, 0x200, 0x2F5): 0, (1, 0x200, 0x313): 0x70000}
# Battle rendering modifies the count in PUSH DI / MOV CX,imm16.
MUTABLE = {(29, 0x960, ip): (2, 4) for ip in (0xE4F4, 0xE5A9)}


def images(port, game):
    for m, base, data, _, _ in port.patched_images(game):
        yield m, base, data, *port.analyze(m, base, data)


def setup(key, block, variant, state, ram):
    if key[0] == 0:
        state[DS] = key[1]  # PLAY.COM's entry address is in its own segment.
    elif key[0] == 1:
        put(ram, state[DS], 0x744, 0x950)  # Overlay PSP.
        put(ram, 0x200, 0x2A8, 0, 0x960)
    elif variant == "frame" and block.ops[-1].mnemonic == "iret":
        if any(op.mnemonic == "pop" and str(op.op1) == "ss" for op in block.ops):
            put(ram, state[SS], state[SP], state[SS])
