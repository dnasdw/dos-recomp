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
            if name == "melee" and "pcm=0 " in trace:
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
    "inventory": "f6f29f42ef0be3f96a30d6500299e01f0afe550ef122d8d4890a997f722f159c",
    "six_months": "7a79a5b3bd368f44fd21b2565f394d590bf92070f299b2fbf0eb63d54ba623a3",
    "unification": "664d40fff2c87a2aa339568a946e9651aeb73e68bc6b1ada53478f56eb50b3fa",
    "divided": "903b35b63e9b2956c51222bab25bf96983274d978610003fd6a57e543112a06b",
    "winter": "500be2fe879a08016ac01920569e7a0a7815b448c3846dd5ab5c76b1de470cc5",
    "summer": "b58d16650edcc4ea4ed2098516d414e314325901177e76339428d522b5316619",
    "monthly_events": "0653fabb4da2b39e96d39ae3fa8e9eaeec57b454cbd3905ef30382c9d98eb027",
    "new_ruler": "9154429fe787935ca61d0b3db66ccb040f672eb41b36b12992073ce6d13149c6",
    "vacant_city": "754ca35099177ef01351ad2010deedf53e1b952a813a3321c952fcbc11924b79",
    "residence": "6e023ebeed768f077def03478d591e0591b786427251648bc4b77b9fe4e1ec9c",
    "audience": "7dc4b34ce11a2eac9a637975aacf4a028bc45783a09a8b6d81abf733fbccf5fa",
    "budget": "1639bd4109f252e2eda1e3a66d27ad2ac7400307259db8753efc9df64fe269f4",
    "levy": "2b060decc40d1ebbba4251ddbde8ad43639f9211525ea3198a9fa2472148e63c",
    "training": "8a504cb2be22d3deca92c91a440d294ed7f763c858505cbf5b1bc5a977920aed",
    "campaign": "a3dac31def9d187c37d20aa099610a6e00af3f725505908098d3608849a68a54",
    "disband": "f5b34b5c5ffd5e92f6a21a07bb4f67505cb1b9cbe7fdfd69ca0181e5635ed07d",
    "arms": "8a504cb2be22d3deca92c91a440d294ed7f763c858505cbf5b1bc5a977920aed",
    "reward": "92731ca30cc2347438a692ac56173eb7c0cdbc307ba292603ffb3bbe8dff030c",
    "relief": "aa3001a19c72f4e4cf8fa4474e102de8b91713606c1f7ef19bb186d9190a4af5",
    "dismiss": "3c2eda3a3cc60028c8bec81f5c540a12d6f3a8db76a523c27ac1471e74da9926",
    "recruit": "b284898a2579a4fd4782be9f923a1d1f3ccfcea75478ac03b916081ca86d7f13",
    "tax": "5d90b7d12409cb0d4a3aa5ccb7296e2763b2fa62ddd088e741d1454e2af87e15",
    "transfer": "80463e5ea3613e34275d1fdaa4f696858e4a99bbcd0dfda37f64be1bcbfb181b",
    "trade": "e743f0b04f08762daf9ddec4071a45ad71023b6fdd0079bf67f907fc3a3f1f18",
    "alliance": "f724ee304cb08ab054f63a2fa4253758e471ca5279eb3182bacc2fa344fd3464",
    "offensive_pact": "c484610ff2ccc12516f1c3579fd53a02c3e8962a07a525fe2b812970cee701d6",
    "aid": "c484610ff2ccc12516f1c3579fd53a02c3e8962a07a525fe2b812970cee701d6",
    "ceasefire": "c484610ff2ccc12516f1c3579fd53a02c3e8962a07a525fe2b812970cee701d6",
    "exchange": "1f0cea266258340486ff7b177166bebae6cdce457e7e313ac38c7849dfe9d4c7",
    "tribute": "16e956ac56dbe397b825ef6bc2dd6c28e8154eb52224b3af5f05c6f4f2b5bfa9",
    "surrender": "29abcdfa6f7e279a9cfd28ffa980b6a7b0e887e8784703ca1bc728b60e62606a",
    "relations": "bab5befee332fec3aac8ffc88bdcc159241fb106eb4914fc89bd319a040a5d29",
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
    "adviser": "539e3d25ac5a5147b43574d52bc7cfcbdcd1e9866f1db5f6135ed9759b334b21",
    "talent": "6dfa361341dfb2be7276b66d161ab2ba1a6b80cfaa4e69b1d6623b65f10c029a",
    "military_advice": "7ecd578e1dd18b7ab03a02acdd42c5e3009b5ec74fd13f7b8019c5fa2f698342",
    "diplomatic_refusal": "6eff4fffe8277d9505edd72ae563d7f36879944dadf277a63da2b9e5275bae21",
    "sortie": "f0df1ba3b74ef0e6f9f53a721966cebeddee029fcb88d1a9cacce3b2ed7d6a8a",
    "mountain_pass": "c1d96094040bf687a30e012e5cd5a17ac9da7ac7643e66d52c511b5c80d2c1f6",
    "melee": "bcff10b84ec5a425361bd2041ec4d43df5111a1ea7ca5b40d94919764a1ccdbc",
    "bridge_4999": "4700051bcd0a873331ef4a9ee614464032fa428b96655f146780c481869c383d",
    "bridge_5000": "90e9063c2125ccbd483e6cfef780a699c292e6272d761247333b073bd339023d",
    "bridge_5001": "90e9063c2125ccbd483e6cfef780a699c292e6272d761247333b073bd339023d",
    "single_guard": "b0ff7d9f1da91ff0e6a3a6d13e277de67d4db7c8a9aec68b750e3f3ca835e2e3",
    "empty_garrison": "bc5942ba3053fa064690eaaa4ea67849eabab2986363470dabd3cd034aa628bf",
    "reinforced": "9ccad1e5fbb6ad606beaa2092fb81552862f22128880dd1b6360a216ddae7e6c",
    "turn_to_host": "ee09562f55f453aeef4f2f2343d94b49ac8c125d34a9aa23420c956ed713c671",
    "border": "925df80d78a558464631a46748fd6423bdfe85adc0f63a8012f46e3981f2f0a5",
    "loyalty": "bdcdaa7315b49b9e9371bef8ab49a86e2c087b65c2bf7ca7452810dd5bd714e6",
    "goods": "172f5abd43660149bb0f5b60e9cf43427b41c28e50da118ae8e9bf60f82de9f5",
    "remaining_time": "21f5252933fa7ed265eb1e2869fbc4319218082015840836532ef68cad90e19d",
    "officer_list": "68aa22c70f3f6df902510d42007a5d51eb01868b56dcaee6ee3a6dca0397a51f",
    "mountain": "498ffc6de11b01b0153445f88c6316736fc3326f98538116aa1156f69ad0fbe0",
    "through_gate": "dee54ff86fbf1499cd72e3d62687da928fae31f7181613b88a76c5abb913c75c",
    "face_officer": "7f5e1e76a115f6efee6d05276a06ce7283b4c08513d024f06a8149697d4dd6f2",
    "palace_rest": "008db0c39f8d7edac022852fa86a7842fccf5de887a7b6bc1e819dc39c68f7b3",
    "mountain_search": "4d0e8a3c85c4c1a9a58e1b70338d6215b34387b8d7d4599599e89a3f65b656ac",
    "one_vacancy": "1ef509b561e9393a3357ecffdd23a7f121afca9d32adeaf8a8642012bde59bee",
    "no_neighbor": "a5484f4c9d1f61bdad54a0a2f0f74cd2de3c9c0227403f3147b92a909cdd2d24",
    "status_again": "e3aadd92895a0406a3ae3b896a21b932dd3ff2c36a284ab29c9ab0d45531fe54",
    "ending_keys": "f0b0eda540ef50a77bb233a25a14f29001424cd77901dbb633eefad098b1a562",
}
