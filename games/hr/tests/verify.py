"""Replay the supplied save revision and the original debt payoff ending."""

import struct
from concurrent.futures import ThreadPoolExecutor

from common.dos import checked_file
from . import smoke
from .smoke import advance, click, play, prepare, slot

SAVES = {
    "GAMEFILE.000": "591ddda3cfaa840228a208cd80ece2420189c792d1dc113a9d85122702a74cff",
    "GAMEFILE.001": "aadf59d0d1763fd66d98139b55290c20cee65a5fab479e5e3345fbb453b33709",
    "GAMEFILE.002": "a008a824067d61be1076b4aafcbb5c7c533d8686b1ebd17d77a2a71ed9b219d4",
    "GAMEFILE.003": "9fecee580d6ebecb403b25fbf8e82d3e6694e24f7dafb853bafbb9a1ed8dff18",
    "GAMEFILE.004": "6d648236b931e15bdc7cf89918f54e88bb293b88e0df40054d158f45007d73e8",
    "FNAME.DAT": "79a1e43ef303b9782cd0c306f8b12cdb0b4bc773f9bfa0c2509e426a004ea1b3",
}
CASH = 25072
DUE = slot(4) + advance(9950, 5)
UNIT = slot(0) + click(9200, 577, 60) + click(9800, 244, 107)
COMMAND = UNIT + click(11900, 210, 212)


def save_reload(exe, game, work):
    run = prepare(game, work)
    save = slot(0) + click(9000, 615, 61) + click(9600, 565, 132) + click(10800, 310, 372)
    leave = click(12800, 615, 61) + click(13300, 569, 178) + click(14300, 317, 330)
    trace = play(exe, run, save + leave + click(16200, 300, 243), {
        6500: "e85480d3a65675ef", 8850: "63191308e71283e4",
        10400: "786b57cfa71c4be6", 16000: "04cc6048c93799fd", 18500: "3630e065eb7b4540",
    })
    assert "exit 2 4c01" in trace and "rb+ GAMEFILE.004" in trace and "PCM e8000" in trace
    data = (run / "GAMEFILE.004").read_bytes()
    assert len(data) == 31839 and struct.unpack_from("<I", data, CASH)[0] == 2122304
    assert b"4 1996/01/01 " in (run / "FNAME.DAT").read_bytes()
    before = (run / "frame8850.raw").read_bytes()
    trace = play(exe, run, slot(4), {8850: "bddfbc010e9581ce"})
    assert "rb GAMEFILE.004 " in trace
    after = (run / "frame8850.raw").read_bytes()
    # The clock hand advances between opening the system menu and saving.
    for y in range(480):
        start = (640 * y + (88 if 312 <= y < 405 else 0)) * 4
        end = (y + 1) * 640 * 4
        assert before[start:end] == after[start:end], y


