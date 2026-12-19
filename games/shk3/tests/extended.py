"""Prepared saves and DOS keyboard routes for the extended Windows suite."""

from .campaign import Case, FIGHT, MENU

EXTRA_MEMBERS = tuple((19 + 29 * i, 1) for i in (1, 2, 3, 5))
SWORDS = tuple((0x1A6 + 8 * i, 2) for i in range(33))
MEDICINE = tuple((0xAE + 8 * i, 4) for i in range(31))


def battles():
    # Random encounters select one enemy per active member. Three can appear
    # at once. Five or more also exercise the check for distinct enemy types.
    for size, xp in ((4, 25770), (5, 25868), (6, 25966)):
        yield Case(f"reinforce{size}", 2, FIGHT + "2850:enter*470",
                   (2850, 3730, 4480, 5420, 7100, 9590), f"level=42 xp={xp} ",
                   EXTRA_MEMBERS[:size - 2])

    for flag in (2, 4, 8, 16):
        yield Case(f"condition{flag}", 2, FIGHT + "2850:enter*160",
                   (2770, 2950, 3250, 3920, 5000), fields=((19, 1 | flag),) + MEDICINE)

    # The weapon, stone, stone level and equipped flag are four consecutive
    # bytes. Keep the same sword and compare levels four and five, where the
    # chance test can give way to an unconditional effect.
    for stone in range(9):
        for level in ((4, 5) if stone >= 3 else (5,)):
            yield Case(f"socket{stone}_lv{level}", 2, FIGHT + "2850:enter*640",
                       (2820, 3250, 3910, 5610, 7130, 11460), "cash=1131093 ",
                       ((0x368, (stone << 8) | 25), (0x36A, 256 | level)))
    for sword in (21, 22, 23):
        yield Case(f"blade{sword}", 2, FIGHT + "2850:enter*245",
                   (2820, 3150, 3780, 4510, 6030), "cash=1131093 ",
                   ((0x368, sword), (0x36A, 257)))

    for row, mp in ((1, 774), (4, 754), (6, 844)):
        yield Case(f"left_skill{row}", 2, FIGHT + f"2850:down,enter 2970:down*{row} "
                   "3200:enter 3350:enter 3550:enter*90",
                   (2930, 3160, 3440, 4200, 5030), f"mp={mp} ")
    for row, mp in enumerate((814, 774, 724)):
        yield Case(f"right_skill{row}", 2, FIGHT + f"2850:down,enter 2970:right,down*{row},enter "
                   "3230:enter 3440:enter*155", (2950, 3150, 3420, 3800, 5370), f"mp={mp} ")
    yield Case("partner_skill", 2, FIGHT + "2850:enter 3000:enter 3180:down,enter "
               "3440:down,enter 3600:enter*150", (3410, 3540, 3900, 4810, 5650),
               "cash=1131093 ", ((135, 0), (164, 1)))

    for size, stone, result in (
        (1, 5, "hp=512 mp=874 cash=1130554 "),
        (1, 8, "hp=425 mp=874 cash=1130554 "),
        (3, 3, "hp=512 mp=874 cash=1131632 "),
    ):
        members = tuple((19 + 29 * i, int(i < size)) for i in range(1, 6))
        yield Case(f"formation{size}_{stone}", 2, FIGHT + "2850:enter*640",
                   (2820, 3250, 3910, 5610, 7130, 11460), result,
                   ((0x368, (stone << 8) | 25), (0x36A, 261)) + members)


