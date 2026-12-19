"""Continue a saved game, recruit both generals, leave town and fight."""

import re
import struct

from common import replay

from . import routes
from .smoke import BOOK, DOWN, ENTER, ESC, RIGHT, SAVE, UP, first_slot, fresh, play, repeat


def campaign():
    keys = BOOK + repeat(20500, UP, 2, 500) + repeat(21500, ENTER, 3, 500)
    # Talk to Guan Yu at the palace exit and Zhang Fei outside.
    keys += repeat(23500, DOWN, 29, 260)
    keys += [(t, ENTER) for t in (32000, 32500, 33500, 35000)]
    keys += [(38700, ESC), (39500, ESC)] + repeat(40000, DOWN, 3, 400)
    keys += [(42000, DOWN)] + [(t, ENTER) for t in (42500, 43000, 44500, 45500)]
    keys += [(50000, ESC)] + repeat(50500, DOWN, 13) + repeat(54500, RIGHT, 8)
    # Keep the first slot, and record the three-man party in the second.
    keys += repeat(57000, DOWN, 10) + repeat(60400, SAVE, 3, 500)
    keys += [(62000, DOWN), (62600, ENTER), (64200, ENTER), (65800, ENTER)]
    # Walk around the mountains to the forest and select all-out attack.
    keys += repeat(66500, RIGHT, 6) + repeat(68300, DOWN, 15)
    keys += repeat(72800, 75, 5) + repeat(74300, DOWN, 20) + repeat(80300, RIGHT, 3)
    keys += [(84000, RIGHT), (85000, ENTER)] + repeat(88000, ENTER, 4, 800)
    return keys


def check(exe, game, work):
    run = first_slot(exe, game, work)
    first = (run / "SAVEFILE").read_bytes()
    log = play(exe, run, campaign(), {
        33340: "32f37e254123b38ceda2e7033730a83262e4b4b4035596c0ffe90987dff3b3c0",
        43700: "5339f760b669f97b15b4467836a5e6f42a2f4530ab532d67c96e7ce1d6343b9d",
        52290: "75362bc2daa4199a93d7c5b96c5329f04cedd46a2490bc45bb5f78c3d16d8618",
        58790: "ef1ec0331ebd1507a2190f6338560b434fa281edb13a8d5e635a9424d05d4891",
        65300: "ba4b6b3d75fdc64043b784dba4279f080389931fb45ea41e3c5589feb1dfcfcc",
        80000: "d0b67dec1f5f830d4ba1f586ef10f87752a2664212560407421fa139813559b9",
        82500: "23b7a44bd3eab7ad64f302ede501323841ca0ce0b51bac867711321a3fe6fe39",
        85900: "d371ef9f53f42be065f8b591e53b20765e358889886ea193f179f52a0094c3e4",
        88790: "f2b5fee459a841726c7d4adc26fc14d72492904435f124f01e22b57620675cfd",
        91190: "e466f12331478dce0cc3da04c21f775564d78cb00ae8b24d83c48d72906b693d",
    })
    if re.findall(r"^\d+ load (\d+)$", log, re.M) != ["0", "2", "4", "5", "6", "7", "6"]:
        raise RuntimeError("Expected a battle and a return through MAIN")
    data = (run / "SAVEFILE").read_bytes()
    if data[36:1536] != first[36:1536] or data[3036:] != first[3036:]:
        raise RuntimeError("Saving in slot two damaged another record")
    if [struct.unpack_from("<H", data, 1536 + i * 42)[0] for i in range(3)] != [1, 2, 3]:
        raise RuntimeError("Missing party members")
    load = sorted(BOOK + [(19500, DOWN)]) + repeat(20500, UP, 2, 500) + repeat(21500, ENTER, 3, 500)
    play(exe, run, load + repeat(24000, DOWN, 4), {
        24290: "545c242cafd25e4f2de91efc02a0119e0bab52aa2175ada2ec31a56e480ead6b",
        25490: "c04eeb000c033eedf2d45308951b60a0160aac11b2a07893e16d5ecd1275724f",
    })
    # Inspect Liu Bei, strategies and troop strengths, then exit through Settings.
    keys = load + [(24000, ENTER)] + repeat(24500, DOWN, 3, 500)
    keys += [(26500, ENTER), (27500, ENTER)] + repeat(29500, ESC, 3, 600)
    keys += [(31300, ENTER), (31900, UP), (32500, ENTER), (33100, UP), (33700, ENTER),
             (34300, UP), (34900, ENTER)]
    log = play(exe, run, keys, {
        28000: "5296338f4ee88adc301474cde491c180b0aa2537785363fd13ce4da1c0726735",
        29800: "7394a5191c62fb08beaac925bc4d860f5490c5513450b830ce3ba29dfa31d836",
        31000: "993ae904960bb737fc68d02c357f56c63e47476f9bb4b5d2e760db38305621a7",
        34600: "ed104ef78e929cbc5db8572856fdcf22e93646833b2d5f7f67ea6f478e6be1f0",
        35500: None,
    })
    if "exit 0 4c00" not in log:
        raise RuntimeError("MAIN did not terminate normally")
    if (run / "SAVEFILE").read_bytes() != data:
        raise RuntimeError("Cold load changed the saved game")

    # Without skip keys MAIN runs the high-resolution character introduction.
    play(exe, fresh(game, work), [], {
        19500: "14e3e4f94f85b71a23bb7a2356852b4dc71afb16ef41284fdf1a62067f332996",
        35000: "c72d67454930d0cedc8b9f3d66876060fee5ba8694f4796d967595e156200c23",
    })

    routes.check(exe, game, work, data)
    if replay.coverage_dir is not None:
        # The machine-speed test selects TITLE3 in normal replays.
        log = play(exe, fresh(game, work), [], {
            8500: "d07d9167010c532169d5b19680fac0b8d56c29b04bd05c0ae7e16b5c00e2ca08",
        }, entry=1)
        if "frame 8500 module 1 " not in log:
            raise RuntimeError("Did not enter TITLE2")
