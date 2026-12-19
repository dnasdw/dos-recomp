"""Normal title-menu starts and battle saves. Times are in replay milliseconds."""

from .saves import HP, ROSTER, STATE, TURN, UNIT, XY, duel, focus, position, remove
from .smoke import click, load, menu, move, title


def advance(start, end, step=300):
    return [e for t in range(start, end, step) for e in click(t, duration=80)]


def end_turn(t):
    return click(t, button=2) + click(t + 500) + click(t + 1000)


def battle():
    return load() + click(29300)


def attack(hero, target):
    return battle() + click(30500, *hero) + click(31400, *hero) + click(32400, *target)


def objective(source, col, row, step, horizontal=0):
    save = source.copy()
    hero = next(j for j in range(0, 7 * UNIT, UNIT) if save[j] == 1)
    for j in range(7 * UNIT, ROSTER, UNIT):
        if save[j] == 2 and tuple(save[j + XY:j + XY + 2]) in ((col, row), (col + horizontal, row + step)):
            remove(save, j)
    position(save, hero, col + horizontal, row + step)
    save[TURN] = 7
    x, y = focus(save, col, row)
    inputs = battle() + click(31100, x + 32 * horizontal, y + 32 * step)
    inputs += click(32400, x, y) + click(33700, x, y)
    return save, inputs + advance(35000, 56000)


def menus(saves):
    first = saves[1]
    for i in range(2):
        inputs = menu(9800, i + 1) + title() + click(22500) + advance(23700, 54000)
        yield f"lcd{i}", first, inputs, 29000
    yield "quit", first, title() + menu(23000, 3) + click(23700), 28000
    bounds = title() + move(22700, 320, 152) + menu(23300, 4) + move(24100, 320, 152)
    yield "bounds", first, bounds + click(25000, button=2), 24800
    yield "locked", first, title() + menu(23000, 2) + click(23600, duration=150), 26000
    empty = title() + move(23000) + click(23300) + move(24100) + click(24600)
    yield "empty", first, empty + click(26000) + click(26800, button=2), 25000
    for i in range(1, 7):
        cmd = battle() + click(30800, button=2) + menu(31200, i) + click(32200)
        yield f"menu{i}", first, cmd + click(34000) + click(35000), 38900 if i == 2 else 32900
    inputs = title() + move(22900, 360, 200) + move(23400, 270, 200) + move(24000)
    yield "horizontal", first, inputs + click(24800) + click(26000) + click(27500), 31000
    save = saves[24].copy()
    x, y = focus(save, 0, 14)
    yield "enemy24", save, battle() + click(30900, x, y) + click(32000, x, y, 2) + click(33800), 32800
    for i, point in enumerate(((304, 204), (260, 177), (340, 356))):
        yield f"status{i}", first, battle() + click(30800, *point, 2) + click(33200), 31700
    for i in (11, 39, 42):
        inputs = battle() + click(31000, button=2) + menu(31500, 4) + click(32600)
        for t, x, y in ((34000, 315, 190), (35500, 310, 4), (37100, 350, 360),
                        (39000, 480, 180), (40000, 22, 22)):
            inputs += move(t, x, y)
        yield f"map{i}", saves[i], inputs + click(41000, 260, 212) + click(42500, button=2), 40400
    for i in (21, 39, 43):
        inputs = battle() + click(31000, button=2) + menu(31500, 4) + click(32600)
        inputs += click(34000, 310, 4, duration=2300) + click(37500, 310, 365, duration=2400)
        yield f"pan{i}", saves[i], inputs + click(41000, 275, 170, button=2), 40000
    for command in (2, 3):
        cmd = battle() + click(30800, button=2) + menu(31200, command) + click(32200)
        for action, selection in (("decline", []), ("empty", move(33200)),
                                  ("back", click(33300, button=2))):
            inputs = cmd + selection + click(34300) + move(35300) + click(36400) + click(37500)
            yield f"file{command}-{action}", first, inputs, 34900
    cmd = battle() + click(30800, button=2) + menu(31200, 6) + click(32200)
    yield "cancel6", first, cmd + click(33600, button=2) + click(35100, button=2), 34300
    cmd = battle() + click(30400, 310, 202) + click(31200, 341, 331) + click(32300, 341, 331)
    yield "undo1", first, cmd + click(33600, button=2) + click(35000, button=2), 34400
    cmd = battle() + click(30400, 310, 202) + click(31200, 341, 331)
    yield "undo-move", first, cmd + click(31800, 341, 331, button=2), 35300


