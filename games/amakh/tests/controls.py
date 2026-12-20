"""Controls, movable windows, save-slot handling and enemy turns."""

from .battle import advance, prepare
from .smoke import replay, CONTINUE, SYSTEM, check_frame, click, frame, key, load, stage


def controls(exe, game, work):
    run = stage(game, work)
    # The original Ctrl+Alt+F10 abort still runs KH_TERM. Dismiss it by mouse.
    abort = (load() + "8200 k 0 0 29\n8300 k 0 0 56\n" + key(8400, 68)
             + "8600 k 0 0 184\n8700 k 0 0 157\n" + frame(9400)
             + click(10300, 360, 155) + frame(11700))
    trace = replay(exe, run, abort)
    assert "KHEND.CMD" not in trace
    assert "Aborted by USER" in trace and "exit 2 status 1" in trace and "exit 3 status 0" in trace
    check_frame(run, 9400, "752265bc8060a9a1")
    for mod, scans, first, last in (
        (29, (45, 32, 31, 18), "d528fd90eb530d54", "a99de11a4858977b"),
        (42, (77, 80, 75, 72), "871c586e3f6109c8", "3e803a8a9deb568d"),
    ):
        events = load() + f"8200 k 0 0 {mod}\n"
        for i, scan in enumerate(scans):
            events += key(8350 + i * 340, scan)
            if i == 1:
                events += frame(8800)
        replay(exe, run, events + f"10500 k 0 0 {mod + 128}\n" + frame(10800))
        check_frame(run, 8800, first)
        check_frame(run, 10800, last)
    replay(exe, run, load() + "8200 m 110 80 0\n9000 m 580 310 0\n" + frame(10800))
    check_frame(run, 10800, "aaf09e5dbadec602")
    replay(exe, run, load() + click(8200, 280, 125, 2) + frame(8800))
    check_frame(run, 8800, "cd6d3a5a93e523e5")

    # Click the title strip and then the new upper-left corner.
    for menu, t, x, y, digest in (
        (CONTINUE, 2700, 298, 105, "adce8481dd3941f0"),
        (SYSTEM, 8500, 421, 94, "b6c66e8ef9ccb5bf"),
        (load() + key(8500, 28), 9100, 436, 149, "74bfb638bd9d9b3f"),
        (SYSTEM + click(8500, 380, 110), 9300, 280, 66, "282033583ae55a39"),
        (SYSTEM + click(8500, 380, 150), 9300, 410, 94, "bae379b480601934"),
    ):
        replay(exe, run, menu + click(t, x, y) + click(t + 500, 74, 35) + frame(t + 900))
        check_frame(run, t + 900, digest)
    settings = SYSTEM + click(8500, 380, 150)
    for i in range(4):
        settings += click(9100 + 450 * i, 370, 105 + 20 * i)
    settings += frame(10900) + click(11100, 344, 94) + key(12000, 1)
    settings += click(12500, 380, 190) + click(13000, 372, 121)
    replay(exe, run, settings + advance(15000, 24400) + frame(24500))
    check_frame(run, 10900, "993077b6ea745fca")
    check_frame(run, 24500, "c11dd50e7831b869")

    # Select allied and opposing commanders, open a soldier's details,
    # and move the corresponding window by its title bar.
    for x, y, digest in ((369, 250, "699af925b0de587e"), (385, 292, "ec1470140c321717")):
        events = (load() + key(8050, 1) + click(8600, x, y) + click(9200, x, y)
                  + click(10100, 224, 258) + click(10700, 270, 258)
                  + click(11400, 212, 134) + click(12100, 100, 30) + frame(12900))
        replay(exe, run, events)
        check_frame(run, 12900, digest)

    slot = run / "GAME6.DAT"
    original = slot.read_bytes()
    select = SYSTEM + click(8500, 380, 170) + click(8900, 352, 208)
    trace = replay(exe, run, select + click(9400, 444, 249) + frame(10600))
    assert "rb+ GAME6.DAT" not in trace and slot.read_bytes() == original
    slot.unlink()
    trace = replay(exe, run, select + frame(9250))
    assert "wb+ GAME6.DAT" in trace and slot.read_bytes() == (run / "GAME1.DAT").read_bytes()
    for i in range(1, 7):
        (run / f"GAME{i}.DAT").unlink()
    replay(exe, run, CONTINUE + click(2600, 240, 139) + frame(3100)
           + click(3500, 231, 106) + frame(4200))
    check_frame(run, 3100, "ea7327a7fbaa7e89")
    check_frame(run, 4200, "e8269db5ca9c9592")
    print("Keyboard modifiers, mouse, windows, empty and occupied slots passed.")


def enemy(exe, game, work):
    run = stage(game, work)
    # Place a first-stage rider or spellcaster beside the selected commander.
    # CHECEND also has a live enemy turn with several units in range.
    for stage_name, units, menu, decisions in (
        ("GAME1.DAT", {8: {"x": 9, "y": 2}}, 380,
         ((278, "e4bd70950477ed9b"), (340, "d8cc07dd66a3836c"))),
        ("CHECEND.DAT", {}, 330,
         ((278, "1659305b537d4f2d"), (340, "b6646c9b6f932018"))),
    ):
        prepare(run, stage_name, units)
        start = load() + key(8500, 1) + click(9100, menu, 190) + click(9750, menu, 121)
        for x, digest in decisions:
            events = start
            checkpoint = 21500 if menu == 380 else 34500
            for ms in range(15000, 49500, 1500):
                if ms == 34500 and checkpoint == ms:
                    events += frame(ms)
                events += click(ms, 312, 164)
                if ms == 21000 and checkpoint == 21500:
                    events += frame(21500)
                events += click(ms + 650, x, 176)
            replay(exe, run, events + frame(50000))
            check_frame(run, checkpoint, digest)
    run = stage(game, work)
    prepare(run, "GAME1.DAT", {9: {"x": 8, "y": 3}})
    replay(exe, run, load() + key(8500, 1) + click(9100, 380, 190) + click(9750, 380, 121)
           + click(15000, 312, 164) + click(16500, 312, 164) + frame(17000))
    check_frame(run, 17000, "708e42f78f319d48")
    print("Enemy attacks, counterattack choices and enemy magic passed.")