def cases():
    yield "intro", "", {5000: "3b03bde3888d2f4c", 57000: "416e6f134b682c6e", 118000: "cc07ffa6f6f11c3f"}
    yield "new", smoke.NEW + advance(9550, 32), {14200: "8e2d69a96eb444f2", 26600: "8e8aef19b505a6e1"}
    for i, (map_view, roster) in enumerate((
        ("70dac615b3928e79", "27a3647730be00a0"),
        ("1700c395efc4f8ee", "d94949028e5d780f"),
        ("bd9817b71ab5b97d", "a9d1df1842fec788"),
        ("d86fe24f4fc12911", "d62f14d62b380ace"),
    ), 1):
        yield f"slot{i}", slot(i) + click(9350, 574, 60), {9150: map_view, 10100: roster}
    yield "world", slot(0) + click(9200, 530, 64), {12100: "c1a26cc8c63570fc"}
    settings = slot(0) + click(9100, 615, 60) + click(9700, 564, 162)
    yield "settings", settings, {10800: "a6586cc55f5d09ad"}
    yield "formation", UNIT + click(12100, 211, 251), {14100: "741e17e321d2ef2e"}
    yield "report", UNIT + click(13500, 210, 228), {15200: "23311cb50e1a5a79"}
    yield "move", UNIT + click(11900, 210, 155) + click(13600, 300, 245), {15100: "a1e58c9aefb8f68f"}

    # First regiment at the castle. Each command opens a different screen.
    for i, (action, digest) in enumerate((
        ("soldiers", "35e69bb3e524dd78"), ("machines", "ed4f2457e2ec27d2"),
        ("exchange", "f7b9a82dd29f56c2"), ("abandon", "8d8a784788c014b8"),
        ("audience", "6e05b5dc0ea44fc3"), ("shop", "3894d6f443ad89c2"),
        ("tavern", "276aae7db631b24e"), ("chapel", "ba810eff3a368bee"),
        ("civil", "f55c69f7c3388c10"), ("military", "dc5c33fbc2566532"),
    )):
        events = COMMAND + click(14300, 231, 199 + 16*i)
        yield action, events, {16100: digest}
        if action == "soldiers":
            yield "transfer", events + click(17100, 106, 126), {18700: "92be27e76ae724f1"}
        elif action == "shop":
            weapon = events + click(16600, 496, 296) + click(18400, 350, 220)
            yield "weapon", weapon + click(20200, 517, 190), {21600: "0f73817c94e9c3ec"}
        elif action == "tavern":
            gossip = events + advance(16700, 5) + click(21300, 486, 299)
            yield "gossip", gossip, {19900: "74cdcc07939f5068", 23300: "1057a79bf1402d4f"}
        elif action == "chapel":
            yield "healing", events + advance(17000, 6), {18550: "7893b78477d68c2a"}
        elif action == "civil":
            job = events + click(16600, 300, 317) + click(18300, 320, 232)
            yield "delivery", job, {19900: "ac98e9c9ca003314"}
        elif action == "military":
            job = events + click(16600, 300, 315) + advance(18500, 7) + click(23000, 300, 220, 2)
            yield "defense", job, {25100: "1e0b392b3167dab7"}

    # Exchanges require a gross balance at least as large as the price
    # even if the old armor's trade-in value exceeds that price.
    def shop(index):
        return COMMAND + click(14300, 231, 279) + click(16600, 487, 300 + 16*index)

    exchange = click(18500, 303, 146) + click(21000, 546, 157) + click(23200, 590, 152)
    yield "trade weapon", shop(1) + exchange, {24500: "314a4e7d614c8a00"}
    for cash, digest in ((4999, "feff912582a9db7f"), (5000, "65f7165836420b9e"),
                         (5001, "8c348f2482d607ac")):
        yield (0, cash), shop(2) + exchange, {25200: digest}
    dismiss = shop(4) + click(18500, 333, 303) + click(20700, 531, 194) + click(23200, 518, 216)
    yield "contract", dismiss + click(25500, 332, 138) + click(27400, 518, 194), {
        24500: "aca7172ec5572deb", 29500: "bbd5dc97b8b3012f",
    }
    yield "buy aircraft", shop(5) + click(18500, 303, 146) + click(21000, 579, 154), {
        22200: "65532070c3ab4a90",
    }
    yield "sell aircraft", shop(5) + click(18500, 333, 258) + click(21500, 571, 152), {
        23100: "c9ed2fa8f6d2f674",
    }
    tavern = COMMAND + click(14300, 231, 295) + advance(16700, 5)
    yield "payroll", tavern + click(21000, 480, 343), {22400: "651ac092c487b781"}
    yield "performance", tavern + click(21300, 489, 375) + click(23400, 366, 235), {
        25500: "cb4893ab77489682",
    }

    # The first save on the island cannot reach the red fort on foot.
    island = slot(1) + click(9200, 577, 60) + click(9800, 244, 107) + click(11900, 210, 155)
    island += "".join(click(t, 340, 187) for t in (13600, 15500, 17500))
    yield "island", island, {18400: "07560aebb41d71d9"}

    # Slot 2 starts on the mainland. March on the southeast fort and
    # distinguish refusing the siege from fighting under three orders.
    march = slot(2) + click(9300, 575, 60) + click(10100, 135, 108) + click(12500, 524, 290)
    march += "".join(click(t, 456, 301) for t in (14000, 15700, 17500))
    yield "decline", march + click(22900, 570, 327), {27500: "b772bdd2a4dd6c49"}
    fight = march + click(22900, 570, 310)
    yield "siege", fight, {22500: "a785f90619821b35", 73000: "dae814a9fe7fbeae", 120000: "7f7c4757d7ca5f16"}
    battle = fight + advance(24500, 22) + advance(45000, 47)
    yield "continue", battle + click(70000, 312, 260), {
        67200: "f214e299fbf96786", 73500: "88fe0f53fc5f71a0", 132000: "16807d31524ea0d2",
    }
    retreat = battle + click(70000, 310, 228) + click(74200, 310, 213)
    yield "retreat", retreat, {74900: "9f1af84d1a0a522a", 81800: "17f5ca13e709cc95"}

    # Decline a payment, then choose the fight with the collection party.
    refuse = DUE + click(12800, 480, 409) + advance(13900, 2) + click(15100, 472, 356)
    yield "apologize", refuse + advance(16500, 16), {
        17300: "2c56e5b8cf0a270f", 20900: "460778c83116329a",
    }
    collect = refuse + click(17000, 361, 201) + click(18400, 448, 300)
    collect += click(19600, 359, 223) + click(20400, 359, 223)
    yield "collectors", collect + advance(41500, 18), {
        25600: "27cc8b4fc11dbc56", 42800: "00574ce375536d56", 51600: "050686231b27a954",
    }

    # Stay on the map past the first battle. The same starting position
    # can reach a second clash or remain in the field for another day.
    for name, start, order, y, first, last in (
        ("pursuit", battle + click(70000, 312, 260), 75000, 260, "45215e224238cfb1", "4f81562d7fa1d1f0"),
        ("field", battle + click(70000, 312, 260), 75000, 210, "af14f324f3f5d4b3", "a53aad7c3f4d379d"),
        ("after collection", collect + advance(41500, 18), 53000, 260, "d90a15b077b90aa0", "03d5ad2872cf989a"),
    ):
        more = "".join(click(t, 312 if y == 260 else 310, y) for t in range(order, 225000, 1400))
        yield name, start + more, {81000: first, 227000: last}

        if name == "after collection":
            # Vary the destination as the collection party travels on.
            travel = "".join(click(t, 312, 260 if (t // 1400) % 3 else 210)
                             for t in range(228000, 528000, 1400))
            yield "collection journey", start + more + travel, {
                264000: "90f51fec023bc775",
                384000: "260d9b9b57c9f6d3",
                531000: "86fcce532b342136",
            }

    # Vary only the cash field at the weekly minimum and payoff thresholds.
    for amount, digest in (
        (4999, "4171b166eafb6289"), (5000, "c4c1e03299a0a59c"), (5001, "4f101564aa0a3762"),
        (9999999, "8e173bdd9e2dce5e"), (10000000, "7a4138aa40def0bd"), (10000001, "841978f779dd3808"),
    ):
        events = DUE
        frames = {12300: digest}
        if amount == 4999:
            events += advance(13100, 16)
            frames[14500] = "8717a66db5626dac"
        if amount == 10000001:
            events += click(12700, 494, 410) + advance(13600, 40)
            frames.update({13400: "896987078f5379b7", 25400: "b705922e86ac0891",
                           39000: "7c2c0fd9d8d7a4c9", 145000: "1194cc0225e92013"})
        yield (4, amount), events, frames


def check(exe, game, work):
    for name in SAVES:
        checked_file(game, name, SAVES)
    smoke.check(exe, game, work)
    save_reload(exe, game, work)

    def case(args):
        name, events, frames = args
        run = prepare(game, work)
        print("CASE", name, run.name, flush=True)
        if isinstance(name, tuple):
            number, cash = name
            path = run / f"GAMEFILE.{number:03}"
            data = bytearray(path.read_bytes())
            struct.pack_into("<I", data, CASH, cash)
            path.write_bytes(data)
        trace = play(exe, run, events, frames)
        if name == "collectors":
            assert "rb battle2.mid" in trace
        elif name == (4, 10000001):
            assert "exit 2 4c00" in trace and "rb ED7.GS" in trace
            assert "frame 145000 module 3" in trace
        elif name in ("siege", "continue", "retreat"):
            assert "rb battle3.mid" in trace and "rb bstage.mrg" in trace

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(case, cases()))
