"""Shared menu and battle input sequences."""

from .smoke import BOOT, click, key

LOAD = BOOT + click(3000, 315, 330)
BATTLE = LOAD + click(3380, 320, 388) + key(4950)
SYSTEM = BATTLE + key(5350) + click(5550, 360, 220, 2) + key(5900)
SETTINGS = SYSTEM + click(6200, 320, 250)
MOVE = BATTLE + click(5350, 270, 190) + click(5680, 224, 212) + click(6400, 379, 260)
SWORD = MOVE + click(6900, 351, 145) + click(7320, 415, 143) + click(7600, 40, 410)


def auto_turn(t):
    return (
        key(t + 5350)
        + click(t + 5550, 360, 220, 2)
        + key(t + 5900)
        + click(t + 6200, 320, 280)
        + click(t + 6500, 395, 282)
    )


HERB = (
    BATTLE
    + click(5400, 305, 190)
    + click(5800, 300, 190)
    + click(6200, 155, 293)
    + click(6600, 323, 37)
)
USE_ITEM = (
    HERB
    + click(7140, 348, 318)
    + click(7520, 380, 211)
    + key(8100)
    + click(8300, 360, 220, 2)
    + key(8660)
    + click(9050, 320, 250)
    + click(9500, 321, 250)
    + click(9950, 320, 104)
)