def menus():
    for sound in (3, 4):
        yield Case(f"volume{sound}", 0, MENU + "right,down,down,enter 2030:down,down,enter "
                   "2200:left*17 2500:right*17 2820:esc 3000:esc,esc",
                   (2140, 2460, 2780, 3200), sound=sound)
    yield Case("step_scroll", 0, "1850:up+270 2300:space+12 2470:esc+10",
               (1910, 2130, 2330, 2650), "map=11 x=10 y=58 ", step_scroll=True)

    # Pair the injured-party cases with full HP/MP. For antidotes, set
    # the four ailment flags on the first party member before loading.
    for item in (*range(10, 16), *range(26, 30)):
        fields = MEDICINE + (((19, 31),) if item >= 15 else ())
        yield Case(f"remedy{item}", 4, MENU + f"down,enter 2010:right,down*{item-5},enter "
                   "2460:enter 2610:enter 2760:esc", (2420, 2560, 2840),
                   "hp=512 mp=874 ", fields)

    for name, keys in (("wrap", "2050:right*7 2285:left*5 2520:down*2,space"),
                       ("last", "2050:right*5 2285:down*3,enter 2520:left,enter")):
        yield Case("target_" + name, 2, MENU + "down,enter " + keys + " 2900:esc,esc",
                   (2030, 2210, 2430, 2660, 3000), "hp=10 ",
                   EXTRA_MEMBERS + MEDICINE + ((1, 10), (117, 15)))
    for name, keys in (("last", "down*20,enter"), ("first", "left,up,space")):
        yield Case("weapon_" + name, 2, MENU + "down,down,enter 2030:left,right,left,space "
                   f"2180:{keys} 2590:left,enter 2790:enter 2910:esc,esc",
                   (2130, 2510, 2690, 2860, 3040), fields=EXTRA_MEMBERS + SWORDS)
    for name, keys in (("last", "down*20,enter"), ("side", "right,down*6,enter"),
                       ("first", "left,up,space")):
        yield Case("jewel_" + name, 2, MENU + f"down,down,enter 2030:down,enter 2180:{keys} "
                   "2590:left,enter 2790:enter 2910:esc,esc", (2130, 2510, 2690, 2860, 3040))
    for name, keys in (("bottom", "down*14,enter"), ("back", "up,right,down*5,enter"),
                       ("side", "down*6,right*3,space")):
        yield Case("mix_" + name, 2, MENU + f"up,enter 2050:{keys} 2390:up*3,left,space "
                   "2630:down,enter 2900:esc,esc", (1990, 2350, 2580, 2810, 3070),
                   fields=((164, 1),) + tuple((0x2AE + i * 2, 9) for i in range(21)))
    yield Case("mix_quantity", 2, MENU + "up,enter 2030:enter 2300:right*3,up*2,left,enter "
               "2540:left,enter 2720:esc,esc", (2200, 2460, 2620, 2910),
               fields=tuple((0x2D8 + 2 * i, 9) for i in range(41)) + ((164, 1),))

    forge = "1860:up+42 2150:up+148 2340:down+8 2490:space+12*50 3570:esc,down,enter "
    for name, keys, cash in (("high", "down*14,enter", 1131396), ("low", "up,left,enter", 1128096)):
        yield Case("sell_" + name, 1, forge + f"3860:{keys} 4300:left,enter 4580:up,right,enter "
                   "4910:esc,esc", (3740, 4230, 4480, 4780, 5180), f"cash={cash} ",
                   SWORDS, (53, 21, 2))


def save_four(t):
    return (f" {t}:esc+15 {t+80}:right+10 {t+140}:down+10 {t+200}:down+10 "
            f"{t+260}:enter+10 {t+340}:enter+10 {t+420}:down*4,enter {t+560}:left,enter")


