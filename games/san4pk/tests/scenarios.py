"""Reproducible campaigns built from slot one written by the native game."""

import random
import struct

from common import replay
from common.replay import directory

from . import smoke
from .frames import FRAMES

LOAD = [(13000, 409, 192), (14500, 396, 232)]
END_TURN = [(21400, 680, 106), (22500, 414, 317)]
PINGYUAN = (21100, 221, 184)
# Military -> war -> Nanpi. Decline advice and send Guan Yu with 20,000
# soldiers, 1,000 gold and 10,001 food. Deploy on the southern edge.
DEPLOY = [
    PINGYUAN, (22000, 541, 146), (22900, 579, 209), (23900, 313, 135),
    (26900, 400, 346), (28000, 407, 265), (29000, 156, 270), (30000, 614, 266),
    (30800, 426, 265), (31400, 426, 265), (32100, 462, 326), (32900, 614, 212),
    (34100, 398, 318), (35000, 400, 264), (35700, 464, 326), (36400, 375, 264),
    (37100, 464, 326), (38300, 401, 295), (53000, 191, 483),
]
LIU, DONG, CAO = 7, 3, 6
CITIES = range(0x3DA, 0x1277, 87)


def officer(number):
    return 0x1C51 + 20 * (number - 1)


def leader(data, faction):
    return struct.unpack_from("<H", data, 0x1756 + 51 * faction)[0]


def last_turn(data, faction, year, month):
    save = bytearray(data)
    for at in (0, 16):  # Slot label and campaign date
        struct.pack_into("<HB", save, at, year, month)
    name = 0x3B91 + 30 * (leader(data, faction) - 1)
    save[7:11] = data[name : name + 4]
    save[0x9C8E + LIU] = 0
    save[0x9C8E + faction] = 1
    # Replace the active entry and terminate the remaining turn order.
    save[0x9C7E:0x9C80] = bytes((faction, 0xFF))
    return save


def unified(data, faction):
    save = bytearray(data)
    for city in CITIES:
        save[city + 23] = faction
        save[city + 84] &= 0xFC
        if save[city + 1 : city + 3] == b"\xff\xff":
            struct.pack_into("<H", save, city + 1, leader(data, faction))
    return save


def expedition(data):
    save = bytearray(data)
    city = CITIES[5]
    struct.pack_into("<3H", save, city + 17, 30000, 50000, 600)
    save[city + 30 : city + 33] = bytes([100] * 3)
    save[0x9C7F] = 0xFF
    return save


def plot(data, month):
    save = last_turn(data, DONG, 192, month - 1)
    # Move Dong Zhuo's court to Chang'an. The event checks ten officers
    # by historical identity in addition to the ruler's own location.
    for number in (10, 17, 18, 99, 122, 123, 127, 143, 144, 145, 160):
        save[officer(number) + 12] = 12
    save[0x1756 + 51 * DONG + 2] = 12
    struct.pack_into("<H", save, CITIES[12] + 1, 122)
    struct.pack_into("<H", save, CITIES[10] + 1, 100)
    save[CITIES[12] + 29] = 10
    return save


