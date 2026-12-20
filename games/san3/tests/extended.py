"""Replay prepared positions through the original menus on fresh copies."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256

from common import replay
from . import saves
from .smoke import MENU, NEW, play, prepare


def presses(keys, start=55500, step=1200):
    """Tactical choices and ability allocation take immediate scan codes."""
    buttons = {"Y": 21, "N": 49, "E": 28, "0": 11, "L": 75}
    return [(start + step * i, buttons[k] if k in buttons else int(k) + 1)
            for i, k in enumerate(keys)]


def advance(start, stop, step=2000):
    return [(t, 28) for t in range(start, stop, step)]


def registration(exe, game, work, choices, gender):
    run = prepare(game, work)
    file = run / "NBDATA.DAT"
    # Keep users' registered officers out of the test. Each of the 68 slots
    # has a 28-byte record and storage for three 28-byte name glyphs.
    file.write_bytes((b"\xff\xff" + bytes(26)) * 68 + bytes(5712))
    actions = MENU + choices(14000, "3111") + choices(21000, "EEEEY11")
    actions += presses("20", 28800, 200) + [(29300, 28), (29900, gender + 1), (30200, 28)]
    actions += presses("6" * 32 + "2" + "6" * 32 + "2" + "6" * 30 + "0EY", 32000, 180)
    actions += [(51800, 21)] + choices(53100, "EY")
    portrait, record = {
        1: ("096424cb13acf19943410818842db617708538dada644ce8289154014eea51a6", "801c5c709c792a67752b1416b3db57bdf3ab929cb948743b4aaa3a4e603381bf"),
        2: ("3ba744e30d712fbc9f0550b3b1ae5c5a0b79b0ef1d534625c8e2d32c080a116a", "82b6e194ebbb65061a3e2f992b8169e4048c69cce85056cba3e86cd47d3b766b"),
    }[gender]
    trace = play(exe, run, actions, {51400: portrait}, until=57000)
    assert "rb NAME.16P" in trace and "rb+ NBDATA.DAT" in trace
    data = file.read_bytes()
    assert len(data) == 7616 and data[3] == gender - 1 and data[10:13] == bytes((1, 1, 20))
    assert sha256(data).hexdigest() == record
    return data


def two_players(exe, game, work, saved, load, expedition, choices):
    """Create a second campaign with human orders on both sides of the siege."""
    run = prepare(game, work)
    slot = run / "SANGOKU3.SAV"
    blank = bytearray(saved)
    blank[10:12] = bytes(2)
    slot.write_bytes(blank)
    actions = NEW + choices(20100, "212121EEYYE")
    actions += choices(36000, "9") + choices(37500, "121Y")
    trace = play(exe, run, actions, {
        35500: "36e11bb088340d60274fba3645f0ff0e42dcb4e76bb47d15b063c60cfb84e699",
        39900: "51226dac44bd114da142f09fc5dffb8e28a9d950b46ba858ef0290f337302ab1",
    }, until=43200)
    assert "rb+ SANGOKU3.SAV" in trace
    pair = slot.read_bytes()
    assert len(pair) == len(saved) and pair[5452:5454] == bytes((1, 2))

    def defend(decisions, frame, digest, *, placement=""):
        run = prepare(game, work)
        (run / "SANGOKU3.SAV").write_bytes(pair)
        actions = load + expedition + choices(44000, decisions)
        if placement:
            actions += presses(placement, 56500, 1800)
        else:
            actions += advance(73000, 108000)
        trace = play(exe, run, actions, {frame: digest}, until=91100 if placement else 105000)
        assert "rb SANGOKU3.SAV" in trace and "rb SNDATA1B.CIM" in trace

    # Request help from Pingyuan, cancel the request or choose troops directly.
    defend("YY6E1Y", 50300, "ec4c5c618309d16ad0de58c3801faff135e1e761da169e87357b5d9b7b1d0962")
    defend("YY", 48000, "a0bd78915e1bc4a62a8bf16114d79daf8ce4779968946bf12a09587d583c1968")
    defend("Y1101E1Y", 59800, "4515f686e675685aba80110f1bb4b26271bf55a01a2c44fc30bd7715734d5437")
    defend("Y1Y11111", 59800, "762897fdde8fd828d261c9bb9a5950abcb40a232525eafcd259fd53beb22557e")
    defend("Y110Y0Y", 50300, "bb251ed039f5dfea511398bac5458f5ea592e8d223623e96f277a402c538f41b")
    # Place the defender and attacker manually. Exercise directions, the
    # sortie command and a movement order after a cancelled retreat.
    for placement, frame, digest in (
        ("1L0", 62000, "b59fef32f6c73b521075a92e0567bcfebca5c2c745be0558aae61f715d74aa21"),
        ("0012", 73000, "84d70de0940f803c78d7300d9427439b2170fde8fba244648c48f6c89dce1e00"),
        ("007", 73000, "723f99a23c6bc360d17858b69a55b5bb834cf4394f263aa78294e2768cd8ef25"),
        ("0061Y", 73000, "471ca30d2cee341cc7bc9f890e568cb6e15be7be21f14cb859b5f66f1ff8e22e"),
    ):
        defend("Y11EY", frame, digest, placement=placement)



def check(exe, game, work, data, load, expedition, choices):
    def resume(actions, frames, *, saved=data, until=0, modules="0123", start=load):
        run = prepare(game, work)
        (run / "SANGOKU3.SAV").write_bytes(saved)
        trace = play(exe, run, start + actions, frames, until=until, modules=modules)
        assert "rb SANGOKU3.SAV" in trace and "rb SNDATA1B.CIM" in trace
        return trace

    # Both missions load portraits with a conventional memory buffer. Cover the
    # guest's attempt to restore EMS window 3 with no allocated portrait handle.
    for keys, portrait, outcome in (
        ("3151NYY", "9e9abbe5b9b46aa947c3451935f39f09d2e58918f1ab78949bc51636747cde24", "bfe576d58adebadec326b2f23df08b7e2a40f530dfc5930198bbad534f310dd0"),
        ("3651NYY", "92526a5ea8fcf85f18573c8b6f15a15000f491d52d1e2a0b15986cbd67b110e4", "d33dd0a73860db303f8cd18fdfafff2ac52307e628deedba7e150174f0376d17"),
    ):
        resume(choices(22700, keys) + advance(32000, 59000), {31000: portrait, 45000: outcome}, until=59000)

    # Move Gongsun Yue to city 1, commit supplies and finish the order.
    # MAIN must itself tell the launcher to run END.
    frontier = saves.frontier(data)
    victory = choices(22700, "1112E11111Y0Y") + advance(38000, 880000, 2500)
    trace = resume(victory, {
        34500: "209bdfd4a40f795ab0804471d12324e0ea062e6189f693a71cb08138c32fedcc",
        43000: "7168dea6ff8425ee86eb4f0ede954f7569c18df9aa583cbc2607cc19e48ac988",
        70000: "5bd2a891bbcd61d37b8624f04a3571a490c8a6801dd7747bfd0c5c826ca08d2d",
        360000: "9a33d89e17f79b407464fe4b2a18a83b9ad105690ae0e45fad90322e5c8349cb",
    }, saved=frontier, modules="01234")
    for event in ("exit 3 4c00", "rb ENDSTIL.DAT", "exit 4 4c00", "exit 0 4c00"):
        assert event in trace, trace

    registered = registration(exe, game, work, choices, 1)

    def officer(actions, frames):
        run = prepare(game, work)
        (run / "NBDATA.DAT").write_bytes(registered)
        trace = play(exe, run, actions, frames, until=53500)
        assert "rb NBDATA.DAT" in trace

    # Reopen the new record as the nineteenth ruler and settle in Xiangping.
    create = NEW + choices(20100, "1") + presses("19E", 21600, 300)
    officer(create + choices(23500, "EY1YYEY121EEYYE"), {
        24600: "53c9bd053a1b200b4917802640b6a490d461f02ac053ffb4a1f84f93299af327",
        40500: "08588a74ee90c2447aae1c28a293f91b653a7c3096aebadf08b21c4299b66b09",
    })

    # Repeat the year boundary with and without a shortage.
    for shortage, digest in (
        (False, "6cf47f30a35c8c5f42bf24023dd1c754f608625ef49e6bd5a802a535664420dc"),
        (True, "5eed78552be0cd743ff6d13f5cd8f8572f9d8c86cc39c17718895b15cb3543e8"),
    ):
        resume(choices(22700, "0Y") + advance(26000, 130000, 1800), {62000: digest},
               saved=saves.settlement(data, 12, shortage=shortage), until=130000)

    deployed = expedition + [(52000, 11)]
    resume(deployed + presses("61Y2EY") + advance(75000, 120000), {
        63000: "3e01a30737f40e25c8eb4b336326a24a7d5d7878ce95622d883eb43ed4e79b38",
        95000: "2903b69c90a2b7966113caf94ba3052f8d8f06628c0d05cff569c9dc84f3861a",
    }, until=120000)
    print("Verified diplomacy, unification, new ruler, December settlements and retreat")
    if replay.coverage_dir is None:
        return

    for month, shortage, digest in (
        (1, False, "c58a141a6bd4e28dd0870aea2428ba741d7ef39cfc740e4ee3a4c4a387d2f513"),
        (6, True, "8b94a2a2744311019987c6e0a071094f8062129e062f57260cecb0a088ebebdf"),
        (10, True, "46e8dad013411ec43ddb22ecf09ca68a5f4f052b9c80d5d98ef25ab47a169b3a"),
    ):
        resume(choices(22700, "0Y") + advance(26000, 130000, 1800), {62000: digest},
               saved=saves.settlement(data, month, shortage=shortage), until=130000)

    # Roll a regular officer, save the roster, then pick her as a subordinate
    # in a second new-ruler campaign.
    run = prepare(game, work)
    records = run / "NBDATA.DAT"
    records.write_bytes(registered)
    actions = MENU + choices(14000, "3211") + choices(21000, "EEEEY11")
    actions += presses("20E2E", 28800, 300) + [(33000, 57)] + choices(35000, "YEEEYYEY")
    trace = play(exe, run, actions, {37500: "f74fdacd8e65de02addf200f4f72668e9ca1b523366704c297e6216ecbb2ea8d"}, until=51000)
    assert "rb+ NBDATA.DAT" in trace
    pair = records.read_bytes()
    assert sha256(pair).hexdigest() == "f4871cd0b992a62776c1e926e8f2a90c0389cd20270e1b7cbd88cefe516ebc63"
    assert pair[:28] == registered[:28] and pair[224:226] != b"\xff\xff"
    run = prepare(game, work)
    (run / "NBDATA.DAT").write_bytes(pair)
    play(exe, run, create + choices(23500, "EY1YYEY3YY121EEYYE"), {
        30800: "42eed05bb5c168717a63c8793a3a116d93065f86f545059aa2ac6ad4cf8d4a50",
        48000: "7e58c084a1086280515c7f6baca328fca78b41d15fac24cc44bba73016cc8d72",
    })

    # A visitor's city is zero based. A meeting also depends on the monthly
    # draw, the human ruler and the capital. Accept the original game's offer.
    def visit(case):
        month, visitor, portrait = case
        saved = saves.settlement(data, month)
        saved[178 + visitor] = 1
        if month == 1:
            events = advance(26000, 37600, 1900) + [(38800, 21)] + advance(40900, 65000, 2100)
            frame, stop = 39750, 65000
        else:
            events = [(26400, 21)] + advance(29000, 48000)
            frame, stop = 27500, 48000
        resume(choices(22700, "0Y") + events, {frame: portrait}, saved=saved, until=stop)

    # Abandon the only city with or without followers. Play the next
    # month's wandering command menu, including movement and resettlement.
    def wander(case):
        leave, order, frame, digest = case
        actions = choices(22700, leave) + advance(37000, 55700)
        actions += choices(57000, order) + advance(71500, 130000)
        resume(actions, {frame: digest}, until=130000)

    def start_with_staff(case):
        keys, digest = case
        run = prepare(game, work)
        (run / "NBDATA.DAT").write_bytes(pair)
        play(exe, run, create + choices(23500, "EY1YYEY" + keys), {48000: digest})

    # Dismiss a subordinate after the second confirmation, then try another.
    resume(choices(22700, "271YY11Y") + advance(36500, 65000), {
        28200: "feb8eb171079e50d9efb9a528db39353741bbca5f91a12b0f85bed1cb1f8e66b",
        31000: "3527165a948f3d8646d1c03555f6a778ee8dbace6e8912939aebc4af6cc404eb",
    }, until=65000)
    resume(choices(22700, "83Y"), {30100: "22e39b3ff7954332c68ca60dd98544eeb1f5d7d3cb4daf352cf7ddf373dc2c80"})
    # Exercise the empty-slot error regardless of the user's other campaigns.
    run = prepare(game, work)
    empty = bytearray(data)
    for slot in range(1, 10):
        offset = 10 + 14 * slot
        empty[offset:offset + 2] = bytes(2)
    (run / "SANGOKU3.SAV").write_bytes(empty)
    select = MENU[:3] + [(12600, 320, 240), (14100, 310, 208), (15500, 292, 126), (16900, 310, 250)]
    trace = play(exe, run, select, {17900: "1f3641753294584fba3e8d928bb2d9e323a7ad76b80a157d06a8f61b3bd16877"}, until=19300)
    assert "rb SANGOKU3.SAV" in trace and "rb SNDATA1B.CIM" not in trace


    def campaign(scenario):
        duration, digest = CAMPAIGNS[scenario]
        actions = NEW[:6] + [(15800, scenario + 1), (16300, 28)] + choices(20100, "0121EEY")
        frames = {duration: digest}
        if scenario in LATE:
            frames.update(LATE[scenario])
        actions += advance(42000, max(frames), 3000)
        trace = play(exe, prepare(game, work), actions, frames, timeout=1200)
        assert trace.count(f"rb SNDATA{scenario}B.CIM") >= 2

    def mouse(case):
        command, digest = case
        # Choose the mouse, select slot one and open a numbered city submenu.
        column, row = map(int, command)
        clicks = [(310, 208), (292, 137), (310, 250), (305, 255), (310, 250), (310, 250),
                  (56 + 56 * column, 49), (65 + 56 * column, 65 + 18 * (row - 1)),
                  (98, 220), (479, 120), (322, 218), (300, 244)]
        actions = [(14100 + 1400 * i, x, y) for i, (x, y) in enumerate(clicks)]
        resume(actions, {31900: digest}, start=MENU[:3] + [(12600, 320, 240)])

    def battle(case):
        keys, frame, digest = case
        resume(deployed + presses(keys) + advance(75000, 120000), {frame: digest}, until=120000)

    def prisoners(case):
        decision, digest = case
        actions = deployed + presses("8Y") + advance(63000, 105000, 1800)
        actions += choices(106000, (decision + "Y") * 45, 1350) + advance(228000, 360000, 1800)
        resume(actions, {
            106000: "8b422071ec66598fc14f0de90faea1bceab83a4e97c9794adf3c1797a5decda7",
            229000: digest,
        }, saved=saves.siege(data), until=360000)

    def envoy(case):
        keys, frame, digest = case
        actions = choices(22700, keys, 1150) + choices(40000, "Y1Y2Y1Y2Y", 2000)
        resume(actions + advance(60000, 79000), {frame: digest}, until=79000)

    def council(case):
        position, keys, frame, digest = case
        resume(choices(22700, keys) + advance(39700, 62000), {frame: digest},
               saved=positions[position], until=62000)

    positions = {"advisor": saves.province(data, advisor=True), "frontier": frontier,
                 "province": saves.province(data)}
    with ThreadPoolExecutor(max_workers=8) as pool:
        campaigns = [pool.submit(campaign, scenario) for scenario in CAMPAIGNS]
        second = pool.submit(two_players, exe, game, work, data, load, expedition, choices)
        registration(exe, game, work, choices, 2)
        for keys, frame, digest in EDIT:
            officer(MENU + choices(14000, "3121Y") + choices(20700, keys), {frame: digest})
        for fn, cases in ((visit, VISITORS), (wander, WANDERING), (start_with_staff, STAFF),
                          (mouse, MOUSE), (battle, BATTLE), (prisoners, PRISONERS),
                          (envoy, DIPLOMACY), (council, ORDERS)):
            list(pool.map(fn, cases))
        second.result()
        print("Verified two-player saves, requests for aid and manual deployment")
        for future in campaigns:
            future.result()
    print("Verified extended campaigns, visits, wandering, officer edits, mouse orders and battles")


# Keep the original 2,300-second checkpoints before carrying the later
# starts through the same 105 minutes of AI play as the other scenarios.
LATE = {
    4: {
        4000000: "814725c33c7d5395afd0a67bd03c2fef99cd05b8c0f50e4cdb8a753f50d3da6a",
        6300000: "6754dd63e7f8478bc20aca022ae472b1911c0e430e288e37dfe3bccb3419a7dc",
    },
    5: {
        4000000: "bbd9763f05afa252ba3476e52a6237b671a6938125a9049ac956bcad1f4523b9",
        6300000: "b939d6bc103c61183bc08e0b228d026d8f35ec232c4aac82a999434af0782379",
    },
}


# Zero-player mode. Allow the original AI to choose every order and battle.
CAMPAIGNS = {
    1: (6300000, "e6316f1765d6f64e0438171aeca0eb891893da8034df27dfc0556b5bf5a7f519"),
    2: (6300000, "51de3c7dcef3bfef8093d2a83ee0deb9904d691d23cb658bd22e0f07b5e2523e"),
    3: (6300000, "188622b513c3f654e03affb50060a4d8205630fba4779239d93ae7b2bb7af721"),
    4: (2300000, "901079dc0900ebc4341d5d940a8f16c3bbe572428f0df7bdedec3a5d5700247b"),
    5: (2300000, "75b66210eb81c396d061d2b10c5501ac190710f5f5cdd94881a4a01d1d0e11fa"),
    6: (6300000, "351c4968613bb39aaa855515545a1c5454b981516643133d2920911a3803cdb0"),
}


EDIT = (
    ("33Y1YEEY", 34500, "ba823573b3ae187ca1c66526a410b16b2e87a3d69d57dca525d1aa6124f46f4b"),
    ("2111YEEY", 34500, "c4ce46935728e1604a45720f1b298acdbbb2cb619ae8ff352a8bbba23ce4d635"),
    ("6EEEY", 31000, "58ef42706bd5995b04c5525717a84cc715874e68eb061529c682940ef4f9f386"),
    ("4", 28000, "7a37b65a56ecdb9ae5c36cea7538d716d8e87ecee230c601c472e75b7aae0175"),
    ("5", 28000, "21ca56004dbdae4078c2cca4f421a5cdbec922f87c7815b28f8a3dbe8f91f1cf"),
    ("1", 28000, "6abfda33a21cc97316b9077b185395d6a5904d25d140411e88d3e8c3dec46249"),
)


MOUSE = (
    ("13", "8345d8348c4b04985a343c9d941149ccdfc072a3d770e1a94e35320733e85900"),
    ("18", "f71cc31423be8fc4c8f6bf61bc6be3135f751901130d6bede5134884443b626d"),
    ("24", "64e3e2be4924580c209d607a84fb5a296b714af447a67beac7b9a77a38079eef"),
    ("31", "2f01af5f806ba926c1f98210eae9776112fe03f8ea964db79e98e15038823a18"),
    ("41", "0972ca0b92a1602279b05f3cb47f3d712c26848b35b51486e1999dcc434b25af"),
    ("44", "55d8dcc683efa07ce4eb56201b7bfa8146ef7f81aaf3468ce17d6879b4083444"),
    ("46", "51b7c6a6bbb801a6e6922f6fa1f1c6fad7e899220cd1037f098c18bdb76bb269"),
    ("61", "7a50cb2f18292c433e1eadfdca2e17d81573ce1a56cfefc350192b5573936aec"),
    ("71", "5eb7ad6d78f78140f2be8117be57dff3c15dca65309b2c420eead384fbb0eb35"),
    ("72", "e21b5004d94ea596136593bcf0b710a89d3847c230fbc808ecbbf333c3f6b3c6"),
    ("73", "338ec2dba1b2c1b61fa07ba364b196095e95bc6575a2aa7512172b72fe45979b"),
    ("74", "f0d730c4f9e5321bb2e817d4591b76405af85ddd4e374834641e39a749ad821d"),
    ("84", "7d5ca94a6315a0dc2e6180f8297e414a8734735215eb522f88c97c73af38609a"),
    ("92", "a38828ef44421736fea879b9c1adb70ebbd5e8fb7e082aa0acb54ca3ac9152dc"),
    ("93", "a38828ef44421736fea879b9c1adb70ebbd5e8fb7e082aa0acb54ca3ac9152dc"),
    ("95", "a38828ef44421736fea879b9c1adb70ebbd5e8fb7e082aa0acb54ca3ac9152dc"),
    ("96", "341013f17a4de95f5657a38fb2fcaea91acfa413cdff59762e4d5a0d9ecd5a83"),
)


BATTLE = (
    ("177771", 68900, "a39b3b48b049fc80ad6685cc0dade65c971557c61c89d6b77f2baa265138970c"),
    ("261", 60500, "9276dcf39750cf7ca757a397b361c6c06607dcc63317d8c44e502794c2f4be67"),
    ("43", 59000, "483056f2aa90cb778e590a52521c3f5084640d93f6308ec2fabd16c3043e83c2"),
    ("212", 60500, "9276dcf39750cf7ca757a397b361c6c06607dcc63317d8c44e502794c2f4be67"),
    ("911", 60500, "78b12bd34a4a9fa1072f47d491676f8294c1a9a1b413b117b4594c3303517ce2"),
    ("4111", 60500, "adee0da0935ef4d7e1be198e84f6e606102d4c259baadd9d5b9e112aacc1efe2"),
    ("51", 59000, "40b32608daadb6a771a3e2ba42cae8eed3eaf60afc3a718f1bf51b5f86b9c1fa"),
    ("52", 59000, "09214685aa4ddf35c0916f3efa4d8825e55073611d69a7e7605128effa9e85ab"),
    ("92", 59000, "ab78ebab324c66b8764b24f0a7536f8e3d985f45672d65bce5f2213c56106c43"),
    ("27", 59000, "42ecc6e5619a413ef213cbe206d8d9b8f0db13696d20a7952c8dbbc8bda21ff5"),
    ("26", 59000, "42ecc6e5619a413ef213cbe206d8d9b8f0db13696d20a7952c8dbbc8bda21ff5"),
    ("61N", 63500, "7559950bc6ee3561ff4cece4e2da5a5105cd29efc6410f06e71e5d2e6cd2940d"),
    ("441", 60500, "c4b7c872d81cedd3e57a64b2cbe95ff937d9b02ddaeca42cc0d24e29cac5ec42"),
    ("21", 59000, "42ecc6e5619a413ef213cbe206d8d9b8f0db13696d20a7952c8dbbc8bda21ff5"),
)


PRISONERS = (
    ("1", "2903b69c90a2b7966113caf94ba3052f8d8f06628c0d05cff569c9dc84f3861a"),
    ("2", "a7ef963a8eb32d722a49c6859533b5bb3e0b37c317a12cdf31ca324354b1d50a"),
    ("3", "a885c430dcfb5ebadfca3e870ec2fe86bb744476be278e0a29d437f2e174b0cf"),
)


DIPLOMACY = (
    ("321151Y11Y", 46500, "1338b4616e1cd2edcf4cd43da4633f89b4882b8e9b172327c09d68ee3cfb7878"),
    ("3411231Y", 39600, "9e75c7586fe967d2162fb9b03a0cd10e3507e3a57ff299b91c24805d3e27c63d"),
    ("3111NYY11Y", 46500, "2cd8ffbca5030b844a5bc3696ec7b1a9a171e722f2bd43c68ec6f5b29e82adb4"),
    ("3611Y11Y", 39600, "767d4ed8237795810dc1711ba0a3760a86d013280ed870dbfb8a7dec269b96a8"),
    ("3151NYY11Y", 46500, "b6e20b10c87925062622880b25a1e6d292eb3eb24d69f15ba050303c9664136a"),
    ("3411121Y", 39600, "b83687245d9b648d7f352155fdb35641f20722526fb3886a322adc27a15ed0bb"),
    ("3611NYY", 35200, "1331b6a776d764f1c7f2447704aae797318a89e63d299a0114612818619b9649"),
)


ORDERS = (
    ("advisor", "611511111Y", 38800, "f0265f1e03d73775b9f8571b7e2bb0c1acb747de5b45d4c4054056136c7ca809"),
    ("advisor", "22151Y", 31200, "370fd5272ce6864cf313d639c4c830b99be93f201926c9a6d1697344e59d17e0"),
    ("frontier", "2511Y", 29400, "c17d5ce09b1b834c9ce93ba48b2b424ec2c6a77e6ac322373bb3f31b0d87d8ce"),
    ("advisor", "26211Y", 31200, "4a4c0e2b4a10d2fae6ab15ede75b7c11ab77ca5aec61b40c696758bed00e3878"),
    ("advisor", "1811E11YY", 33500, "aa2362a8500d78e7c0d52bb4f70a685e647e2d18a8096f4984e170acc5829657"),
    ("province", "1221E", 29400, "22e39b3ff7954332c68ca60dd98544eeb1f5d7d3cb4daf352cf7ddf373dc2c80"),
    ("advisor", "2411Y", 31200, "3e63470a384d1c601fc9eea0fde549988258d4dd4c0ab609194b073323c1d0e6"),
    ("advisor", "14151Y", 31200, "cdf6fca1104aabdd513aa07f9c6364c0dd01413d22ce58fed0c97033afe2aa11"),
    ("frontier", "12111Y", 31200, "1731f2ad117953d665937490daee8fdb9a47f1488f9419edb9af090523ab949e"),
    ("advisor", "152111", 31200, "3e14cf70883dc2662e4fba677dcb9a4d3df12003fa4fccd94d370f9a4ec1bc8b"),
    ("advisor", "64511Y", 31200, "b11f19956ae57af20f7910db96ed8751f40aba70be4cbaad4d17a630ec458c59"),
    ("advisor", "271Y", 29400, "a179f18461fc5b5739adb1dd7803cab00b1e16b407ea9a62bf39be67db962d6d"),
    ("province", "3151Y111Y", 33500, "f0b33023e34bec3b5c25f2f5d4184ed16707f74ba18f193a159b6afb0dbf7b88"),
    ("advisor", "19111Y", 31200, "38b634daa86fb29f9cad6c700a6b5a5466907f99b7fe0c53b14e2563a87165d1"),
    ("advisor", "511E1Y", 31200, "370fd5272ce6864cf313d639c4c830b99be93f201926c9a6d1697344e59d17e0"),
    ("advisor", "8411Y", 29400, "5ac4bc986ec90038145ee283131c276e12d487e293b9a4ab2b3564ab07f4b72b"),
    ("frontier", "44111Y", 31200, "aea17fcc177dc399c2d354b8a7c53b7427c8e008b8d3f4c3c3cc55b6c75df6e5"),
    ("province", "3651", 29400, "acdd26cbc43a2ab8ae080fade0e9de62c3a253fccb975d5dc03603c805b06d40"),
    ("province", "25211", 31200, "c6d6620c932ac3ffbb7257e3ae5c1c0ff7b14d037f8bb42eae93ceac17c24e67"),
    ("advisor", "14111", 31200, "9690b067509f848888fdf7a26d0d20b5158952a6961f5552cb674ca9250233f8"),
    ("advisor", "1511Y", 31200, "bfa631e0acd84d49867496fa28bbb0e7964685e800dcfd7ed7081120cb66ca56"),
    ("advisor", "1711Y", 31200, "7fd375ed2cddf790d0f994ad3621a4d17974df9d9822a88e1addbcd71e93d509"),
    ("advisor", "23111Y", 31200, "6a9124f67b033953d196dad3e0f736fc082cad9b90eee8afef735c9d3b48daf7"),
    ("advisor", "23211Y", 31200, "13e1fd972a80800aa51ae0d376a0418ffd88aed237ac9acf3048c7351e658343"),
    ("advisor", "281Y", 29400, "b65d49a1e78c3f975bbbda39b6f62b16302732233ffe1be48c0f9fadcb1bca9f"),
    ("frontier", "43111Y", 31200, "92c716253f886d216102fab78d5cb832c65862d30db02c389fb5e54c623cb906"),
)


VISITORS = (
    (1, 1, "e54ca1b893f0998fa30381017a3cebed97bf46eaa5ae112a24507f13a24a97bf"),
    (1, 3, "3fcf979292084e1870e5ebcd9af23672829736e4cce3ffdc8d2489dc9936600f"),
    (1, 5, "fee7e9b2cc69cd2a606a6dfa55a42e6b4c66846e225d063d87753d7975056a61"),
    (1, 6, "99c9aafc15e2df034a3bc2acb6008860a0decabdaab74a7a9a62f0eb730237b7"),
    (4, 2, "03549482545c2e03b4e015e29d717bcc0df22fed19031033a50962f324343524"),
    (4, 3, "1feb1c02d6cf881f9470f27f22df293fe5ea97d6d500696f07434391dba305c2"),
    (4, 4, "262c08b2241a53c1208f17faf2a468cb27f6cb6f09a8662af3f1b9fd756b93d6"),
    (7, 1, "cbcd8903a71764d6d258a93f578e769186409971509816addf2091bf0a0ecc11"),
    (10, 3, "21684aa85878bb4573f0cd8c52f99d3590eaec5e619dd90f44b87d792bce6dd1"),
    (10, 4, "1728ffefc59abacc7177d49ab3f729f86a742fa4d5f2176cca1b762e6253ceb3"),
)


WANDERING = (
    ("81YY", "22", 65000, "7dbf0f8612c5060d1c3fc6388476e296a564b2f22e5985c38a9ce800489d43e1"),
    ("81Y1Y", "11Y", 82500, "a315bd99559eb72acaa56b3f5ac82490f4908c26eed8ee9bd40830e709a0be89"),
    ("81YY", "23", 65000, "a4c2056d9cd46235ead4cf9a41f3e788e2207308cf2c01a965c212af7df21fa5"),
    ("81Y1Y", "3Y", 82500, "72087a2424e06628510b06279b278970fc3c20922a57193d521c6f74aa9bfad1"),
    ("81YY", "51", 65000, "31256b8fef48db607af10dcacea8132c078737d88220bf001513659647dde9ab"),
    ("81YY", "15Y", 82500, "fa7ea519a4109015f84c448ae2a3016ebc532077037bdae811591b4a6e9a06a8"),
    ("81YY", "21", 65000, "306645ffec23152ea93333974590139bb2730a52079cd8b708f447d6f0eaf2e5"),
    ("81Y1Y", "4Y", 82500, "49396a88d7a3bb0243a02327fec69695377d89c5840129a19ae6a5ae51060f16"),
    ("81YY", "1", 65000, "0a7ae44280727acd8f993dd3b2f39311865491c9e1d1d42c5c54c747cfc48734"),
    ("81Y1Y", "15Y", 82500, "f8e9be35bed5838c3a01102b539471c314503de95263dfa0908167f59207644d"),
    ("81YY", "53", 65000, "a2c1a37835447a9800360b44ac7e5772e2396b8f87a8cc446b56c12db7aef131"),
)


STAFF = (
    ("3YY1121EEYYE", "b47c44d2ceabdcc12901e6133ffced426a70ecd78ac32cf2816961713362fdb2"),
    ("3EY121EEYYE", "2218ae5b251146e720e2f6369eb30dce25ff7397f1c6527066e0bf4689e140c6"),
    ("1Y", "42eed05bb5c168717a63c8793a3a116d93065f86f545059aa2ac6ad4cf8d4a50"),
)