def visits():
    # Direction order in the save is south, west, north, east.
    for name, slot, pos, result in (
        ("street_vendor", 0, (105, 60, 2), "map=11 x=105 y=53 "),
        ("east_bank", 1, (126, 55, 1), "map=9 x=126 y=55 "),
        ("tavern", 1, (44, 40, 2), "map=9 x=20 y=6 "),
        ("west_gate", 2, (3, 12, 1), "map=3 x=45 y=37 "),
        ("clinic", 2, (113, 28, 0), "map=10 x=21 y=34 "),
        ("crossroads", 4, (14, 15, 2), "map=29 x=70 y=4 "),
    ):
        direction = ("down", "left", "up", "right")[pos[2]]
        hold = 100 if name == "west_gate" else 95
        keys = f"1850:{direction}+42 2110:{direction}+{hold} 2370:space+12*37 3100:enter*40"
        frames = (1950, 2260, 2500, 2820, 3250, 3500)
        if name == "street_vendor":
            keys = "1850:space+12 2010:up+34 2160:space+12*45 3000:enter*32"
        if name == "clinic":
            keys += " 3700:up+40 4000:up+116 4200:space+12*260"
            frames += (3900, 4450, 5050, 6340, 8300)
        if name == "crossroads":
            keys += " 3760:left+500 4390:up+290 4770:left+500 5520:enter*190"
            frames += (4240, 4770, 5500, 7800)
        yield Case(name, slot, keys, frames, result, position=pos)

    yield Case("mountain_path", 4, "1850:up+70 2150:up+190 2450:left+125 2680:up+320 "
               "3100:space+12*100", (2400, 2620, 3050, 3760, 4590), "map=129 x=30 y=32 ",
               position=(45, 6, 2))

    for name, slot, disc, trigger, pos, result in (
        ("night", 0, 1, 79, (76, 62, 2), "map=13 x=35 y=71 "),
        ("ambush", 0, 1, 83, (91, 113, 2), "map=16 x=58 y=63 "),
        ("guards", 0, 2, 82, (86, 111, 1), "map=16 x=58 y=63 "),
        ("inn_scene", 0, 2, 85, (93, 107, 2), "map=11 x=95 y=107 "),
        ("siege", 0, 2, 86, (80, 122, 2), "map=16 x=58 y=63 "),
        ("street_scene", 0, 2, 87, (4, 41, 0), "map=11 x=8 y=20 "),
        ("harbour_west", 1, 2, 79, (45, 15, 1), "map=9 x=47 y=16 "),
        ("harbour_east", 1, 2, 80, (31, 41, 1), "map=9 x=33 y=42 "),
        ("rescue_scene", 2, 2, 80, (112, 34, 2), "map=229 x=42 y=40 "),
        ("stairway", 4, 2, 75, (54, 55, 2), "map=29 x=60 y=61 "),
    ):
        direction = ("down", "left", "up", "right")[pos[2]]
        yield Case(name, slot, f"1850:{direction}+46 2070:space+12*280 6800:enter*180",
                   (2010, 3190, 4470, 6000, 7460, 9510), result, position=pos, disc=disc, event=trigger)


def roads():
    for name, slot, pos, dest in (
        ("west_road", 0, (72, 122, 0), 2),
        ("east_road", 1, (47, 6, 2), 3),
        ("pass_road", 4, (45, 6, 2), 129),
    ):
        direction = "down" if slot == 0 else "up"
        yield Case(name, slot, f"1850:{direction}+75" + save_four(2300), (2200, 2760, 3120),
                   f"map={dest} ", position=pos, save_map=dest)


def destinations():
    for name, source, disc, pos, dest in (
        ("snow", "west_road", 1, (101, 25, 2), 28),
        ("dock", "west_road", 1, (267, 5, 0), 8),
        ("village", "west_road", 1, (243, 85, 0), 7),
        ("ridge", "west_road", 1, (209, 97, 2), 24),
        ("hall", "east_road", 2, (17, 38, 2), 14),
        ("shrine", "east_road", 2, (30, 84, 0), 22),
        ("summit", "pass_road", 2, (34, 5, 2), 229),
    ):
        direction = "up" if pos[2] == 2 else "down"
        yield Case(name, 4, f"1850:{direction}+45 2140:up+70" + save_four(2700),
                   (2060, 2600, 3170, 3500), f"map={dest} ", position=pos, disc=disc,
                   source=source, save_map=dest)
    # The ferry movie and the tournament use the second disc. Bring the
    # original late party to the mountain and save after entering Wudang.
    yield Case("ferry", 4, "1870:up+45 2160:up+70 2700:space+12*290",
               (2060, 2600, 3170, 3500, 5040, 7190), "map=1 x=171 y=14 ",
               position=(223, 122, 2), disc=2, source="west_road")
    yield Case("wudang", 4, "1850:up+48" + save_four(2720), (2050, 2400, 2700, 3160, 3530),
               "map=126 x=18 y=96 ", position=(160, 21, 2), disc=2, source="west_road",
               event=75, save_map=126, late_party=True)


