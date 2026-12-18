"""Check the opening loop, alternate ending and saved inventories through normal menus."""

from . import scenes, smoke

# First item in each 18-byte officer record in MSAVE. Level precedes it by two bytes.
LIU_BEI = 0x69F
GUAN_YU = LIU_BEI + 18
BLADE = 12
BEANS = 30


def play(exe, run, name, clicks, frames, until, *, loads="01235", save=False):
    """Keep the evidence and empty the slots before the next cold start."""
    slot = (run / "MSAVE0.R3S", run / "ESAVE0.R3S")
    loading = slot[0].exists()
    if loading:
        original = [p.read_bytes() for p in slot]
        clicks = scenes.LOAD_FIRST + clicks
    trace = smoke.play(exe, run, clicks, frames, loads, until)
    if loading:
        assert "rb ESAVE0.R3S" in trace and [p.read_bytes() for p in slot] == original
    if save:
        assert "wb+ MSAVE1.R3S" in trace and "wb+ ESAVE1.R3S" in trace
        assert (run / "MSAVE1.R3S").stat().st_size == 8789
        assert (run / "ESAVE1.R3S").read_bytes() == original[1]
    else:
        assert "wb+" not in trace
    evidence = run / name
    evidence.mkdir()
    files = [*run.glob("*.R3S"), *run.glob("frame*.raw"), run / "replay.txt", run / "trace.txt"]
    for path in files:
        path.rename(evidence / path.name)
    return trace


def chenliu(seed, run, count=0):
    main = bytearray((seed / "MSAVE0.R3S").read_bytes())
    assert main[LIU_BEI:LIU_BEI + 8] == b"\xff" * 8 and main[GUAN_YU] == BLADE
    main[LIU_BEI:LIU_BEI + count] = bytes([BEANS]) * count
    (run / "MSAVE0.R3S").write_bytes(main)
    (run / "ESAVE0.R3S").write_bytes((seed / "ESAVE0.R3S").read_bytes())
    return bytes(main[LIU_BEI:LIU_BEI + 8])


def cinema(exe, game, work, seed):
    run = smoke.prepare(game, work)
    # Let OPEN repeat before interrupting it. Check the second sunset and menu.
    clicks = [(1300, 310, 257), (465000, 200, 220), (477000, 200, 220)]
    frames = {
        160000: "bbb6321f59e7128596ddf48763fc6eae97e58df9261e6bf4377ec510c384229a",
        460000: "7317d0c2660915d3650b12d93aba1d0ec1b18d8d4b5b4443104bc05e0d77423f",
        471000: "703a75ec51de7a1ca235ff959c55ccceef3b72d314f7f1b08b11e81b3d4fb528",
        482000: "9067ab0443e6913bae007b03abaad2fe95218f55b78184104934de29a8171f79",
    }
    trace = play(exe, run, "opening", clicks, frames, 484000, loads="0123545")
    assert trace.count("rb OPGRP.R3") == 2 and "exit 4 4c00" in trace

    # The last event in section 3/4/7 passes 3 to the shell. Decline both saves.
    scenes.make_slots(seed, run, [("test", 3, 4, 7)])
    clicks = scenes.advance(8900, 42700) + [(45400, 295, 231)]
    clicks += scenes.advance(47000, 82400) + [(86200, 295, 231), (646000, 310, 215)]
    frames = {
        44000: "8d1b95da01f2161d6dfca2af3289934d6d37f6397ec6c51ff7ebfb4adc727891",
        85100: "29dad025e851bc86adbefc7c9a761b013f3e625a02164cd03c458c4b0cbb3d88",
        121000: "a1485fc85e1142b63f0bc0f6a7a1484211aa21d578879784dfa29a3279a00e4c",
        288000: "8a2d735548d58c8dbe24f32614afd9b709062379105faaf618089dbd5a92d3e7",
        561000: "ffa141619cd098ec1212867d53f0987f3ca6c04f93eb1d485a1da14e3687a690",
        630000: "ffa141619cd098ec1212867d53f0987f3ca6c04f93eb1d485a1da14e3687a690",
    }
    trace = play(exe, run, "ending", clicks, frames, 650000, loads="01235623")
    assert "exit 5 4c01" in trace and "rb EDMUSIC.R3" in trace
    assert trace.index("rb END2GRP.R3") < trace.index("rb END1GRP.R3")
    assert "exit 6 4c00" in trace and "exit 0 4c65" in trace
    print("Verified the opening loop, return to MAIN and chapter three ending")