def battles(saves):
    for number, save in saves.items():
        yield f"turn{number}", save, battle() + end_turn(30700) + advance(32700, 56500), 57000

    # The same unedited save as the campaign test. Move four squares, then attack.
    inputs = load() + click(29300, duration=60)
    for t, x, y in ((30400, 310, 202), (31200, 341, 331), (32300, 341, 331),
                    (33600, 341, 365), (34800, 320, 200)):
        inputs += click(t, x, y, duration=60)
    yield "move", saves[1], inputs, 34000
    for number, h, dx, dy in ((1, 1, 0, -1), (1, 1, 1, 0), (1, 1, -1, 0), (24, 4, -1, 0)):
        save = saves[number].copy()
        if number == 1:
            position(save, UNIT, 9, 7)
        col, row = save[h * UNIT + XY:h * UNIT + XY + 2]
        x, y = focus(save, col, row)
        position(save, 7 * UNIT, col + dx, row + dy)
        inputs = attack((x, y), (x + dx * 32, y + dy * 32)) + advance(33800, 55000)
        yield f"party{number}-{dx}-{dy}", save, inputs, 33000

    # The second AI pass runs only below five remaining enemies.
    for count in (4, 5):
        save = saves[24].copy()
        for j in range((7 + count) * UNIT, ROSTER, UNIT):
            if save[j] == 2:
                remove(save, j)
        yield f"few{count}", save, battle() + end_turn(30700) + advance(32700, 70000), 40000

    for number, turns in ((9, (1, 2, 9)), (17, (14, 15)), (36, (15, 16)), (42, (60, 61))):
        for turn in turns:
            save = saves[number].copy()
            save[TURN] = turn
            if number == 9:
                save[TURN + 2] = min(6, max(0, turn - 2))
            inputs = battle() + end_turn(30700) + advance(32700, 95000, 220)
            yield f"t{number}-{turn}", save, inputs, 67000

    for number, x, y, step in ((8, 10, 0, 1), (8, 11, 11, -1), (20, 5, 4, 1),
                               (25, 9, 0, 1), (33, 9, 6, 1)):
        yield f"exit{number}-{x}", *objective(saves[number], x, y, step), 34600
    yield "exit39", *objective(saves[39], 19, 8, 0, -1), 34600
    yield "approach39", *objective(saves[39], 18, 8, 0, -1), 34600
    for number, x, y in ((8, 9, 5), (25, 9, 1)):
        yield f"spot{number}-{x}", *objective(saves[number], x, y, 1), 34600

    for number in (1, 11, 19, 43):
        save = saves[number].copy()
        for j in range(0, ROSTER, UNIT):
            if save[j] == 1:
                save[j + HP:j + HP + 2] = b"\x01\0"
        inputs = battle()
        for t in (30500, 53000, 78000, 104000, 130000):
            inputs += end_turn(t) + advance(t + 2000, t + 21000)
        yield f"loss{number}", save, inputs, 108000

    save, _, _ = duel(saves[41])
    save[6 * UNIT + HP:6 * UNIT + HP + 2] = b"\x01\0"
    save[7 * UNIT + HP] = save[7 * UNIT + HP + 2]
    yield "break41", save, battle() + end_turn(31000) + advance(32500, 93000), 46000