def scenes():
    for name, source, disc, trigger, pos, result in (
        ("snow_pass", "snow", 1, 76, (21, 36, 1), "map=27 x=124 y=34 "),
        ("dock_fight", "dock", 1, 76, (70, 28, 2), "map=16 x=58 y=63 "),
        ("sail", "dock", 1, 80, (73, 87, 3), "map=104 x=25 y=175 "),
        ("village_fight", "village", 1, 76, (21, 79, 2), "map=7 x=20 y=12 "),
        ("ridge_gate", "ridge", 1, 75, (13, 121, 0), "map=24 x=124 y=33 "),
        ("ridge_path", "ridge", 1, 77, (77, 53, 2), "map=34 x=63 y=25 "),
        ("hall_fight", "hall", 2, 75, (57, 105, 2), "map=14 x=60 y=97 "),
        ("shrine_exit", "shrine", 2, 76, (15, 48, 2), "map=3 x=31 y=91 "),
        ("cliff", "summit", 2, 75, (42, 41, 2), "map=229 x=66 y=41 "),
    ):
        direction = ("down", "left", "up", "right")[pos[2]]
        yield Case(name, 4, f"1850:{direction}+48 2070:space+12*280 6800:enter*180",
                   (2010, 3190, 4470, 6000, 7460, 9510), result,
                   position=pos, disc=disc, source=source, event=trigger)

    yield Case("dock_duel", 4, "1850:up+45 2110:up+126 2390:space+12*140 4750:enter*80",
               (2040, 2410, 3020, 3700, 4590, 5820), "cash=557217 level=19 xp=1273 ",
               position=(95, 67, 2), disc=1, source="dock")
    # The two adjoining trigger rows have different dialogue, fights and
    # endings. Let the program return on its own after the credits.
    for trigger, pos, direction, xp, tick in (
        (75, (129, 66, 0), "down", 27318, 30125),
        (76, (127, 69, 2), "up", 27526, 41319),
    ):
        frames = (2080, 2690, 3400, 4850, 6170, 7610, 9200, 11740, 13230, 15210, 18450,
                  21780, 25300, 29100)
        if trigger == 76:
            frames += (32340, 36700, 41000)
        yield Case(f"ending{trigger}", 4, f"1850:{direction}+35 2100:space+12*1150 "
                   "21000:enter*620 30000:space+12*560 39200:enter*440",
                   frames, f"level=43 xp={xp} ", position=pos, disc=2,
                   source="wudang", event=trigger, exit_tick=tick)


def journeys():
    # Each batch can run in parallel after the preceding saves have closed.
    yield [*roads(), *visits()]
    yield list(destinations())
    crossing = Case("crossing", 4, "1850:right+48" + save_four(2800),
                    (2010, 2500, 3070, 3490, 3870), "map=104 x=25 y=175 ",
                    position=(73, 87, 3), source="dock", event=80, save_map=104)
    yield [*scenes(), crossing]
    yield [Case("landfall", 4, "1850:up+45 2140:up+70" + save_four(2750),
                (2010, 2500, 3020, 3400, 3810), "map=12 x=138 y=133 ",
                position=(176, 52, 2), source="crossing", free_travel=True, save_map=12)]
    # One step onto row 36 runs MAP012.TFO event 87 (change to disc two).
    # Leave the original event and the map tiles intact.
    yield [Case("story_disc", 4, "1850:down", (1800, 1880, 1950, 2100, 2500, 3100),
                "map=12 x=130 y=36 dir=0 size=160,150 disc=2",
                position=(130, 35, 0), source="landfall", event=87)]
