"""Routes use retrace ticks, DOS keys, +hold durations and *repeat counts."""

from dataclasses import dataclass

START = [(310, "F10"), (510, "esc+12")]
KEYS = dict(F10=68, esc=1, enter=28, space=57, left=75, right=77, up=72, down=80)
MENU = "1820:esc+15 1900:"
INN = "1860:up+42 2150:up+135 2340:left+60 2500:up+43 2680:space+10 2860:space+10 "
STORE = "1850:up+45 2110:up+143 2370:space+15 2600:space+15 2790:"
FIGHT = "1850:right+220 2150:up+110 2275:down+110 2400:up+110 2525:down+110 "


def load(slot):
    return START + [(1070, "down enter"), (1140, "down " * slot + "enter"),
                    (1250, "left enter")]


def events(seq, frames, *, until=None):
    lines = []
    for tick, keys in seq:
        for key in keys.split():
            key, _, repeat = key.partition("*")
            name, _, duration = key.partition("+")
            hold = int(duration or (15 if name == "F10" else 4))
            code = KEYS[name]
            for _ in range(int(repeat or 1)):
                lines.extend([(tick, f"k {code} 1"), (tick + hold, f"k {code} 0")])
                tick += max(14, hold + 4)
    lines.extend((tick, "f") for tick in frames)
    stop = until or frames[-1] + 3
    lines = [(t, op) for t, op in lines if t < stop]
    lines.append((stop, "q"))
    return "".join(f"{t} {op}\n" for t, op in sorted(lines))


@dataclass(frozen=True)
class Case:
    name: str
    slot: int | None
    commands: str
    frames: tuple
    expect: str = ""
    fields: tuple = ()
    position: tuple | None = None
    disc: int | None = None
    event: int | None = None
    source: str = ""
    save_map: int | None = None
    sound: int | None = None
    step_scroll: bool = False
    late_party: bool = False
    free_travel: bool = False
    exit_tick: int | None = None

    def script(self):
        seq = load(self.slot) if self.slot is not None else []
        for group in self.commands.split():
            tick, keys = group.split(":")
            seq.append((int(tick), keys.replace(",", " ")))
        return events(seq, self.frames, until=self.exit_tick + 1 if self.exit_tick else None)


