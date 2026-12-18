"""Exercise the new game, notebook saves, item limits, battles and ending."""

import hashlib
import struct
from concurrent.futures import ThreadPoolExecutor

from common import replay as runner
from common.dos import checked_file, dos_file, word
from common.replay import replay
from . import reference, routes, smoke
from .smoke import MENU, play, prepare

SLOT = MENU + [(30500, 302, 62)]
DEPLOY = SLOT + [(40000, 591, 76), (41000, "key", 29), (50000, "key", 157)]
SCRIPT = {"YURI.MES": "41782104e89ee6778814e9c5cc3c82725aa948b481820090fa2fa528decc86ff"}
DATA = {
    "FLAG0": "c74d1bf15214a8963aade6372b0bafb71d433137dde24c743e76e8c5c1c3c7bc",
    "UNIT0.DAT": "f47bc36b13f790f89d23f0c83e95bb93fbe8e51245525cbfd7423a021c48e02b",
}


def missing_resource(exe, game, work):
    # Only an incomplete installation reaches the file error prompt.
    run = prepare(game, work)
    dos_file(run, "SELWAKU.GP4").rename(run / "withheld.gp4")
    trace = replay(exe, run, (
        "20 k 0 0 28\n80 k 0 0 156\n27000 k 0 0 28\n27060 k 0 0 156\n"
        "30000 f 0 0 30000\n32000 k 0 0 28\n32060 k 0 0 156\n34000 m 0 0 0\n"
    ), special=True)
    before, wait, after = trace.partition("frame 30000 module 1 ")
    assert "rb selwaku.gp4 failed" in before and wait
    assert "File error in selwaku.gp4" in after and "exit 1 " in after
    assert "vector 21=f000:0021" in after and "exit 0 " in after


def opening(exe, game, work):
    actions = MENU + [(30500, 302, 142), (32000, "key", 29), (112000, "key", 157)]
    trace = play(exe, prepare(game, work), actions, {
        115000: "125f69ea6b20badef0f4d744dcdec0d07912542ac10445035c7eda7c1c9d9dbe",
    })
    for filename in ("unit.dat", "open.mes", "sonia.mes", "sonia.map", "sonia.c5"):
        assert f"rb {filename} " in trace, trace


def system_menu(exe, game, work):
    # 8AC4:8940 accepts x >= 248 at the centre of the dialogue border.
    play(exe, prepare(game, work), SLOT + [(40000, 247, 339)], {
        40900: "9008bc961e6c381a8bff03911675fd2efc82ee820d0bb8aa2f7f8d2f2b5d2c28",
    })
    trace = play(exe, prepare(game, work), SLOT + [
        (40000, 248, 339), (42000, 300, 128), (44000, 300, 62), (45000, 28),
    ], {
        40900: "93033774dca1fdb4158908d4463c99293be23d69e4b2c95750768a0064a1f78d",
        43100: "ee8338d9dbb51635b950d0a3369ffc850b3a43453cba1a772835b8611b3fc8f6",
    }, end=48000)
    assert "rb term.mes " in trace and "exit 1 " in trace and "exit 0 " in trace
    for vector in (8, 9, 0x10, 0x1C, 0x21):
        assert f"vector {vector:02x}=f000:{vector:04x}" in trace, trace


