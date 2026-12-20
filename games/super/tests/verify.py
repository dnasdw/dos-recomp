"""Construct slot one, save to slot two, cold-load, then fight through turn three."""

import re
import struct
import subprocess

from common import replay as runs
from common.dos import checked_file

from ..generate import HASHES
from .smoke import BOOT, MENU, frame, prepare

BATTLE = "8f13c00999f48f2ca88c52feb7a5db896c92806f11f52a63c189cae1becf56b5"
COMMAND = "2020 k 1 1\n2030 k 1 0\n2150 k 1 1\n2160 k 1 0\n2240 f\n"


def click(t, x, y, button=1):
    return f"{t} m {x} {y} 0\n{t + 8} m {x} {y} {button}\n{t + 16} m {x} {y} 0\n"


def select(slot):
    return (
        BOOT
        + "1120 m 154 158 0\n1130 m 154 158 1\n1138 m 154 158 0\n"
        + click(1280, 154, 31 + 15 * (slot - 1))
    )


def enter(slot):
    return select(slot) + "1730 f\n" + click(1810, 155, 164) + "1980 f\n"


def load(slot):
    return enter(slot) + COMMAND


def prepare_slot(exe, run):
    # Empty the ten 15-byte records in this isolated copy. Exercise New Game,
    # the opening movie, story, map and dialogue before saving via System.
    (run / "FILE.IND").write_bytes(bytes(150))
    intro = BOOT + click(1120, 154, 137) + "1350 f\n"
    for tick in (1650, 1950, 2220, 2480, 2730, 2970):
        intro += f"{tick} k 1 1\n{tick + 8} k 1 0\n"
    intro += "3110 f\n"
    intro += "".join(click(3150 + n * 32, 155, 160) for n in range(36))
    intro += "4350 k 1 1\n4360 k 1 0\n4480 k 1 1\n4490 k 1 0\n4580 f\n"
    trace = runs.replay(
        exe,
        run,
        intro
        + click(4610, 159, 102)
        + click(4730, 158, 63)
        + click(4870, 155, 31)
        + "4970 f\n5110 q\n",
    )
    if "exit 0 tick 5110" not in trace or "plays=2 track=7 first=2" not in trace:
        raise AssertionError(trace)
    frame(run, 1350, "692f280bf8af54e6c5a3538280da704aa65061a550cc13eb36eb256f32169f00")
    frame(run, 3110, "c297e7e422a130643be6260ceb860090a5fc8de97057f8d378c81bcc1fccf306")
    frame(run, 4580, "4cd93748f1b6b4c0dbc26dc33342851f9d454849dbd56f70213c35bf26f10cfb")
    save = bytearray((run / "UJ01.SAV").read_bytes())
    if len(save) != 4885 or (run / "FILE.IND").read_bytes()[:6] != b"C01T01":
        raise AssertionError("New game did not save in slot one")
    # The first 20 bytes are read at 48453c. Change volume in the copy
    # so loading a default or a different slot cannot pass the round trip.
    struct.pack_into("<I", save, 8, 40)
    (run / "UJ01.SAV").write_bytes(save)
    return save


def play(exe, run, events, end):
    trace = runs.replay(exe, run, events + f"{end} q\n", timeout=300)
    if (
        f"exit 0 tick {end}" not in trace
        or not re.search(r"1980 f .*volume=40 stage=1 turn=1", trace)
        or not re.search(
            r"audio peak=[1-9]\d* pcm=[1-9]\d* midi=[1-9]\d* plays=[1-9]\d* track=7",
            trace,
        )
    ):
        raise AssertionError(trace)
    frame(run, 1090, MENU)
    frame(run, 1980, BATTLE)
    return trace


def command(t):
    return f"{t} k 1 1\n{t + 10} k 1 0\n{t + 115} k 1 1\n{t + 125} k 1 0\n{t + 190} f\n"


def automatic(t):
    return command(t) + click(t + 240, 155, 126) + click(t + 370, 199, 147)


def check(exe, game, work):
    checked_file(game / "CD", "Track01.iso", HASHES)
    subprocess.run(
        [exe, "--licenses"], check=True, stdout=subprocess.DEVNULL, timeout=10
    )
    run = prepare(game, work)
    original = prepare_slot(exe, run)
    play(
        exe,
        run,
        load(1)
        + click(2270, 159, 102)
        + click(2390, 158, 63)
        + "2480 f\n"
        + click(2530, 155, 46)
        + "2630 f\n",
        2730,
    )
    frame(run, 2240, "c371388cc75f576c39717c4da538a7c7567b9be9804528282b20fb6222c1f9f2")
    saved = (run / "UJ02.SAV").read_bytes()
    if (
        len(saved) != len(original)
        or saved[:120] != original[:120]
        or (run / "FILE.IND").read_bytes()[15:21] != b"C01T01"
    ):
        raise AssertionError("Invalid battle save or slot directory")
    (run / "UJ01.SAV").unlink()
    trace = play(
        exe,
        run,
        load(2)
        + click(2270, 155, 126)
        + click(2400, 199, 147)
        + "2540 f\n3100 f\n"
        + automatic(3150)
        + "3800 f\n4400 f\n"
        + "".join(click(4460 + 37 * n, 155, 160) for n in range(28))
        + "5600 f\n"
        + automatic(5650)
        + "6425 f\n7260 f\n"
        + command(7600),
        7800,
    )
    for tick, turn in ((3100, 2), (4400, 3), (7790, 4)):
        if not re.search(rf"{tick} f .*volume=40 stage=1 turn={turn}", trace):
            raise AssertionError(trace)
    # Enemy attack, reinforcements, XP gain and the next command menu.
    frame(run, 3800, "4850c1ec3073328c2857775c1d6bd75d9055317e0894c96016370acdbd899dee")
    frame(run, 4400, "2db015fb48f6dceb6f0fd6e5fba79cf2fa80f7ce6ba0da188f7a8d49558885b9")
    frame(run, 6425, "66de98aa93cc07f4325bd7afb8ec47659d88e896b1f375906f89dc97b4e890c3")
    frame(run, 7790, "dfd9b95c9170e3f1c9a65573a13d0623edbc91c682fec1c302d6978d18d14ae2")
    print(
        "Verified new game, two saves, cold reload, combat to turn four, PCM, MIDI and CD playback"
    )
    from . import campaign

    campaign.check(exe, game, work, saved)
    if runs.coverage_dir:
        from . import paths

        return paths.check(exe, game, runs.coverage_dir)
