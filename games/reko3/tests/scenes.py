"""Exercise story and battle scripts from a fresh, native Chenliu save."""

import struct

from . import smoke

# Frozen sample from Random(0x524B33). See docs/port.md for the populations.
# Values are the scenario file, part and section, all zero based.
STORY = (
    ("徐州攻防戰", 1, 4, 0),
    ("諸葛孔明下山", 2, 2, 2),
    ("荊州所有權的糾紛", 3, 1, 0),
    ("蜀魏最後決戰", 4, 2, 0),
)
BATTLES = (
    ("巨鹿之戰", 1, 0, 13),
    ("清河之戰", 1, 0, 11),
    ("漢水之戰", 3, 3, 12),
    ("天蕩山之戰", 3, 3, 8),
)
ENDINGS = (
    ("結局　關張均不在場", 4, 2, 5),
    ("結局　張飛在場", 4, 2, 5),
    ("結局　關羽、張飛在場", 4, 2, 5),
)
LOAD_FIRST = [(1300, 300, 211), (2300, 301, 176), (3200, 348, 232)]
ZHANG_FEI = 0x87
GUAN_YU = 0x3A
PRESENT = ((), (ZHANG_FEI,), (ZHANG_FEI, GUAN_YU))


def make_slots(seed, run, cases):
    for slot, (title, chapter, part, section) in enumerate(cases):
        main = bytearray((seed / "MSAVE0.R3S").read_bytes())
        event = bytearray((seed / "ESAVE0.R3S").read_bytes())
        assert len(main) == 8789 and len(event) == 1369
        assert struct.unpack_from("<4H", event) == (0, 0, 4, 2)
        # Slot label and the independent chapter byte used in the battle objective.
        label = title.encode("big5")
        assert len(label) < 30
        main[5:35] = label.ljust(30, b"\0")
        main[53] = chapter
        struct.pack_into("<4H", event, 0, chapter, part, section, 0)
        if (chapter, part, section) == (2, 2, 2):
            # Resume the fifth interaction of the group at record six, entering
            # the cottage. MAIN advances to section three after staging the actors.
            struct.pack_into("<H", event, 6, 6)
            struct.pack_into("<HBB6H", event, 0x184, 5, 2, 1, 21, 6, 0, 0xBA, 0x30C, 1)
        if (chapter, part, section) == (4, 2, 5):
            # MAIN:94E8 tests bit 7 first. Leave the final script to choose END.
            for flag in PRESENT[slot]:
                event[0x395 + flag // 8] |= 0x80 >> (flag % 8)
        (run / f"MSAVE{slot}.R3S").write_bytes(main)
        (run / f"ESAVE{slot}.R3S").write_bytes(event)


def advance(start, stop):
    return [(t, 300, 312) for t in range(start, stop, 500)]


def stories():
    # Zhang Fei, then Cao Cao's messenger.
    xuzhou = advance(9400, 15600) + [(17500, 339, 307)] + advance(20000, 23000)
    xuzhou += [(24200, 177, 288)] + advance(27200, 31800)

    # Talk to the boy and Guan Yu. Wait for Zhuge Liang and answer five prompts.
    cottage = [(10300, 210, 277)] + advance(13000, 15000)
    cottage += [(16800, 178, 306)] + advance(18800, 22000)
    cottage += [(25100, 210, 277)] + advance(26900, 41000)
    cottage += [(43900, 177, 287)] + advance(46000, 56000)
    for t, y in zip(range(59000, 119000, 12000), (220, 170, 195, 170, 243), strict=True):
        cottage += [(t, 260, y)] + advance(t + 1300, t + 11200)

    # Consult Zhuge Liang, admit Lu Su and follow the advice four times.
    jingzhou = advance(9400, 16700) + [(18000, 353, 171)] + advance(20000, 23000)
    jingzhou += [(25500, 223, 273)] + advance(28000, 37500)
    jingzhou += [(39600, 195, 280)] + advance(42300, 44000)
    for t in (46000, 51700, 57400, 63100):
        jingzhou += [(t, 260, 225)] + advance(t + 1300, t + 5000)
    jingzhou += advance(69100, 84000)
    return xuzhou, cottage, jingzhou, advance(9400, 49000)


def deployment():
    return [
        (6700, 300, 312), (7400, 300, 312), (8200, 241, 231),
        (10300, 279, 345), (12400, 240, 232), (15100, 279, 345), (17000, 240, 232),
    ]


def julu_start():
    return deployment() + advance(22900, 27600) + [(30900, 342, 295)]


JULU_MOVE = [(35000, 545, 88), (37500, 470, 122), (42400, 190, 182)]


def third_turn():
    # Wait twice, acknowledge the reinforcements and move beside the infantry.
    orders = JULU_MOVE + [
        (48000, 245, 260), (51000, 220, 232),
        (119500, 470, 122), (124000, 255, 244), (129000, 200, 323), (132000, 220, 232),
    ]
    orders += [(192000 + i * 900, 300, 312) for i in range(16)]
    return orders + [(224000, 545, 88), (226000, 470, 122), (229000, 318, 279)]


def battles():
    deploy = deployment()
    julu = julu_start()
    # End two turns via the menu. Let both AI phases run before reinforcements.
    for t in (35000, 104000):
        julu += [(t, 42, 54), (t + 1300, 86, 111), (t + 2600, 221, 230)]
    julu += advance(164000, 176000)
    return (
        julu,
        deploy + advance(22900, 38100),
        deploy + advance(30000, 32000),
        deploy + advance(30000, 33000),
    )


def endings():
    # Decline the final save. Click the logo after the cast roll.
    return [advance(13500, 29500) + [(30500, 293, 231), (560000, 310, 215)]] * 3


# Reviewed BGRA frames, in slot order. Timings are relative to program launch.
STORY_FRAMES = (
    {
        20700: "5be5dfc93cd5ae5386be0772633a6fb1be963ada68fb74233f25fa891f6a38df",
        26800: "1234898f04d5d4e7c02a9fe09fab8f3aed6dc47370f23f975146940ccd2f7fe3",
    },
    {
        11700: "41ca7d9027728a1bc1818f5fe3c747007f29834824e2f3c795b210c7892345c1",
        60200: "96a80ad4fae67e2cb143d228304cd51d38da40ba5f0f968bad55b5783cac4c1f",
        85200: "6d835c0dc4348294e3f9fcf000c100e5753fd164da3780bb4b08e63fd0ac3b3e",
        122000: "6268c1f7aa51af175229496f476108bd27d9dcc0a0f9719fe6ea6967b4d03d92",
    },
    {
        22500: "d341a4179352993f7250806b90e91e6f88cf60544df006e8f7b427f9c6e6adf4",
        45000: "3e0259fa871940fb2589ff817047e8723c939f8f8711b4ead498f2c631d87305",
        69200: "03b3ebe43bbcf6774f547e1eb5585600a44d4b0ad51d55692c41a5cb8cd794fd",
        80500: "d07acf828aaa7555a1a8066f4504df9a8ed115e8f5096d8fb222be8dfd215a9b",
    },
    {
        11600: "f7b50d6c8b4cca471b4359a049d944a51e8dce8c8b71d28ce654c7044c2d4afd",
        26100: "61ebd8f7607acb2cec193b7bb9bf16306e3ea0d05ddfa4f586526fa362869b58",
        40200: "0d13687ca4139961fde5214d8483dd56417008f846d5284b16cfc5c7b7b2ae2b",
    },
)

BATTLE_FRAMES = (
    {
        28400: "1b0be6150a52c95e56506d9cc3608f50e8a21f2635e7f74934b46ddd5b083ac6",
        43000: "59735f7398e71aa8e62ac3791533419c0b9644c8f5b46bf3285a9ef9d887c787",
        168000: "1c728a1c74f78da2722b27329ffe440ec202322a0b0debc4b39fa27e0cd991dc",
        171000: "cd0ac0dfcde845f3c71c68d4f9131e6311643d5272087fa1a99fa06a6087e41f",
        181000: "4017dc00570219f25431093d8929848d44a6bd8c11c12eb5a68b4a7ae685d513",
    },
    {
        22600: "8525490f0b7868acc845fe6e729c2df19c892d1ce71522f4e76bdf538c6a029a",
        28000: "a5eec61e7f29481ce61b5c35cd0d53f9119b16c924a9b8b1d5bb0ceb7a771839",
        34500: "0034bae7da999d9d39f2666278c2a48d325cd6bebecfb6afcbaba9abdbae30e4",
        39900: "49b7af10150ad1c75102a543bf0e4020b2ca0d387fa59aab342dcd86c9b8febd",
    },
    {
        28000: "4fb462676c0611bd1eeeb79f5748b1d0d0b6c43f210e55820fa909e30b0158ee",
        33000: "73e7d12d476e155ddbdd4cd8e184d4a30b0a0367da14465b82ec81020e5bbc76",
    },
    {
        28000: "179a761138e1d6463a295aae6e3e24c5442d0297d3dd30cbe312b80caad302a8",
        34800: "c8cfafc2c0b102a1988004b0d0629f49567faed77d5e17f056cd3cb8420381ba",
    },
)

CREDITS = {
    40800: "6b489d20c1815a74d6047becc86d01cdef0111e4b57a48fe7833610ef60a6222",
    319000: "7374c93c4fb31db16f199966262ffe64a096ad4321e9f293619a9217932866cc",
    544000: "ffa141619cd098ec1212867d53f0987f3ca6c04f93eb1d485a1da14e3687a690",
}
ENDING_FRAMES = (
    {
        **CREDITS,
        25400: "29500080ca03f07d5244c2c9f96182506260a611c6682c52f1166d54aa1f8006",
        277000: "ba0b9e063f9355ac2501aeddadf116afafeb80627e4f03ae0e8c90e5016df557",
    },
    {
        **CREDITS,
        25400: "ef904f6dfdca5a1ea6148441d786610be186898ab2bccb042475209b072e7051",
        277000: "ba0b9e063f9355ac2501aeddadf116afafeb80627e4f03ae0e8c90e5016df557",
    },
    {
        **CREDITS,
        25400: "e0c8283e1e9f3e1478c238becaa4ce7e8d54a929188fb9d1036be9af240f6bb5",
        277000: "4b4fe0842acde5f5ca7022199b53a8ad9273871646ca2182660b60bdccdb53e9",
    },
)


def check(exe, game, work, seed, compare_flags):
    for cases, actions, expected in (
        (STORY, stories(), STORY_FRAMES),
        (BATTLES, battles(), BATTLE_FRAMES),
        (ENDINGS, endings(), ENDING_FRAMES),
    ):
        run = smoke.prepare(game, work)
        make_slots(seed, run, cases)
        final = cases is ENDINGS
        if final:
            compare_flags(game, run)
        for slot, (case, clicks, frames) in enumerate(zip(cases, actions, expected, strict=True)):
            title, chapter, _, _ = case
            load = [(1300, 300, 211), (2300, 301, 176 + slot * 24), (3200, 348, 232)]
            trace = smoke.play(
                exe, run, load + clicks, frames,
                "01235623" if final else "01235",
                until=565000 if final else None,
            )
            assert f"rb ESAVE{slot}.R3S" in trace and "wb+" not in trace
            assert f"rb SNR{chapter}D.R3" in trace
            if final:
                assert "exit 5 4c01" in trace and "exit 6 4c00" in trace
                assert "rb EDMUSIC.R3" in trace and "rb END1GRP.R3" in trace
                assert "exit 0 " in trace
            # Preserve each slot's inputs, trace and frames beside the playable set.
            evidence = run / f"slot-{slot + 1}"
            evidence.mkdir()
            for name in ("replay.txt", "trace.txt", *(f"frame{t}.raw" for t in frames)):
                (run / name).rename(evidence / name)
            print(f"Verified {title} in slot {slot + 1}", flush=True)


def julu_orders(exe, game, work, seed):
    def play(orders, frames):
        run = smoke.prepare(game, work)
        make_slots(seed, run, BATTLES[:1])
        files = (run / "MSAVE0.R3S", run / "ESAVE0.R3S")
        before = [path.read_bytes() for path in files]
        trace = smoke.play(exe, run, LOAD_FIRST + julu_start() + orders, frames)
        assert "rb ESAVE0.R3S" in trace and "rb SNR1D.R3" in trace
        assert [path.read_bytes() for path in files] == before

    # Restart the battle, review its objectives or open display options.
    for y, prompt, outcome in (
        (135, "3630e065eb7b4540fbab11dbfd2619e8500f211b9c404380a1867fdc44b77c0c",
         "9dc2b9811000b7e55a24153fa902159166efa87160932fc959654a2dc4e53e7d"),
        (159, "170982eab23bb64be97739469d6fc8f5530d472b81118a01056a9bdc885a4db6",
         "2e67e2d178b2fea4a68050268065583b271a5f7708031cf07084f3fc283d7a56"),
        (234, "eebe20bee8a077b88c957ef1f2c4f61d0187e84fc41f10e4fc269fd5cd404785",
         "d7db97c50116f2ad9831146f8a6555d5c96c1df1d4634f55d0b5efdcfc919a08"),
    ):
        orders = [(35000, 42, 54), (37200, 86, y), (39800, 250, 268)]
        orders += [(42700 + 1750 * i, 300, 310) for i in range(17)]
        play(orders, {41500: prompt, 72800: outcome})

    # Vary the display settings before ending orders. Leave the troops in
    # place and follow the computer attacks and reinforcement messages.
    turns = []
    for start in (42300, 118000, 208000, 308000, 408000):
        turns += [(start, 42, 54), (start + 1900, 86, 107), (start + 3700, 220, 232)]
        turns += [(start + 7500 + i * 2300, 300, 310) for i in range(28)]
    for y, row, frames in [
        (182, 206, {
            59000: "06252c1fc583d869d65a70362640530098d0fb00dd00db6730b346108bd42709",
            203000: "643b775016b9d8bd2c820472f979c0e9a638f38b6a2c471e1a94cd0c1f0de399",
            491000: "18b3dfa007981d024825ffe8ac2b1aa493c25662fc8e6f6a134993825d92d3a4",
        }),
        (207, 158, {
            59000: "c2d3d8a92c44c0546a7f7903d3cc6d90782d3e2fb6f0f48e16b9ab62f940af52",
            203000: "87af5ed84a5d753c802912ae2796ccce1af01e3ac775ad86a0ed0e40fcb43a61",
            491000: "cdcb06f6f08e1e1e3af6a515fdcfd7857dbc55ffc7ba42fd6b0f527af1e2db14",
        }),
        (232, 255, {
            59000: "c2d3d8a92c44c0546a7f7903d3cc6d90782d3e2fb6f0f48e16b9ab62f940af52",
            203000: "8d8857b0bef78abc227e3c457325149e8b81b7f93dc2b271957c2d874414dafc",
            491000: "57ab18738361682f3715a3feb6613af86da0fe905fd9571b3ee10091491644c7",
        }),
        (257, 279, {
            59000: "e6724ac5fc2aa1bef8258fc99075892ea952b7a06c1285bf45f35f432612dbc8",
            203000: "17c2c66d21d767bbbaaa9531f1ae9898410d75f85badea7a5f35428ff302fb91",
            491000: "57ab18738361682f3715a3feb6613af86da0fe905fd9571b3ee10091491644c7",
        }),
    ]:
        later = []
        if y == 207:
            # Continue giving end-turn orders after the reinforcements.
            for start in range(508000, 1100000, 100000):
                later += [(start, 42, 54), (start + 1900, 86, 107), (start + 3700, 220, 232)]
                later += [(start + 7500 + i * 2300, 300, 310) for i in range(28)]
            frames.update({
                603000: "e012c5f8cd4db1cf877a6506c9fefde48a259342903323fea3cf02aa392993b3",
                803000: "010a859204c9f74119cd4e87f12ecc74da11366938f3c8064880e877d03fb16c",
                1103000: "010a859204c9f74119cd4e87f12ecc74da11366938f3c8064880e877d03fb16c",
            })
        play([(35000, 42, 54), (37200, 86, y), (39800, 135, row)] + turns + later, frames)

    # After moving, check the distinct messages for an out-of-range
    # attack, no available tactics and an empty inventory. Then wait.
    for y, digest in (
        (180, "c7a9a1c43e1be3a204b5afd04dcfebd02a05e7702cde6f8f183f59cf59bb1fc9"),
        (212, "bd4a72929e0bef922da1c11838f065bdfcd9e3312fd2aad83caebb3a6e4f8e36"),
        (237, "a0ec6459206912c0fea0ab07111868ebdf6f7920e64b71e62ff0a4579ee6e9e1"),
    ):
        orders = JULU_MOVE + [(48000, 245, y), (51000, 245, 256), (53000, 220, 203)]
        play(orders, {
            49500: digest,
            53800: "9648352232d988445a141fa870d9b5a3f6170910f42fbf0252c551a93580e248",
        })

    orders = third_turn() + [(234000, 255, 281), (236000, 351, 278)]
    frames = {
        47500: "744935554aca4bc0274eecac2ea49208a09ddf1235ab076c1e7823c80f9a5188",
        223000: "59ba6abbb5fabf3332048ba89afa4f5a7af1c22ee9bee8e4cad25405c2ccb1cd",
        242000: "b0b6d589c2fc8ff000451f666cad90fa17fee9c11d52187c56af722b98b81e68",
        250000: "954c482fbf21c83ec2221412d1829ee25f080c605786f3bbceb1d4e333da69e2",
    }
    play(orders, frames)


def inspect_enemy(exe, game, work, seed):
    # Resume each deployment from slot one. Close the objectives, pass
    # the turn and select the first enemy from the opposing roster.
    frames = {
        1: {
            54500: "c78ca76b9f8658b3eb0572d005772ec48dfd7c2885f8d6b61833368fcf5ad496",
            104000: "38ef0592e7a7727eacc85e601cff07ad5a594d0de9b9e56668773c0dc5f7910c",
            110000: "0c5f1c696c23c957f3d971b7597cc07c47f6d45e535022285b18d821a090d904",
            116000: "456b8260582289bdcc8f52387622f5c51001f9f904c1164e08386c4201cbf946",
        },
        2: {
            54500: "891c69199c75dba352f490ad1edb4f23b53e2f8fc989010f46493b64b6f2207e",
            104000: "cb37717f86828361aee44dbddd9e19e39376d5124aa1c240a07a6fe0f11e5158",
            110000: "ac2d2af3025103c15e30886b477fae1c87441de8c06498fd2f850e2475fb34e5",
            116000: "0890e0c42af935a059c51dad5d0aa4fedbd56987bb74988a1a72799a7f32c631",
        },
        3: {
            54500: "e07c47d531f73d0a767d3268bb1649bec324ecf0054f53ac00fb06d20917910a",
            104000: "62718bcf48f22ab0f5206870747dee428c8c9cfa08aee141a7b0612a0b0420d8",
            110000: "d3f9b51a9b694bfbfc90690aa5bdc78bb64a88882282b59241f9ebce8f5a7d82",
            116000: "65b013256337faa061679b82b3b8acd6a421c89011e8afe0aff225614e464fc4",
        },
    }
    orders = [(43000, 342, 295), (48000, 42, 54), (49700, 86, 111), (51400, 221, 230)]
    orders += [(87000 + i * 900, 300, 312) for i in range(16)]
    orders += [(105000, 567, 88), (107000, 470, 122), (112000, 360, 100)]
    starts = battles()
    for index, expected in frames.items():
        run = smoke.prepare(game, work)
        case = BATTLES[index]
        make_slots(seed, run, [case])
        paths = (run / "MSAVE0.R3S", run / "ESAVE0.R3S")
        before = [path.read_bytes() for path in paths]
        trace = smoke.play(exe, run, LOAD_FIRST + starts[index] + orders, expected)
        assert "rb ESAVE0.R3S" in trace and f"rb SNR{case[1]}D.R3" in trace
        assert [path.read_bytes() for path in paths] == before


def extra_sections(exe, game, work, seed):
    # Round out the deployment pool and start additional chapter parts
    # from the same Chenliu roster. Always use the first load-menu row.
    for chapter, part, section, digest in (
        (1, 0, 15, "7af3eeeb974d9d1dfa60fa17c92c703b5935cc3877d44fad79ce110bcc3fb4e7"),
        (3, 3, 4, "573c149c6fd82a5a160e15c88e37dcb842193cc1a2324aed5db2f5d8a4513e78"),
        (3, 3, 6, "c91a410ec2338673bd259a68c245de0dbd3830def948f113a37b9e4bfc21f666"),
        (3, 3, 10, "8be77c33474ba7d83969f889e0925aa2a53728b20afa624a3fade5e0f9bec39e"),
        (1, 0, 0, "295b87362baa5930c536bad8f6ed3560100a9fc92b4dd7ae59bafa1c2071b81b"),
        (1, 1, 0, "fb26bc67402f237b46ef259677fdbdbe946b030940fb4214c55f1198f7663a77"),
        (1, 3, 0, "7d60c399fbfc2e7726160a2eae5fd5302c0dba808c8fc6ef188a467f476f612b"),
        (3, 3, 0, "6839fa157859aa9a1edf5756c4e29033e21c6ab320405c79376d49f69aefe4c6"),
        (4, 1, 0, "13c5b8a8207e198d47ec1ef657f95297d265281ada85cded477cbdca16fc5a05"),
    ):
        run = smoke.prepare(game, work)
        make_slots(seed, run, [("test", chapter, part, section)])
        clicks = battles()[0] if section else advance(9400, 44000)
        trace = smoke.play(exe, run, LOAD_FIRST + clicks, {177000 if section else 45000: digest})
        assert "rb ESAVE0.R3S" in trace and f"rb SNR{chapter}D.R3" in trace
        assert "wb+" not in trace
