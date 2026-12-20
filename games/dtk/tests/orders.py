"""Menu-driven cases using the city and expedition saves made by verify.py."""

from concurrent.futures import ThreadPoolExecutor
import struct

from common import replay as runs
from .smoke import START, click, frame, key
from ..generate import package_assets


# The primary data record starts at byte 27. SANGOW writes 20 actor
# records (6 + 65 bytes each) then 46 cities (86 bytes), then officers.
def prepare(slot, source, fields):
    data = bytearray(source)
    for offset, value in fields.items():
        struct.pack_into("<H", data, offset, value & 0xffff)
    slot.write_bytes(data)


def party(x, y):
    fields = {43: x, 45: y}
    for i in range(5):
        fields[287 + 71 * i] = x + i
        fields[289 + 71 * i] = y
    return fields


def ownership(count):
    # 41584Fh counts the player's cities. With all sites occupied,
    # 4158B5h also tests for a divided map when the count falls short.
    return {1707 + 86 * i: 0 if i < count else 9 for i in range(46)}


def actions(steps, tick=2000):
    """Click a point or press Enter every 125 retraces. Integers set the next tick."""
    events = ""
    for step in steps:
        if isinstance(step, int):
            tick = step
            continue
        if isinstance(step, str):
            events += key(tick, {ENTER: 28, SPACE: 57, "up": 72}[step])
        else:
            events += click(tick, *step)
        tick += 125
    return events, tick + 5


SPACE = "space"
ENTER = "enter"
PALACE = [(246, 200), 2300, (564, 390)]
MILITARY = PALACE + [(614, 415)]
OFFICERS = PALACE + [(614, 437)]
TERRITORY = PALACE + [(504, 437)]
MONTH = [(500, 347)] + [ENTER] * 6 + [3200, ENTER, 3950, ENTER, 4500, ENTER]
SECOND_CITY = {1707 + 2 * 86: 0, 1707 + 3 * 86: 0}


def embassy(x, y):
    return PALACE + [(561, 415), (x, y), (335, 160), (277, 180), (490, 160),
                     (435, 201), (487, 202), (484, 139), ENTER, ENTER]


