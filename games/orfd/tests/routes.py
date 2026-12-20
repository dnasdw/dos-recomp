"""Menu replay fixtures. Each row pins a frame SHA-256 prefix and the EXEC sequence."""

from .smoke import TITLE

SNOW = (0, 3, 25, 79, 1)
COAST = (0, 6, 136, 5, 1)
WALK = (12000, "rldu", 3200, 3050)
ENCOUNTER = (12000, "rl", 3200, 3050)
TALK = (13000, "u", 600, 460)


def inventory(item):
    # Clear the two original stacks so the selected item is first in the menu.
    return [(0x946, 0), (0x954, 0), (0x946 + 2 * item, 1)]


def learned(spell):
    return [(0x546 + 2 * n, int(n == spell)) for n in range(64)]


def routes():
    yield "opening", None, [], TITLE + [(5500, "ddz", 800, 130)], {155000: "d693c4309f2f"}, "0161"
    ending = [(13000, "u", 500, 350), (14400, "s" * 30, 600, 180)]
    yield "ending", (27, 12306, 21, 19, 10), [], ending, {155000: "320c2c5cc7f7"}, "01271"
    cat = [(13000, "u", 600, 600), (14500, "ss", 720, 180), (18100, "rsru" * 16, 540, 430)]
    yield "cat race", (11, 3204, 15, 12, 10), [], cat, {57000: "916f8286a248"}, "01252"

    # Flag 20h places the fighter in front of the shrine. Fight until the field resumes.
    for keys, delay, ms, modules, digest in (
        ("llzzxxssuuddlzrx" * 10, 330, 81000, "0124", "4f6278471543"),
        ("z" * 270, 340, 119000, "0124", "88016cbde231"),
        ("lzsx" * 67 + "lz", 340, 119000, "01242", "e45d37bd88e2"),
    ):
        actions = [(12100, "u"), (13200, "z"), (18100, keys, delay, 220)]
        yield f"duel {digest}", (15, 4200, 44, 23, 10), [(0x20, 4)], actions, {ms: digest}, modules

    # Stock save, status pages, inventory, magic, equipment and options.
    for keys, digest in (
        ("ezzrzsxxsxx", "80539d098821"),
        ("edzdddzzxx", "e827b1e9db49"),
        ("eddzdzzzxx", "dd250cfc6ced"),
        ("euuuzssxx", "e2ba4678fe7f"),
        ("euzdzddzzzxx", "54237481cfb2"),
        ("euzuzxx", "54237481cfb2"),
        ("euuzdzrzszxx", "54237481cfb2"),
        ("euuzzzrzzxxx", "e1c3e772ab96"),
        ("euzzzxzzxx", "dd250cfc6ced"),
    ):
        yield keys, (), [], [(12500, keys, 720, 200)], {22200: digest}, "012"

    for gold, digest in ((199, "2cab54b1a08b"), (200, "7b331c02e313")):
        actions = [TALK, (14200, "ssssssssdssxx", 720, 220)]
        frames = {15200: digest, 24200: "82e823bdc777"}
        yield f"inn {gold}", (11, 3201, 16, 19, 10), [(0xBAC, gold), (0x40A, 1)], actions, frames, "012"
    for location, keys, digest in (
        ((11, 3202, 23, 12, 10), "ssssssssdssxx", "9cb346e52f71"),
        ((4, 2702, 20, 14, 10), "ssssssssdssxx", "02615b4aa199"),
        ((4, 2702, 20, 14, 10), "szrzzzddzzxxx", "d361049381ff"),
    ):
        yield keys, location, [], [TALK, (14200, keys, 720, 220)], {24200: digest}, "012"
    merchant = (11, 3202, 23, 12, 10)
    for keys, digest in (
        ("sdsdsrsdsxx", "9cb346e52f71"),
        ("sdssrsdssxx", "6830c5f3984c"),
        ("ssdsrdsssxx", "784e48473745"),
    ):
        yield keys, merchant, [], [TALK, (14200, keys, 920, 250)], {26400: digest}, "012"
    yield "no cash", merchant, [(0xBAC, 0)], [TALK, (14200, "ssssss", 920, 250)], {
        21500: "db547f4b2146",
    }, "012"

    # World-map takeoff, movement in all directions and attempted landing.
    for region, x, y, modules, digest in (
        (6, 136, 5, "012", "691f052f4b09"),
        (3, 25, 79, "012", "4b4f86fa1403"),
        (10, 75, 33, "0123", "c7e7834101df"),
        (6, 145, 19, "012", "fbe3475ff0f8"),
    ):
        keys = [(12500, "edzss", 1100, 220), (21000, "rdlu", 2800, 2100),
                (33000, "e", 500, 300), (37700, "dzss", 720, 180)]
        yield f"flight {x}", (0, region, x, y, 1), inventory(70), keys, {42500: digest}, modules

    for item, digest in (
        (0, "39fbd0a26e25"),
        (1, "39fbd0a26e25"),
        (2, "6398364b60be"),
        (3, "c8ab6a728c4c"),
        (4, "44668336ba40"),
        (5, "47eadc703d67"),
        (6, "e55f9d4cc97e"),
        (7, "39fbd0a26e25"),
        (8, "01418212b5ee"),
        (9, "52fe8ad27e4a"),
        (10, "39fbd0a26e25"),
        (16, "39fbd0a26e25"),
        (18, "077086e7fae9"),
        (43, "39fbd0a26e25"),
        (44, "39fbd0a26e25"),
        (45, "39fbd0a26e25"),
        (46, "39fbd0a26e25"),
        (47, "39fbd0a26e25"),
        (60, "64bb65278714"),
    ):
        edits = inventory(item) + [(0x40A, 5), (0x406, 1), (0x51C, 10)]
        keys = [(12500, "edzssss", 720, 180), (19000, "rdlu", 1500, 1200)]
        yield f"item {item}", SNOW, edits, keys, {25200: digest}, "012"

    for spell, digest in (
        (30, "e335433145ee"),
        (31, "79e7a08e125f"),
        (32, "189e15613d77"),
        (33, "20136d25f7a5"),
        (34, "fd91b86cdf33"),
        (35, "5be9e1cf7886"),
        (36, "52fae01f85a9"),
        (37, "c1d33e6d08ba"),
        (38, "52a310b62508"),
        (53, "95d21b909790"),
        (54, "7103092aba93"),
    ):
        down = spell in (36, 37, 38)
        edits = learned(spell) + [(0x406, 5 if down else 1), (0x40A, 0 if down else 3), (0x518, 20)]
        keys = [(12500, "eddzds", 720, 180), (18200, "sssdss", 920, 180)]
        yield f"field spell {spell}", SNOW, edits, keys, {24100: digest}, "012"

    # Scripted events and battles reached by walking up to the event tile.
    for area, scene, x, y, modules, digest in (
        (26, 10301, 17, 67, "0123", "20c5b02e8620"),
        (14, 10900, 52, 38, "0123", "692ee28fef33"),
        (29, 12300, 84, 52, "012", "6fc86695a5e8"),
        (29, 12301, 40, 51, "012", "7f3920ee7f02"),
        (5, 12803, 45, 22, "0123", "4ce6064ef6f0"),
        (26, 11601, 20, 13, "012", "f550621f8e0f"),
        (26, 11903, 14, 55, "01232", "a300d1578aed"),
        (5, 12000, 17, 16, "0123", "1cde93613bdc"),
    ):
        keys = [(13000, "u", 600, 500), (14300, "s" * 72, 720, 220)]
        yield f"event {scene}", (area, scene, x, y, 10), [], keys, {67600: digest}, modules
    yield "scene 6100", (1, 6100, 22, 13, 10), [], [
        (13000, "u", 600, 500), (14300, "s" * 40, 720, 220),
    ], {46000: "d85cc4c45ff1"}, "012"

    # Enter the scripted crossings from adjacent tiles. Scene 12305 places the
    # hero at (34,19) and reads bits 2..4 of flag byte 3Bh to select its scene.
    for area, scene, x, y, digest in (
        (15, 3900, 40, 28, "b4cf4eac9432"),
        (10, 4100, 6, 36, "02f575c125f3"),
        (35, 5103, 20, 42, "fb99c953b37a"),
        (16, 4000, 54, 4, "6430d825bbba"),
    ):
        keys = [(13000, "u", 600, 400), (14400, "s" * 75, 750, 210)]
        yield f"scene {scene}", (area, scene, x, y, 10), [], keys, {71500: digest}, "012"
    for phase, modules, digest in (
        (1, "0123", "3e07130e73bd"),
        (2, "012", "843f23cc2003"),
        (3, "012", "c1c491c30272"),
        (4, "012", "5f19fb1cf1db"),
    ):
        keys = [(13000, "u", 600, 400), (14400, "s" * 75, 750, 210)]
        edits = [(0x3B, phase << 2)]
        yield f"crossing {phase}", (29, 12305, 34, 20, 10), edits, keys, {71500: digest}, modules
    for scene, x, y, direction, digest in (
        (12301, 40, 45, "d", "c0a6abc5101f"),
        (12301, 22, 47, "u", "24d07b7514ea"),
        (12303, 32, 24, "d", "977677fcf3b1"),
    ):
        keys = [(13000, direction, 600, 480), (16500, "s" * 39, 750, 210)]
        yield f"door {scene} {x}", (29, scene, x, y, 10), [], keys, {46800: digest}, "012"

    # Distinct encounter zones from FMAPnn.MON. The encounter roll is the game's own.
    for region, x, y, modules, digest in (
        (10, 13, 80, "0123", "764a56fc4c65"),
        (9, 149, 79, "0123", "156f00a2b626"),
        (9, 159, 89, "01232", "71dbf4ae5f5f"),
        (6, 144, 63, "01232", "d5e5bfa78db0"),
        (13, 88, 12, "012", "c55e5c8ebbf3"),
        (13, 153, 26, "012", "39e822b591d8"),
        (10, 82, 83, "0123", "01534e09b3b2"),
        (7, 19, 60, "01232", "7b331c02e313"),
        (7, 15, 137, "012", "b9198bd428b9"),
        (6, 139, 162, "01232", "4d3f03ede7f6"),
        (11, 5, 7, "012", "d6d48ac10380"),
        (2, 164, 100, "012", "7b8e7504f398"),
        (10, 126, 55, "01232", "e8c417947338"),
        (13, 122, 8, "0123", "49934dba6e9e"),
        (8, 163, 163, "012", "17d3aca42b4d"),
        (9, 106, 126, "0123", "24180a9924f7"),
        (9, 37, 136, "01232", "4a190edc8290"),
        (13, 47, 5, "012", "589b57010708"),
        (8, 156, 145, "01232", "e6047a3f245a"),
        (12, 86, 30, "0123", "8b750e6b7849"),
        (3, 90, 137, "01232", "e9982a1c9702"),
        (12, 82, 39, "01232", "bd18c6799f3f"),
        (12, 96, 83, "01232", "975a16a33aac"),
        (16, 70, 16, "0123", "24879a5f9b45"),
        (16, 72, 98, "0123", "466015a9e314"),
        (13, 53, 22, "0123", "38a50209346e"),
        (13, 50, 38, "0123", "7b331c02e313"),
    ):
        keys = [WALK, (25000, "s" * 42, 590, 160)]
        yield f"map {region} {x} {y}", (0, region, x, y, 1), [], keys, {51000: digest}, modules
    for region, x, y, modules, digest in (
        (13, 48, 5, "0123", "4fc653589678"),
        (13, 120, 40, "01232", "cb538c4af520"),
    ):
        keys = [WALK, (25000, "z" * 24, 500, 140)]
        yield f"walk {x}", (0, region, x, y, 1), [], keys, {38000: digest}, modules

    # Keep moving between battles. The last snow route returns through
    # the title and reaches the dialogue at the start of the next game.
    for location, command, modules, digests in (
        (COAST, "rdss", "0123232",
         ("84e6f778d8af", "1b1f5008b350", "8a941989e174")),
        (COAST, "rdds", "0123232",
         ("25e05c6fff09", "0698bb75ec66", "12917e679e22")),
        (COAST, "sddssss", "012323232",
         ("7b331c02e313", "debd29ccf057", "8050ad4f7407")),
        (SNOW, "rdss", "0123232323232",
         ("26f64f57b34e", "c06f03b950d3", "2ee360dbe2d8")),
        (SNOW, "rdds", "01232312",
         ("754df7c635ff", "e5ef15ed64bd", "54580b206df8")),
    ):
        actions = [ENCOUNTER]
        for t in range(22000, 321400, 49900):
            actions += [(t, command + "s" * 42, 580, 150), (t + 29800, "rldu", 3200, 3050)]
        checks = dict(zip((110000, 202000, 324000), digests))
        yield f"patrol {location[1]} {command}", location, [], actions, checks, modules

    # Defeat, title and new game, with and without existing ailments.
    for changes, digest in (
        ([(0x40A, 1), (0x518, 1)], "c421de475494"),
        ([(0x40A, 10), (0x518, 3), (0x41A, 1), (0x528, 1), (0x406, 2), (0x514, 2)], "97fab645bf0c"),
    ):
        keys = [WALK, (25000, "s" * 62, 550, 140)]
        yield f"defeat {digest}", SNOW, changes, keys, {61000: digest}, "012312"

    for command, modules, digest in (
        ("rdss", "01232", "ec80e1b913a6"),
        ("rdds", "01232", "891697d3a4e0"),
    ):
        keys = [ENCOUNTER, (23500, command + "s" * 39, 580, 150)]
        yield command, COAST, [], keys, {51000: digest}, modules
    for command, digest in (
        ("sddssss", "424dad432fb5"),
        ("rddss", "d4fa4b90b0c1"),
        ("ldss", "7ba33e732687"),
    ):
        keys = [ENCOUNTER, (23500, command + "s" * 26, 720, 160)]
        edits = [(0x40A, 1), (0x518, 5), (0x41A, 1), (0x528, 1)]
        yield command, COAST, edits, keys, {49000: digest}, "01232"

    for row, digest in (
        (1, "424dad432fb5"),
        (2, "e46cadd6927e"),
        (3, "6cc63be89ddc"),
        (4, "91191318a188"),
        (5, "7ba33e732687"),
    ):
        keys = [ENCOUNTER, (23500, "rdds", 760, 230), (28300, "d" * row, 390, 130),
                (28800 + row * 390, "s" * 27, 650, 200)]
        yield f"technique {row}", COAST, [], keys, {48900: digest}, "01232"

    for item, modules, digest in (
        (0, "01232", "d4fa4b90b0c1"),
        (11, "01232", "d4fa4b90b0c1"),
        (12, "01232", "d4fa4b90b0c1"),
        (13, "01232", "d4fa4b90b0c1"),
        (14, "01232", "d4fa4b90b0c1"),
        (15, "01232", "d4fa4b90b0c1"),
        (18, "01232", "6cc63be89ddc"),
        (2, "01232", "d4fa4b90b0c1"),
        (3, "01232", "d4fa4b90b0c1"),
        (4, "01232", "d4fa4b90b0c1"),
        (5, "01232", "d4fa4b90b0c1"),
        (6, "01232", "d4fa4b90b0c1"),
        (7, "01232", "d4fa4b90b0c1"),
        (8, "01232", "d4fa4b90b0c1"),
        (9, "0123", "47a0234ca8d9"),
    ):
        edits = inventory(item) + [(0x40A, 20), (0x518, 100)]
        keys = [ENCOUNTER, (23500, "dds", 760, 230), (27500, "s" * 24, 610, 170)]
        yield f"battle item {item}", COAST, edits, keys, {43500: digest}, modules

    # Guard with the hero, then scroll the original spell list with the cat.
    for row, modules, digest in (
        (1, "0123", "cc5d3e5a9f62"),
        (2, "0123", "dff242946333"),
        (3, "0123", "cc5d3e5a9f62"),
        (7, "0123", "b759d702b6f2"),
        (8, "0123", "da7c0e848266"),
        (9, "0123", "ab71899c94f0"),
        (10, "0123", "7b331c02e313"),
        (11, "0123", "c545f98415c5"),
        (12, "0123", "e8855e346213"),
        (13, "0123", "7abcab14da0c"),
        (14, "0123", "7abcab14da0c"),
        (15, "0123", "cc5d3e5a9f62"),
        (16, "0123", "e275021f57d0"),
        (17, "0123", "406d0502b9cb"),
        (19, "0123", "ee7a13dd3ca8"),
        (20, "0123", "e275021f57d0"),
        (21, "0123", "c545f98415c5"),
        (22, "0123", "7b331c02e313"),
        (23, "0123", "7b331c02e313"),
        (24, "0123", "cc5d3e5a9f62"),
        (25, "0123", "7b331c02e313"),
        (26, "0123", "7b331c02e313"),
        (27, "0123", "cc5d3e5a9f62"),
        (28, "0123", "6dc1eb98afb1"),
        (29, "0123", "8c8d40e1586e"),
        (30, "0123", "051efa687d53"),
    ):
        delay = row * 275
        actions = [ENCOUNTER, (23500, "rsds", 760, 230), (27900, "d" * row, 275, 100),
                   (28500 + delay, "s" * 14, 610, 150)]
        yield f"spell row {row}", COAST, [], actions, {37500 + delay: digest}, modules

    # Isolate the later spells in a single-entry list.
    for spell, modules, digest in (
        (33, "0123", "f68abda7acd3"),
        (34, "0123", "f68abda7acd3"),
        (35, "0123", "073bd9ae9540"),
        (36, "0123", "f643151cc2fa"),
        (38, "0123", "73decc290c04"),
        (44, "0123", "f643151cc2fa"),
        (45, "0123", "7b331c02e313"),
        (46, "0123", "7b331c02e313"),
        (47, "0123", "7b331c02e313"),
        (48, "0123", "7b331c02e313"),
        (49, "0123", "7b331c02e313"),
        (50, "0123", "7b331c02e313"),
        (51, "0123", "7b331c02e313"),
        (52, "01232", "91191318a188"),
        (55, "0123", "073bd9ae9540"),
        (56, "0123", "77438e8fb985"),
        (57, "0123", "7b331c02e313"),
        (58, "0123", "f643151cc2fa"),
        (59, "0123", "f643151cc2fa"),
        (60, "0123", "1acf75a10530"),
        (61, "0123", "3c1fec890e32"),
        (62, "01232", "ec80e1b913a6"),
        (63, "0123", "6697e641b05f"),
    ):
        edits = learned(spell) + [(0x40A, 5), (0x518, 300)]
        actions = [ENCOUNTER, (23500, "rsds", 760, 230), (28500, "s" * 21, 610, 150)]
        yield f"spell {spell}", COAST, edits, actions, {42500: digest}, modules
