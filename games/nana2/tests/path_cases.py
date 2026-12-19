"""Compare both dispatchers with the driver, EXE and unpacked DOS instructions."""

COUNTS = {0: 303, 1: 6198}


def images(port, game):
    for m, base, data, _, _ in port.images(game):
        code, heads = port.analyze(m, base, data)
        yield m, base, port.unpack(data) if m else data, code, heads


def setup(key, block, variant, state, ram):
    from common.tests.paths import AX, DS, SI, put

    module, cs, ip = key
    if not module:
        if ip == 0x16B:
            # Expire the BIOS tick divider on this interrupt.
            ram[cs * 16 + 0x112] = 1
        elif ip == 0x4DF:
            put(ram, cs, 0x18F, 192)  # MIDI ticks per quarter note
        elif ip == 0xD8C:
            ram[state[DS] * 16 + state[SI]] = 0xF7  # End of SysEx
    elif cs == 0x1306 and ip in (0x49DF, 0x49E4):
        # Last ascending and descending bytes of the LZ dictionary.
        state[AX] = 255 if ip == 0x49DF else 1
    elif cs == 0x1A42 and ip in (0x240B, 0x241B, 0x2DCE, 0x2DDE):
        put(ram, cs, 0x3644, 19, 12)  # map dimensions