def town(exe, game, work):
    def walk(start, button, targets):
        for i, (x, y) in enumerate(targets):
            t = start + 2500 * i
            yield t, "mouse", x, y, button
            yield t + 1100, "mouse", x, y, 0

    # Compare pathfinding from inside the inn with the same left-button
    # movements after a right-button route through the doorway.
    waypoints = [(470, 260), (134, 70), (475, 75), (135, 240),
                 (442, 233), (215, 142), (330, 270), (307, 60)]
    trace = play(exe, prepare(game, work), SLOT + [
        (39000, 248, 339), (41700, 300, 92), (44000, 300, 62),
        *walk(52600, 1, waypoints),
    ], {
        42500: "a7f6b7e61d7adbb4ec4c3d6723b8df738c2a03544bd4ac43bc051f89779d30a9",
        73000: "64b30efd4d67f270c09be301ce607893aea6929961f27c18aaba6b152402d4aa",
    })
    for name in ("flag0", "unit0.dat", "yuri.mes"):
        assert trace.count(f"rb {name} ") == 2, trace

    keys = (72, 80, 75, 77, 79, 42, 54, 30, 1, 82, 57)
    play(exe, prepare(game, work), SLOT + [
        *walk(39100, 2, [(65, 73), (555, 255), (70, 273), (521, 88)]),
        *walk(50100, 1, waypoints),
        *((71000 + i * 390, key) for i, key in enumerate(keys)),
    ], {
        45000: "94bd2fcfe8da16caff9cf8c7fc090c141aa2ef1f4474e65a1771ab433230b3d9",
        70500: "052fcfc12b1c620963c071be95f749e4f97f2162343ea8b9166fc0dc34674c00",
        76500: "c275fabc06dee35f931567063369adde63baabcdc5e358c942b26186762df330",
    })

    play(exe, prepare(game, work), SLOT + [
        (39000, "key", 80), (43200, "key", 208),
        *((44000 + i * 250, 28) for i in range(10)),
    ], {
        43000: "99a485e9fe983aca764731bf3df911fb5d1e7b4b460fe204f9755069e8eeb8b7",
        48000: "ddbc10a7df970f3aadcf5ac35e0f3e96279f5daf361ae8c14959ce90b5b21c5f",
    })


def save_seeds(exe, game, work, image, script, flags, units):
    actions = SLOT + [
        # Use both strength seeds on the leader and dismiss the menu.
        (40000, 248, 339), (42000, 300, 62), (43500, 300, 62), (44900, 300, 78),
        (46100, 28), (53500, 310, 126),
        # Walk over to the innkeeper and write the yellow notebook.
        (57000, 77), (57900, 77), (59000, 28), (59600, 28), (60700, 310, 112),
        (62000, 28), (63000, 28), (64000, 28),
    ]
    for attack in (252, 253, 254):
        run = prepare(game, work)
        source = units[:43] + bytes([attack]) + units[44:]
        dos_file(run, "UNIT0.DAT").write_bytes(source)
        expected, remaining, clear = reference.seeds(image, script, flags, source)
        assert expected[43] == min(255, attack + 2) and remaining == bytes(2)
        trace = play(exe, run, actions, {
            45500: ("c8f2e06af342e70fc828f42d3bf423dc7a05ca64f1ad5a943f04befa0ef2c684"
                    if attack == 252 else
                    "42ef96f713fcac8879209f17d2f4d4d231eec5e9ea4e52f296c9da22401b5646"),
            60000: "7284563c5a3c19ce6e4e7b0c0db9ea39325779068ae7cc730db1c1d7aae7c31e",
        }, end=65000)
        assert f"clear {clear[0]:04x} x {clear[1]:04x}" in trace, trace
        assert "rb+ flag3 " in trace and "rb+ unit3.dat " in trace
        saved = dos_file(run, "FLAG3").read_bytes()
        assert len(saved) == 3072 and saved[:0x420] == flags[:0x420]
        assert saved[0x424:0x426] == remaining and word(saved, 0x484) == 3
        assert dos_file(run, "UNIT3.DAT").read_bytes() == expected
        assert dos_file(run, "FLAG0").read_bytes() == flags
        assert dos_file(run, "UNIT0.DAT").read_bytes() == source

    # Cold restart after the overflow case. Reopen the leader's stats via
    # defence seeds, since the strength option has disappeared.
    trace = play(exe, run, MENU + [
        (30500, 302, 110), (40000, 320, 339), (41700, 300, 62), (43000, 300, 62),
    ], {44000: "edbe6c4a93fa1415af07edf2aad4f60d9eca5d2a84ddbfa95621aa52874a5446"})
    assert "rb flag3 " in trace and "rb unit3.dat " in trace and "rb yuri.mes " in trace


def checkpoint(flags, script, map_id):
    slot = bytearray(flags)
    slot[:32] = script.encode("ascii").ljust(32, b"\0")
    # Clear the town resume bit and set script variables N and A.
    slot[0x5F] &= 15
    struct.pack_into("<H", slot, 0x43C, 0)
    struct.pack_into("<H", slot, 0x422, map_id)
    return slot


