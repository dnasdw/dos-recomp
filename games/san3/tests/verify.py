"""Exercise the normal DOS menus, cold loads, city orders and computer campaigns."""

from concurrent.futures import ThreadPoolExecutor
from struct import pack_into, unpack_from

from common import replay
from . import extended, smoke
from .smoke import MENU, NEW, play, prepare


def choices(start, keys, spacing=1100):
    """Submit each numbered choice. E is a blank Enter and Y/N answer prompts."""
    actions = []
    for i, key in enumerate(keys):
        t = start + i * spacing
        if key.isdigit():
            actions.extend([(t, 11 if key == "0" else int(key) + 1), (t + 350, 28)])
        else:
            actions.append((t, {"E": 28, "Y": 21, "N": 49}[key]))
    return actions


LOAD = MENU + choices(14000, "21YE", 1300) + [(20500, 28)]
SAVE = "SANGOKU3.SAV"
GOLD = 540  # Slot one, Beiping: population in hundreds, gold, grain.


def save_campaign(exe, game, work):
    run = prepare(game, work)
    save = run / SAVE
    original = save.read_bytes()
    assert len(original) == 662640
    # Clear just the slot's year in the isolated directory to avoid an overwrite prompt.
    blank = bytearray(original)
    pack_into("<H", blank, 10, 0)
    save.write_bytes(blank)
    # One player, Gongsun Zan, beginner, hide other battles, historical mode.
    setup = NEW + [(20100, 2), (20600, 28), (21600, 2), (22100, 28)]
    setup += choices(23500, "121EEYYE")
    orders = choices(34000, "9") + choices(35400, "121Y")
    trace = play(exe, run, setup + orders, {
        33400: "341013f17a4de95f5657a38fb2fcaea91acfa413cdff59762e4d5a0d9ecd5a83",
        36300: "a8d243e0caabadc449c3dc51f4afcdb026b98b4ff6806e96a9b8df236fabf795",
    }, until=39500)
    data = save.read_bytes()
    assert f"rb+ {SAVE}" in trace and len(data) == len(original)
    assert unpack_from("<HBB", data, 10) == (189, 1, 1)
    assert unpack_from("<HHI", data, GOLD - 2) == (780, 1500, 25000)
    return data