# Each row gives the input sequence, slot, changes to the original slot,
# and the retrace at which to check the resulting frame.
CASES = {
    "unification": ([(500, 347), ENTER, ENTER, ENTER, 7500, ENTER], 1, ownership(46), 6975),
    "divided": (MONTH, 1, ownership(45), 3310),
    "winter": ([(500, 347)] + [ENTER] * 11, 1, {23: 191, 25: 12, 211: 191, 213: 12}, 3485),
    "summer": ([(500, 347)] + [ENTER] * 13, 1,
               {23: 200, 211: 200, 213: 6, 25: 6, 233: 0, 235: 0, 229: 0, 1719: 0, 1721: 0}, 3485),
    "monthly_events": ([(500, 347)] + [(236, 313)] * 12, 1, {}, 3485),
    "new_ruler": ([(285, 180), (231, 278), (451, 150), 1940, (444, 118),
                   2380, ENTER, ENTER, (500, 345), ENTER], 0, {}, 2615),
    "vacant_city": ([(251, 267), ENTER, (174, 310), ENTER, (246, 141), ENTER],
                    2, party(272, 15), 2360),
    "residence": ([(185, 400), 2300, (399, 199), (395, 191), (401, 203), 2900,
                   (251, 235), (254, 238), (504, 345), (251, 232), ENTER, ENTER], 1, {}, 3260),
    "audience": ([(246, 200), 2300, (187, 140), 2600, (187, 140), (615, 347),
                  (187, 140), (566, 393)], 1, {}, 2960),
    "budget": (PALACE + [(506, 415), (358, 200), (298, 240), (358, 217), (298, 264),
                         (529, 277), (526, 298), (524, 340), (525, 178)], 1, {}, 3535),
    "levy": (MILITARY + [(500, 437), (354, 159), (303, 204), (481, 184),
                         (483, 183), (483, 183), (474, 136), ENTER], 1, {}, 3160),
    "training": (MILITARY + [(550, 436), (460, 217), (390, 264), (459, 239),
                             (381, 300), (455, 195), ENTER], 1, {}, 2910),
    "campaign": (MILITARY + [(608, 436), (286, 138), (208, 161), (172, 186),
                             (360, 157), (504, 119), ENTER], 1, {}, 2910),
    "disband": (MILITARY + [(502, 455), (398, 154), (400, 153), (412, 137), ENTER], 1, {}, 2910),
    "arms": (MILITARY + [(557, 456), (460, 217), (390, 264), (459, 239),
                         (381, 300), (455, 195), ENTER], 1, {}, 2910),
    "reward": (OFFICERS + [(545, 457), (338, 155), (275, 222), (412, 170),
                           (413, 169), (412, 135), ENTER], 1, {}, 3285),
    "relief": (OFFICERS + [(607, 457), (414, 156), (415, 174), (415, 134), ENTER], 1, {}, 3035),
    "dismiss": (OFFICERS + [(606, 435), (244, 244), (282, 139), ENTER, (175, 315), ENTER], 1, {}, 3160),
    "recruit": (OFFICERS + [(544, 437), (357, 156), (290, 199), (435, 177),
                            (318, 202), (429, 136), ENTER], 1, {}, 3285),
    "tax": (TERRITORY + [(606, 437), (408, 156), (413, 140), (244, 319), ENTER], 1, {}, 3035),
    "transfer": (TERRITORY + [(545, 436), (249, 209), (287, 139), (330, 202),
                              (428, 140), (308, 250)], 1, SECOND_CITY, 3285),
    "trade": (PALACE + [(561, 437), (530, 183), (548, 161), ENTER, (560, 415), (610, 435)], 1, {}, 3160),
    "alliance": (embassy(501, 410), 1, {}, 3410),
    "offensive_pact": (embassy(560, 410), 1, {}, 3410),
    "aid": (embassy(612, 410), 1, {}, 3410),
    "ceasefire": (embassy(558, 434), 1, {}, 3410),
    "exchange": (embassy(500, 456), 1, {}, 3660),
    "tribute": (embassy(560, 456), 1, {}, 3410),
    "surrender": (embassy(616, 456), 1, {}, 3410),
    "relations": (PALACE + [(561, 415), (610, 435)], 1, SECOND_CITY, 2660),
}


MARCH = [(251, 265), 2250, ENTER, ENTER, (245, 183), (240, 142), (246, 140), ENTER, ENTER]
SEARCH = [(560, 346), (240, 365), (560, 347), (240, 365), (505, 365), (496, 435)]
SUPPLIES = {**party(328, 26), 229: 20000, 233: 35000, 237: 35000,
            241: 10000, 245: 15000, 249: 6000}
DEPLOY = [2010, (153, 302), 2430, (209, 160), 2550, (165, 182), 2650, (491, 161),
          2730, (438, 193), 2820, (373, 160), 2917, (515, 118), 3360]


def command(y):
    return DEPLOY + [(192, 298), (270, 293), (267, y), (294, 219), (260, 274),
                     (211, 240), (293, 219), ENTER]


CASES.update({
    "six_months": (([(500, 347)] + [ENTER] * 12) * 6, 1, {}, 11735),
    "inventory": ([(560, 346), (231, 406), (505, 366), (494, 429), (246, 160), (400, 126),
                   (251, 192), ENTER], 2, {**party(217, 32), 233: 10000}, 2860),
    "cavern": (MARCH, 2, {**party(246, 29), 229: 5000, 233: 18000, 237: 15000}, 2610),
    "village": (MARCH, 2, {**party(162, 264), 229: 5000, 233: 18000, 237: 15000}, 2610),
    "gold": (SEARCH, 2, party(311, 128), 2110),
    "relic": (SEARCH, 2, party(217, 32), 2110),
    "troop_status": (DEPLOY[:9] + [(438, 249), 2820, (373, 160), 2925, (515, 118),
                                    3370, (575, 227), (311, 218), (514, 118), ENTER, ENTER],
                     2, SUPPLIES, 3480),
    "withdraw": (DEPLOY + [(578, 263), (166, 315), 4090, ENTER, ENTER, (212, 234)],
                 2, SUPPLIES, 4200),
    "attack": (command(286), 2, SUPPLIES, 3845),
    "strategy": (command(306), 2, SUPPLIES, 3845),
    "battle_items": (command(326), 2, SUPPLIES, 3845),
    "rest_army": (command(345), 2, SUPPLIES, 3845),
})