def battle_slot(flags, stage, map_id):
    # Retain the first notebook's party and the battle settings established
    # at YURI.MES 7345h..7541h (clear flags 10..99 and set flag 125).
    slot = checkpoint(flags, f"stage{stage:02d}.mes", map_id)
    slot[0x25:0x52] = bytes(45)
    slot[0x5E] = (slot[0x5E] & 15) | 0x10
    return slot


def battle(exe, game, work, flags):
    run = prepare(game, work)
    slot = battle_slot(flags, 2, 1)
    dos_file(run, "FLAG0").write_bytes(slot)
    # Pick the cavalry, cross the bridge, attack and return to the same map.
    trace = play(exe, run, DEPLOY + [
        (51200, 380, 269), (53200, 415, 255), (55500, 449, 269),
        (57000, 28), (59200, "key", 29), (67000, "key", 157),
    ], {
        54800: "a4985d3ab4f6cd041ce7b0e08e713bb41374c8aa090c65124029e893bc015e27",
        68500: "94bd84a42b5dbc6ed9e5ea3d72760ed0bf24f842932b2512ea4a267f355a1030",
    })
    assert trace.count("rb sento.mes ") == 1 and trace.count("rb stage02n.mes ") == 2

    trace = play(exe, run, DEPLOY + [
        (51500, 472, 411), (54000, 28), (56500, "key", 29), (73000, "key", 157),
    ], {
        53000: "8df0d7cbd7098e7a2329fd3162606b57d22ca5bebbe142243a3bf83c718c2b63",
        59000: "ee5971e9ab6f3fc29318de0e81102404a1b99f72c97761c8830f1531c9254e0d",
        75000: "1653e77a59570cb0ddc3bf7a3cd79a83e03e3269ecf73653db2ab3847ac0a29e",
    })
    assert trace.count("rb sento.mes ") == trace.count("rb batmap.map ") == 3
    assert trace.count("rb stage02n.mes ") == 4 and trace.count("rb m08.m ") == 2

    trace = play(exe, run, DEPLOY + [
        (51500, 422, 411), (54000, 28), (56500, "key", 29), (73000, "key", 157),
    ], {75000: "0d258ee779f3e61e52cf367f6b86640aa8a14a0f28ac22679da9af589edd7f48"})
    assert "rb gameover.mes " in trace and trace.count("rb start1.mes ") == 2


def keyboard_routes(exe, game, work, flags):
    # Use the same four directions, Escape and Enter in town and after deployment.
    def arrows(start):
        return [(start + i * 510, code) for i, code in enumerate((72, 80, 75, 77, 1, 28))]

    run = prepare(game, work)
    trace = play(exe, run, SLOT + [(39000, "key", 80), (43200, "key", 208)] + arrows(44000), {
        43700: "1a5a825c12643c98573607327997e45c5c3809255012b3a5c73999dcd9ef3c0f",
        45800: "ddbc10a7df970f3aadcf5ac35e0f3e96279f5daf361ae8c14959ce90b5b21c5f",
        51200: "99a485e9fe983aca764731bf3df911fb5d1e7b4b460fe204f9755069e8eeb8b7",
    })
    assert "rb yuri.map " in trace

    run = prepare(game, work)
    dos_file(run, "FLAG0").write_bytes(battle_slot(flags, 2, 1))
    trace = play(exe, run, DEPLOY + arrows(50800), {
        50300: "70533c1a810724ea61285ce57f5e3bb8f3491668861ffa43c2e8fb612915a9d8",
        57300: "bb70a7044b38720baec401121e5bd8625d0096c66798e9dd684faed5c7487cd5",
    })
    assert "rb stage02n.mes " in trace and "rb sento.mes " not in trace