def check(exe, game, work, data, *, seed):
    rng = random.Random(seed)
    root = directory(work, f"scenarios-{seed:x}-")

    def play(name, save, clicks, *, ending=False):
        frames = FRAMES[name]
        run = root / name
        smoke.stage(game, run)
        slot = run / "SAVEDAT.S4"
        slot.write_bytes(save)
        trace = smoke.play(exe, run, LOAD + clicks, frames, ending=ending)
        assert "rb SAVEDAT.S4" in trace and slot.read_bytes() == save, name
        print(f"Verified {name}, frames checked = {len(frames)}", flush=True)
        return trace

    def sample(population, count):
        if replay.coverage_dir is not None:
            return population
        return rng.sample(population, count)

    menus = [
        # Send Jian Yong to search the northern provinces.
        ("personnel", 576, [
            (23500, 538, 212), (26100, 107, 150), (28000, 572, 204),
            (30000, 401, 358), (32300, 347, 259),
        ]),
        ("diplomacy", 612, []),
        ("domestic", 646, [(23500, 540, 116), (26100, 703, 44)]),
        ("merchant", 681, []),
        ("plots", 718, []),
        ("advice", 755, [(23500, 741, 212)]),
    ]
    for name, x, follow in sample(menus, 3):
        play(name, data, [PINGYUAN, (22000, x, 146)] + follow)

    army = expedition(data)
    # Reopen Pingyuan with the expedition treasury and troops. Vary the
    # command, then use the same officer selection and confirmation clicks.
    for name, x, column, y in [
        ("adviser", 755, 755, 212),
        ("envoy", 612, 612, 212),
        ("military", 541, 541, 179),
        ("development", 646, 646, 179),
        ("recruit", 576, 576, 212),
        ("commerce", 681, 681, 212),
        ("intrigue", 718, 718, 212),
        ("conscription", 541, 616, 212),
        ("training", 541, 653, 212),
        ("production", 541, 690, 212),
        ("scout", 541, 727, 212),
        ("officer-panel", 576, 764, 212),
        ("charity", 576, 653, 212),
        ("tribute", 612, 579, 212),
        ("invitation", 612, 764, 212),
        ("sell-rice", 681, 630, 212),
        ("agitation", 718, 630, 212),
    ]:
        play(name, army, [
            PINGYUAN, (22000, x, 146), (23500, column, y), (25800, 120, 150),
            (28100, 401, 345), (30500, 405, 265), (32400, 464, 326),
        ])

    orders = [
        ("end-orders", 370, [(60500, 379, 89)]),
        ("inspect-unit", 410, [(60500, 190, 483)]),
        ("delegate", 450, [(60500, 190, 483), (65000, 171, 483)]),
    ]
    for name, x, follow in sample(orders, 2):
        play(name, army, DEPLOY + [(57500, x, 85)] + follow)
    attack = DEPLOY + [(57500, 190, 483), (59400, 254, 454), (61000, 298, 453)]
    trace = play("attack", army, attack)
    assert "rb HEXMAP.S4" in trace and "rb HUNIT.S4" in trace

    # On day two, target the same adjacent unit in both replays. Charge
    # directly or choose Guan Yu for the duel with Zhang He.
    target = attack + [(74000, 254, 454), (76800, 255, 419)]
    charge = play("charge", army, target + [(80800, 192, 255)])
    duel = target + [(80800, 233, 255), (84200, 277, 329)]
    duel += [(95500 + i * 1800, 360, 305) for i in range(23)]
    trace = play("duel", army, duel)
    assert "rb HIGRP.S4" in trace and "rb HIGRP.S4" not in charge

    # Follow the intervening computer turns from the December campaign
    # and the expedition save. Check the January settlement and each map
    # before ending orders again. The April prompt interrupts one route.
    months = END_TURN + [(30000 + i * 3200, 380, 310) for i in range(10)]
    for start in range(66500, 184000, 39000):
        months += [(start, 680, 106), (start + 1500, 414, 317)]
        months += [(start + 6800 + i * 3400, 380, 310) for i in range(8)]
    # Keep acknowledging reports into the following year. The expedition
    # save stops at an audience while the ordinary campaign returns to the map.
    later = months.copy()
    for start in range(184000, 610000, 39000):
        later += [(start, 680, 106), (start + 1500, 414, 317)]
        later += [(start + 6800 + i * 3400, 380, 310) for i in range(8)]
    play("winter", data, months)
    play("campaign", army, months)
    play("winter-later", data, later)
    play("campaign-later", army, later)

    # Start at the end of January with a different player each time.
    # Check the February news, computer moves and returning map or prompt.
    february = [event for event in months if event[0] < 66500]
    for faction in (13, 0, 11, 16, 5):
        play(f"february-{faction}", last_turn(data, faction, 190, 1), february)

    events = sample(["coalition", "locusts", "march", "april"], 3)
    if "coalition" in events:
        cao = last_turn(data, CAO, 190, 1)
        play("one-city", cao, END_TURN)
        cao[CITIES[18] + 23] = CAO
        struct.pack_into("<H", cao, CITIES[18] + 1, leader(data, CAO))
        # Accept Dian Wei and follow the proclamation to a recipient.
        play("coalition", cao, END_TURN + [(33200, 432, 295)])
        play("response", cao, [event for event in months if event[0] < 104500])
    if "locusts" in events:
        dong = last_turn(data, DONG, 191, 12)
        dong[CITIES[10] + 29] = 10
        play("locusts", dong, END_TURN)
        play("relief", dong, [event for event in months if event[0] < 42000])
    if "march" in events:
        march = plot(data, 3)
        play("march", march, END_TURN)
        march[officer(17) + 12] = 10
        play("absent-officer", march, END_TURN)
    if "april" in events:
        play("april", plot(data, 4), END_TURN)

    trace = play("defeat", unified(data, DONG), END_TURN)
    assert "rb ENDDAT.S4" not in trace
    advance = [(t, 420, 320) for t in range(37000, 79000, 2000)]
    trace = play(
        "victory", unified(data, LIU), END_TURN + advance + [(420000, 410, 320)],
        ending=True,
    )
    assert "rb ENDDAT.S4" in trace and "rb EDMUSIC.S4" in trace
    assert "exit 5 4c00" in trace and "exit 0 " in trace
    assert "vector 18=f000:0018" in trace and "vector 08=f000:0008" in trace
    return root