def check(exe, game, work):
    smoke.check(exe, game, work)
    data = save_campaign(exe, game, work)

    def resume(actions, frames, *, saved=data, until=0):
        run = prepare(game, work)
        (run / SAVE).write_bytes(saved)
        trace = play(exe, run, LOAD + actions, frames, until=until)
        assert f"rb {SAVE}" in trace and "rb SNDATA1B.CIM" in trace, trace
        return trace

    trace = resume(choices(22700, "911YNN") + [(37000, 28)], {
        22000: "a7ef963a8eb32d722a49c6859533b5bb3e0b37c317a12cdf31ca324354b1d50a",
        36000: "1efd6153a05b2057d9e507d32967dad3c2bcbc0c1169c8bf2ffa8bc50f45b716",
    }, until=45000)
    assert "exit 3 4c64" in trace and "exit 0 4c00" in trace and "vector 08=f000:0008" in trace

    # The development budget is capped at 100 and cannot exceed the treasury.
    for gold, digest in (
        (99, "4ec9c6f326d71ea01a61f66bd5c5f7c6cfcbd5f941e45cdd05fab670636bdfba"),
        (100, "7a6c8f4ed8df5630954e8adacab95d09e6a79fce44904753421ee68b1ebc6d7d"),
    ):
        saved = bytearray(data)
        pack_into("<H", saved, GOLD, gold)
        resume(choices(22700, "511E") + [(27100, 2), (27300, 11), (27500, 11),
                                        (27700, 28), (28500, 21)], {
            27000: digest,
            28300: "283e8dab1d43a8fbcb88923f96ee4ee4a892c429c55966187a3a817f653bbfd9",
        }, saved=saved, until=30700)

    # Attack city 5 with Gongsun Yue, infantry, one gold and 10,000 grain.
    supplies = [(30400, 2)] + [(t, 11) for t in range(30600, 31400, 200)]
    attack = choices(22700, "14521E1") + supplies
    attack += [(31600, 28), (32600, 21), (35000, 28), (38000, 28), (42000, 28)]
    resume(attack, {
        40000: "b1d0de1338fb7d5395efb50d619eb92ce338c3648af9b77eb8b5e4cd6510ae49",
        50000: "e40d747ee68617eadd9e6607eae8e951b2e196bc3fe08a56f09a3c3c2e38be85",
    })
    trace = play(exe, prepare(game, work), MENU + choices(14000, "3111"), {
        20200: "98451603182a4b843dabdd4a31e70a003f82e4b44053fd32e790ca3b76fac37d",
    })
    assert "rb NAME.16P" in trace
    print("Verified save, cold load, exit, budget limits, battle deployment and officer entry")
    extended.check(exe, game, work, data, LOAD, attack, choices)
    if replay.coverage_dir is None:
        return

    # Send the ruler instead, appoint a governor and delegate combat.
    leader = choices(22700, "14511E1") + supplies
    leader += [(31600, 28), (32600, 21), (35000, 2), (35350, 28), (38000, 28),
               (42000, 28), (47000, 28), (56000, 11), (59000, 9), (60000, 21)]
    leader += [(t, 28) for t in range(64500, 156000, 3000)]
    resume(leader, {
        55000: "43993194f8e217b75353e097268d0811018e2c0fd9d24e11e0f8ca9cab681303",
        156000: "7158cc05c20bc57cf6961c45168ea6ecc7610f503f546e6bd3cac898e2536c8d",
    })
    delegate = [(52000, 11), (56000, 9), (57000, 21)]
    resume(attack + delegate + [(t, 28) for t in range(61500, 93000, 3000)], {
        93000: "2903b69c90a2b7966113caf94ba3052f8d8f06628c0d05cff569c9dc84f3861a",
    })

    def tactics(option):
        # Deploy with zero, then exercise a battlefield command and its prompts.
        actions = attack + [(52000, 11), (55000, option + 1), (56100, 28)]
        actions += [(57200, 21)] if option in (3, 6) else [(57200, 2), (58300, 28), (59400, 2)]
        resume(actions, {
            54000: "7559950bc6ee3561ff4cece4e2da5a5105cd29efc6410f06e71e5d2e6cd2940d",
        }, until=65000)

    def observe(scenario):
        # Select zero players and let the original AI run both sides.
        actions = NEW[:6] + [(15800, scenario + 1), (16300, 28)] + choices(20100, "0121EEY")
        duration = 780000 if scenario == 6 else 240000
        actions += [(t, 28) for t in range(42000, duration, 5000)]
        frames = {780000: "7ae4871429e45c0fd70c9b187e4d21fc38d4598b26ff7a7d1db228eadd9fc987"} if scenario == 6 else {}
        trace = play(exe, prepare(game, work), actions, frames, until=duration)
        assert trace.count(f"rb SNDATA{scenario}B.CIM") >= 2, trace

    def order(command):
        # Each cold start resets all officers and resources to the same values.
        resume(choices(22700, command + "1E1Y1E1Y"), {}, until=34000)

    with ThreadPoolExecutor(max_workers=4) as pool:
        campaigns = [pool.submit(observe, n) for n in range(1, 7)]
        commands = ("11 13 15 16 17 18 21 22 23 24 26 27 28 29 31 32 33 34 36 "
                    "41 42 43 44 45 46 47 52 53 54 61 64 71 72 73 74 81 83 84 92 93 94 95 96")
        list(pool.map(order, commands.split()))
        list(pool.map(tactics, (2, 3, 4, 5, 6, 9)))
        for campaign in campaigns:
            campaign.result()
    play(exe, prepare(game, work), [], {
        60000: "1c76843bf658062a64fdbb9c6129bfcb3f583d7898c10bec2eb46ac779fc5d45",
    }, until=240000, modules="012")
    trace = play(exe, prepare(game, work), [(4000, 1)] + [(t, 28) for t in range(42000, 850000, 3000)], {
        40000: "9a9c4ab306eee40603804dd31b3e4e0d249dc9110714fac52c109d66cf094cb4",
    }, modules="0124", ending=True)
    assert "rb ENDSTIL.DAT" in trace and "exit 4 4c00" in trace and "exit 0 4c00" in trace