def later_battles(exe, game, work, flags):
    # The town scripts assign A immediately before the stage transition.
    # RON.MES 9275h, DIN.MES 8F13h and LYM_BR.MES 39B8h select maps 5, 12 and 15.
    for stage, map_id, music, fights, frames in (
        (6, 5, "m36.m", 4, {
            51000: "b31a7ac65cfb2ca03bd184f0bbddef4d60a54731204779033422b876f64f1e67",
            136000: "a868cf6bd95f848465278611be8aca12412079a16239e5b385305bf1975ee92f",
            177000: "0faa12547c61be852df9d917c93cf026604ebae110a4fad0427246b53e499473",
        }),
        (13, 12, "m12.m", 0, {
            51000: "3630e065eb7b4540fbab11dbfd2619e8500f211b9c404380a1867fdc44b77c0c",
            75000: "57dcf3ecbdf8b8695aaf7e7b8b525c4aacf91c0273bb5d8ab9c92ab0c2e927f9",
        }),
        (31, 15, "m02.m", 1, {
            51000: "211f9b1142b0fa49369deb7a175fb8b894c0ec4a4a068ee903b5b74758f9b1d3",
            75000: "c8a08f0489f6e70d7be482d999be88041e12733a8206d3f8dee60757742efabe",
        }),
    ):
        run = prepare(game, work)
        dos_file(run, "FLAG0").write_bytes(battle_slot(flags, stage, map_id))
        actions = DEPLOY + [(51500, 472, 411), (54000, 28), (56500, "key", 29)]
        if stage == 6:
            actions.append((88000, "key", 157))
            actions.extend((90000 + i * 500, 28) for i in range(10))
            for t in (99000, 140000):
                actions.extend([(t, 472, 411), (t + 2500, 28),
                                (t + 5000, "key", 29), (t + 34000, "key", 157)])
        else:
            actions.append((73000, "key", 157))
        trace = play(exe, run, actions, frames)
        assert f"rb stage{stage:02d}.mes " in trace and f"rb map{map_id:02d}.map " in trace
        assert f"rb {music} " in trace and trace.count("rb sento.mes ") == fights
        assert trace.count("rb batmap.map ") == fights
        assert trace.count(f"rb stage{stage:02d}n.mes ") == fights + 1


def after_battle(exe, game, work, flags):
    # STAGE10N.MES 0615h and STAGE31N.MES 0DC1h clear N and load the next script.
    actions = SLOT + [(33000, "key", 29), (75000, "key", 157)]
    run = prepare(game, work)
    dos_file(run, "FLAG0").write_bytes(checkpoint(flags, "drg.mes", 9))
    trace = play(exe, run, actions + [(76000 + i * 650, 28) for i in range(11)], {
        39000: "ddf0b922bf79616cf3797a99636da25eaf4be973d677a8d439e413b4c8edecbe",
        85000: "1d381744f749d506b76bc64c7b6c3a39a3fbe72e2792a09e2fcf88ac0cb0e46f",
    })
    assert "rb drg.mes " in trace and trace.count("rb drg.map ") == 2
    assert "rb drg_c4.gp4 " in trace and "rb m39.m " in trace

    run = prepare(game, work)
    dos_file(run, "FLAG0").write_bytes(checkpoint(flags, "lym_cr.mes", 15))
    trace = play(exe, run, actions + [(75900, 315, 260, 2)] + [
        (t, 28) for t in range(77000, 512000, 450)
    ], {
        85000: "68d05e0e3c1bb3e25b023b3bf8cf8bfe2d5a8b9ed1b9ac1d9ca0adb96058f89f",
        275000: "bd34573c6c7add5749f906869cf9f94514c3feb279dc0f8bc8ecd5921526d3db",
        512000: "3b2eb69187813cc56b8c1cc45b90a7b6ca3cf6549829741981a0fcb388526978",
    })
    for name in ("lym_cr.mes", "end1.mes", "end2.mes", "end3.mes", "m30.m", "tobe.gp4"):
        _, match, trace = trace.partition(f"rb {name} ")
        assert match, name


def check_hit(run, ip, expected):
    if runner.coverage_dir is None:
        return
    inventory = (runner.coverage_dir / "blocks.txt").read_text(encoding="ascii").splitlines()
    key = f"1 8AC4:{ip:04X}"
    hit = (run / "blocks.bin").read_bytes()[inventory.index(key)]
    assert bool(hit) == expected, (run, key, hit)


