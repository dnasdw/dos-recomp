"""Desktop replays using the supplied campaign snapshots."""

import shutil
from concurrent.futures import ThreadPoolExecutor

from common.replay import replay

from . import battle, controls, smoke
from .battle import advance
from .smoke import GO, SYSTEM, check_frame, click, frame, key, load, stage

# Episode title cards for stages 2-22 followed by the turn 11 battle.
EPISODES = """
f281c291c2428447 0f85df1b5b4c65dc a2ffd4374056bcb6 eaa21188912a84d8
d8fac9d3e3ec11a1 22affc6b061be782 8d0f49e787eaeb71 d3169e18d20a5182
3f755f2727575d01 05732735e547562f 9f7a8f567266099a 3e5fb3bcccaeb732
fc2812159704e340 20aa114f114956ee df0d17acf71f189b a54142122766c29e
e9d98dcbb84bfe3b 5ecaeb7f67ccae42 202150e3d7f065c7 50e8cae0788574b5
8ad0cbd8ad99fc54 f6e2c07ee1f82700
""".split()


# Turn transitions sampled after deployment. Episode 2 starts farther right.
TURNS = {
    2: "7d03e9e384175564", 4: "6453eb0192e1ba66", 6: "4c1acf6ef9ca92f7",
    7: "65c0268501da536b", 8: "029e43278891c1ad", 11: "594f36986ae9ae1a",
    14: "a0689537dac66f89", 15: "03431ee65bf1551a", 18: "bba6cee9de1e0d0e",
    19: "63da4cd139d37cab", 21: "d73b20bb6838f9ea",
}


def enemy_phase(number):
    offset = 96 if number == 2 else 0
    start = 70000 if number in (7, 8, 19) else 69000
    events = "".join(click(ms, 300, 165) for ms in range(start, 118000, 1100))
    events += click(119000, 344 + offset, 150) + key(120000, 1)
    events += click(121000, 450 if offset else 360, 190)
    events += click(121700, 420 if offset else 320, 121)
    for ms in range(125000, 175000, 1500):
        events += click(ms, 312, 164) + click(ms + 650, 278, 176)
    return events + frame(176000)


# Post-deployment maps and scripted events.
MAPS = """
1d177a28821b11ca d502694c3386e088 b498d58aec78c377 9a24f0f05c0827ab
aaf40fe5520683f0 9b9a08e7baeeeafd 123e869d81575b35 93d97a0b490a6b2e
c8acd8acc57766e7 59f4b1d2760fc01b 2a3d9941fa868c25 60b2527c0d3fa4d3
db6bdc93ea36a6cf 2b739706c629ddd9 13e7a6fe4e9eddd7 d0510b6d3ea852af
7def717a88e22d8a 4c23dd5efc8fda21 f8551c62280dc3be bae332a0dc5a05da
a569f62b0041e114
""".split()


def commands(exe, game, work):
    run = stage(game, work)
    for y, digest in ((110, "763a1ea6d15ee3b5"), (130, "56dc7218ed1c8bcb")):
        replay(exe, run, SYSTEM + click(8500, 380, y) + frame(9300))
        check_frame(run, 9300, digest)
    replay(exe, run, load() + key(8150, 28) + click(8650, 410, 165) + frame(9050))
    check_frame(run, 9050, "9af08e0bbf5ce453")
    # Toggle LCD and cancel a load through the close box.
    replay(exe, run, click(1250, 340, 149) + click(1550, 362, 205) + frame(1790)
           + click(1850, 390, 263) + key(2750, 75) + key(3000, 77) + key(3300, 28)
           + click(3700, 231, 106) + frame(4000))
    check_frame(run, 1790, "ae6bfe16cc6f9583")
    check_frame(run, 4000, "e8269db5ca9c9592")
    # At zero WP the attack is disabled. One point opens targeting.
    attack = load() + key(8050, 28) + click(8600, 417, 209) + frame(9050)
    for wp, digest in enumerate(("3ddc64f560f67fa9", "ebcde5ee68417543")):
        battle.prepare(run, "GAME1.DAT", {0: {"flags": 1, "wp": wp}})
        replay(exe, run, attack)
        check_frame(run, 9050, digest)
    run = stage(game, work)
    # Inspect a wounded commander, try recovery without supplies and then with them.
    battle.prepare(run, "GAME1.DAT", {0: {"hp": 5, "flags": 1}})
    for y, digest in ((166, "8da36161f159e398"), (246, "ec44b6d94bbdd15b")):
        replay(exe, run, load() + key(8500, 28) + click(9200, 412, y) + frame(10500))
        check_frame(run, 10500, digest)
    battle.prepare(run, "CHECEND.DAT", {0: {"hp": 4}})
    replay(exe, run, load() + key(8500, 28) + click(9200, 371, 246)
           + click(10800, 279, 177) + frame(11500))
    check_frame(run, 11500, "5aa0b55d8dcb3c8f")

    battle.prepare(run, "CHECEND.DAT", {0: {"x": 24, "y": 3, "hp": 5}})
    spells = ("861f7c24c1e4fd07", "6cfd5aa705ed1cb4", "ada9597fe6e118c6",
              "1d686f2ddcfa4bf1", "0a38186fbf8b83a2", "a1bcd440a93f0b10", "648a5bc3e7fb3640")
    for i, digest in enumerate(spells):
        replay(exe, run, load() + key(8500, 28) + click(9200, 370, 224)
               + click(10000, 300, 123 + i * 16) + key(11600, 77) + key(12100, 28)
               + frame(13700))
        check_frame(run, 13700, digest)
    print("Map, objectives, settings, recovery and spell selections passed.")