def save_second(start, panels=4):
    # Back out with the right mouse button, then use the scroll to save to slot two.
    close = [(start + i * 1000 - 50, 281, 211, 2) for i in range(panels)]
    t = start + panels * 1000 + 1400
    return close + [(t, 606, 352), (t + 1000, 335, 188),
                    (t + 2000, 215, 199), (t + 3000, 304, 231)]


def inventory(exe, game, work, seed):
    run = smoke.prepare(game, work)
    # Take Guan Yu's blade, then click the receiving cell to give it back
    # or the original cell to keep it. Close the panels and save to slot two.
    take = [(10700, 605, 304), (12900, 466, 256), (15400, 463, 232)]
    results = {}
    for count, give_back, digest in (
        (0, True, "a5202bef458db851e60e28948f73e93b2780564bd5fbf1629462ee20902fab12"),
        (0, False, "381d5ab0d170776f5b8237959aacc1797d7bba011ceb1aa749f8781e852da38f"),
        (7, False, "04e8eb4d9fd15e89856c12ac64cef2136d4929842b1a095025e729efd0e7aa32"),
        (8, False, "6da4ed5a9dc9229cd5c96e576730916347452c58bb6667e5d7080d4b7427ffe3"),
    ):
        before = chenliu(seed, run, count)
        name = "return" if give_back else f"take-{count}"
        second = (17400, 212, 229) if give_back else (17400, 463, 232)
        clicks = take + [second] + save_second(19400)
        play(exe, run, name, clicks, {18750: digest}, 29600, save=True)
        main = (run / name / "MSAVE1.R3S").read_bytes()
        if give_back:
            control = main
            assert control[LIU_BEI:LIU_BEI + 8] == before and control[GUAN_YU] == BLADE
            continue
        expected = bytearray(control)
        expected[LIU_BEI:LIU_BEI + 8] = before
        if count < 8:
            expected[LIU_BEI + count] = BLADE
            expected[GUAN_YU] = 0xFF
        assert main == expected, name
        results[count] = before, main[LIU_BEI:LIU_BEI + 8]
    return results