def cases():
    yield Case("start", None, "310:F10 510:esc+12 1070:enter", (990, 1480, 1800))
    yield Case("master", None, "310:F10 510:esc+12 1070:enter 1800:down+480 2350:left+540 "
               "3060:space+12*205 6480:esc+15 6560:right+10 6620:down+10 6680:down+10 "
               "6740:enter+10 6820:enter+10 6900:down*4,enter 7040:left,enter",
               (2980, 3690, 4000, 4900, 6400, 7010, 7130), "map=16 x=36 y=109 ")
    yield Case("opening", None, "", (2600, 5100, 10000))
    for slot in range(5):
        yield Case(f"load{slot}", slot, "", (1230, 1470, 1850, 2110))
    yield Case("overwrite", 0, MENU + "right+10 1960:down+10 2020:down+10 2080:enter+10 "
               "2160:enter+10 2240:down*4,enter 2380:left,enter", (2350, 2470))
    yield Case("options", 0, MENU + "right,down,down,enter 2040:down,down,enter "
               "2200:right,down,left,enter 2370:esc 2520:down,enter 2750:esc", (2140, 2320, 2640, 2820))
    yield Case("status", 4, MENU + "right,down,enter 2060:right 2160:right 2250:left 2390:esc",
               (2010, 2120, 2220, 2450))
    yield Case("skills", 2, MENU + "right,enter 2020:down,enter 2170:right,enter 2340:esc,esc",
               (1970, 2110, 2260, 2420))
    yield Case("equipment", 0, MENU + "down,down,enter 2040:enter 2160:enter 2260:enter "
               "2350:down,enter 2470:esc,esc", (2000, 2110, 2300, 2550))
    for hp in (181, 182, 183, 282):
        yield Case(f"heal{hp}", 0, MENU + "down,enter 2020:enter 2120:enter 2260:esc",
                   (2000, 2150, 2300), f"hp={min(hp + 100, 282)} ", ((1, hp),))
    yield Case("recipe", 0, MENU + "up,enter 2020:enter 2120:left,enter 2300:enter 2430:esc",
               (2000, 2100, 2260, 2480))
    yield Case("ingredients", 0, MENU + "up,enter 2020:down*8,enter 2270:enter 2400:esc",
               (1980, 2200, 2350, 2500))
    yield Case("vendors", 0, "1850:space+12 2050:space 2240:up+24 2350:space+12 2530:space",
               (2000, 2190, 2480, 2690))
    yield Case("climb", 4, "1800:left+130 1950:up+670 2700:left+360 3100:space*30",
               (1930, 2430, 2820, 3550))
    yield Case("pass", 4, "1850:up+70 2150:up+190", (1800, 2090, 2430), position=(45, 6, 2))
    for money in (29, 30):
        yield Case(f"inn{money}", 0, INN + "3050:left,enter 3270:enter",
                   (2650, 2840, 3200, 3690), "hp=282 mp=122 cash=0 " if money == 30 else "hp=1 mp=122 cash=29 ",
                   ((1, 1), (0x370, money)), (96, 106, 2))
    for money in (59, 60):
        yield Case(f"buy{money}", 1, STORE + "enter 2940:enter 3080:right,enter 3330:esc,esc",
                   (2730, 2880, 3020, 3200, 3450), f"cash={money % 60} ",
                   ((0x370, money),), (65, 46, 2))
    yield Case("sell", 1, STORE + "down,enter 2940:enter 3080:right,enter 3260:down*3,enter 3490:esc,esc",
               (2880, 3020, 3200, 3390, 3650), "cash=1128076 ", position=(65, 46, 2))

    # A victory awards 196 experience. Level 42 ends at 26,820.
    for xp, level in ((26623, 42), (26624, 43)):
        yield Case(f"level{level}", 2, FIGHT + "2850:enter*115", (2810, 3150, 3500, 3700, 4500),
                   f"cash=1131093 level={level} xp={xp + 196} ", ((15, xp),))
    for mp, remaining in ((14, 14), (15, 0)):
        yield Case(f"skill{mp}", 2, FIGHT + "2850:down,enter 3000:enter 3130:enter 3250:enter*30",
                   (3090, 3490), f"mp={remaining} ", ((9, mp),))
    yield Case("technique", 2, FIGHT + "2850:down,enter 2970:down*3,enter 3150:enter 3300:enter*70",
               (3030, 3420, 4110))
    yield Case("group", 2, FIGHT + "2850:down,down,enter 3000:enter*80", (3050, 3650, 4290))
    yield Case("defend", 2, FIGHT + "2850:up,enter 3000:enter*90", (3020, 3820, 4500))
    yield Case("escape", 2, FIGHT + "2850:right 2950:down,down 3050:enter 3150:enter 3250:enter",
               (2900, 3000, 3200, 3400))
    yield Case("battle_item", 2, FIGHT + "2850:right,down,enter 3010:enter 3150:enter 3280:enter 3400:enter",
               (2980, 3100, 3320, 3650))
    yield Case("battle_equip", 2, FIGHT + "2850:right,enter 3000:enter 3150:enter 3300:enter 3500:enter",
               (2990, 3220, 3580))
    yield Case("patrol", 2, FIGHT + "2850:enter*90 4350:up+190 4590:down+190 4820:up+190 "
               "5050:down+190 5310:enter*110 7100:up+150 7310:down+180 7540:enter*180",
               (2810, 3300, 4200, 4600, 5250, 6450, 7600, 10200))
    weak = tuple((i, 1) for i in (1, 3, 5, 7, 117, 119, 121, 123))
    empty = tuple((0xAE + 8 * i, 0) for i in range(31))
    for name, fields in (("rescue", weak), ("defeat", weak + empty)):
        yield Case(name, 2, FIGHT + "2850:up,enter 3030:up,enter 3190:up,enter 3480:up,enter "
                   "3730:up,enter 4100:enter*70 5200:space+12 5500:esc+12",
                   (2830, 3420, 4060, 5100, 6350), fields=fields)
    yield Case("party", 4, "1790:down+180 2040:left+280 2390:right+260 2700:left+330 "
               "3100:enter*290", (2700, 3850, 5260, 7110), "level=43 xp=26921 ")
    yield Case("boatman", 1, "1850:up+160 2110:up+47,down+9 2240:space+10 2350:space+10 "
               "2500:space+10 2650:space+10 2810:space+10 3000:enter 3200:enter", (2220, 2700, 3130))
    yield Case("return", 1, "1850:up+160 2110:left+21,down+35 2380:space+14 2550:space+14 "
               "2760:space+14 3080:enter", (2370, 2640, 3140), "size=160,100 disc=2")
    yield Case("shelves", 0, "1860:up+42 2150:up+135 2300:left+65 2520:space+14 2700:space+14 "
               "2950:space+14 3150:enter", (2510, 2830, 3270), position=(31, 72, 2))
    yield Case("counter", 0, "1860:up+42 2150:up+135 2340:left+102 2500:up+43 2600:right+28 "
               "2690:space+14 2850:space+14 3050:enter", (2680, 3020), position=(96, 106, 2))
    # Load from the field menu in both directions. No input follows confirmation.
    reload_menu = MENU + "right,down,down,enter 2050:down,enter "
    yield Case("change_disc", 0, reload_menu + "2200:down,down,enter 2370:left,enter",
               (2130, 2300, 2590, 3230), "map=10 x=105 y=34 dir=0 size=120,75 disc=2")
    yield Case("disc_back", 1, reload_menu + "2200:enter 2370:left,enter",
               (1850, 2130, 2300, 2590, 3230), "map=11 x=9 y=108 dir=1 size=160,125 disc=1")
    yield Case("teacher", None, "310:F10 510:esc+12 1070:enter 1780:up+165 2020:up+149 "
               "2260:space+12 2450:space+12 2700:space+12*110", (2020, 2220, 2600, 4500))

    # A full stock permits reaching each item's own effect handler. The right
    # column starts at index five, then Down scrolls one row at a time.
    stock = tuple((0xAE + 8 * i, 3) for i in range(31)) + ((1, 101), (9, 10))
    for item in (5, *range(10, 31)):
        move = f"down*{item - 5}," if item > 5 else ""
        yield Case(f"potion{item}", 4, MENU + f"down,enter 2010:right,{move}enter "
                   "2460:enter 2610:enter 2760:esc", (2420, 2560, 2840), fields=stock)
    # The blacksmith has a separate conversation on the first visit.
    forge = "1860:up+42 2150:up+148 2340:down+8 2490:space+12*"
    yield Case("forge", 1, forge + "75 4700:enter 4900:enter 5100:left,enter",
               (2830, 3120, 3900, 4600, 4830, 5300), "cash=1127946 ", position=(53, 21, 2))
    for name, keys, cash in (("sell_sword", "esc,down,enter", 1128096), ("no_sword", "down,enter", 1128046)):
        yield Case(name, 1, forge + f"50 3570:{keys} 4060:enter 4300:left,enter 4600:enter "
                   "4800:esc,esc 5100:down,enter 5400:enter",
                   (3420, 3940, 4450, 5310), f"cash={cash} ", position=(53, 21, 2))

    # Each record already has level, HP, equipment and skills. Only set the
    # membership flag for one additional companion in each three-person party.
    for member in (1, 2, 3, 5):
        yield Case(f"ally{member}", 2, FIGHT + "2850:enter 2990:enter 3180:down,enter "
                   "3370:enter 3560:enter*125", (2810, 3150, 3480, 5130),
                   fields=((19 + 29 * member, 1),))
    companion = ((164, 1),)
    yield Case("socket", 2, MENU + "down,down,enter 2030:right,down,enter 2200:down,enter "
               "2350:left,enter 2490:esc,esc", (2120, 2290, 2440), fields=companion)
    yield Case("stone", 0, MENU + "down,down,enter 2030:down,enter 2200:down,enter "
               "2350:left,enter 2490:esc,esc", (2120, 2290, 2440))
    gu = tuple((0x302 + 2 * i, 1) for i in range(20))
    for row in (0, 3, 6, 8, 10):
        move = ("right," if row >= 7 else "") + (f"down*{row % 7}," if row % 7 else "")
        yield Case(f"gu{row}", 2, FIGHT + "2850:enter 2990:enter 3180:down,enter "
                   f"3360:{move}enter 3650:enter*118", (3510, 3810, 5300), fields=companion + gu)
    # Cross the city gate and walk in both directions between encounters.
    patrol = " ".join(
        f"{t}:up+200 {t+220}:down+211 {t+460}:right+220 {t+710}:left+220 {t+960}:enter*165"
        for t in range(5600, 23100, 3500)
    )
    for slot, position, result in (
        (0, (72, 122, 0), "hp=162 mp=122 cash=557487 level=19 xp=1287 "),
        (1, (51, 21, 2), "cash=1128346 level=42 xp=25047 "),
        (2, (5, 14, 2), "cash=1133065 level=42 xp=25868 "),
    ):
        direction = "down" if slot == 0 else "up"
        yield Case(f"walk{slot}", slot, f"1840:{direction}+120 2070:right+180 2310:left+180 "
                   "2550:right+180 2790:left+180 3050:enter*170 " + patrol,
                   (2050, 3040, 4090, 5460, 6900, 9050, 12500, 16100, 19610, 23170),
                   result, position=position)
    # Continue the third party's patrol until the next level.
    later = " ".join(
        f"{t}:up+200 {t+220}:down+211 {t+460}:right+220 {t+710}:left+220 {t+960}:enter*165"
        for t in range(23400, 65000, 3500)
    )
    yield Case("long-patrol", 2, "1840:up+120 2070:right+180 2310:left+180 2550:right+180 "
               "2790:left+180 3050:enter*170 " + patrol + " " + later,
               (28100, 45700, 65800), "hp=522 mp=881 cash=1139215 level=43 xp=26852 ",
               position=(5, 14, 2))
    yield Case("gate", 0, "1840:down+120 2140:esc+15 2250:enter 2400:space*60",
               (2110, 2320, 2550, 3020), position=(72, 122, 0))
    yield Case("courtyard", 2, "1840:down+120 2070:right+180 2310:left+180 2550:right+180 "
               "2790:left+180 3050:enter*170", (2050, 3040, 4090, 5460), position=(26, 71, 0))
    yield Case("investigate", 0, "1840:down+120 2140:esc+15 2250:enter 2400:right+28 "
               "2600:space+12 2800:enter", (2110, 2320, 2550, 3020), position=(72, 122, 0))
    yield Case("turn", 1, "1860:up+42 2150:up+148 2340:right+18 2490:space+10 "
               "2670:space+10 2860:space+10 3040:enter 3230:enter 3410:left,enter",
               (2450, 2830, 3120, 3550), position=(53, 21, 2))
    for name, xy in (("street", (56, 72, 2)), ("shop", (65, 103, 2))):
        yield Case(name, 0, "1860:up+45 2150:up+135 2360:space+14 2590:space+14 2750:enter",
                   (2320, 2650), position=xy)
    yield Case("recipe_missing", 2, MENU + "up,enter 2040:right,down,enter 2190:enter "
               "2370:left,enter 2530:enter", (2010, 2150, 2470), fields=companion)
    yield Case("harbour", 1, "1840:up+120 2070:right+180 2310:left+180 2550:right+180 "
               "2790:left+180 3050:enter*170", (2050, 3040, 4090, 5460), position=(102, 23, 2))
    yield Case("exit", 0, MENU + "right,down,down,enter 2070:up,enter 2200:left,enter",
               (2020, 2150), exit_tick=2239)
