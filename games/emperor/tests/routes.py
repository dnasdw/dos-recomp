"""Slot-one replay inputs, capture ticks and SHA-256 prefixes for the final BMP."""

from .smoke import click


def repeat(tick, count, spacing, x, y, button=1):
    return "".join(click(tick + i * spacing, x, y, button) for i in range(count))


DRAG = "1840 m 544 186 1\n1850 m 544 112 1\n1870 m 544 112 0\n"

LOAD = (
    click(290, 304, 375)
    + click(365, 409, 240)
)
PALACE = (
    LOAD
    + repeat(540, 4, 80, 306, 222)
)
COURT = (
    LOAD
    + click(550, 350, 220)
    + repeat(620, 2, 170, 405, 300)
)
EMBASSY = (
    COURT
    + click(1020, 436, 205)
    + click(1120, 440, 244)
    + click(1400, 343, 295)
    + click(1650, 451, 295)
    + click(1930, 352, 129)
)
DEFENCE = (
    click(290, 304, 375)
    + click(369, 409, 240)
    + repeat(580, 4, 80, 306, 222)
    + click(980, 405, 300)
)
DEPLOY = (
    DEFENCE
    + click(1390, 27, 333)
    + click(1480, 182, 84)
    + click(1580, 44, 334)
    + click(1660, 183, 142)
    + click(1780, 59, 331)
    + click(1860, 174, 210)
)
ORDERS = (
    DEPLOY
    + click(2000, 334, 368)
    + repeat(2450, 9, 230, 560, 180)
)
MINISTRY = (
    COURT
    + click(1020, 188, 211)
    + click(1120, 208, 245)
    + click(1420, 360, 304)
)
RETURN = (
    PALACE
    + click(920, 80, 140)
    + repeat(1200, 9, 140, 290, 200, 2)
)

# Name, save changes, normal mouse input, capture tick, expected frame.
PHARMACY = PALACE + click(920, 556, 160) + click(1300, 135, 287)
CONFIRM = click(2060, 314, 359) + click(2350, 343, 294) + click(2840, 159, 285) + click(3080, 160, 225)

ADVANCE = (
    ORDERS + click(4800, 351, 156) + click(5200, 343, 289) + click(5890, 181, 83)
    + click(6080, 251, 82) + click(6530, 333, 154) + click(6830, 260, 85) + click(7040, 334, 378)
)
FOLLOW = "".join(click(t, 334, 368) + repeat(t + 370, 5, 218, 560, 180)
                 for t in range(9900, 29900, 1780))