def menus(exe, game, work, seed):
    run = smoke.prepare(game, work)
    for index, digest in enumerate((
        "ad2ab01d39a7a220d64870a51c309514e189818272c4858fbc971e170e5ecf09",
        "ed18eb24cc86da28e3f6b16e07e16f8b57d049789a506a39caf4b7b888634151",
        "e9a448cacf9fb411f4bfb8c796568d2ca2859afbc14fb48ddaa970f51b573ea6",
    )):
        clicks = [(1300, 320, 234), (2700, 333, 223 + 24 * index), (4200, 334, 205),
                  (5700, 340, 232), (7200, 320, 260)]
        play(exe, run, f"setting-{index}", clicks, {3820: digest}, 9500)

    # Residents, information panels and the three middle entries on the scroll.
    for x, y, digest in (
        (177, 283, "41c095a4bead2a63d26827bfee6ca58f59a1155f748c6b63d90ce5d519d17819"),
        (273, 221, "8a060923c8212d002e34e3e3424eee457db4b2717549cf4e261f1bb1083e546c"),
        (560, 304, "daf7f65375097d99c9eee4e697ebc7019776aa450fbeed0935b77349ae75d3fc"),
        (560, 352, "6dd24966f18639c0743e3e65fa334387c1279c2f4008f13b1fb4825eef5f8dd0"),
        (580, 103, "ea200d705849a702382b01f98987d549d1e0961794ef7213adcf03a43e345df2"),
    ):
        chenliu(seed, run)
        clicks = [(10700, x, y)] + scenes.advance(12900, 23100)
        play(exe, run, f"hall-{x}-{y}", clicks, {14900: digest}, 23600)
    for y, digest in (
        (117, "54e39272f802d585044de5ecd040f8d366d8723b936e82d5e28278693a880755"),
        (141, "609324c308abf3b3d986dd08d6dce6c5c10c3d0ccf3a7d5ced149719bd8174cc"),
        (165, "def607026bc723a40b865f711871541a5c683fbb28ee48795b214a8ea3df8aaf"),
    ):
        chenliu(seed, run)
        clicks = [(10700, 605, 352), (13000, 333, y), (15500, 241, 232),
                  (18100, 290, 231), (21100, 345, 205)]
        play(exe, run, f"scroll-{y}", clicks, {22400: digest}, 23600)

    # Inspect officers and change the selected officer on the exchange screen.
    for name, row, choices, digest in (
        ("blade", 256, [(463, 232), (313, 231)],
         "245aac48531fe147fa3b0e25c8e0e6ca74eb93eb859a5d0f8c21967cdb462668"),
        ("liu", 232, [(463, 232), (463, 232)],
         "9e675db8c407c2e6f011265f1e777e5faaa8d213062c373744c00dcd6ee58f32"),
        ("guan", 232, [(462, 256)],
         "bd7beca34008ebdd2f0c750fd60c17330ea471d7411538997149b1530cf6a083"),
        ("spear", 232, [(461, 281), (313, 231)],
         "48f92c96a0b2d769841e68ab9bd22abcac33242259af1b29fab519a28382b637"),
        ("switch", 256, [(350, 201), (461, 281), (463, 232)],
         "d189d1d9a9e6c9a11d81b2c49d0f4dc148cf385f67cd7bc77a14cdb16f362d7c"),
    ):
        chenliu(seed, run)
        clicks = [(10700, 605, 304), (12900, 466, row)]
        clicks.extend((15400 + i * 2000, x, y) for i, (x, y) in enumerate(choices))
        end = 15400 + 2000 * len(choices)
        frames = {end - 650: digest}
        if name == "spear":
            clicks.append((end, 391, 256))  # Dismiss the item description.
            end += 2000
        play(exe, run, name, clicks + save_second(end), frames, end + 10200, save=True)
        result = (run / name / "MSAVE1.R3S").read_bytes()
        owners = (result[LIU_BEI], result[GUAN_YU])
        assert owners == ((BLADE, 0xFF) if name == "blade" else (0xFF, BLADE)), name
    print("Verified settings, Chenliu residents, scroll and officers")


def sections(exe, game, work, seed):
    run = smoke.prepare(game, work)
    # Chapter, part and section in SNRnD. Hulao Pass starts with deployment.
    for chapter, part, section, digest in (
        (0, 0, 7, "8542d6996724f2abbc5659317db8ea9ad2a98123d1380e488a88b50e3bcb1f40"),
        (1, 0, 12, "eea38aa8e1f4dce0a91ae24df3cc628162f271990080dcd35320c13a7df93653"),
        (1, 0, 7, "2e69c0fdd5399a432e803c18b7dfe4d69765ada1e7402ead7eab5a2abfc1a9e4"),
        (1, 1, 8, "6b6e9d56784353876934d796b1c050a2e5b834d2cc75b6556933224db4fd7ad9"),
        (1, 2, 1, "a7b95e4ba809f9b3698592c76270c6ab36a0ca828d45aad79f19a61c2c29288f"),
        (1, 2, 13, "186cfb433ec856f50a0e4690b6c647d785ef6c8acfbe037d9ae79768c1dc0e08"),
        (1, 2, 7, "a2e03d52c5c0aeffaeb621b1161f216282e08161b59e9f976059780b1a5c4114"),
        (3, 0, 11, "add667e3769b76550b0076a08ad77febdc3c8f1bbf8e2698c6623df51eb52982"),
        (3, 2, 1, "800ad25b24cc4ef1a4c6a11298511e7eff338a665b3bb3a8c19540c5987ac4a8"),
        (3, 3, 11, "aaa2dc5d2e957d91f9b1620e3ed46369ba3dce1357c6aa205d0242b2be0f1ce6"),
        (3, 4, 8, "742cccb3a98416df62d0e1595b7a29b91cb842ef92c6ff42c98e7002dcccab30"),
        (4, 1, 3, "279ac8118647d7173e32b3aa97e173e1d1bafea9f6b93e218cd2b6a2de98a73b"),
    ):
        scenes.make_slots(seed, run, [("test", chapter, part, section)])
        if chapter == 0:
            clicks = scenes.deployment() + scenes.advance(22000, 41900)
        else:
            clicks = scenes.advance(7300, 42000)
        name = f"section-{chapter}-{part}-{section}"
        frames = {42400: digest}
        if chapter == 0:
            clicks += [(45100, 342, 294), (48000, 42, 54), (49300, 86, 111),
                       (50600, 221, 230), (94000, 300, 312)]
            frames[98000] = "c0eadfb0c1a0df44c3e87248102f0c8027ae3ed58b278db01474ca954dd36473"
        trace = play(exe, run, name, clicks, frames, max(frames) + 1000)
        assert f"rb SNR{chapter}D.R3" in trace and f"rb SNR{chapter}M.R3" in trace
    print("Verified additional story sections and battle objectives")


