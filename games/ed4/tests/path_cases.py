"""Compare the compiled dispatchers with the DOS bytes from each overlay."""

from common.tests.paths import BP, BX, CX, DI, DS, ES, SI, SP, SS, put
from ..generate import MAP_CS, SHELL

COUNTS = {0: 65, 1: 196, 2: 14, 3: 475, 4: 1067, 5: 7588, 6: 629, 7: 503, 8: 1405, 9: 6}


def images(port, game):
    maps = port.scripts(game)
    for m, base, data, _, _ in port.programs(game):
        parts, code, heads = port.analyze_images(m, base, data, maps)
        # Materialize the relocated loader and non-overlapping map routines
        # at their actual guest addresses for the shared DOS path runner.
        if len(parts) > 1:
            memory = bytearray(max((cs - base) * 16 + len(blob) for cs, blob, _ in parts))
            memory[:len(data)] = data
            for (cs, ip), op in code.items():
                seg, blob, _ = parts[op.image_part]
                src = (cs - seg) * 16 + ip
                pos = (cs - base) * 16 + ip
                memory[pos:pos + op.length] = blob[src:src + op.length]
            data = memory
        yield m, base, data, code, heads


EXTRA = {"menu_exit": [(4, SHELL, 0x1118)]}


def setup(key, block, variant, state, ram):
    if key[1] == MAP_CS and block.ops[-1].mnemonic == "retf":
        put(ram, state[SS], state[SP], 0xCDF9, SHELL)
    _, cs, ip = key
    ds, ss = state[DS], state[SS]
    actor = 0xB66 + 4 * 0x4A
    if key == (0, 0x200, 0x158):
        ram[cs * 16 + 0x111] = 1  # Chain to the previous timer vector.
    elif key == (0, 0x200, 0x1BF):
        put(ram, ss, state[SP], 0x14D, cs, 0x202)
    elif variant == "menu_exit":
        put(ram, ss, state[SP], 0x10E9)
    elif key == (5, SHELL, 0xC14):
        # The divide exception handler advances the saved IP by two.
        put(ram, ss, state[SP], 0xA9B4, cs, 0x202)
    elif key[0] == 5 and cs == SHELL:
        if ip in (0x1E05, 0x1E09):
            put(ram, ds, 0x5C80, actor)
        elif ip == 0x1F1B:
            state[SI] = actor
        elif ip == 0x2307:
            put(ram, ss, state[BP] + 5, 4)
        elif ip == 0x2692:
            state[BX] = actor
        elif ip == 0x3473:
            put(ram, ss, state[BP] + 2, actor)
        elif ip == 0x3614:
            state[DI] = actor
        elif ip == 0x4DA7:
            put(ram, ds, 0x173D, 0)
            put(ram, ds, 0x5D28, actor)
        elif ip == 0x7583:
            state[CX] = 0x100
        elif ip == 0xA974:
            put(ram, ds, state[DI] + 0x29, 4)
    elif key[0] == 8 and cs == 0x400 and ip in (0x222, 0x263):
        put(ram, state[ES], state[BX] + 2, 0x2FF, cs)