def abilities(saves):
    # Heal a badly wounded ally and another only one point below maximum.
    for hp in (1, 19):
        save = saves[14].copy()
        save[HP] = hp
        x, y = focus(save, 8, 19)
        yield f"heal{hp}", save, attack((x, y), (x + 32, y)) + advance(33800, 57000), 35500
    save = saves[14].copy()
    save[HP] = 19
    position(save, UNIT, 7, 19)
    x, y = focus(save, 8, 19)
    inputs = battle() + click(30500, x - 32, y) + click(31400, x, y)
    inputs += click(32400, x, y) + click(33800, x + 32, y) + advance(35000, 56000)
    yield "move-heal", save, inputs, 34200

    # Party members 2 and 3 have different damage and range rules.
    for number, h, dx, dy in ((14, 2, 0, 1), (14, 3, -2, 0), (14, 3, 2, 0),
                              (17, 2, 0, -1), (17, 3, 0, -2)):
        save = saves[number].copy()
        col, row = save[h * UNIT + XY:h * UNIT + XY + 2]
        x, y = focus(save, col, row)
        position(save, 7 * UNIT, col + dx, row + dy)
        save[7 * UNIT + HP] = 1
        inputs = attack((x, y), (x + dx * 32, y + dy * 32)) + advance(33800, 51000)
        yield f"skill{number}-{h}-{dx}-{dy}", save, inputs, 35100

    save = saves[14].copy()
    save[STATE + 2:STATE + 4] = b"\xff\xff"  # battle animation enabled
    x, y = focus(save, 10, 19)
    position(save, 8 * UNIT, 10, 20)
    yield "anime14-2", save, attack((x, y), (x, y + 32)) + advance(33800, 55000), 33100

    for number, caster in ((10, 18), (19, 7)):
        save = saves[number].copy()
        hero = next(j for j in range(0, 7 * UNIT, UNIT) if save[j])
        col, row = save[hero + XY:hero + XY + 2]
        focus(save, col, row)
        for j in range(7 * UNIT, ROSTER, UNIT):
            if save[j] == 2 and j != caster * UNIT:
                remove(save, j)
        position(save, caster * UNIT, col, row + (1 if number == 19 else -1))
        inputs = battle() + end_turn(30700) + advance(33000, 60000)
        yield f"cast{number}-1", save.copy(), inputs, 36600
        save[STATE + 2:STATE + 4] = b"\xff\xff"
        yield f"ec{number}", save, inputs, 36600


def missions(saves):
    # Enemy phase callbacks compare the active unit's position with a
    # boundary. Put the runner or escorted party at that boundary.
    for number, unit, col, row in ((5, 7, 0, 8), (9, 28, 8, 0), (14, 7, 0, 19), (20, 7, 9, 13),
                                   (21, 27, 8, 46), (24, 7, 14, 0), (28, 25, 0, 5),
                                   (28, 25, 3, 5), (33, 23, 9, 30), (34, 7, 0, 7)):
        save = saves[number].copy()
        save[TURN] = 9
        if number == 9:
            save[TURN + 2] = 6
            remove(save, 24 * UNIT)
        for k in range(3 if number == 21 else 1):
            position(save, (unit + k) * UNIT, col + k, row)
        focus(save, col, row)
        offset = col if number == 28 else 0
        yield f"npc{number}-{offset}", save, battle() + end_turn(30700) + advance(33000, 88000), 38600

    for number, runner, col, row in ((3, 19, 12, 0), (9, 28, 8, 1), (36, 7, 27, 16)):
        save = saves[number].copy()
        save[TURN] = 9
        for j in range(7 * UNIT, ROSTER, UNIT):
            if save[j] == 2 and j not in (runner * UNIT, 8 * UNIT):
                remove(save, j)
        position(save, runner * UNIT, col, row)
        focus(save, col, row)
        inputs = battle()
        for t in (30700, 54000, 79000):
            inputs += end_turn(t) + advance(t + 2000, t + 21700)
        yield f"escort{number}", save, inputs, 45200

    save = saves[3].copy()
    remove(save, 19 * UNIT)
    save[TURN] = 9
    yield "later3", save, battle() + end_turn(30700) + advance(33000, 85000), 39600

    for turn in (5, 6):
        save = saves[11].copy()
        save[TURN] = turn
        save[7 * UNIT] = 2  # the randomly placed enemy is still alive
        position(save, 7 * UNIT, 4, 3)
        yield f"guard{turn}", save, battle() + end_turn(30700) + advance(32700, 95000, 220), 40900

    for flag in (0, 1):
        save = saves[14].copy()
        save[TURN] = 7
        save[TURN + 2] = flag
        position(save, 0, 5, 11)
        focus(save, 5, 11)
        yield f"trap{flag}", save, battle() + end_turn(30700) + advance(33000, 68000), 39800

    # Rescue each of the six allies from different directions, then the last one.
    for col, row in ((1, 4), (10, 3), (13, 4), (16, 3), (7, 4), (9, 6)):
        yield f"ally{col}-{row}", *objective(saves[20], col, row, 1), 34600
    save, inputs = objective(saves[20], 5, 4, 1)
    for k in (1, 2, 3, 4, 6):
        old = (k + 13) * UNIT
        save[k * UNIT] = 1
        position(save, k * UNIT, *save[old + XY:old + XY + 2])
        save[old] = 0
    yield "last-ally20", save, inputs, 41800

    for number, escort in ((21, 27), (29, 21)):
        save = saves[number].copy()
        j = escort * UNIT
        col, row = save[j + XY:j + XY + 2]
        focus(save, col, row)
        save[j + HP:j + HP + 2] = b"\x01\0"
        for j in range(8 * UNIT, ROSTER, UNIT):
            if save[j] == 2:
                remove(save, j)
        position(save, 7 * UNIT, col, row + (1 if number == 21 else -1))
        yield f"protect{number}", save, battle() + end_turn(31000) + advance(33000, 74000), 37800

    # Occupy one or both ends of the bridge before the escort moves.
    for count in (1, 2):
        save, inputs = objective(saves[33], 9, 25, 1)
        for k in range(count):
            position(save, (1 + k) * UNIT, 5 + k * 8, 30)
        position(save, 23 * UNIT, 9, 29)
        for j in range(7 * UNIT, ROSTER, UNIT):
            if save[j] == 2:
                remove(save, j)
        inputs = [e for e in inputs if e[0] < 35000] + end_turn(35500) + advance(37500, 76000)
        yield f"bridge33-{count}", save, inputs, 41800

    # Stage 38 has three real targets and many decoys. Retry and decline.
    for k in (7, 8, 9, 10):
        save = saves[38].copy()
        x, y = focus(save, 10, 9)
        if k < 10:
            for j in range(7, k):
                remove(save, j * UNIT)
        target = k * UNIT
        position(save, 36 * UNIT, *save[target + XY:target + XY + 2])
        position(save, target, 10, 10)
        inputs = attack((x, y), (x, y + 32))
        yield f"find{k}", save, inputs + advance(33800, 65000), 34600
        if k == 10:
            inputs += click(35000) + move(36800) + click(37400) + advance(39400, 62000)
            yield "decline-retry", save, inputs, 39150