def prepare_julu(seed, run, level, items=()):
    scenes.make_slots(seed, run, [("test", 1, 0, 13)])
    path = run / "MSAVE0.R3S"
    main = bytearray(path.read_bytes())
    assert main[LIU_BEI:LIU_BEI + 8] == b"\xff" * 8 and len(items) <= 8
    main[LIU_BEI - 2] = level
    main[LIU_BEI:LIU_BEI + len(items)] = bytes(items)
    path.write_bytes(main)


def julu(exe, game, work, seed):
    run = smoke.prepare(game, work)
    move = scenes.julu_start() + scenes.JULU_MOVE

    # At level 35 Liu Bei can inspect the tactics list and its descriptions.
    prepare_julu(seed, run, 35)
    clicks = move + [(48000, 245, 212), (51400, 260, 202), (53800, 256, 219), (56200, 190, 182)]
    frames = {
        50900: "02b3cb77c7aff1104ec52361366a782e2824cf342a37478689f1314f11042dd3",
        53400: "67aa72a6d46dd4eb0b8b6d0267de7e825a20d693e68d3293038ba70198844726",
        60700: "d1a1eddf3d1964cafaa1de3fc64293cb7d49436a515a7c4c3ceeb6728f31e2d3",
    }
    play(exe, run, "tactics", clicks, frames, 62000)

    prepare_julu(seed, run, 5, [BEANS])
    clicks = move + [(48000, 245, 237), (51950, 257, 200, 2)]
    frames = {56100: "877c36e35bc0c89795e05accd3d5deebec8e45b5c314877b343081280923049c"}
    play(exe, run, "cancel-item", clicks, frames, 56600)

    # First item in the list. Exercise class changes, consumables, manuals,
    # a bomb and a report, plus the give, discard and inspect commands.
    for item, y, digest in (
        (16, 206, "9e6de2514d240cea09d403e8f680bcac853651ed5b91893a6dba72d2c6b5105f"),
        (19, 206, "9406adfc7a4c34c9d0a1ffe7447ebc45db706f925fc412aada4cf1a4a6ede0b3"),
        (20, 206, "c6c44a74d232364b5793ec4dc88056980b24d17dcadfddbf90d16f2fcc532142"),
        (33, 206, "3ad4140bfb0b14081d91fb2cbba2a132d9767b21ade1a03965111bbac9596ba7"),
        (35, 206, "20c48a97293ae8d1447e4b49b511020e769fef3fa7dd106a91d22b157a27836d"),
        (42, 206, "bc2b96d42424c73bc2ed976d5d481f94e4755fedfb84070f5598cb07e7367df9"),
        (56, 206, "1b79748c9b0206f7bbcc9fb7b022e880fe9a5521fb6112c161f6a86331b7a0bd"),
        (30, 222, "31d8c94ab6890bbd4eb9030c1f5c41bdb86737548db44f5c1ac1d34c5a13df8c"),
        (30, 270, "2defba3287c3eae36c50f7e5c66dd3633aef75f3e3015f8e50a16812463ac5cf"),
    ):
        prepare_julu(seed, run, 5, [item])
        clicks = move + [(48000, 245, 237), (52000, 290, y), (54600, 280, 224)]
        play(exe, run, f"item-{item}-{y}", clicks, {62100: digest}, 62600)

    use = move + [(48000, 245, 237), (52000, 290, 206), (54600, 280, 224)]
    for item, digest in (
        (27, "f910d4d319d9606f219087e7f32bd3907ec4e4f0c7251feddea648e0ae3a59b9"),
        (30, "ce47fcc04d2dd01228e556e10c075fcd092c245bb8fcdb58e955a3de8bb85ae4"),
        (43, "b5241b5bdaa41cebd2744f8b73827a35ca6812dd07a707dd993cf00ece30a2d5"),
        (49, "90b96f5868ebe0676f49e509d255fb91164876a334ec807cd195a0bc73a77151"),
        (52, "eda03d5b21c673d1416d8793928f5105f9b7d3ea512eee1f49b4130c52fcaa8d"),
        (55, "44f12cbdf6ecbb64b8b05917cb854a5da92d8ec2974efb1870fc935949098d2c"),
    ):
        prepare_julu(seed, run, 5, [item])
        clicks = use + [(57200, 191, 182), (59800, 221, 231)]
        play(exe, run, f"use-{item}", clicks, {61300: digest}, 69000)

    # Use the reinforcement manual and reach the end-of-orders prompt.
    prepare_julu(seed, run, 5, [46])
    frames = {
        58700: "b41b170b5703bc6acaf5788db9a1c2f52cbce4c5ac99235674e16bb0146533fb",
        68500: "57c25d720fec0b334cb85df782e47e1dab08e45e6a1185c39ab0212739718570",
    }
    play(exe, run, "reinforce", use + [(57200, 221, 231)], frames, 69000)

    # Discard the beans, confirm, and let the enemy phase run.
    prepare_julu(seed, run, 5, [BEANS])
    clicks = move + [(48000, 245, 237), (52000, 290, 254), (54600, 280, 224), (57200, 221, 231)]
    frames = {
        58700: "123ec70df900b9b41362282d67415ad4dd529cb14b602f7aea7d7af1c8629e36",
        88900: "8dd248959e89274f8db1f83fb74814b8537194641eb715713420b01835374622",
    }
    play(exe, run, "discard", clicks, frames, 89900)
    print("Verified Julu tactics, battle items, confirmation and enemy orders")