def deployment(exe, game, work):
    run = stage(game, work)
    start = GO + key(2050, 28) + advance(4000, 36500)
    add = "".join(click(t, 150, 80) for t in range(37000, 39000, 500))
    add += click(39000, 150, 180) + click(39500, 150, 280)
    remove = (click(37500, 150, 80) + click(38000, 167, 80)
              + click(39000, 150, 69) + click(39500, 166, 69))
    for action, digest in ((add, "b19b60fa0b71854e"), (remove, "a73d7ac3457d4908")):
        replay(exe, run, start + action + click(41000, 388, 385) + advance(43000, 58400)
               + frame(58500))
        check_frame(run, 58500, digest)
    # Inspect reinforcements and choose the other companion in episode 17.
    intro = load() + advance(12800, 33200)
    shutil.copyfile(run / "CHEC02OK.DAT", run / "GAME1.DAT")
    replay(exe, run, intro + click(34500, 151, 80) + click(35200, 151, 66)
           + click(35900, 199, 80) + frame(37000))
    check_frame(run, 37000, "2ddb683c5924f002")
    shutil.copyfile(run / "CHEC17OK.DAT", run / "GAME1.DAT")
    replay(exe, run, intro + click(34000, 374, 335) + frame(37000))
    check_frame(run, 37000, "bbd71f259aa9f804")


def check(exe, game, work):
    smoke.check(exe, game, work)
    battle.check(exe, game, work)
    run = stage(game, work)
    replay(exe, run, GO + key(2050, 28) + frame(10001))
    check_frame(run, 10001, "d3e6a89b8c24daee")

    def episode(number):
        run = stage(game, work)
        name = f"CHEC{number:02}OK.DAT" if number < 23 else "CHECEND.DAT"
        shutil.copyfile(run / name, run / "GAME1.DAT")
        events = load() + frame(12500)
        if number < 23:
            events += advance(12800, 33200)
            if number == 17:
                events += click(34000, 270, 335)
            events += click(38000, 388, 385) + advance(40000, 67600) + frame(68000)
            if number == 10:
                events += click(69000, 388, 385) + frame(78500)
            if number in TURNS:
                events += enemy_phase(number)
        trace = replay(exe, run, events)
        if number in TURNS:
            check_frame(run, 176000, TURNS[number])
        if number < 23:
            check_frame(run, 78500 if number == 10 else 68000, MAPS[number - 2])
        assert f"rb STAGE{min(number, 22):02}.BND" in trace, name
        check_frame(run, 12500, EPISODES[number - 2])

    with ThreadPoolExecutor(max_workers=4) as pool:
        tasks = [pool.submit(case, exe, game, work)
                 for case in (commands, deployment, controls.controls, controls.enemy)]
        list(pool.map(episode, range(2, 24)))
        for task in tasks:
            task.result()
    print("Prologue, episode starts and turn 11 of the final battle passed.")
