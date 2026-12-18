"""Long, menu-driven replays. All offsets below are relative to save slot one."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import struct

from common.replay import replay
from .smoke import START, campaign, click, select_ruler, stage

LOAD = START + click(11000, 310, 216) + click(12000, 310, 150)


def advance(end, start=15000, interval=900):
    return ''.join(click(t, 350, 280, 2) for t in range(start, end - 140, interval))


def select_side(saved, faction):
    data = bytearray(saved)
    struct.pack_into('<HB', data, 13, faction * 64, faction)
    return data


def siege(may, faction, manual, last_city=False):
    data = select_side(may, faction)
    # 1400:4ED7 checks bit 2 of the player's army before offering command.
    if manual:
        for unit in range(0x22C0, 0x4280, 64):
            if data[unit] & 0x80 and data[unit + 1] == faction:
                data[unit] &= ~4
    # One movement tick until contact. The unit positions, map pointers and
    # route table all come from the May save.
    data[0x2583] = 1
    if not last_city:
        data[0x23C3] = 1
        return data
    # Faction 11 has only city 3 left. Keep the capital and city count in sync.
    ruler = 0x80 + 11 * 64
    data[ruler + 3] = 3
    data[ruler + 0x23] = 1
    for city in range(192):
        owner = 0x8C0 + 32 * city + 1
        if city != 3 and data[owner] == 11:
            data[owner] = 24  # neutral
    for unit, troops, strength in ((0x3580, 6, 1), (0x2580, 8000, 200)):
        struct.pack_into('<H', data, unit + 4, troops)
        for squad in range(6):
            data[unit + 41 + 4 * squad] = strength
    return data


def field_battle(may, faction, challenge):
    data = siege(may, faction, True)
    # Intercept the attackers one row north of the city. The occupancy map
    # uses a 384-byte stride and a segment:offset pointer in the unit record.
    unit = 0x3580
    assert data[unit + 18] == 17
    data[unit + 18] -= 1
    segment = struct.unpack_from('<H', data, unit + 28)[0]
    struct.pack_into('<H', data, unit + 28, segment - 24)
    if challenge:
        # 1400:A34F scores the two commanders using the attributes read at 9C29.
        for officer in (11, 75):
            pos = 0x42C0 + 32 * officer + 17
            data[pos:pos + 2] = bytes((15, 6))
    return data


def embassy(saved, relations=183, pending=None):
    data = bytearray(saved)
    # Xun You is officer 63. His post and the host faction's envoy index
    # are the two fields written by 1400:6BB3. Relations are directional.
    data[0x80 + 64 + 42] = 63
    data[0x42C0 + 32 * 63 + 23] = 3
    data[0x681] = data[0x698] = relations
    if pending is not None:
        # The first four-byte pending order is due on the next daily pass.
        assert data[0x30:0x32] == bytes(2) and data[0x52C0:0x52C4] == bytes(4)
        data[0x52C0:0x52C4] = bytes((pending, 1, 0, 0 if pending == 7 else 255))
    return data


def choose(t, offset):
    # The DOS selector warps the pointer after each move beyond rows 100..131.
    return ''.join(f'{t + i*100} m 0 {96 if offset < 0 else 140} 0\n'
                   for i in range(abs(offset))) + click(t + 600, 0, 116)


def confirm(t):
    return f'{t} m 0 96 0\n{t+40} m 0 131 1\n{t+150} m 0 131 0\n'


def top(column):
    return LOAD + click(14200, 660, 166) + click(15000, 358 + 48 * column, 196)


def row(t, index=0):
    y = 112 + 16 * index
    return click(t, 105, y) + click(t + 400, 105, y)


def sort_list(x=53, y=94):
    columns = (10, 77, 131, 174, 213, 250, 298, 15)
    return (''.join(click(17200 + 350*i, x + dx, y) for i, dx in enumerate(columns))
            + click(20200, x-14, y+160) + click(20600, x-14, y+24) + click(21000, x-14, y+8)
            + click(21400, x+20, y+21) + click(22000, x+20, y+21) + click(23000, 390, 280))


def scenarios(saved, may):
    # Let the intro finish, including the wait on INT 1Ch after the music stops.
    yield 'opening', saved, click(5100, 500, 240), 115000
    yield 'months', saved, LOAD + advance(720000), 720000
    yield 'fourth', saved, campaign(3, 2) + advance(600000), 600000
    custom = select_ruler() + click(14500, 350, 255)
    keys = [(310, 190), (310, 155), (246, 230), (360, 212), (311, 250), (464, 369),
            (240, 369), (276, 287), (362, 197), (290, 247), (380, 312), (430, 199),
            (496, 197), (350, 280)]
    yield 'rename', saved, custom + ''.join(click(15500 + i*430, x, y) for i, (x, y) in enumerate(keys)), 22300
    yield 'cancel', saved, custom + click(16000, 0, 0, 2), 17500
    field = (LOAD + advance(23500) + click(24000, 565, 380) + click(24800, 565, 380)
             + click(25500, 550, 375) + click(26200, 566, 365) + click(26900, 560, 380)
             + advance(88000, 28000))
    yield 'field', field_battle(may, 14, False), field, 88000
    for side in (11, 14):
        yield f'duel-{side}', field_battle(may, side, True), field, 88000
        controls = [(560, 385), (516, 257), (585, 320), (190, 192),
                    (591, 285), (200, 175), (510, 320)]
        battle = (LOAD + advance(23500)
                  + ''.join(click(24000 + 1000*i, x, y) for i, (x, y) in enumerate(controls))
                  + ''.join(click(t, 150, 256, 2) for t in range(31500, 148000, 900)))
        yield f'battle-{side}', siege(may, side, True), battle, 150000
        yield f'siege-{side}', siege(may, side, True, True), LOAD + advance(80000), 80000
    yield 'defeat', siege(may, 11, False, True), LOAD + advance(40000), 40000
    # Pick the garrison or city at Yi, then order Zhang He to attack Zhuo.
    garrison = LOAD + click(14500, 4128, 312)
    yield 'city', select_side(may, 11), garrison + choose(16300, -1) + click(18100, 0, 0, 2), 18900
    dispatch = garrison + choose(16300, 0) + row(17900) + row(19100)
    yield 'dispatch', select_side(may, 11), (dispatch + click(21100, 3952, 280) + confirm(22900)
                                             + advance(32100, 24000)), 32100
    # Compare messages with no envoy, with an envoy, and at the low and high
    # ends of the relationship scale. The player replies from the modal menu.
    for order in (3, 5):
        for answer in (-1, 0):
            script = (LOAD + click(16500, 350, 280, 2) + click(17500, 350, 280, 2)
                      + click(19000, 350, 280, 2) + choose(23000, answer) + confirm(25000)
                      + click(26200, 225, 192) + confirm(27000) + advance(40000, 28000, 700))
            yield f'reply-{order}-{answer}', embassy(saved, pending=order), script, 40000
    for order in (6, 7):
        for relations in (128, 228):
            yield f'order-{order}-{relations}', embassy(saved, relations, order), LOAD + advance(44000), 44000
    for option in (0, 1):
        script = (top(0) + choose(16000, option) + row(17500) + row(19500, 1)
                  + row(20500, 1) + confirm(22000) + advance(40000, 22600, 500))
        for relations in ((128, 228) if option else (128,)):
            yield f'envoy-{option}-{relations}', embassy(saved, relations), script, 40100
    # Diplomacy, appointments, armies and cities. The army lists need a
    # populated field army, so use the later save for those two cases.
    for menu, options in ((0, 5), (1, 4), (4, 2), (5, 2)):
        for option in range(-1, options - 1):
            script = top(menu) + choose(16000, option)
            if menu == 0 and option in (-1, 2):
                script += sort_list()
            else:
                script += (row(17500) + row(19000) + row(20500, 1) + confirm(22000)
                           + click(23000, 280, 200, 2) + click(24000, 315, 250, 2)
                           + click(25000, 325, 250, 2))
            yield f'menu-{menu}-{option}', select_side(may, 11) if menu == 4 else saved, script, 25600
    for menu in (3, 6, 7):
        yield f'list-{menu}', saved, top(menu) + sort_list(), 23500
    for option in (-1, 2):
        yield f'scroll-{option}', saved, top(0) + choose(16000, option) + sort_list(56, 96), 25100
    tax = ''.join(click(16600 + j*500, 264, y) for j, y in enumerate((165, 181, 197, 213, 165, 181)))
    yield 'finance', saved, top(2) + tax + click(21000, 280, 225, 2), 22000
    yield 'ruler', saved, LOAD + click(14200, 692, 166), 15500
    yield 'recenter', saved, (LOAD + click(14200, 724, 166) + click(15900, 855, 250)
                              + click(16900, 855, 250, 2) + click(17900, 724, 166)), 18900
    yield 'navigate', saved, (LOAD + click(14200, 724, 166) + click(15500, 540, 135)
                              + click(16400, 525, 210) + click(17100, 590, 212)
                              + click(18000, 724, 166)), 18500


def extended(exe, game, work, saved):
    run = stage(game, work)
    save = run / 'SAVE.DAT'
    save.write_bytes(saved)
    orders = (LOAD + advance(129600) + click(130000, 757, 166) + click(130900, 375, 158)
              + click(131700, 310, 150) + '132300 f 0 0 1\n')
    trace = replay(exe, run, orders)
    may = save.read_bytes()
    assert trace.count('rb+ SAVE.DAT') == 4 and may[0x56C0:] == saved[0x56C0:]
    assert (may[0], may[4], may[0x2581], may[0x3581]) == (19, 5, 14, 11)

    def play(case):
        label, data, events, end = case
        folder = stage(game, work)
        (folder / 'SAVE.DAT').write_bytes(data)
        if label == 'defeat':
            events += '21000 f 0 0 8\n'
        if label in ('menu-4-0', 'menu-5-0'):
            events += '18600 f 0 0 2\n'
        # Insert snapshots in chronological order even in long replays.
        lines = events.splitlines() + [f'{end} f 0 0 1']
        events = '\n'.join(sorted(lines, key=lambda line: int(line.split()[0]))) + '\n'
        trace = replay(exe, folder, events, timeout=240)
        assert 'frame 1 module 6' in trace and '0200:0174' not in trace, label
        assert (folder / 'SAVE.DAT').read_bytes() == data, label
        frame = (folder / 'frame1.raw').read_bytes()
        assert len(frame) == 640 * 480 * 4 and len(set(frame)) > 4, label
        if label == 'opening':
            assert all(f'rb OPEN_S{i}.DAT' in trace for i in range(1, 7))
        elif label in ('fourth', 'rename', 'cancel'):
            assert 'rb SINARIO.DAT' in trace, label
        else:
            assert 'rb SAVE.DAT' in trace and 'rb MMAP.MCH' in trace, label
        if label.startswith(('battle-', 'siege-', 'field', 'duel-', 'dispatch')):
            assert 'rb BATTLE.MAP' in trace and 'rb BATTLE.DAT' in trace, label
        if label == 'defeat':
            assert 'exit 6 4c01' in trace and 'frame 8 module 8' in trace
            assert 'rb GAMEOVER.DAT' in trace and trace.count('load 5\n') == 2
            frame = (folder / 'frame8.raw').read_bytes()
        if label in ('menu-4-0', 'menu-5-0'):
            frame = (folder / 'frame2.raw').read_bytes()
        digest = sha256(frame).hexdigest()
        print(label, folder.name, digest, flush=True)
        return label, digest

    with ThreadPoolExecutor(max_workers=4) as pool:
        frames = dict(pool.map(play, scenarios(saved, may)))
    assert frames['defeat'] == '6abf793c63d8370037d6339942f7128eede0ec2092cb2f0f4573643fe5fa3d2b'
    assert frames['duel-14'] == '4ab1a0cf0e1985c49f29fa9380c38485fe7722070099476f13c5f805b1096d61'
    assert frames['rename'] == '56f0b0cc88555cbd622cdf0742e50d85c97f027f833620d3029c330ff3234f42'
    assert frames['dispatch'] == '962e9c4839af181995467d1dadc64ab6ff927c1788b52e41fa9710d4e80d3512'
    assert frames['battle-14'] == 'cb5692f7245bbc2f2ca1a36142d41455fbdd5e8cfebcab24dee74c208714766d'
    assert frames['menu-4-0'] == '9507b6c5d6b3017934f513cd148c047404b9f1f209bb0f801b512fb1921f598b'
    assert frames['menu-5-0'] == '3290c82a1ca4b0d7a1a7398898354fcf35f8043ea9c5042161ffc553ab0aeb33'