# West of (276, 135), BIGMAP.0MP has water tiles 51, 53, 50, then
# land. 40ED03h compares the treasury to 5,000 and 40EE71h debits it.
BRIDGE = [(612, 364), ENTER, (202, 236), ENTER, (614, 455), (545, 435),
          (290, 225), (425, 149)]
ADVICE = PALACE + [(561, 455)]
CASES.update({
    "conversation": ([(185, 400), 2300, (170, 312), (180, 315), SPACE, ENTER,
                      (290, 141), ENTER], 1, {}, 2660),
    "village_talk": (MARCH[:7] + [SPACE, ENTER, (176, 315), ENTER],
                     2, {**party(162, 264), 229: 5000, 233: 18000, 237: 15000}, 2985),
    "map_list": ([(520, 278), (611, 290), (503, 280), (565, 346), (281, 333),
                  (509, 279), ENTER, (331, 150)], 1, {}, 2485),
    "empty_stores": ([(500, 347)] + [ENTER] * 12, 1,
                     {229: 0, 233: 0, 235: 0, 237: 0, 1715: 0, 1719: 0, 1721: 0, 1729: 0}, 3360),
    "low_supplies": ([(501, 345), ENTER, ENTER, ENTER, (502, 345), ENTER, ENTER],
                     2, {**party(206, 94), 233: 1, 237: 5000}, 2735),
    "options": ([(615, 455), (480, 435), (522, 455), (565, 457), (490, 455),
                 (612, 455), (412, 313), ENTER], 1, {}, 2235),
    "adviser": (PALACE + [(559, 457), (561, 436), (287, 139), (243, 199),
                          (285, 136), ENTER], 1, {}, 2660),
    "talent": (ADVICE + [(495, 431), (241, 190), (284, 138), (562, 435), ENTER], 1, {}, 2660),
    "military_advice": (ADVICE + [(614, 455), (247, 187), (284, 139), ENTER], 1, {}, 2660),
    "diplomatic_refusal": (PALACE + [(561, 415), (500, 437), (331, 156), (290, 184),
                                    (490, 160), (435, 206), (484, 139), ENTER], 1, SECOND_CITY, 2660),
    "sortie": (MILITARY + [(605, 435), (249, 182), (285, 137), (250, 183), (286, 138),
                           (249, 187), (285, 139), ENTER, ENTER], 1, {}, 3160),
    "mountain_pass": ([(245, 206), ENTER, (208, 161), (160, 186), (490, 160), (434, 195),
                       (371, 161), (516, 116), ENTER, ENTER], 2, {**SUPPLIES, **party(305, 69)}, 2485),
    "melee": ([(153, 302), 2350, (210, 160), (170, 183), (490, 160), (426, 192),
               (375, 162), (510, 115), 3500, (577, 294), 8800, ENTER, 11500, ENTER],
              2, {**SUPPLIES, 1805: 1, 1807: 0}, 8910),
})
for gold in (4999, 5000, 5001):
    CASES[f"bridge_{gold}"] = (BRIDGE, 2, {**party(276, 135), 229: gold, 233: 10000}, 2110)


