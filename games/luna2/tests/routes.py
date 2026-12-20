"""Real-time mouse replays. Integer steps wait that many guest milliseconds."""

# All coordinates refer to the 640 by 400 game screen.
TITLE = ((318, 276), 3580)
EXIT_SHOP = ((175, 180, 2),) * 3
SAVE_SECOND = ((251, 359), (225, 234), (198, 175), 1100)


def visit(row):
    return ((53, 355), (50, 212 + 20 * row), 550, (153, 172))


LEAVE = ((111, 200, 2), (112, 200, 2))
HIRE = visit(6) + ((47, 318), (51, 276), (120, 160), (304, 260), (238, 257), (160, 150)) + LEAVE
SWORD = visit(0) + ((46, 276), (31, 224), (173, 373), (98, 369))
EQUIP = SWORD + EXIT_SHOP + ((444, 64), (275, 319), (249, 375), (183, 369))
LESSON = visit(3) + ((44, 346), (31, 232), (58, 268), 3300)
COACH = visit(8) + ((88, 374), (62, 311), (39, 303), 3000)
LAND = visit(7) + ((57, 364), 5500, (57, 314), (49, 353), 1500)
FIELD = ((158, 185, 2), (114, 194), 3200, (169, 192), 500)
EAST = FIELD + ((444, 197), 300, (498, 197), 8000)
RUINS = FIELD + ((321, 300), (379, 165), 12500) * 4 + ((431, 204), 4200, 3500)
LAB = FIELD + ((469, 65), (379, 165), 12500) * 4 + ((522, 108), 4200, 4800)
DOOR = RUINS + ((252, 144, 1, 2500), (242, 116, 1, 2000), (240, 139, 1, 1200))
# Walk through the trap and into the skeleton encounter.
MOVES = {"e": (270, 137), "w": (106, 126), "s": (122, 219)}
BATTLE = LAB + tuple(
    click for direction in "eeewewweewwssw"
    for click in ((*MOVES[direction], 1, 1900), (190, 174))
) + (7300,)
CAST = BATTLE + ((187, 162),)
DEFEND = BATTLE + ((187, 119), 24000)
STRIKE = DEFEND + ((178, 41), (287, 173), (279, 140), (263, 106))


# A save produced by the game supplies each starting state. The few changes
# below affect one field each and use the game's little-endian record widths.
def gold(amount):
    return ("LUNACHAR", 20, "I", amount)


