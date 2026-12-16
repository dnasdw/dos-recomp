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


def battles():
    deploy = [
        (6700, 300, 312), (7400, 300, 312), (8200, 241, 231),
        (10300, 279, 345), (12400, 240, 232), (15100, 279, 345), (17000, 240, 232),
    ]
    julu = deploy + advance(22900, 27600) + [(30900, 342, 295)]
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