# Revisit narrow branches from the first survey. The defenders' food
# and troop counts are dwords in Beiping's second city record.
REINFORCE = [event for i in range(35) for event in (2880 + i * 22, (368, 160))]
CASES.update({
    "single_guard": (CASES["melee"][0], 2, {**SUPPLIES, 1805: 1, 1807: 0, 1815: 1, 1817: 0}, 11610),
    "empty_garrison": ([(153, 302), 2350, ENTER, (221, 159), (160, 182), (490, 159),
                        (426, 193), (375, 162), (510, 115), ENTER], 2,
                       {**SUPPLIES, 1815: 0, 1817: 0}, 3085),
    "reinforced": (DEPLOY[:12] + REINFORCE + [3730, (518, 118), 4450, (578, 294), 15495],
                   2, {**SUPPLIES, 1815: 10, 1817: 0, 1805: 200, 1807: 0}, 15000),
    "turn_to_host": ([(185, 400), 2300, (399, 199), (395, 191), (401, 203), 2900,
                      (252, 252), "up", SPACE, ENTER, ENTER, (175, 314), ENTER], 1, {}, 3385),
    "border": ([(500, 347)] + [ENTER] * 16, 1, {23: 222, 25: 11, 211: 222, 213: 11,
                1815: 54000, 1805: 55000, 1729: 500, 237: 500, 1879: 9, 1965: 9}, 3360),
    "loyalty": ([(500, 347)] + [ENTER] * 16, 1, {5675 + 68 * i: 0 for i in range(1, 5)}, 2360),
    "goods": (ADVICE + [(552, 455), (260, 214), (288, 138), ENTER], 1, {}, 2660),
    "remaining_time": ([(564, 365), (500, 434), (564, 365), (562, 411), (280, 170),
                        (300, 210), (283, 134), ENTER], 1, {}, 2360),
})


# Short variations that exercise additional branches in the last survey.
CASES.update({
    "officer_list": (OFFICERS + [(607, 436), (297, 220), (281, 249)], 1, {}, 2910),
    "mountain": ([(251, 266), 2280, (246, 121), (244, 60), 2760, (250, 118), ENTER],
                 2, {**party(362, 9), 233: 15000}, 2515),
    "through_gate": ([(248, 266), 2240, (250, 67), 2600, (230, 137), (228, 148),
                      ENTER, (564, 395)], 2, {**party(272, 15), 233: 15000, 237: 20000}, 2710),
    "face_officer": ([(246, 200), 2300, (188, 165), "up", SPACE, ENTER, ENTER, ENTER],
                     1, {}, 2660),
    "palace_rest": (PALACE + [(504, 455), (505, 433), (240, 205)], 1, {}, 2535),
    "mountain_search": ([(566, 347), (220, 294), ENTER, ENTER, (567, 364), (614, 411),
                         (290, 180), ENTER], 2, {**party(166, 204), 233: 10000}, 2110),
    "one_vacancy": ([(500, 347)] + [ENTER] * 9, 1,
                    {**ownership(45), 1707 + 86 * 45: -1, 23: 197, 25: 11, 211: 197, 213: 11}, 2485),
    "no_neighbor": ([SPACE, ENTER, ENTER, (176, 297), (275, 135), ENTER], 1, {}, 2110),
    "status_again": ([(563, 366), (563, 366), (300, 200)], 1, {}, 2110),
    "ending_keys": (MONTH, 1, ownership(46), 4610),
})


# Repeated rests trigger an invasion in November 187. Keep the original
# city save for both branches and choose an officer only in the second.
def months(count):
    return ([(500, 347)] + [ENTER] * 12) * count


def mobilize(row):
    return months(9) + [(209, 160), 16950, (165, row), 17200, (491, 161),
                        17450, (438, 193)]


CASES.update({
    "border_winter": (months(18), 1, CASES["border"][2], 31130),
    "winter_orders": (months(15), 1, {23: 199, 211: 199, 25: 11, 213: 11}, 26255),
    "disloyalty": (months(12), 1, CASES["loyalty"][2], 21380),
    "divided_realm": (months(15), 1, ownership(20), 26255),
    "undefended": (mobilize(192) + [18100, (515, 118), 19000, (577, 294), 24500], 1, {}, 24500),
    "city_defense": (
        mobilize(214) + [step for i in range(50) for step in (17700 + 22 * i, (368, 160))]
        + [19000, (515, 118), 19900, (577, 294), 28000, ENTER, 32500],
        1, {}, 32500,
    ),
})