# Checked prefixes of SHA-256 over the displayed frame. Save-producing cases
# use record checks instead so other slot names cannot affect the result.
CASES = (
    ("arm_save", None, None, EQUIP + LEAVE + SAVE_SECOND),
    ("sword_short", gold(3502), "d827bb2aa767f7ce5a9253ff", SWORD),
    ("sword_exact", gold(3503), "66b701832e4cfbc1b583d4f1", SWORD),
    ("sword_stats", None, "074ac3143cd35eae9bac1fa2",
     SWORD + EXIT_SHOP + ((444, 64), (335, 319), (317, 282),)),
    ("resale_price", None, "399d9ffcb79b9ed6e9b81c6c",
     SWORD + ((41, 290, 2), (129, 274), (120, 184), (113, 244),)),
    ("short_fee", gold(249), "8654da1ff8eb197616f66164", LESSON),
    ("exact_fee", gold(250), "9a60be5a8e94705370fa31bb", LESSON),
    ("ride_short", gold(1199), "cae1e98cd19175d9b2df8240", COACH),
    ("ride_exact", gold(1200), "9dbec8ae80d0051e96cda0f2", COACH),
    ("ride_mid", None, "2cbaff20e1bd890a48953179",
     visit(8) + ((88, 374), (62, 335), (39, 321), 3000, 26000, (53, 355),)),
    ("carriage", None, "ca8ed15aa1d52f3b3b27970d",
     visit(8) + ((88, 374), (62, 355), (39, 303), 3000, 36000, (53, 355), 90000,)),
    ("heal_injury", ("LUNACHAR", 42, "H", 30), "b0ecfc5079da44b8e67d3362",
     visit(4) + ((52, 339), (162, 373), (54, 341), (45, 365), 2200,)),
    ("already_healthy", None, "9fe644119909401e449a0067", visit(4) + ((52, 339),)),
    ("dark_temple", None, "7b86c475177d711a82ddbd13", visit(5) + ((124, 340), (72, 386), 2500,)),
    ("food_buy", None, "431bd0214a65892cd6843257",
     visit(1) + ((48, 271), (46, 217), (66, 250), (48, 288),)),
    ("shop_request", None, "3579e4d6e4c86a6cea724fb5",
     visit(0) + ((81, 328), (368, 385), (190, 385),)),
    ("delivery", None, "e967201e8dccda079c34717b",
     visit(6) + ((85, 347), (69, 352), (200, 372), (62, 365), (135, 190),
                 (355, 234, 2), (355, 234, 2), (126, 354), (99, 291),)),
    ("hire_save", None, None,
     HIRE + SAVE_SECOND),
    ("dismiss", None, "3b0eab4f975e2c6d24aab7b2", visit(6) + ((127, 316),)),
    ("king", None, "fe28d844b11869273591960a", visit(7) + ((70, 347),)),
    ("inn", None, "2ff3a4ecc4fb51e79a7d0cc7", visit(6) + ((83, 376),)),
    ("school", None, "36665c2dfab87936c7d66f6a", visit(3) + ((81, 373),)),
    ("bought", gold(23000), None, LAND + LEAVE + SAVE_SECOND),
    ("land_short", gold(22999), "cf969b339f50ce90acac3935", LAND),
    ("magic_slots", None, "b3d16c899a7e3a4d0c0a5b0d", ((126, 356), (100, 273),)),
    ("rename", None, "d21e7739f545a81b123ee7fb", ((251, 359), (223, 314),)),
    ("empty_pack", None, "16a62d6fc6e72cd681a6300b", ((444, 64), (335, 319),)),
    ("map", None, "e965f4dafd15ccc81fa0fc87", ((186, 356), (121, 120),)),
    ("battle_orders", None, "4c912cd60056c5a1e91cedb5", ((126, 356), (100, 333),)),
    ("formation", None, "5626badac3096fbf3a465222", ((126, 356), (100, 353),)),
    ("portrait", None, "17d892bc2c7cb8b056853f5d",
     ((251, 359), (223, 335), (247, 194), (464, 64),)),
    ("display", None, "7b331c02e313c7599d5a9021", ((251, 359), (223, 293),)),
    ("weakness", "title", "9fc43de2158e167c1763cf44", TITLE + ((398, 72),)),
    ("family", "title", "ce704d97ccb6af1356f23407", TITLE + ((398, 49),)),
    ("gender", "title", "228fc97163ad6280a71fa3c0", TITLE + ((398, 98),)),
    ("opening", "title", "f75759c0eb2a0c45923c3d0a", ((318, 325), 208000,)),
    ("camp", None, "39de6d34c1807a57877da67e",
     FIELD + ((280, 357), (230, 342), (243, 383), 11500, (334, 302),)),
    ("field_magic", None, "df071810df0831d2641e9ecf", FIELD + ((280, 357), (236, 235),)),
    ("empty_distribution", None, "ce0ed512c4f2a7c705dc6c19",
     FIELD + ((280, 357), (234, 362), (235, 359),)),
    ("world_map", None, "545098e10eaa5e461a78fc9d", FIELD + ((346, 353),)),
    ("east_journey", None, "c8426a0769707175f0a4d2e0", EAST + ((522, 169), 6500) * 35),
    ("east_save", None, None,
     EAST + ((420, 356), (396, 294), (382, 212), 1300,)),
    ("one_ration", ("OYABUN", 22, "H", 1), "8e8affa5232d02fe4b988063", EAST),
    ("two_rations", ("OYABUN", 22, "H", 2), "c8eb60d26feb8795fb8903ae", EAST),
    ("locked_door", None, "48529b581267b508c02a634a",
     DOOR),
    ("spell_none", None, "488e97b2f0327666c9103106", BATTLE + ((187, 162),)),
    ("special_none", None, "90162ae22fae2c22eb6d15ad", BATTLE + ((187, 182),)),
    ("bag_none", None, "7a2f3f31be5b90cffc936610", BATTLE + ((187, 226),)),
    ("shout", None, "30c2e65212454a431fcd39ec", BATTLE + ((187, 206),)),
    ("escape_wall", None, "70b826eef83acfdcf08f8931", BATTLE + ((187, 251), (0, 0), 5000,)),
    ("battle_unarmed", None, "5a84fe57d0ecbdf4ef53c881", BATTLE + ((187, 95),)),
    ("battle_move", None, "65180e084bf18c3e1e866e96", BATTLE + ((187, 140), (321, 149), 20000,)),
    ("enemy_turn", None, "48e822ebe143edece903c900", DEFEND),
    ("unarmed_defeat", None, "e3589aa7db0c4b41943108aa",
     DEFEND + ((181, 61), 24000) * 4 + ((256, 190), 7000)),
    ("armed_defeat", "armed", "4b60787750dba27b37fdfa29",
     STRIKE + (38000, (183, 38), (288, 173), (279, 141), (264, 109), 37000,)),
    ("sword_hit", "armed", "10b539fa4f594b6369c97cb3", STRIKE + (18000,)),
    ("distant_target", "armed", "e2d3bc5146d89272d1c9613b",
     BATTLE + ((187, 95), (382, 15), (372, 22), (364, 23), 21000,)),
    ("below_build_threshold", ("TOWNDATA", 194, "H", 99), "600e0f792347a93a8eefae09",
     ((251, 359), (220, 351),)),
    ("occupied_plot", ("TOWNDATA", 194, "H", 100), "78d4a14069693d83a70de2c7",
     ((251, 359), (220, 351), (197, 244), 1200, (153, 145),)),
    ("retire", None, "1e9f17e8f1f5b7fdaa147359", ((251, 359), (222, 353), (342, 377), 7000,)),
    ("load_town", None, "e8d58863b0c5366ea5b2e15e", ((251, 359), (222, 253), (193, 190), 6800,)),
    ("party_formation", None, "bae8b86e668e1627c7f8a069",
     HIRE + ((126, 356), (100, 353), (81, 370),)),
    ("custom_character", "title", "d3c75e3e75d2ac1aee5a3335",
     TITLE + ((398, 98), (387, 172), (397, 49), (374, 121), (402, 77), (382, 157),)),
    ("training_broke", gold(0), "eb0ed994bc54294d0a6feb6c",
     visit(3) + ((121, 342), (86, 232), (39, 272), 6100,)),
    ("stat_lesson", None, "6a7659b25a48f3ef1d6b363d",
     visit(3) + ((121, 342), (86, 232), (39, 272), 6100,)),
    ("temple_training", None, "a2864dc4be5a3ab868a6b0d6",
     visit(4) + ((110, 330), (40, 351), (43, 363), 8000,)),
    ("town_magic", "mage", "9f06d8970161a95f6076db8a",
     ((444, 64), (205, 320), (185, 287),)),
    ("remove_item", "armed", "1df22859c417237cd4165698",
     ((444, 64), (275, 319), (140, 263), (140, 300),)),
    ("remove_all", "armed", "8f5a829d84b6ac59aa903b5e",
     ((444, 64), (275, 319), (375, 372), (341, 370),)),
    ("distribute", None, "ef75bc341cbc53f07027b42e",
     HIRE + ((126, 356), (99, 368), (42, 367), (46, 380), (429, 47),)),
    ("companion_status", None, "512a9929589e6dd506d45b4e",
     HIRE + ((574, 65), (497, 314),)),
    ("set_tactics", None, "cd406f40db0f4f1ef6a9961d",
     HIRE + ((126, 356), (100, 330), (161, 228), (567, 76),)),
    ("physical_target", "mage", "b888fc17679354b3025933e8",
     CAST + ((166, 132), (163, 98), (384, 13), (373, 21), 18000,)),
    ("curse", "mage", "0a2fbacde366f84f3742eb22",
     CAST + ((182, 196), (182, 163), (382, 14), (378, 19), 22500,)),
    ("flame", "mage", "bcbdab16eef2214e229f0fb1",
     CAST + ((164, 148), (157, 150), (139, 118), (381, 15), (372, 25), 25100,)),
    ("chill", "mage", "bcbdab16eef2214e229f0fb1",
     CAST + ((164, 148), (157, 150), (138, 140), (381, 15), (372, 25), 24500,)),
    ("shock", "mage", "bcbdab16eef2214e229f0fb1",
     CAST + ((164, 148), (157, 150), (138, 159), (381, 15), (372, 25), 25000,)),
    ("cure", "mage", "71617d60875b81e327f51dc2",
     CAST + ((165, 169), (156, 151), (324, 118), (314, 87), 22000,)),
    ("holy_target", "mage", "6a5ddbab5baf6f117b37aece",
     CAST + ((165, 169), (156, 128), (318, 118), (313, 78), 24000,)),
    ("dark_target", "mage", "7782ee00c4495949b5618f91",
     CAST + ((182, 196), (173, 185), (382, 14), (375, 22), 23800,)),
    ("light_details", "mage", "490f5ec22aeaabbbee85a675",
     ((444, 64), (205, 320), (185, 287), (182, 224), (396, 51), (312, 200),)),
    ("dismiss_member", None, "f2e0d28b91b0cfd14823a85d",
     HIRE + visit(6) + ((127, 316), (51, 262), (46, 289), (167, 262),
                        (118, 291), (41, 375), (178, 151), (73, 327), (136, 190),)),
    ("two_travellers", None, "45e9f517d2a017721c773f62",
     HIRE + EAST),
    ("companion_camp", None, "c4d2662057c982edb874148a",
     HIRE + FIELD + ((280, 357), (230, 342), (243, 383), 11500, (334, 302),)),
    ("field_orders", None, "23bbe1aa0c7ade41fe000c27",
     HIRE + FIELD + ((278, 358), (243, 318), (223, 304), (435, 195),)),
    ("resale", None, "1b866d4e4681442730b22982",
     SWORD + ((41, 290, 2), (129, 274), (120, 184), (113, 244),
              (149, 375), (77, 368), (153, 185),)),
    ("autoequip", None, "e72cffe77768ee5366e3c7fa",
     EQUIP),
    ("full_rations", ("OYABUN", 22, "H", 3), "54715ce1364b86d521516b72",
     EAST),
    ("west", ("OYABUN", 22, "H", 30), "47ddf47e96e4376b395d59a0",
     FIELD + ((161, 141, 1, 1400), (379, 165), 18000, (175, 173), 11500,)),
    ("failed_pick", ("LUNACHAR", 128, "B", 1), "48529b581267b508c02a634a",
     DOOR),
    ("pick_lock", ("LUNACHAR", 128, "B", 99), "5f4de1fdfc01a708cbd1270d",
     DOOR),
    ("ruin_deep", ("LUNACHAR", 128, "B", 99), "02829f171e74b688d1f6f8fd",
     DOOR + ((153, 180), (245, 134, 1, 3600), (190, 174), (112, 112, 1, 3000),
             (190, 174), (254, 138, 1, 2800), (190, 174), 8000,)),
    ("ruin_party", ("LUNACHAR", 128, "B", 99), "784876d1eaf8bb6f1c7b53e2",
     DOOR + ((153, 180), (89, 358), (55, 285),)),
)