def outcomes(saves):
    save = saves[3].copy()
    position(save, 7 * UNIT, 21, 0)
    focus(save, 22, 0)
    yield "pursuit3", save, battle() + end_turn(30700) + advance(32700, 65000), 42000

    # Let the final civilian leave, then follow the script into the next battle.
    for number, unit, col, row in ((3, 19, 10, 5), (9, 28, 8, 1), (28, 25, 1, 5)):
        save = saves[number].copy()
        save[TURN] = 9
        for j in range(7 * UNIT, ROSTER, UNIT):
            if j != unit * UNIT and save[j]:
                remove(save, j)
        position(save, unit * UNIT, col, row)
        focus(save, col, row)
        yield f"safe{number}", save, battle() + end_turn(30700) + advance(32700, 157000, 170), 40000

    save, inputs = objective(saves[8], 11, 11, -1)
    save[UNIT] = save[2 * UNIT] = 0
    inputs = [e for e in inputs if e[0] < 35000] + advance(35000, 149000, 170)
    yield "forest1", save, inputs, 46500

    save = saves[11].copy()
    save[TURN] = 4
    save[7 * UNIT] = 2
    save[7 * UNIT + HP] = 1
    position(save, 7 * UNIT, 13, 11)
    x, y = focus(save, 13, 10)
    yield "catch0", save, attack((x, y), (x, y + 32)) + advance(33800, 145000, 170), 39500

    save, hero, target = duel(saves[14])
    save[TURN + 2] = 1  # reinforcements have already arrived
    yield "second14", save, attack(hero, target) + advance(33800, 152000, 170), 46000

    for number in (2, 10, 16, 19, 22, 23, 32, 40, 43):
        save, hero, target = duel(saves[number], survivor=True)
        yield f"kill{number}", save, attack(hero, target) + advance(34200, 71000), 47000

    for turn in (59, 60):
        save, hero, target = duel(saves[42])
        save[TURN] = turn
        yield f"win42-{turn}", save, attack(hero, target) + advance(33800, 130000, 170), 61000

    # Continue through the original post-battle scripts, including the credits.
    for number in (1, 4, 5, 6, 7, 10, 12, 13, 14, 15, 16, 18, 20, 23, 24, 25,
                   26, 27, 28, 29, 30, 31, 32, 34, 35, 36, 37, 39, 43):
        save, hero, target = duel(saves[number])
        yield f"long{number}", save, attack(hero, target) + advance(33800, 139000, 170), 99000