# Vary the defending force, then return to the map and issue nine
# further monthly orders. All three routes load the original city slot.
for companies in (20, 70, 100):
    assignment = [step for i in range(companies) for step in (17700 + i * 22, (368, 160))]
    after = [20200, (515, 118), 21100, (577, 294), 29800] + [ENTER] * 32 + [42200]
    CASES[f"defense_{companies}"] = (
        mobilize(214) + assignment + after + months(9) + [58500], 1, {}, 58000,
    )


def check(exe, game, work, reload, city, world):
    def group(names):
        directory = runs.directory(work, "orders-")
        package_assets(game, directory)
        for name in names:
            steps, slot, fields, tick = CASES[name]
            # The load menu inspects every slot. Restore the companion
            # save too, so 48FF71h sees the same location in every batch.
            if slot:
                other = 3 - slot
                (directory / f"DATA/SANDATA{other}.SAV").write_bytes(world if other == 2 else city)
                save = directory / f"DATA/SANDATA{slot}.SAV"
                prepare(save, city if slot == 1 else world, fields)
                start = reload(slot)
                events, end = actions(steps)
            else:
                start = START + click(1100, 365, 180)
                events, end = actions(steps, 1350)
            # Slot content is personal to the installation. The options
            # checkpoint covers the audio toggle before displaying the list.
            commands = (start + events + f"{tick} f\n{end} q\n").splitlines()
            if name == "city_defense":
                commands.extend(["19600 f", "22000 f"])
            if name.startswith("defense_"):
                commands.append("24500 f")
            commands.sort(key=lambda line: int(line.split()[0]))
            (directory / f"frame{tick}.bmp").unlink(missing_ok=True)
            trace = runs.replay(exe, directory, "\n".join(commands) + "\n", timeout=240)
            if name == "unification":
                if "SANGOW.XXX returned 66" not in trace or "SANEND.XXX returned 1" not in trace:
                    raise AssertionError(trace)
            elif f"exit 0 tick {end}" not in trace:
                raise AssertionError((name, trace))
            if ("SANEND.XXX returned" in trace) != (name in ("unification", "ending_keys")):
                raise AssertionError((name, trace))
            if steps is BRIDGE:
                gold = fields[229]
                built = gold >= 5000
                data = save.read_bytes()
                if (struct.unpack_from("<H", data, 221)[0] != int(built)
                        or struct.unpack_from("<I", data, 229)[0] != gold - 5000 * built
                        or ("pcm=0 " in trace) == built):
                    raise AssertionError((name, "bridge cost, count or sound"))
            if name == "city_defense":
                frame(directory, 19600, "f2db83fc79b03412e7b62084544126a188650ce56a73625ba87fa67f3b0d3d0d")
                frame(directory, 22000, "6dc5e879fb54f136dc221b3a650d8a54394b063f53de0f2c3eec533985b46aac")
            if name.startswith("defense_"):
                frame(directory, 24500, HASHES[name + "_battle"])
            if name in ("melee", "city_defense") and "pcm=0 " in trace:
                raise AssertionError("Missing attack sound")
            try:
                frame(directory, tick, HASHES[name])
            except AssertionError as error:
                raise AssertionError(f"{name} in {directory}: {error}") from error

    opening = runs.directory(work, "opening-")
    package_assets(game, opening)
    trace = runs.replay(exe, opening, "7500 f\n12500 f\n12550 q\n", timeout=240)
    if "SANBEGIN.XXX returned 1" not in trace or "SANGOW.XXX returned" not in trace:
        raise AssertionError(trace)
    frame(opening, 7500, HASHES["opening"])
    frame(opening, 12500, HASHES["title"])

    # Each worker owns a separate copy, including the ten writable DOS slots.
    names = list(CASES)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(group, [names[i::4] for i in range(4)]))