ROUTES = (
    ("discard", dict(phase=1, medicine=(0xC0, 0)),
     PHARMACY + click(1650, 105, 268) + CONFIRM, 3460, "71792add578441a598876bce"),
    ("trial", dict(phase=1, medicine=(0xC0, 0)),
     PHARMACY + click(1650, 127, 268) + CONFIRM, 3460, "9767d7fb019265ddd4ab5e84"),
    ("take", dict(phase=1, medicine=(0xFC, 4)),
     PHARMACY + click(1650, 151, 268) + CONFIRM, 3460, "dc8152d5034d98768b8d56c2"),
    # The four equally weighted attributes also cross the combined thresholds.
    *((f"rating-{n}", dict(age=30, life=0, rating=n), LOAD + repeat(585, 22, 105, 306, 222),
       3040, "b3f6e4b2a63ac38c03777fbe")
      for n in (99, 100, 199, 200, 299, 300, 399, 400, 499, 500)),
    *((f"due-{row}-{col}-{n}", dict(period=1, phase=2, due=(row, col, n)),
       RETURN + repeat(2860, 4 if row == 3 else 5, 80, 306, 222), 3370, "e0c7d9488f50b074fe65b6fa")
      for row, col, n in ((1, 0, 2), (3, 4, 1), (3, 4, 2), (3, 4, 3), (3, 4, 100),
                          (5, 1, 2), (9, 1, 2), (33, 1, 2), (63, 0, 2), (63, 1, 2), (63, 2, 2))),
    # Calendar and work in progress
    ("calendar-0", dict(period=1, phase=2),
     RETURN + repeat(2830, 7, 80, 306, 222) + click(3450, 405, 300) + repeat(3760, 4, 80, 306, 222),
     4330, "d63f09d03238dad233da4b42"),
    ("calendar-11", dict(month=11, period=1, phase=2),
     RETURN + repeat(2830, 7, 80, 306, 222) + click(3450, 405, 300) + repeat(3760, 4, 80, 306, 222),
     4330, "2082b8b7a9dd7e0ce3d16124"),
    ("calendar-5", dict(month=5, period=1, phase=2),
     RETURN + repeat(2830, 7, 80, 306, 222) + click(3450, 405, 300) + repeat(3760, 4, 80, 306, 222),
     4330, "1620e40f3f5b873dfcd6abb2"),
    ("palace-new-year", dict(month=11, period=1, phase=2),
     PALACE + click(920, 96, 52) + repeat(1210, 3, 80, 306, 222) + click(1690, 542, 270)
      + repeat(2060, 10, 120, 520, 150, 2),
     3400, "8daa9e2d791369f7a4474410"),
    ("project-242", dict(month=11, period=1, phase=2, project=0),
     RETURN + repeat(2900, 4, 80, 306, 222),
     3410, "00392eea3fd3d9256ea47eae"),
    ("project-246", dict(month=11, period=1, phase=2, project=2),
     RETURN + repeat(2900, 4, 80, 306, 222),
     3410, "00392eea3fd3d9256ea47eae"),
    ("summer", dict(month=5, period=1, phase=2),
     PALACE + click(920, 152, 172) + repeat(1150, 14, 80, 306, 222) + click(2400, 96, 52)
      + repeat(2600, 7, 80, 306, 222),
     3330, "24dbc9685d41a1fe443355b8"),
    ("theatre", dict(month=11, period=1, phase=2),
     PALACE + click(920, 415, 104) + repeat(1300, 15, 125, 537, 180),
     3380, "7c5e7ac91a7a11fa2f21525c"),
    # Court and administration
    ("accept-appointment", {},
     COURT + click(1020, 460, 265) + click(1120, 479, 276) + click(1400, 343, 295)
      + click(1650, 554, 400) + click(1730, 504, 134) + click(2540, 347, 295),
     2830, "afa20024f539a5f2943982a5"),
    ("adjust-training", {},
     COURT + click(1060, 415, 161) + click(1250, 422, 224) + click(1480, 234, 142)
      + click(1820, 451, 83) + click(1960, 486, 279),
     2200, "96ce37c9d23825a2877f34d6"),
    ("appointments", {},
     COURT + click(1020, 460, 265) + click(1120, 503, 276) + click(1400, 343, 295),
     1630, "985a35146660f6793562f148"),
    ("approve-training", {},
     COURT + click(1060, 415, 161) + click(1250, 398, 224) + click(1480, 234, 142)
      + click(1730, 341, 302),
     2130, "9fd9d65c17950d4264562ed2"),
    ("army-records", {},
     COURT + click(1060, 103, 220) + click(1250, 132, 275) + click(1480, 234, 142),
     1710, "cdc8c78a4c3932952ea3de77"),
    ("auto-appoint", {},
     COURT + click(1020, 460, 265) + click(1120, 431, 276) + click(1400, 343, 295)
      + click(1650, 52, 181) + click(1730, 575, 289),
     2050, "cdf2c3feff4be79478cea850"),
    ("cancel-war", {},
     MINISTRY + click(1760, 543, 114) + click(1880, 612, 255) + click(2320, 343, 294)
      + click(2800, 552, 195, 2) + click(3140, 345, 288),
     3490, "352dc96f1ef22ad0fea7c0db"),
    ("census", {},
     COURT + click(1020, 166, 270) + click(1120, 111, 280) + click(1400, 343, 295),
     1630, "454a1cc9dcd02fc3bd33ea8a"),
    ("collect-taxes", {},
     COURT + click(1020, 166, 270) + click(1120, 135, 280) + click(1400, 408, 137)
      + click(1480, 444, 239) + click(1760, 151, 381),
     2020, "b3aa48feed830f9283f4d56b"),
    ("confirm-taxes", {},
     COURT + click(1020, 166, 270) + click(1120, 207, 280) + click(1400, 343, 295)
      + click(1650, 345, 293),
     1910, "3b26eb6bbb940676b1dcaa58"),
    ("decline-appointment", {},
     COURT + click(1020, 460, 265) + click(1120, 479, 276) + click(1400, 343, 295)
      + click(1650, 554, 400) + click(1730, 504, 134) + click(2010, 299, 285),
     2270, "ffda12abbe597047b5b6e08e"),
    ("dismiss-workers", {},
     COURT + click(1020, 215, 173) + click(1120, 151, 217),
     1380, "854b9baaccf87963df42e32d"),
    ("drill", {},
     COURT + click(1020, 390, 162) + click(1160, 386, 212) + click(1530, 346, 290),
     1790, "44ee36c8157d995c51ca5469"),
    ("embassy-demand", {},
     EMBASSY + click(2210, 360, 365) + click(2510, 502, 181) + click(2590, 539, 329),
     2970, "3d820f66d8bcb19edbb3b115"),
    ("embassy-gift", {},
     EMBASSY + click(2210, 312, 365) + click(2510, 500, 130) + click(2590, 541, 335),
     2850, "3b9b416a63b7fefdf0d929e4"),
    ("embassy-offer", {},
     EMBASSY + click(2210, 287, 365) + click(2510, 501, 130) + click(2590, 541, 338)
      + click(2870, 310, 163) + click(2950, 345, 292),
     3350, "83dea5b1a91ff10cea1e814f"),
    ("embassy-status", {},
     EMBASSY + click(2360, 260, 357) + click(2650, 501, 126) + click(2820, 545, 329)
      + click(3120, 196, 115) + click(3420, 340, 292),
     3730, "2af7bc2ede18dcd3acc6fc2f"),
    ("embassy-treaties", {},
     EMBASSY + click(2210, 410, 365) + click(2510, 472, 269) + click(2590, 323, 181),
     2910, "4b373da5be10b56a6ece3240"),
    ("enlist", {},
     COURT + click(1020, 188, 211) + click(1120, 184, 245),
     1380, "57ca33f5e137d92a973386a8"),
    ("finance-reports", {},
     COURT + click(1020, 94, 223) + click(1120, 84, 275) + click(1400, 610, 284)
      + click(1480, 612, 380),
     1800, "c0eb44a52ad2d212bb9668eb"),
    ("foreign-map", {},
     COURT + click(1020, 500, 217) + click(1120, 478, 239) + click(1400, 171, 244)
      + click(1680, 111, 230) + click(1760, 246, 177) + click(1840, 589, 446),
     2160, "384bc340d0b2e5759606a072"),
    ("foreign-policy", {},
     COURT + click(1020, 500, 217) + click(1120, 526, 239),
     1380, "c37c1821245c227f441e403c"),
    ("inspect-officers", {},
     COURT + click(1060, 532, 240) + click(1250, 523, 275) + click(1480, 234, 142),
     1710, "7be715c3a15af64e359e7279"),
    ("law-records", {},
     COURT + click(1020, 149, 194) + click(1120, 158, 222),
     1380, "236dbc176e3287038e1edf18"),
    ("law-report", {},
     COURT + click(1020, 149, 194) + click(1120, 134, 222),
     1380, "fa74f1d50ceb469d5c7029bf"),
    ("local-appointments", {},
     COURT + click(1020, 460, 265) + click(1120, 431, 276) + click(1400, 343, 295)
      + click(1650, 544, 208) + click(1730, 565, 206) + click(1810, 580, 296),
     2130, "43e8ebd60148801312f91ab9"),
    ("local-general", {},
     COURT + click(1020, 497, 125) + click(1120, 316, 157) + click(1400, 343, 295),
     1630, "abe9ad38404760d58db019cb"),
    ("military-map", {},
     COURT + click(1060, 103, 220) + click(1250, 106, 275) + click(1480, 234, 142),
     1710, "f958513aaeb6cac23262699d"),
    ("minister-advice", {},
     COURT + click(1020, 112, 300) + click(1350, 253, 129),
     1610, "3d8a16b098ef21d304bb71c9"),
    ("move-reserves", {},
     COURT + click(1020, 390, 162) + click(1160, 361, 212) + click(1580, 552, 68)
      + click(1710, 599, 295),
     1920, "9392de895fb7410e819f456c"),
    ("neighbours", {},
     COURT + click(1020, 500, 217) + click(1120, 502, 239),
     1380, "ccd96d0c6b4bbd35cd1792e8"),
    ("official-rank", {},
     COURT + click(1020, 460, 265) + click(1120, 455, 276) + click(1400, 343, 295)
      + click(1650, 510, 128) + click(2040, 298, 154) + click(2340, 327, 286),
     2670, "dc0e1ddfc4056ff31b1b829e"),
    ("prefects", {},
     COURT + click(1020, 94, 223) + click(1120, 132, 275),
     1380, "a17025af560c6e1654c486ea"),
    ("province-project", {},
     COURT + click(1030, 265, 141) + click(1340, 325, 156) + click(1620, 364, 299)
      + click(1900, 326, 291),
     2160, "fc9a2920803c1dc2b4012e95"),
    ("province-workers", {},
     COURT + click(1030, 265, 141) + click(1340, 300, 150) + click(1620, 364, 293)
      + click(1900, 320, 295),
     2160, "853dbd02ecbf5703e572ac05"),
    ("public-works", {},
     COURT + click(1020, 215, 173) + click(1120, 247, 217) + click(1400, 425, 295)
      + click(1980, 327, 298) + click(2250, 343, 290) + click(2640, 342, 292) + click(3050, 151, 370),
     3400, "98ff85dba206032e520a8add"),
    ("purchase-equipment", {},
     COURT + click(1020, 166, 270) + click(1120, 183, 280) + click(1400, 343, 295)
      + click(1650, 548, 80) + click(1730, 554, 392),
     1990, "9cce494c8867499a6244f674"),
    ("raise-troops", {},
     COURT + click(1020, 188, 211) + click(1120, 160, 245) + click(1400, 409, 81)
      + click(1480, 444, 272),
     1740, "75bc9e6efb9ac36d2c9be689"),
    ("receipts", {},
     COURT + click(1020, 94, 223) + click(1120, 156, 275),
     1380, "6089c28ddbac1c467d58d0d3"),
    ("recruit-workers", {},
     COURT + click(1020, 215, 173) + click(1120, 175, 217) + click(1440, 404, 110)
      + click(1540, 444, 263) + click(1840, 145, 371),
     2040, "2e7e5bac27225cc2e6210339"),
    ("region-budget", {},
     COURT + click(1020, 166, 270) + click(1120, 159, 280) + click(1400, 343, 295)
      + click(1650, 424, 300) + click(1930, 412, 117) + click(2010, 451, 314) + click(2090, 225, 142),
     2410, "28390881ad7cbef097d22392"),
    ("region-map", {},
     COURT + click(1020, 94, 223) + click(1120, 36, 275) + click(1460, 376, 204),
     1610, "bf2caf7aa788da7a8994880c"),
    ("regional-forces", {},
     COURT + click(1020, 497, 125) + click(1120, 340, 157) + click(1400, 343, 295),
     1630, "abe9ad38404760d58db019cb"),
    ("regional-reports", {},
     COURT + click(1020, 94, 223) + click(1120, 60, 275) + click(1400, 610, 194)
      + click(1480, 610, 284) + click(1560, 610, 372),
     1880, "938d67b6830ae1cbc4da7c8e"),
    ("religion", {},
     COURT + click(1020, 436, 205) + click(1120, 416, 244) + click(1400, 343, 295),
     1630, "7b35ff0b13b2eebe29ab8d8f"),
    ("retain-army", {},
     MINISTRY + click(1760, 543, 114) + click(1880, 612, 255) + click(2320, 343, 294)
      + click(2720, 566, 128, 2) + click(3480, 290, 292),
     3800, "e67d9f1a0568ac850ebe6674"),
    ("scroll-officers", {},
     COURT + click(1020, 460, 265) + click(1120, 455, 276) + click(1400, 343, 295)
      + click(1650, 550, 383) + click(1730, 550, 331) + click(1810, 500, 199),
     2070, "73dc02266af5760aa1cb45f9"),
    ("set-infantry", {},
     MINISTRY + click(1760, 544, 187) + DRAG + click(1970, 610, 252),
     2230, "b14316fc0767b92b6a8ea4b3"),
    ("sort-roster", {},
     COURT + click(1020, 460, 265) + click(1120, 455, 276) + click(1400, 343, 295)
      + click(1650, 602, 390) + click(1730, 533, 152) + click(1810, 431, 188),
     2130, "804b0db2cc98d3963e71f2c9"),
    ("territory-map", {},
     COURT + click(1020, 149, 194) + click(1120, 110, 222) + click(1400, 567, 447)
      + click(1480, 535, 430) + click(1560, 585, 444),
     1880, "9de560ce5c055de4563f58bd"),
    ("training", {},
     COURT + click(1020, 390, 162) + click(1160, 412, 212) + click(1530, 346, 290),
     1790, "44ee36c8157d995c51ca5469"),
    ("transfer-army", {},
     COURT + click(1020, 497, 125) + click(1120, 292, 157) + click(1400, 428, 122)
      + click(1480, 590, 309) + click(1560, 237, 309),
     1880, "b85848ff994884f0602a470c"),
    ("treasury", {},
     COURT + click(1020, 94, 223) + click(1120, 108, 275),
     1380, "485242acd9901a172c6e7d63"),
    ("troop-type", {},
     MINISTRY + click(1760, 575, 118),
     2230, "83d472b1ff95d003727ffec6"),
    # Defence
    ("advance", dict(month=1, frontier=True),
     ADVANCE,
     7480, "3820b2044ccb05b0c4f45aba"),
    ("follow-advance", dict(month=1, frontier=True), ADVANCE + FOLLOW, 31000, "cf35372225585b968fccdbca"),
    ("battle-return", dict(month=1, frontier=True),
     ORDERS + click(4800, 326, 156) + click(5200, 343, 289) + repeat(6010, 14, 205, 583, 226),
     9320, "7b71138b44b9be03cfe841af"),
    ("ceasefire", dict(month=1, frontier=True),
     ORDERS + click(4800, 279, 156) + click(5200, 343, 289) + click(5920, 424, 169),
     6320, "ad2e01948949d069a2a03a1c"),
    ("delegate", dict(month=1, frontier=True),
     ORDERS + click(4800, 326, 156) + click(5200, 343, 289),
     5780, "cd9ef47fe0210cfdaa8fab5c"),
    ("dismiss", dict(month=1, frontier=True),
     DEFENCE + click(1400, 80, 161, 2),
     2090, "552d91fa3fdc84a422bb76aa"),
    ("hold", dict(month=1, frontier=True),
     ORDERS + click(4800, 351, 156) + click(5200, 343, 289) + click(5890, 181, 83)
      + click(6080, 251, 82) + click(6530, 311, 154) + click(6830, 260, 85) + click(7040, 334, 378),
     7480, "25efd7f34d7b2484c8ea6634"),
    ("inspect-general", dict(month=1, frontier=True),
     DEFENCE + click(1400, 78, 157),
     2090, "d1d8f2f162f964890611f30b"),
    ("invasion", dict(month=1, frontier=True),
     DEFENCE,
     1280, "37cbdf63ed18a2626989d22f"),
    ("peace-treaty", dict(month=1, frontier=True),
     ORDERS + click(4800, 279, 156) + click(5200, 343, 289) + click(5920, 280, 169),
     6320, "74d0c655f4236a31b1a19771"),
    ("surrender", dict(month=1, frontier=True),
     ORDERS + click(4800, 302, 156) + click(5200, 343, 289) + click(5920, 478, 369),
     6340, "a51d8fd1a61ff24129a1d014"),
    ("tribute", dict(month=1, frontier=True),
     ORDERS + click(4800, 279, 156) + click(5200, 343, 289) + click(5920, 328, 169),
     6320, "5ba5ca52ebbcca795612d2b6"),
    ("withdraw-unit", dict(month=1, frontier=True),
     ORDERS + click(4800, 351, 156) + click(5200, 343, 289) + click(5890, 181, 83)
      + click(6080, 251, 82) + click(6530, 285, 154) + click(6830, 260, 85) + click(7040, 334, 378),
     7480, "0acf64c9e2ff737ba3d6c958"),
    # Hunting, town and travel
    ("hunt", dict(activity=1),
     LOAD + repeat(575, 5, 80, 306, 222) + repeat(1330, 30, 85, 271, 236),
     4060, "0f391fabedb0868df2fd77bf"),
    ("popular", dict(activity=2, popularity=95),
     LOAD + repeat(575, 5, 80, 306, 222) + click(1260, 74, 125) + click(1560, 135, 129),
     1890, "39f8f28f7fc9c07352049ed8"),
    ("tour-exit", dict(activity=3),
     LOAD + repeat(575, 5, 80, 306, 222) + click(1240, 110, 179, 2),
     1560, "4e56bee5d0a7e1ee7454ea88"),
    ("town-exit", dict(activity=2),
     LOAD + repeat(575, 5, 80, 306, 222) + click(1260, 29, 120) + click(1520, 274, 135),
     1840, "94fca63d2e0458a0293929da"),
    ("town10", dict(activity=2),
     LOAD + repeat(575, 5, 80, 306, 222) + click(1260, 344, 144),
     1500, "d712b81e07879287c37d68c4"),
    ("town11", dict(activity=2),
     LOAD + repeat(575, 5, 80, 306, 222) + click(1260, 416, 44),
     1500, "c9747be07559ba281a4e2ef4"),
    ("town13", dict(activity=2),
     LOAD + repeat(575, 5, 80, 306, 222) + click(1260, 480, 137),
     1500, "a8c84d7edc9fb1e17b639e83"),
    ("town2", dict(activity=2),
     LOAD + repeat(575, 5, 80, 306, 222) + click(1260, 307, 338),
     1500, "1e648336ba9e8d637e666129"),
    ("town3", dict(activity=2),
     LOAD + repeat(575, 5, 80, 306, 222) + click(1260, 99, 421),
     1500, "f794f6a29c24a59682b34296"),
    ("town5", dict(activity=2),
     LOAD + repeat(575, 5, 80, 306, 222) + click(1260, 614, 369),
     1500, "5e9d0fcddd3fd7ae79ebc928"),
    ("town6", dict(activity=2),
     LOAD + repeat(575, 5, 80, 306, 222) + click(1260, 238, 128),
     1500, "3e519a873b4943fca928c090"),
    ("town8", dict(activity=2),
     LOAD + repeat(575, 5, 80, 306, 222) + click(1260, 568, 122),
     1500, "a3432a06049826b80dea3b19"),
    ("town9", dict(activity=2),
     LOAD + repeat(575, 5, 80, 306, 222) + click(1260, 531, 365),
     1500, "f5dfccd446b38fb76bbe925b"),
    # Offensive campaign
    ("attack", {},
     MINISTRY + click(1760, 544, 110) + click(1870, 611, 255) + click(2090, 344, 290)
      + click(2280, 544, 110) + click(2390, 611, 255) + click(2610, 344, 290) + click(2800, 544, 110)
      + click(2910, 611, 255) + click(3130, 344, 290) + click(3320, 544, 110) + click(3430, 611, 255)
      + click(3650, 344, 290) + click(3840, 544, 110) + click(3950, 611, 255) + click(4170, 344, 290)
      + click(4360, 544, 110) + click(4470, 611, 255) + click(4690, 344, 290) + click(4880, 544, 110)
      + click(4990, 611, 255) + click(5210, 344, 290) + click(5400, 544, 110) + click(5510, 611, 255)
      + click(5730, 344, 290) + click(6150, 171, 377) + click(6600, 273, 286, 2) + click(6810, 6, 471)
      + click(6940, 126, 413) + repeat(7250, 5, 115, 306, 222) + click(8080, 89, 136)
      + click(8330, 334, 380) + repeat(9500, 6, 155, 302, 170, 2) + repeat(10600, 4, 80, 306, 222)
      + click(11000, 80, 140) + repeat(11300, 8, 170, 304, 206, 2) + repeat(12750, 8, 80, 306, 222)
      + click(13510, 26, 332) + click(13600, 421, 36) + click(13695, 42, 332) + click(13785, 421, 80)
      + click(13880, 58, 332) + click(13970, 421, 124) + click(14065, 74, 332) + click(14155, 421, 168)
      + click(14250, 90, 332) + click(14340, 421, 212) + click(14435, 106, 332)
      + click(14525, 421, 256) + click(14720, 333, 366) + click(15700, 278, 153)
      + click(16600, 582, 202),
     17195, "bd203985616daa56488f1358"),
    # Palace, examination and ceremonies
    ("carriage", dict(phase=1),
     PALACE + click(920, 504, 356) + click(1300, 506, 318, 2),
     1590, "6fbe242fc0097fe20fcd1d62"),
    ("children", dict(phase=1),
     PALACE + click(920, 296, 252) + click(1300, 449, 270) + click(1620, 449, 275)
      + repeat(1810, 2, 80, 306, 222),
     2150, "eba06506f4d687695bf3a171"),
    ("choose-scholars", dict(phase=1, audience=1),
     LOAD + repeat(550, 7, 80, 306, 222) + click(1360, 552, 241) + click(1440, 522, 239)
      + click(1520, 495, 240) + click(1600, 459, 241) + click(1680, 601, 375) + click(1760, 335, 303),
     2080, "ae7f16d429649c34ea8050d7"),
    ("consorts", dict(phase=1),
     PALACE + click(920, 296, 252) + click(1300, 449, 270) + click(1620, 423, 275)
      + repeat(1810, 2, 80, 306, 222),
     2150, "e7d388334e82a508661b39d4"),
    ("crafts", dict(phase=1),
     PALACE + click(920, 78, 289),
     1280, "92c615781b6e911cab9f46ef"),
    ("family-rank", dict(phase=1),
     PALACE + click(920, 296, 252) + click(1300, 449, 270) + click(1620, 473, 275)
      + repeat(1810, 2, 80, 306, 222) + click(2320, 133, 162) + click(2550, 337, 296)
      + click(3040, 531, 261) + click(3300, 341, 292) + click(3780, 215, 341) + click(4010, 344, 291),
     4400, "fb803f81b02ee0dec84dd120"),
    ("leave-hall", dict(phase=1),
     PALACE + click(920, 296, 252) + click(1300, 5, 470) + click(1610, 132, 412),
     1930, "d04529e1ccd632d344a82f0c"),
    ("marriage", dict(phase=1),
     PALACE + click(920, 296, 252) + click(1300, 155, 267) + click(1620, 135, 275)
      + repeat(1810, 2, 80, 306, 222) + click(2170, 185, 250) + click(2570, 186, 270)
      + click(2990, 184, 241),
     3310, "6c113d12a542a3cd56f469e7"),
    ("martial", dict(phase=1),
     PALACE + click(920, 352, 44),
     1280, "2112e6c4fa9abb412064f6e2"),
    ("medicine", dict(phase=1),
     PALACE + click(920, 556, 160) + click(1300, 135, 287) + click(1670, 172, 273)
      + click(2020, 397, 300) + click(2230, 419, 406),
     2500, "45ad4e0cb0ffa87a15b012d3"),
    ("medicine-dialog", dict(phase=1),
     PALACE + click(920, 556, 160) + click(1300, 135, 287) + click(1620, 175, 275)
      + repeat(1810, 2, 80, 306, 222) + click(2170, 375, 313) + click(2250, 419, 406)
      + click(2800, 314, 200, 2),
     3160, "9c9309184f6eb591f5fea002"),
    ("night", dict(phase=2),
     PALACE + click(920, 96, 52) + repeat(1210, 3, 80, 306, 222) + click(1690, 45, 343)
      + repeat(2030, 10, 120, 525, 162),
     3450, "5c4a21a162500e224ab43807"),
    ("no-selection", dict(phase=1, audience=1),
     LOAD + repeat(550, 7, 80, 306, 222) + click(2880, 598, 365),
     3120, "5aa855add3b357357a5dd82d"),
    ("palace-gate", dict(phase=1),
     PALACE + click(920, 208, 388),
     1280, "166169d3c57872b1b16e5e2f"),
    ("ritual", dict(phase=1, audience=2),
     LOAD + repeat(550, 7, 80, 306, 222) + repeat(1620, 2, 110, 530, 100, 2),
     1960, "5293db737638a1c3715c03cb"),
    ("selection", dict(phase=1),
     PALACE + click(920, 296, 252) + click(1300, 155, 267) + click(1620, 160, 275)
      + repeat(1810, 2, 80, 306, 222) + click(2170, 171, 246),
     2550, "b5fcf9941802443183349c62"),
    ("summon", dict(phase=1),
     PALACE + click(920, 296, 252) + click(1300, 449, 270) + click(1620, 498, 275)
      + repeat(1810, 2, 80, 306, 222) + click(2170, 481, 234),
     2550, "3b60a0ead3ce1cc168ee5d6a"),
    ("visit-mother", dict(phase=1),
     PALACE + click(920, 224, 100),
     1280, "91dd05a8c726932781a0c236"),
    ("workshop", dict(phase=1),
     LOAD + click(550, 350, 220) + click(620, 405, 300) + click(785, 56, 268),
     1040, "52ba74801e498d6c66b21baa"),
    # Ruler attributes and endings
    ("accomplished-ruler", dict(stats=((34, 400), (36, 400), (38, 400), (40, 400), (47, 2000), (49, 120), (51, 6))),
     LOAD + repeat(550, 5, 80, 306, 222) + click(1050, 405, 300),
     1310, "80273351cae66f93b277fc26"),
    ("after-award", dict(stats=((34, 500),)),
     COURT + click(1030, 7, 473) + click(1340, 130, 410) + repeat(1680, 3, 80, 306, 222)
      + click(2080, 152, 172) + repeat(2420, 7, 111, 330, 231, 2) + repeat(3390, 3, 80, 306, 222),
     3770, "b96a0562980e5e92c9a4253d"),
    ("age29", dict(age=29, life=0),
     LOAD + repeat(600, 7, 80, 306, 222),
     1300, "3ed5602eb35072e2a58d3ac0"),
    ("age30", dict(age=30, life=0),
     LOAD + repeat(600, 7, 80, 306, 222),
     1300, "22b753cb4b1117de20a18d13"),
    ("age49", dict(age=49, life=0),
     LOAD + repeat(600, 7, 80, 306, 222),
     1300, "6a388e74c5292f3e70860300"),
    ("age50", dict(age=50, life=0),
     LOAD + repeat(600, 7, 80, 306, 222),
     1300, "a6ff748a2c1b386844bf8afd"),
    ("age64", dict(age=64, life=0),
     LOAD + repeat(600, 7, 80, 306, 222),
     1300, "a6ff748a2c1b386844bf8afd"),
    ("age65", dict(age=65, life=0),
     LOAD + repeat(600, 7, 80, 306, 222),
     1300, "3bc4e2bd66c27e87c00b7625"),
    ("appraisal", dict(age=65, life=0, stats=((56, 10),)),
     LOAD + repeat(570, 10, 135, 306, 222) + repeat(1990, 17, 200, 306, 222, 2),
     5520, "556dd5b2629ac86ce20b3d14"),
    ("before-award", dict(stats=((34, 499),)),
     COURT + click(1030, 7, 473) + click(1340, 130, 410) + repeat(1680, 3, 80, 306, 222)
      + click(2080, 152, 172) + repeat(2420, 7, 111, 330, 231, 2) + repeat(3390, 3, 80, 306, 222),
     3770, "862fdd548a211927abdac5f1"),
    ("credits", dict(age=30, life=0),
     LOAD + repeat(585, 22, 105, 306, 222),
     3040, "b3f6e4b2a63ac38c03777fbe"),
    ("rule24-100", dict(age=100),
     LOAD + repeat(590, 5, 80, 306, 222),
     1220, "bd9533bc9440f5c2776974ce"),
    ("rule24-99", dict(age=99),
     LOAD + repeat(590, 5, 80, 306, 222),
     1220, "bd9533bc9440f5c2776974ce"),
    ("rule34-499", dict(stats=((34, 499),)),
     LOAD + repeat(590, 5, 80, 306, 222),
     1220, "bd9533bc9440f5c2776974ce"),
    ("rule34-500", dict(stats=((34, 500),)),
     LOAD + repeat(590, 5, 80, 306, 222),
     1220, "bd9533bc9440f5c2776974ce"),
    ("rule42-29", dict(stats=((42, 29),)),
     LOAD + repeat(590, 5, 80, 306, 222),
     1220, "f407fe8e45f57e9c1d716b1c"),
    ("rule42-30", dict(stats=((42, 30),)),
     LOAD + repeat(590, 5, 80, 306, 222),
     1220, "bd9533bc9440f5c2776974ce"),
    ("rule44-29", dict(stats=((44, 29),)),
     LOAD + repeat(590, 5, 80, 306, 222),
     1220, "5d48c258cbfda55d918e66f3"),
    ("rule44-30", dict(stats=((44, 30),)),
     LOAD + repeat(590, 5, 80, 306, 222),
     1220, "bd9533bc9440f5c2776974ce"),
    ("rule47-499", dict(stats=((47, 499),)),
     LOAD + repeat(590, 5, 80, 306, 222),
     1220, "bd9533bc9440f5c2776974ce"),
    ("rule47-500", dict(stats=((47, 500),)),
     LOAD + repeat(590, 5, 80, 306, 222),
     1220, "bd9533bc9440f5c2776974ce"),
    ("st36", dict(stats=((36, 500),)),
     LOAD + repeat(550, 9, 80, 306, 222),
     1480, "bd9533bc9440f5c2776974ce"),
    ("st38", dict(stats=((38, 500),)),
     LOAD + repeat(550, 9, 80, 306, 222),
     1480, "bd9533bc9440f5c2776974ce"),
    ("st40", dict(stats=((40, 500),)),
     LOAD + repeat(550, 9, 80, 306, 222),
     1480, "bd9533bc9440f5c2776974ce"),
    # Seasonal audiences
    ("rate11", dict(month=11),
     PALACE + repeat(860, 2, 80, 306, 222) + click(1090, 405, 300) + repeat(1320, 6, 80, 306, 222),
     2040, "1b57063dffc9941822ea9e2c"),
    ("rate2", dict(month=2),
     PALACE + repeat(860, 2, 80, 306, 222) + click(1090, 405, 300) + repeat(1320, 6, 80, 306, 222),
     2040, "1d82c6055e0fef1aff3226cd"),
    ("rate5", dict(month=5),
     PALACE + repeat(860, 2, 80, 306, 222) + click(1090, 405, 300) + repeat(1320, 6, 80, 306, 222),
     2040, "9b04a1f53a7f6445ef15eaa8"),
    ("rate8", dict(month=8),
     PALACE + repeat(860, 2, 80, 306, 222) + click(1090, 405, 300) + repeat(1320, 6, 80, 306, 222),
     2040, "006e361a3b77e5b6dbd033c6"),
    ("rate9", dict(month=9),
     PALACE + repeat(860, 2, 80, 306, 222) + click(1090, 405, 300) + repeat(1320, 6, 80, 306, 222),
     2040, "468a1c34b61841ba7163facc"),
    # Calendar and work in progress
    ("balanced", dict(balance=0, period=1, phase=2),
     RETURN + repeat(2860, 4, 80, 306, 222) + click(3360, 405, 300) + repeat(3600, 6, 80, 306, 222),
     4260, "d63f09d03238dad233da4b42"),
    ("deficit", dict(balance=-1, period=1, phase=2),
     RETURN + repeat(2860, 4, 80, 306, 222) + click(3360, 405, 300) + repeat(3600, 6, 80, 306, 222),
     4260, "d63f09d03238dad233da4b42"),
    ("late-visit", dict(month=11, period=1, phase=2),
     PALACE + click(920, 296, 252) + repeat(1210, 3, 80, 306, 222),
     1650, "54c418d3befbec8e1d232b3a"),
    ("night-gate", dict(month=11, period=1, phase=2),
     PALACE + click(920, 208, 388) + repeat(1210, 3, 80, 306, 222),
     1650, "54c418d3befbec8e1d232b3a"),
    # Court and administration
    ("borders", {},
     COURT + click(1020, 500, 217) + click(1120, 478, 239) + click(1400, 551, 445)
      + click(1480, 566, 445) + click(1560, 592, 445),
     1880, "215d96e26ac3e4b2413b4303"),
    ("choose-purchase", {},
     COURT + click(1020, 166, 270) + click(1120, 183, 280) + click(1400, 343, 295)
      + click(1650, 515, 113) + click(1730, 574, 399) + click(1810, 318, 144),
     2130, "40ccfc283caa36183188b4ec"),
    ("distant-governor", {},
     COURT + click(1000, 265, 101),
     1150, "49d9230d59152b8395a50ea7"),
    ("minister-rank", {},
     COURT + click(1020, 460, 265) + click(1120, 455, 276) + click(1400, 343, 295)
      + click(1650, 510, 128) + click(2040, 298, 216) + click(2340, 327, 286),
     2670, "638733747b7455fa1a6223d1"),
    ("notice-11", dict(notice=11),
     LOAD + repeat(550, 6, 80, 306, 222),
     1520, "bd9533bc9440f5c2776974ce"),
    ("notice-12", dict(notice=12),
     LOAD + repeat(550, 6, 80, 306, 222),
     1520, "bd9533bc9440f5c2776974ce"),
    ("notice-13", dict(notice=13),
     LOAD + repeat(550, 6, 80, 306, 222),
     1520, "bd9533bc9440f5c2776974ce"),
    ("smaller-treasury", dict(treasury=10000),
     COURT + click(1020, 215, 173) + click(1120, 247, 217) + click(1400, 425, 295)
      + click(2100, 344, 300) + click(2390, 341, 289) + click(2720, 155, 380),
     3030, "3ba2189f38b3de75e31bedbf"),
    # Defence
    ("concession", dict(month=1, frontier=True),
     ORDERS + click(4800, 279, 156) + click(5200, 343, 289) + click(5920, 304, 169),
     6320, "863aa8b9c348f13962fc3548"),
    ("mutual-defence", dict(month=1, frontier=True),
     ORDERS + click(4800, 279, 156) + click(5200, 343, 289) + click(5920, 376, 169),
     6320, "40ceb19b24d89afdcd2a66c6"),
    ("non-aggression", dict(month=1, frontier=True),
     ORDERS + click(4800, 279, 156) + click(5200, 343, 289) + click(5920, 400, 169),
     6320, "47db12ca34da021270aa4982"),
    ("protectorate", dict(month=1, frontier=True),
     ORDERS + click(4800, 279, 156) + click(5200, 343, 289) + click(5920, 352, 169),
     6320, "45aaada83b82009d612ef34e"),
    # Hunting, town and travel
    ("town-16", dict(activity=2, popularity=16),
     LOAD + repeat(575, 5, 80, 306, 222) + click(1260, 74, 125),
     1660, "b61d4f6dd3a54cdbdd692938"),
    ("town-17", dict(activity=2, popularity=17),
     LOAD + repeat(575, 5, 80, 306, 222) + click(1260, 74, 125),
     1660, "41758ed0a26627c95e7fc68b"),
    ("town-26", dict(activity=2, popularity=26),
     LOAD + repeat(575, 5, 80, 306, 222) + click(1260, 74, 125),
     1660, "4be3c17ac334f9b1201fba5d"),
    ("town-8", dict(activity=2, popularity=8),
     LOAD + repeat(575, 5, 80, 306, 222) + click(1260, 74, 125),
     1660, "9959212694a23bb38f94ebb7"),
    ("town12", dict(activity=2),
     LOAD + repeat(575, 5, 80, 306, 222) + click(1260, 50, 349),
     1500, "257d23802bcf09794f95eb9a"),
    # Palace, examination and ceremonies
    ("brazier", dict(phase=1),
     PALACE + click(920, 556, 160) + click(1300, 286, 334),
     1590, "547f14c0aeacab0377ef74d9"),
    ("night-court", dict(phase=2),
     LOAD + click(550, 350, 220) + click(620, 405, 300) + click(785, 96, 52)
      + repeat(950, 4, 80, 306, 222),
     1460, "862fdd548a211927abdac5f1"),
    ("theatre-afternoon", dict(phase=1),
     PALACE + click(920, 415, 104),
     1280, "b55090370db90454da85cccc"),
    # Ruler attributes and endings
    ("early-credits", dict(age=29, life=0),
     LOAD + repeat(585, 22, 105, 306, 222),
     3040, "a3698f1eba1c04667b93b5ee"),
)
