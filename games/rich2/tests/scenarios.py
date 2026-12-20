"""Load prepared positions through slot one, then use ordinary mouse input."""

from .saves import finalists, hand, road
from .smoke import LOAD

ROLL = LOAD + ((31000, 121, 8),)


def boards(game, saved, actions):
    yield actions, {
        255000: "992e1fc2ca5a6a0d", 315000: "890662aaebb15186",
    }, finalists(game, saved, 0, 30, 1), "rb SAVE_8.DSK"
    yield actions, {
        85000: "015a083ae495ec88", 140000: "5a5fcab3bb817a4b",
    }, finalists(game, saved, 1, 30, 1), "rb SAVE_9.DSK"
    yield actions, {
        55000: "dfe5c202f7dd7fea", 200000: "ea6e888c71e91f54", 300000: "342f9e7725635534",
    }, finalists(game, saved, 2, 365, 1), "rb END.PXX"

    # Swap which contender has low funds. The game can still recover
    # through windfalls or dividends, so check the event, not a forced loss.
    yield actions, {
        140000: "2602071ca0e01e56", 315000: "d78e34fb0fe3e0a5", 420000: "7657fee66b8529b9",
    }, finalists(game, saved, 0, 30, 0), "rb BP2.PXX"
    yield actions, {
        125000: "6451ac0c9ecc31e9", 300000: "ecc9594c478c7aa7",
    }, finalists(game, saved, 1, 365, 0), "rb DTT.PXX"

    # Adjacent start dates change the turn order of the monthly settlement,
    # jail and news events. Keep the first two players on the Taiwan board.
    for day, first, last in (
        (1, "ea7f3322cdbfdcb1", "1412462952dc2481"),
        (2, "f4a5d92fcbb91aee", "24e9c197eeb60198"),
        (3, "7387212e11cb23c5", "73389d9788029703"),
    ):
        yield actions, {330000: first, 450000: last}, finalists(game, saved, 0, day, 1), "rb SAVE_1.DSK"
    yield actions, {
        420000: "9ce2d86d4dfc9301", 450000: "a7e49c0f4a6326e0",
        505000: "0001d5d9cf876ed6", 540000: "be306a48ab6e3ed2",
    }, finalists(game, saved, 2, 30, 1), "rb END.PXX"

    # Lose on the last board and try both answers to the retry question.
    loss = finalists(game, saved, 2, 365, 0)
    yield actions + ((201000, 147, 38),), {
        195000: "acce743ec0263b56", 220000: "13274d589a21eead",
    }, loss, "rb SAVE_9.DSK"
    yield actions + ((201000, 147, 52),), {
        200000: "d9ac9370c229a545", 205000: "24a046dc04fefdb6",
    }, loss, "exit 4c00"


def destinations(saved):
    # Buy 310 shares of China Steel, sell 298, check the next page.
    yield ROLL + (
        (38300, 278, 28), (39000, 43, 118), (40000, 176, 120), (41000, 278, 46),
        (42000, 41, 119), (43000, 195, 120), (44000, 275, 63), (45000, 34, 118),
    ), {40500: "3a566875b69fff60", 43500: "5e5cc96e7f114ab0",
        45500: "e68a82c9f77a5f2b"}, road(saved, 92, 4), "rb SAVE_1.DSK"
    # Withdraw 17,500 and pass the bank.
    yield ROLL + ((39500, 242, 76), (40500, 209, 145)), {
        40000: "b2046d838bbc8542", 41500: "2b705a0034f8b145",
    }, road(saved, 99, 1), "rb SAVE_1.DSK"
    # Buy and resell a card before leaving the market.
    yield ROLL + (
        (42500, 38, 9), (43100, 150, 42), (44200, 40, 29), (45000, 279, 43),
        (46000, 43, 46), (46500, 153, 45), (48800, 38, 62), (51500, 38, 45),
        (52000, 155, 59), (57300, 47, 66),
    ), {43800: "d27c312588f75a19", 50500: "a77bff3faa1a9017",
        60000: "86db7afd7a5ece4a"}, road(saved, 86, 4), "rb SAY2.PXX"
    yield ROLL + ((47000, 175, 90), (50000, 178, 90), (53000, 174, 90), (56500, 192, 90)), {
        48200: "d3f6e4acca73a6e1", 59000: "2d6764ec8f0cc705",
    }, road(saved, 95, 4), "rb SAY3.PXX"
    # Catch falling coins and return to the board.
    yield ROLL + ((43000, 270, 155), (43500, 50, 176), (44000, 160, 150)), {
        46000: "27c76003fc6ff4ae", 58500: "aece4e350838d6fd",
    }, road(saved, 93, 4), "rb 777.PIX"

    casino = road(saved, 71, 2)
    win = ROLL + ((38000, 120, 137), (39000, 149, 35))
    yield win + ((51700, 241, 181),), {
        51000: "69efb3aa0fc0b81f", 54000: "5304d8751d5fc666",
    }, casino, "rb DTT.PXX"
    yield win + ((51700, 241, 168), (52500, 65, 67)), {
        54000: "5426d402f9342ade",
    }, casino, "rb DTT.PXX"
    yield ROLL + ((38000, 120, 137, 2), (39000, 149, 35)), {
        38500: "112797e0c414788f", 51000: "8b6648207558255d",
    }, casino, "rb DTT.PXX"


def cards(saved, second_day):
    def choose(number):
        return LOAD + ((31000, 211, 8), (32000, 211, 29 + (number - 1) % 9 * 18))

    # Place obstacles and target the next player. The last click rolls again.
    for number, digest in {
        4: "efc81829b63ac2ae", 5: "112b60b9f5186eb7", 8: "2cd29dd629c47210",
        9: "f32ec8e8c04570e7", 10: "02421ccbd14be6a9", 21: "2e63adf993fe62da",
        23: "0f9f147fd2f718b4", 30: "45b4d2e246263685", 33: "6a8aa9fcd49b152c",
        34: "be33c00431df64d1",
    }.items():
        actions = choose(number) + (
            (35000, 213, 145) if number < 6 else (35000, 212, 82),
            (36500, 212, 60), (40200, 121, 9),
        )
        yield actions, {35500: digest}, hand(saved, number), "rb SAVE_1.DSK"
    for number, digest in {
        6: "41585dfa9bd9d3a2", 7: "0d3806912d6e87d8", 17: "8aeda73670ef4404",
        18: "841bca2dabdb0e7d", 19: "3528abd0e46f6438", 20: "7de830a4a30fbeef",
        22: "4f2ef7314fcfc146", 24: "31933f3c8e42f28a", 25: "3001c85dafb1b118",
        26: "9177ce57a1d4e368",
    }.items():
        yield choose(number), {35000: digest}, hand(saved, number), "rb SAVE_1.DSK"
    yield choose(36), {38000: "12d726b429947645"}, hand(saved, 36), "rb SAVE_1.DSK"
    # The second day has occupied lots, so property cards have real targets.
    for number, digest in {
        1: "16d4afb97c6a0f64", 2: "16d4afb97c6a0f64", 18: "88bac25f3bcf18cd",
        19: "f12f6fb9fd0e72df", 20: "114402878259ca84",
    }.items():
        actions = choose(number) + ((35700, 211, 76), (37000, 213, 93), (41000, 121, 9))
        yield actions, {44500: digest}, hand(second_day, number), "rb SAVE_1.DSK"
