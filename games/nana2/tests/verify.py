"""Cold starts, normal saves, extended battles and post-game menus."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common.replay import replay
from .routes import abilities, battles, menus, missions, outcomes
from .saves import STATE, stages, validate, write_slot
from .smoke import check as smoke, click, digest, events, load, menu, move, stage, title


def first_save(exe, game, work):
    run = stage(game, work, "campaign")
    campaign = title() + click(22500)
    for t in range(23600, 88001, 165):
        campaign += click(t, duration=60)
    campaign += click(90000, button=2, duration=100) + click(90500, y=245, button=0)
    campaign += click(91000) + click(92000) + click(93000)
    trace = replay(exe, run, events(campaign, [93500]))
    assert "wb+ N2UNT0.DAT" in trace and "wb+ N2TMR.DAT" in trace
    assert digest(run / "N2UNT0.DAT") == "e6e08a0613b4dfd83fc790bfe429e84b79bdf8284a76e34a355e5a63711e0f33"
    trace = replay(exe, run, events(load(), [29000]))
    assert "rb N2UNT0.DAT" in trace
    assert digest(run / "frame29000.raw") == "a8caaef9992a37d615811c41bc102a329d592659bf26b60dfb9e10a64e733900"
    return (run / "N2TMR.DAT").read_bytes(), (run / "N2UNT0.DAT").read_bytes()


def check(exe, game, work):
    smoke(exe, game, work)
    index, seed = first_save(exe, game, work)
    saves, maps = stages(game, seed)
    routes = [*menus(saves), *battles(saves), *abilities(saves), *missions(saves), *outcomes(saves)]
    expected = dict(line.split() for line in Path(__file__).with_name("frames.txt").read_text().splitlines())
    assert {name for name, *_ in routes} | {"gallery", "music"} == expected.keys()

    def play(run, name, inputs, shot):
        frames = [shot]
        if inputs[-1][0] > shot:
            frames.append(inputs[-1][0] + 1000)
        trace = replay(exe, run, events(inputs, frames), timeout=180)
        actual = digest(run / f"frame{shot}.raw")
        assert actual == expected[name], (name, shot, actual, run)
        assert " failed" not in trace, (name, run)
        assert "OPL " in trace and "peak 0\n" not in trace, (name, run)
        if name == "locked":
            assert "rb effect/040.efc" in trace
        if name == "move":
            assert "rb effect/078.efc" in trace and "PCM 0 peak" not in trace
        if name in ("heal1", "heal19", "move-heal"):
            assert "rb effect/037.efc" in trace and "rb effect/075.efc" in trace
        return trace

    def exercise(case):
        name, save, inputs, shot = case
        validate(save, maps[save[STATE + 16]])
        run = stage(game, work, name)
        write_slot(run, index, save)
        trace = play(run, name, inputs, shot)
        if name == "quit":
            for line in ("exit 1 status 00", "vector 08=f000:0008", "pit 65536",
                         "vector 61=f000:0061", "vector 60=f000:0060", "exit 0 status 00"):
                assert line in trace, (line, run)
        elif name not in ("lcd0", "lcd1", "locked", "empty", "bounds"):
            assert "rb N2UNT0.DAT" in trace, (name, run)
        if name == "menu2":
            assert trace.count("rb N2UNT0.DAT") == 2
        if name == "menu3":
            assert "wb+ N2UNT0.DAT" in trace and "wb+ N2TMR.DAT" in trace
        if name in ("guard5", "guard6"):
            assert ("rb effect/054.efc" in trace) == (name == "guard6")
        if name == "long43":
            assert "wb+ N2TMR.DAT" in trace
            assert (run / "N2TMR.DAT").read_bytes()[200:] == b"\xff\xff"
            bonus = title() + menu(23000, 2) + click(23600, duration=150)
            for item, select in (("gallery", []), ("music", move(24300))):
                inputs = bonus + select + click(24800, duration=60) + click(27000, duration=60)
                play(run, item, inputs, 29800)

    with ThreadPoolExecutor(max_workers=7) as pool:
        list(pool.map(exercise, routes))
