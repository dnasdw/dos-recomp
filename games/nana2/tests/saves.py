"""Construct battle saves from the original maps, units and event scripts."""

import struct
from random import Random

from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, x86_const as x

from common.dos import dos_file, word
from ..generate import RESOURCES, expand, images

UNIT = 128
ROSTER = 64 * UNIT
STATE = 2 * ROSTER
TURN = STATE + 0x12
HP = 0x33
XY = 0x21


def resources(game):
    for name in RESOURCES:
        if not name.endswith(".DL1"):
            continue
        data = dos_file(game, name).read_bytes()
        count, table = struct.unpack_from("<HI", data, 8)
        assert table + 16 * count == len(data)
        offset = 16
        for i in range(count):
            entry, size = struct.unpack_from("<12sI", data, table + 16 * i)
            yield entry.rstrip(b"\0 ").decode("ascii"), data[offset:offset + size]
            offset += size
        assert offset == table


def deploy(image, initializer, units, number):
    # The per-stage initializer loads graphics, then tests the reload flag
    # before placing the party with 1A42:0313. Run only that second part
    # on private RAM. This does not enter or change the replay process.
    base = 0x1A420
    start = image.index(b"\x2e\x83\x3e\x38\x36\x00", 0xA420 + initializer, 0xA420 + 0x1C6B)
    uc = Uc(UC_ARCH_X86, UC_MODE_16)
    uc.mem_map(0, 0x100000)
    uc.mem_write(0x10000, image)
    uc.mem_write(0x42870, bytes(units))
    uc.reg_write(x.UC_X86_REG_CS, 0x1A42)
    uc.reg_write(x.UC_X86_REG_SS, 0x9A27)
    uc.reg_write(x.UC_X86_REG_SP, 0x13FC)
    uc.mem_write(0x9A270 + 0x13FC, b"\xfe\xff")
    # Stage 38 calls a random placement routine after positioning the party.
    stop = 0x18D0 if number == 38 else 0xFFFE
    uc.emu_start(0x10000 + start, base + stop, count=2000)
    assert uc.reg_read(x.UC_X86_REG_IP) == stop
    return uc.mem_read(0x42870, ROSTER), uc.mem_read(base + 0x363C, 4)


def scatter(units, tiles):
    # Match 1A42:2D98's requirements for an empty walkable map square.
    width, height = struct.unpack_from("<HH", tiles)
    occupied = {tuple(units[j + XY:j + XY + 2]) for j in range(0, 7 * UNIT, UNIT)}
    free = [(col, row) for row in range(height) for col in range(width)
            if (col, row) not in occupied and not word(tiles, 16 + 128 * row + col * 2) & 0x8000]
    Random(38).shuffle(free)
    for j in range(7 * UNIT, ROSTER, UNIT):
        if units[j] == 2:
            units[j + XY:j + XY + 4] = bytes(free.pop()) * 2


def stages(game, seed):
    """Use the first real save for the seven party records and DOS padding."""
    files = dict(resources(game))
    image = list(images(game))[1][2]
    saves = {}
    maps = {}
    for number in range(1, 44):
        init, name = struct.unpack_from("<HH", image, 0xA420 + 0x1C6B + 8 * number)
        map_name = image[0xA420 + name:0xA420 + name + 8].decode("ascii")
        tiles = expand(image, files[map_name + ".MPD"], 0x2747)
        maps[number] = tiles
        enemies = expand(image, files[f"E2_INI{number:02}.BIN"], 0x2747)
        assert len(enemies) == 2 + word(enemies, 0) * UNIT
        party = bytearray(seed[:7 * UNIT])
        party[::UNIT] = bytes(7)
        units, camera = deploy(image, init, (party + enemies[2:]).ljust(ROSTER, b"\0"), number)
        if number == 38:
            scatter(units, tiles)

        # Resume at the DOS battle opcode after the music selection. Keep
        # both the live roster and the restart snapshot in the save.
        script = f"S{number:02}.AB"
        data = expand(image, files[script], 0x2747)
        battle = bytes((0, 0, number, 0x1D, 0))
        assert data.count(battle) == 1
        pos = data.index(battle)
        track = data[:pos - 1].rsplit(b"\x1b\0", 1)[1] + b".S"
        assert track.decode("ascii") in files and len(track) <= 10
        state = bytearray(seed[STATE:])
        state[4:16] = camera * 2 + tiles[:4]
        struct.pack_into("<H", state, 16, number)
        struct.pack_into("<H", state, 28, pos)
        state[30:36] = script.encode("ascii")
        state[46:56] = track.ljust(10, b"\0")
        saves[number] = units * 2 + state
    assert saves[1] == seed
    return saves, maps


def validate(save, tiles):
    """Keep active units in bounds, on open tiles and in separate squares."""
    assert len(save) == STATE + 62 and save[STATE + 12:STATE + 16] == tiles[:4]
    occupied = set()
    for j in range(0, ROSTER, UNIT):
        if not save[j]:
            continue
        col, row = save[j + XY:j + XY + 2]
        assert col < word(tiles, 0) and row < word(tiles, 2)
        assert (col, row) not in occupied
        occupied.add((col, row))
        # Some original deployments use impassable scenery as fixed positions.
        if save[j + XY:j + XY + 2] != save[ROSTER + j + XY:ROSTER + j + XY + 2]:
            assert not word(tiles, 16 + row * 128 + col * 2) & 0x8000


def write_slot(run, index, save):
    label = bytearray(index)
    label[20:22] = b"%02d" % save[STATE + 16]
    (run / "N2TMR.DAT").write_bytes(label)
    (run / "N2UNT0.DAT").write_bytes(save)


def remove(save, offset):
    save[offset] = 0
    struct.pack_into("<H", save, offset + HP, 0)


def focus(save, col, row):
    left = max(0, min(col - 9, save[STATE + 12] - 19))
    top = max(0, min(row - 6, save[STATE + 14] - 12))
    struct.pack_into("<HH", save, STATE + 4, left, top)
    return (col - left) * 32 + 14, (row - top) * 32 + 14


def position(save, unit, col, row):
    # Current and previous coordinates are adjacent pairs.
    save[unit + XY:unit + XY + 4] = bytes((col, row)) * 2


def duel(source, survivor=False):
    """Place the first enemy in reach, one hit from defeat."""
    save = source.copy()
    hero = next(j for j in range(0, 7 * UNIT, UNIT) if save[j] == 1)
    target, *others = [j for j in range(7 * UNIT, ROSTER, UNIT) if save[j] == 2]
    for j in others[int(survivor):]:
        remove(save, j)
    col, row = save[hero + XY:hero + XY + 2]
    occupied = {tuple(save[j + XY:j + XY + 2]) for j in range(0, ROSTER, UNIT) if save[j]}
    # The first open neighbour by roster order can be a wall on these maps.
    directions = {7: (1, 0), 14: (0, -1), 37: (0, -1)}
    for dx, dy in (directions.get(save[STATE + 16], (0, 1)), (1, 0), (-1, 0), (0, -1)):
        if (0 <= col + dx < save[STATE + 12] and 0 <= row + dy < save[STATE + 14]
                and (col + dx, row + dy) not in occupied):
            break
    else:
        raise ValueError("No space beside the attacker")
    position(save, target, col + dx, row + dy)
    struct.pack_into("<H", save, target + HP, 1)
    save[TURN] = 8
    x, y = focus(save, col, row)
    return save, (x, y), (x + 32 * dx, y + 32 * dy)