HASHES = {
    "defense_20_battle": "775f7df2bb0cfbfbc1055e0f992108ccaeaebcca53b9c9c5581fab4c821d36c5",
    "defense_20": "5f2d75b061bd5be450c9b5e1b4e60db308f656f5cae75711f0fedd5cdebcd9d0",
    "defense_70_battle": "8e7ae9fa8bdcf05cf4216b0773b653aa65864c23eee6bbb343c64dbb5dcef314",
    "defense_70": "bc7b55680a54ca8728022b35883616f288fb3edc8df698dd3b911cecb24f68d7",
    "defense_100_battle": "39f410cc9bcffe4a71ce9235bcc75df05782ab9175e4319cda3744840802cac9",
    "defense_100": "dc1cfbf5c43d914f99c8d06ce19f1ecf4c36d1b8156b2065142afb5e71b76f5d",
    "border_winter": "8fa771e305c3a5ca645a0f6886c3b44a32bca87ef80580db568c5f5fdb00d491",
    "winter_orders": "178f429999c0b90977b6801fe8091060816fee3e6a2d93e22cde224187eaa17e",
    "disloyalty": "8db271e0cb971092e9d81e31aea40050de85112864bc0587a840681946575104",
    "divided_realm": "903b35b63e9b2956c51222bab25bf96983274d978610003fd6a57e543112a06b",
    "undefended": "e46f5aa917bc83e5c227f561b3878af1883837344e06039692bdb534b9c91cc6",
    "city_defense": "a4ec6afb706259d19dbde8030c26281ae5dd29988baa7523a4abfbff929e0099",
    "inventory": "f6f29f42ef0be3f96a30d6500299e01f0afe550ef122d8d4890a997f722f159c",
    "six_months": "7a79a5b3bd368f44fd21b2565f394d590bf92070f299b2fbf0eb63d54ba623a3",
    "unification": "664d40fff2c87a2aa339568a946e9651aeb73e68bc6b1ada53478f56eb50b3fa",
    "divided": "903b35b63e9b2956c51222bab25bf96983274d978610003fd6a57e543112a06b",
    "winter": "500be2fe879a08016ac01920569e7a0a7815b448c3846dd5ab5c76b1de470cc5",
    "summer": "b58d16650edcc4ea4ed2098516d414e314325901177e76339428d522b5316619",
    "monthly_events": "0653fabb4da2b39e96d39ae3fa8e9eaeec57b454cbd3905ef30382c9d98eb027",
    "new_ruler": "9154429fe787935ca61d0b3db66ccb040f672eb41b36b12992073ce6d13149c6",
    "vacant_city": "754ca35099177ef01351ad2010deedf53e1b952a813a3321c952fcbc11924b79",
    "residence": "dd201946908606d4952e6f9035c6ac81c78a15cb6337b7a23c6637e807e82582",
    "audience": "0e71de673b2aa26aaf6c6b1ac2809fab4ba835a03c226bfd7f4ef1bbcbadf870",
    "budget": "2f142bf6f73b4a229bdc27f1b136ec8d2a1b1aceba4d6f6d4a9fc437be570f14",
    "levy": "389d0227c5fc74ab4005d67b1f85da87c48612b1dd48dc1bcd2a99b2e085eec8",
    "training": "24ee4752ecd1b349e55866dff343d52d7cc3a10c665e77abb8ff9e4adf0f4a89",
    "campaign": "37dc8730608f9715c1467036c2e2a48c4c975b377bb8ff7692abc6d4a1910f21",
    "disband": "d39eec7c46dd16fc359a5fd8c6ce43fb1ce10c5c26597b03591222b9e3980994",
    "arms": "24ee4752ecd1b349e55866dff343d52d7cc3a10c665e77abb8ff9e4adf0f4a89",
    "reward": "723b05d4a4395a5edfea8d5f5e639f67d4e755954b28321367c7947431ab0a41",
    "relief": "1f822ad6629c746068d599f12464f948f891d206cc7e8ad9d365606e47050467",
    "dismiss": "0197251db7ffb91223fa83e34d44ef35c3031bc7eb6e0f68dd9a16879212dff1",
    "recruit": "758181600efa2a8a39c9753b60c03d669a9eef85936cfa3d61f33f45cd4dc1af",
    "tax": "5ce1ca9f82c963a9692607700a06089b0481c0af69bb13408e8da1f8921e45c2",
    "transfer": "a7a1d7de982de8b342924a1ea748d8ff905932873788c94b22a5a897eaf93811",
    "trade": "b24698118fa3765842a7fcf0347d8edfc697c895bf8e15746c1d48b630d3545a",
    "alliance": "5320fd9b538c6bb92987f0caa3f15a58c115ab2bde12fb4ee6d9a5d74be27ac3",
    "offensive_pact": "27fce0469f5c516142acc41923af24b597d3e8d30df7dd5a52bd264c6e2471bb",
    "aid": "27fce0469f5c516142acc41923af24b597d3e8d30df7dd5a52bd264c6e2471bb",
    "ceasefire": "27fce0469f5c516142acc41923af24b597d3e8d30df7dd5a52bd264c6e2471bb",
    "exchange": "13ec3e50233cdd8d19332fdc40bbab4207cbe0481c59342b98857124c63a6563",
    "tribute": "ace284f373a69c724460d69d4347ebb5b2801d7e6def564414347d3ce9af9976",
    "surrender": "f11720e4cb1d4c57258892e440f99ee4b477f257019adb53dc76705f5f2ba7bc",
    "relations": "938c635c42c1be893b9a42b82d47173ac1bdca9c976b3630c28ef86d92551f21",
    "cavern": "8f9f4f199f3bbb69af25c7ba3b7a03e1272b6f9941b8c3ce03b1127f29a03885",
    "village": "949b5e1ade8bbef197b7afc9e961f17e23bf82086bed1198ce55c0fbe981fecb",
    "gold": "10d28db017a452da6522e89535c7e1522aa691ee05efa39dab6566a01567de5d",
    "relic": "c02eb17f15ef771eb32adde7a26519c083b72ef9cd903da4a7881d17000b3b2a",
    "troop_status": "d5013e68a60cf4d7c084e306590925522fd80f41dc7b03465ecd3fac84349ae9",
    "withdraw": "0baa5fdbdcd6a9bb3fd4d51f042570562b0d7924a542c5cdd63cd5a30f68d03f",
    "attack": "a4de59e9fce25cc2a9ccb3ca5fb9b1e62f48b7d41a4e59c75d5edfc13becd7df",
    "strategy": "9ed8e82c534a1ad358a2300983912a240edd93fe345cba8959e625164acdcad4",
    "battle_items": "a877690fec54ecc7178f62417b1a703c6bee409f155a072c61fcab49908a6e37",
    "rest_army": "73ca00df2242a737b161d7f3306e4109422e1d2a271043e2855e07648b3d5809",
    "opening": "34643b1e90a1a3af6263942791d7bb4b088ff192cb64020ce86b4e3f41b16719",
    "title": "a3c2ba354d8b383a42e423c228e11686cad70d9fbfd69e6ee0d686aec14c4eca",
    "conversation": "cc2c7cec71ba13f4fcf981c510a435aa0fecbca187ed7ca1893103054ae52ce0",
    "village_talk": "9d31433d6dc88351833e22a820a5d49d939a8faaf749b4b41f1f12884cabef5f",
    "map_list": "b9dbda92c221da58d4f2377d699dfbcad32762c597a557d30fd35ccb89e9eb3b",
    "empty_stores": "731b2c70dca71837528b0f3ef69aeb1941e8cd697ad1885ddd8cd6696c108d22",
    "low_supplies": "a1104e77f999b0c712e8cd3562074115963f6b9929d23fba2d0181f91c200eb3",
    "options": "a34e9110a6cea8426bfa7a69107d742385495c68c67517edaf94adff7573a0b9",
    "adviser": "984a75c58ba2a89ff103eb44ec7761f691e7dc7a00cba36534c94aeeb0a9e8a5",
    "talent": "b9d9d5ddb3ab381bcf4d4bc1f1a70722de14d1f44f88196a614376f52ae4c582",
    "military_advice": "cef7e809ea942215145a77cab909c632f9f2a95bcb7bf7c5869c7474da0f1d9f",
    "diplomatic_refusal": "434cfbc703999c044e736ef7c76d9a0ac498a3fce6d97c850c32793b614d99dc",
    "sortie": "2c02de7a5c3aecb479659e06886476d05333b8d2f470cd1ea5e7b920e39fbc43",
    "mountain_pass": "c1d96094040bf687a30e012e5cd5a17ac9da7ac7643e66d52c511b5c80d2c1f6",
    "melee": "bcff10b84ec5a425361bd2041ec4d43df5111a1ea7ca5b40d94919764a1ccdbc",
    "bridge_4999": "4700051bcd0a873331ef4a9ee614464032fa428b96655f146780c481869c383d",
    "bridge_5000": "90e9063c2125ccbd483e6cfef780a699c292e6272d761247333b073bd339023d",
    "bridge_5001": "90e9063c2125ccbd483e6cfef780a699c292e6272d761247333b073bd339023d",
    "single_guard": "b0ff7d9f1da91ff0e6a3a6d13e277de67d4db7c8a9aec68b750e3f3ca835e2e3",
    "empty_garrison": "bc5942ba3053fa064690eaaa4ea67849eabab2986363470dabd3cd034aa628bf",
    "reinforced": "9ccad1e5fbb6ad606beaa2092fb81552862f22128880dd1b6360a216ddae7e6c",
    "turn_to_host": "29bbfe32b169e78962515732d98327eb82991f5cc6da6b46a7e4f4d5f1d5caae",
    "border": "925df80d78a558464631a46748fd6423bdfe85adc0f63a8012f46e3981f2f0a5",
    "loyalty": "bdcdaa7315b49b9e9371bef8ab49a86e2c087b65c2bf7ca7452810dd5bd714e6",
    "goods": "a6daeb2a61d45a058e7d9ee1d200a2d6e8d6dd0a01f0de257eba6be1ed739056",
    "remaining_time": "21f5252933fa7ed265eb1e2869fbc4319218082015840836532ef68cad90e19d",
    "officer_list": "ab2539a84a14166b1198e020899589fe60a338dd8d9ced2ac200cc627d80e129",
    "mountain": "498ffc6de11b01b0153445f88c6316736fc3326f98538116aa1156f69ad0fbe0",
    "through_gate": "dee54ff86fbf1499cd72e3d62687da928fae31f7181613b88a76c5abb913c75c",
    "face_officer": "d941e6e922473d3673d789a9b378401650e1cd1e55a30aba733af8caeac6ab7e",
    "palace_rest": "1059e5047cec028c7817319f5d63f50ccc0a4ed945a2d35a8586c5810f97a7ee",
    "mountain_search": "4d0e8a3c85c4c1a9a58e1b70338d6215b34387b8d7d4599599e89a3f65b656ac",
    "one_vacancy": "1ef509b561e9393a3357ecffdd23a7f121afca9d32adeaf8a8642012bde59bee",
    "no_neighbor": "a5484f4c9d1f61bdad54a0a2f0f74cd2de3c9c0227403f3147b92a909cdd2d24",
    "status_again": "e3aadd92895a0406a3ae3b896a21b932dd3ff2c36a284ab29c9ab0d45531fe54",
    "ending_keys": "f0b0eda540ef50a77bb233a25a14f29001424cd77901dbb633eefad098b1a562",
}