def fort_orders(exe, game, work, flags, units, image):
    terrain = dos_file(game, "MAP01.DAT").read_bytes()
    for row, encounters, frame in (
        (6, 3, "27a3f1e894e778cb1e313c60b9ed9149a9d7812dfe508e90be45661a4d179dec"),
        (7, 4, "716b2213840c4b590f844c37b370e71bce4e7c2aef7d857672a7f9067ff522ff"),
    ):
        run = prepare(game, work)
        dos_file(run, "FLAG0").write_bytes(battle_slot(flags, 2, 1))
        # Record 33, bytes 22..24 are the AI order and the two coordinates.
        army = bytearray(units)
        start = 33 * 70 + 22
        army[start : start + 3] = bytes([2, 1, row])
        dos_file(run, "UNIT0.DAT").write_bytes(army)
        x, y, arrived = reference.fort(image, terrain, army)
        assert (x, y, arrived) == (1, 7, row == 7)
        trace = play(exe, run, DEPLOY + [
            (51500, 472, 411), (54000, 28), (56500, "key", 29), (73000, "key", 157),
        ], {75000: frame})
        assert trace.count("rb sento.mes ") == encounters
        assert trace.count("rb stage02n.mes ") == encounters + 1
        check_hit(run, 0x9A11, arrived)
        check_hit(run, 0x9A14, not arrived)
    print("Verified DOS fort selection and the two native encounter counts")


def terrain_orders(exe, game, work, flags):
    # STAGE04N:68CBh and STAGE05N:6D25h recruit unit 18 when flag 114 is set.
    # Omit units 7, 10 and 11 so the stock unit takes the fourth deployment tile.
    for stage, x, found, before, after in (
        (4, 128, False,
         "a931b30375ff9416819b5e001fe09ba0b27d41cccc97f7115cd9c3635622a49d",
         "f7693e06773581963bcf1042e0c18a5863c989fc50508cf23e4d510f9cc67997"),
        (5, 192, True,
         "f023a2696631b5bf7cfd2cabe34ddee95b19a12cb64b4de6587c7010973b392a",
         "f0bfae83f3044acde9690440038f16c5d83c00cd9136c7b2bc21030b147b7638"),
    ):
        run = prepare(game, work)
        slot = battle_slot(flags, stage, stage - 1)
        slot[0x59] = (slot[0x59] & 0xF0) | 1
        slot[0x5D] &= 0x0F  # Flag 123
        slot[0x5E] &= 0x0F  # Flag 125
        slot[0x64] &= 0xF0  # Flag 136
        dos_file(run, "FLAG0").write_bytes(slot)
        # Select the squad and confirm its own cell without attacking.
        trace = play(exe, run, DEPLOY + [(51200, x, 176), (53400, x, 176)],
                     {51000: before, 56500: after})
        assert f"rb map{stage - 1:02d}.dat " in trace and "rb sento.mes " not in trace
        check_hit(run, 0x9BE9, True)
        check_hit(run, 0x9C65, found)


def attack_limits(exe, game, work, flags, units):
    # Cross the bridge, attack and let the enemy take two turns.
    actions = DEPLOY + [
        (51200, 380, 269), (53200, 415, 255), (55500, 449, 269),
        (57000, 28), (59200, "key", 29), (67000, "key", 157),
    ]
    for t in (68500, 96000):
        actions.extend([(t, 472, 411), (t + 2500, 28),
                        (t + 4300, "key", 29), (t + 24500, "key", 157)])
    # At 41 attack a weakened squad takes the below-four branch. At 68
    # the odd-numbered flag saturates at 15 without changing the last frame.
    capped = "1390bc02d5653a02e1413461e54734d1eea2eeb1ed61313fe4b0666b36140677"
    for unit, attack, fights, ip, taken, frame in (
        (7, 40, 4, 0x988F, False, "e78573e68187c6e2e1b3dbb4423082eebadce2f298ec17982b40f8a3ca5c13d0"),
        (7, 41, 4, 0x988F, True, "9fc1b0cfeabdcd7aa3942165af22a272e1df74a5d1ca192e26ef88bc8ab113bb"),
        (33, 67, 3, 0x0555, False, capped),
        (33, 68, 3, 0x0555, True, capped),
    ):
        run = prepare(game, work)
        army = bytearray(units)
        army[unit * 70 + 43] = attack
        dos_file(run, "UNIT0.DAT").write_bytes(army)
        dos_file(run, "FLAG0").write_bytes(battle_slot(flags, 2, 1))
        trace = play(exe, run, actions, {122000: frame})
        assert trace.count("rb sento.mes ") == fights, (unit, attack, run)
        assert trace.count("rb stage02n.mes ") == fights + 1, (unit, attack, run)
        check_hit(run, ip, taken)


