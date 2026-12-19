"""Make a new reign, save through the palace menu and hold a court examination."""

import hashlib
import re

from common import replay as runs
from common.dos import dos_file

from . import paths, smoke, survey
from .smoke import BOOT, click, frame, prepare

PALACE = "51dbc76bac15b4c7996aa7dddbd688ffea815e9ee046d277d811bff276b53d7b"
SETTINGS = "aed2b23f1008cc88ed6a54dfb5ed76e7781d7d0da598b870030f928c5053f782"
SAVED = "4f628d3db67092f4cb2c78bd8ee87c6716c1a9923e6ae412dccd3d73477b21c2"
COURT = "80273351cae66f93b277fc26252626f11f98ed10d260946901084d1fae91d8a8"
QUESTION = "ccf3944a5598eab70057be56c01d35f324add777c32def481e0d11706ad68365"
ACCEPTED = "b270865205b07bf23009049eaaa64888073c1582661d4d3a03d9adc0b69aa3f3"


# Repeat from the same game-created slot, changing only the destination.
VISITS = (
    (148, 186, "4bb42fe55612e20e5e7943739cbd0f4459d4093c6ac05ac0dad9afce3a5a0f48"),  # Study
    (415, 104, "ddc15825249734716d083d09ed01ffcec083a538157e7c0d6ef4d191ce463202"),  # Theatre
    (78, 289, "779501678aea61082f9c8d38e85717fa313f269ec55cb3a98a760a459468a6c4"),  # Workshop
    (515, 382, "5d203527ded612249e7ab32d66838b2ced37d525b24b235d28844d561b6b1e2f"),  # Excursion
)
LOAD = BOOT + click(290, 304, 375) + click(365, 409, 240)
MORNING = LOAD + click(550, 350, 220) + click(620, 405, 300)


def audio(trace):
    if not re.search(r"audio peak=[1-9]\d* pcm=[1-9]\d*", trace):
        raise AssertionError(trace)


def reign(exe, game, work):
    run = prepare(game, work)
    # Choose the first answer through the questionnaire, then confirm the
    # two-character name and enter the era name from the four-stroke page.
    events = BOOT + click(290, 345, 375) + click(380, 360, 375)
    events += "".join(click(500 + 35 * i, 280, 175) for i in range(26))
    events += click(1460, 527, 266) + click(1550, 277, 103) + click(1580, 297, 103)
    events += click(1610, 529, 268) + click(1740, 329, 232, 2)
    events += click(1810, 335, 243) + click(1880, 328, 228)
    events += "".join(click(t, 322, 223) for t in range(1960, 2201, 60))
    events += "2220 f\n" + click(2260, 322, 223)
    events += click(2340, 6, 6) + "2380 f\n" + click(2400, 440, 230)
    events += click(2460, 384, 180) + "2510 f\n2512 q\n"
    audio(runs.replay(exe, run, events))
    frame(run, 2220, PALACE)
    frame(run, 2380, SETTINGS)
    frame(run, 2510, SAVED)
    save = dos_file(run, "KING1.SAV").read_bytes()
    if len(save) != 16574 or save[:4] != save[10:14] or save[7:10] != bytes(3):
        raise AssertionError("First slot header or size changed")
    if hashlib.sha256(save).hexdigest() != "428a103ea521486fcf0799507b11f93749210b9ed3166febf8a3eaf81fe9a601":
        raise AssertionError("First reign save differs")
    return run


def court(exe, run):
    events = MORNING + click(790, 405, 300)
    events += "1000 f\n" + click(1020, 460, 265) + click(1100, 406, 274)
    events += "1230 f\n" + click(1290, 345, 290) + "1470 f\n1472 q\n"
    audio(runs.replay(exe, run, events))
    frame(run, 1000, COURT)
    frame(run, 1230, QUESTION)
    frame(run, 1470, ACCEPTED)


def overwrite(exe, run):
    first = dos_file(run, "KING1.SAV").read_bytes()
    # A stale suffix must be truncated by the game's zero-length DOS write.
    fifth = run / "KING5.SAV"
    fifth.write_bytes(first + bytes(128))
    events = MORNING + click(790, 6, 6) + click(850, 440, 230) + click(910, 224, 185)
    audio(runs.replay(exe, run, events + "970 q\n"))
    saved = fifth.read_bytes()
    if len(saved) != len(first) or saved[:24] != first[:24] or saved == first:
        raise AssertionError(f"Fifth slot was not replaced correctly ({len(saved)} bytes)")
    if dos_file(run, "KING1.SAV").read_bytes() != first:
        raise AssertionError("Another slot changed")


def check(exe, game, work):
    smoke.check(exe, game, work)
    story = prepare(game, work)
    runs.replay(exe, story, "1700 f\n2100 f\n2102 q\n")
    frame(story, 2100, "875d44f44420704022d82e4a4b3724b6560bbfbf042e1a33e3c523ad329f9e32")
    run = reign(exe, game, work)
    # The guest writes 1 to its return slot at 00405BAD after shutdown.
    trace = runs.replay(exe, run, MORNING + click(791, 7, 7) + click(866, 159, 215)
                        + "1060 f\n" + click(1140, 199, 333) + "2060 q\n", expected_exit=1)
    frame(run, 1060, "3a06a6b06b9269b57f2d938f121109c0715c6bce57808f19a434b52e3aa7a29b")
    if "exit 1 tick 1141" not in trace:
        raise AssertionError("Guest did not exit from the settings dialog")
    court(exe, run)
    for x, y, expected in VISITS:
        events = MORNING + click(790, x, y) + click(1090, 320, 220) + click(1280, 312, 238)
        audio(runs.replay(exe, run, events + "1460 f\n1462 q\n"))
        frame(run, 1460, expected)
    overwrite(exe, run)
    survey.replay_cases(exe, game, work, dos_file(run, "KING1.SAV").read_bytes())
    if runs.coverage_dir:
        return paths.check(exe, game, runs.coverage_dir)