def trade(exe, game, work, seed):
    run = smoke.prepare(game, work)
    yes, no = (389, 151), (438, 150)
    liu, guan = (455, 155), (452, 175)
    buy = [(257, 187), (452, 159), yes]
    sell = [(257, 210), guan, (455, 159)]
    # The first manual costs 50. Test one gold short, exact payment,
    # last free slot, refusal, and choosing a second recipient.
    for name, gold, count, choices, balance, changes in (
        ("short", 49, 0, buy + [(320, 312)], 49, {}),
        ("exact", 50, 0, buy + [liu, yes, no], 0, {LIU_BEI: 40}),
        ("last", 50, 7, buy + [liu, yes, no], 0, {LIU_BEI + 7: 40}),
        ("full", 50, 8, buy + [liu, no], 50, {}),
        ("redirect", 50, 8, buy + [liu, yes, guan, yes, no], 0, {GUAN_YU + 1: 40}),
        ("empty", 500, 0, [(257, 210), liu, (315, 312)], 500, {}),
        ("cancel", 500, 0, sell + [no, no], 500, {}),
        ("sell", 500, 0, sell + [yes, no], 2410, {GUAN_YU: 0xFF}),
    ):
        chenliu(seed, run, count)
        path = run / "MSAVE0.R3S"
        main = bytearray(path.read_bytes())
        main[35:37] = gold.to_bytes(2, "little")
        path.write_bytes(main)
        clicks = [(10700, 177, 283), (12900, 300, 312)]
        clicks.extend((14900 + i * 2200, x, y) for i, (x, y) in enumerate(choices))
        end = 14900 + len(choices) * 2200
        clicks += save_second(end, panels=5)
        play(exe, run, name, clicks, {}, end + 11000, save=True)
        result = (run / name / "MSAVE1.R3S").read_bytes()
        for offset, item in changes.items():
            main[offset] = item
        assert int.from_bytes(result[35:37], "little") == balance, name
        for start in (LIU_BEI, GUAN_YU, GUAN_YU + 18):
            assert result[start:start + 8] == main[start:start + 8], name
    print("Verified Chenliu purchases, insufficient gold, alternate recipient and sale")