def town_route(exe, game, work, flags, case):
    script, map_id, hold, steps, end, digest = case
    run = prepare(game, work)
    actions = SLOT.copy()
    if map_id is None:
        start = 39000
    else:
        dos_file(run, "FLAG0").write_bytes(checkpoint(flags, script, map_id))
        actions.extend([(33000, "key", 29), (75000, "key", 157)])
        actions.extend((76000 + i * 650, 28) for i in range(11))
        start = 85000
    actions.extend(routes.walk(start, hold, steps))
    trace = play(exe, run, actions, {end: digest})
    assert f"rb {script} " in trace and f"rb {script[:-4]}.map " in trace


def story_routes(exe, game, work, flags):
    # BRE.MES:8669h sets flag 32 and clears flags 70..99 before the call.
    # Check command 04 23 and the return to town using the resource sequence.
    run = prepare(game, work)
    slot = checkpoint(flags, "bre_h1.mes", 7)
    slot[0x30] = (slot[0x30] & 0xF0) | 1
    slot[0x43:0x52] = bytes(15)
    dos_file(run, "FLAG0").write_bytes(slot)
    advance = [(34000 + i * 380, 28) for i in range(100)]
    trace = play(exe, run, SLOT + advance, {}, end=99000)
    _, entered, rest = trace.partition("rb bre_h1.mes ")
    _, returned, town = rest.partition("rb bre.mes ")
    assert entered and returned and "rb bre.map " in town and "rb bre.c5 " in town
    check_hit(run, 0x1167, True)

    # RABI.MES at 75E4h and LYM_AR.MES at 3039h select these two scenes.
    actions = SLOT + [(33000, "key", 29), (103000, "key", 157)]
    actions.extend((105000 + i * 330, 28) for i in range(88))
    for script, map_id, resume, digest in (
        ("rabi_a.mes", 1, "rabi.mes", "344ca1c5ebd7caf2e32b52137f5020e8f63fcc599f5e55e27c1106076d9bb1e3"),
        ("lym_br.mes", 14, "stage31n.mes", "ab0f3919c734926d3649e9880bdeff103a7f973fc94bc921eb41af38b0faf0de"),
    ):
        run = prepare(game, work)
        dos_file(run, "FLAG0").write_bytes(checkpoint(flags, script, map_id))
        trace = play(exe, run, actions, {135000: digest})
        assert f"rb {resume} " in trace.partition(f"rb {script} ")[2]


def check(exe, game, work):
    image = reference.check_unpacker(game)
    smoke.check(exe, game, work)
    opening(exe, game, work)
    missing_resource(exe, game, work)
    for name, digest in DATA.items():
        path = dos_file(game, name)
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            print(f"Skipping notebook scenarios: different or missing {name}")
            return
    flags, units = (dos_file(game, name).read_bytes() for name in DATA)
    script = checked_file(game, "YURI.MES", SCRIPT)
    system_menu(exe, game, work)
    town(exe, game, work)
    save_seeds(exe, game, work, image, script, flags, units)
    battle(exe, game, work, flags)
    keyboard_routes(exe, game, work, flags)
    later_battles(exe, game, work, flags)
    after_battle(exe, game, work, flags)
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [
            pool.submit(fort_orders, exe, game, work, flags, units, image),
            pool.submit(terrain_orders, exe, game, work, flags),
            pool.submit(attack_limits, exe, game, work, flags, units),
            pool.submit(story_routes, exe, game, work, flags),
        ]
        jobs.extend(pool.submit(town_route, exe, game, work, flags, row) for row in routes.WALKS)
        for job in jobs:
            job.result()