def roster(exe, game, work, seed):
    run = smoke.prepare(game, work)
    # The first prompt offers an exchange before officers are selected.
    liu, guan, blade = (52, 140), (192, 140), (370, 241)
    give = [guan, blade, liu]
    for name, count, choices, digest in (
        ("empty", 0, [liu, blade], "578005ae28321e063191e1a9ad26f88a0f8f3e501b94cd8237b8405f0a9d6f1e"),
        ("same", 0, [guan, blade, guan], "8b9c90966feac12638efd36773b7df81bb4ca82bca0ca9f07f4a878188e8527b"),
        ("refuse", 0, give + [(294, 231)], "b15a5a251fe76418e823d0447db311ef14cfc9208b76790f4abe6566e401390b"),
        ("full", 8, give, "7b11b29dc38185bac30ecbce88bff2cc9f2ea75df0fe023cf321e1a71bb38044"),
        ("take", 7, give + [(239, 231)], "1ee0df9c5412195ce79c09074268a12e63aaa592bbd4c0b4ba9cd5788ab1ea9c"),
        ("toggle", 0, [(279, 345), (240, 232), guan, guan],
         "38d6e34943801485ced92065a719b8006459b449b9cc4f964e6f299a75821cb1"),
    ):
        prepare_julu(seed, run, 1, [BEANS] * count)
        clicks = scenes.deployment()[:3]
        clicks.extend((10500 + i * 2200, x, y) for i, (x, y) in enumerate(choices))
        end = 10500 + 2200 * len(choices)
        frames = {end - 600: digest}
        if name == "take":
            # Confirm the exchange, deploy both brothers and check the five-unit roster.
            clicks += [(19300, 279, 345), (21500, 240, 232), (24300, 192, 140),
                       (26300, 48, 209), (28800, 279, 345), (30900, 240, 232)]
            clicks += scenes.advance(36100, 46200)
            frames[27600] = "cb4b3e25bf2a0d5417837625389764c5cf8807e12df4d02dff4bb3bbeb5b9e39"
            frames[49200] = "1203a7bc95b08119d1622151d14b70666e2ca5ccbcd063d64f0e41d2b08dea15"
            end = 48800
        play(exe, run, name, clicks, frames, end + 1000)
    print("Verified exchange before deployment, roster changes and the Julu objective")


def attacks(exe, game, work, seed):
    run = smoke.prepare(game, work)
    approach = scenes.julu_start() + scenes.third_turn()
    prepare_julu(seed, run, 35)
    clicks = approach + [(234000, 255, 281), (237000, 351, 278)]
    frames = {241500: "56999f4ffa598261ab98ec60dd3141905f264beded1118d1066b8d7de18a44a5"}
    play(exe, run, "attack", clicks, frames, 249900)

    # Keep the third-turn position fixed. Compare the terrain warning with
    # a usable tactic, then try a bomb and a landslide book at level one.
    for item, row, t, digest in (
        (0xFF, 300, 244900, "43d1d03e86dca4eb0531247bbde462797e865fc819b0ae4c3ac87739af8a9b8b"),
        (0xFF, 324, 241900, "be51f4bd4cabf4f8eac08ab67d83186aa900982dbec68d10e0e54890581d3c17"),
        (33, 0, 247900, "bcbb5fffdba1d8c970255d1ff4be5679e5810ed1e93e2a4bbfa9405794c92f78"),
        (35, 0, 247900, "7969399c5519a9c0b45a4fda658febb6d97e0f0ccfb4f42e9f5402f66d0a709b"),
    ):
        if row:
            prepare_julu(seed, run, 35)
            order = [(255, 302), (266, row)]
        else:
            prepare_julu(seed, run, 1, [item])
            order = [(255, 325), (271, 302), (266, 317)]
        order += [(351, 278), (221, 231)]
        clicks = approach + [(234000 + i * 3000, x, y) for i, (x, y) in enumerate(order)]
        play(exe, run, f"attack-{item}-{row}", clicks, {t: digest}, 274000)
    print("Verified terrain restrictions, tactics and adjacent targets at Julu")
