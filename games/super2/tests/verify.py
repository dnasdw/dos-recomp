"""Normal starts and menu-loaded saves. DOS comparisons run separately."""

import os
import shutil
from concurrent.futures import ThreadPoolExecutor

from common import replay as runs
from common.dos import checked_file

from ..generate import package_assets
from . import campaign
from .controls import (
    BATTLE,
    HERB,
    LOAD,
    MOVE,
    SETTINGS,
    SWORD,
    SYSTEM,
    USE_ITEM,
    auto_turn,
)
from .smoke import BOOT, TITLE, click, frame, key

SAVES = {
    "FILE.IND": "601fdfd6affb87f0e87e2420e2c38011991e7be8b459046331fc5d0e78bb04c0",
    "UJ09.SAV": "9ac6b2ca7e8b6399acec9d19593c18bc3d1c5e613060ad3b783792655baae6ba",
    "UJ10.SAV": "f6ba31860d07a26f05951801a04d2c895d624af9cfcceb7f286bfd243ea80887",
}
# One side starts at 1 HP. Turn three adds a unit to the automatic save.
BATTLES = {"leader": range(1), "party": range(6), "enemy": range(6, 20)}


def cases():
    for name in BATTLES:
        first = BATTLE + "".join(auto_turn(t) for t in (0, 6000, 13000, 20000))
        yield name, first
        yield name + "-long", first + "".join(auto_turn(t) for t in range(29600, 86500, 8000))

    yield (
        "start",
        (
            BOOT
            + click(3000, 312, 298)
            + click(3400, 328, 279)
            + click(3600, 337, 420)
            + key(4200)
            + key(4700)
        ),
    )
    yield "dialogue", LOAD + click(3380, 320, 355) + key(4780) + key(5300)
    yield "save1", SETTINGS + click(6660, 321, 250) + click(7000, 320, 104)
    yield "unit", SYSTEM + click(6200, 320, 215) + click(6600, 315, 218)
    yield "turn", SYSTEM + click(6200, 320, 310) + click(6500, 395, 108)
    yield "ai", BATTLE + auto_turn(0)
    yield (
        "options",
        (
            SETTINGS
            + click(6650, 320, 280)
            + click(7000, 320, 175)
            + click(7480, 235, 269)
            + click(7660, 230, 298)
            + click(7840, 230, 330)
            + key(8250)
        ),
    )
    yield (
        "equip",
        (
            BATTLE
            + click(5400, 338, 190)
            + click(5800, 300, 190)
            + click(6180, 526, 169)
            + click(6500, 580, 169)
        ),
    )
    yield "herb", HERB
    yield "hp1", USE_ITEM
    yield "hp80", USE_ITEM
    yield (
        "strike",
        MOVE
        + click(6990, 385, 143)
        + click(7330, 386, 222)
        + click(7820, 378, 277)
        + click(8280, 350, 144),
    )
    yield "sp4", SWORD
    yield "sp5", SWORD


# Reviewed XRGB frame captures. The last tick in each case is its final check.
FRAMES = {
    "leader-long": {
        39400: "6707a343de9532adcd478041499734ceb0a7c4a3d95221cbfb4bae5e29fe7109",
        66000: "a98a005a46be83c15da5eba568c2fe9a99d83c1f676557610dcfc4c017766cc5",
        93000: "a98a005a46be83c15da5eba568c2fe9a99d83c1f676557610dcfc4c017766cc5",
    },
    "enemy-long": {
        39400: "b9811fac4226d46e15c532e2b2b7a42676c738b7f8ec0c7d9739c51f52108fcd",
        66000: "2726b75dff160e178f2f934aa402c623725aae5b11fad11045c32959cf99822a",
        93000: "8d04805e33107dff81bb11ef8cf9511b654ba4651fef48d6c6d4e3b90418b6f0",
    },
    "party-long": {
        39400: "fc1263f4a4edbfd767b1705f825aebe446329fa005caeec6ee7ff738100065ff",
        66000: "d1fd381e5a83e66bf05a640569399ff3b482fbf62267a735fa3e7afb18dc3179",
        93000: "658fff355cc8c5209314fdd569fe66b66d7d5727bba0327af88d6b9d1899ba4b",
    },
    "start": {
        4100: "bc23252f16320e04c63b7cc22aff3f4e99b338fef3ae03bd522389890152f6f2",
        6100: "a64110340c4827b05ef8d29f82746eda3190f0361130a5743c1c052f29d4368c",
    },
    "dialogue": {
        3200: "b0dc9c3a346b10e11e93217629eab4243c416c2e1fae44a86122a0d67b39b636",
        5700: "c89c64bf05939fd2384bc605ea8af515e0c73bbdd47d93b1d4bc87c0a530fa6d",
    },
    "save1": {
        4500: "daae98d8fa07ddc1630a76db312d44895c6c5a4ea2685429248de06d169ad84f",
        5300: "b60bd772ad635b38571ba3388d3ce48f438eb7231982a8572bdbeefbf42fdc6f",
        6900: "d0d9f40842a59acdbcc72c9b750caf1a4befc1bc13c5150bc74a3ce191c688c9",
        7400: "e4700ad7174c90c6599f31126162dbe516372d672d840f11f8ce5acd69d7222c",
    },
    "cold": {
        4500: "daae98d8fa07ddc1630a76db312d44895c6c5a4ea2685429248de06d169ad84f",
        5300: "b60bd772ad635b38571ba3388d3ce48f438eb7231982a8572bdbeefbf42fdc6f",
    },
    "unit": {
        6900: "45f2e9d85d1250c4a0bd5a77dc41c032c5295fb980c9de6918781a4716075360",
    },
    "turn": {
        8100: "a6cd1db2ea86494cae1983dc0916c360ba666efedbd57b1ff3acac7753ed2a0d",
        9300: "80d0fa2c977464fc99db804097918b0ccbf0a5af61d59fd6a8ffe93bd0e3604a",
    },
    "ai": {
        7000: "22f395d0a63e953ffb7506f593bffba86561e2c1164d2473c5ba6981d2c0d916",
        9500: "2072251ed9bcb72af79db980a4b4296cad5353fd84d89d9d37de378de85c30c1",
    },
    "options": {
        8110: "7b39c4425b2b76822bec9253848532c558a2a977ea698b05895d63c167f1d6df",
        8500: "3012a2c91ccbfbcf50dfec9b8674533e49e5480d73a8f18566fb1130980241cc",
    },
    "equip": {
        6400: "23dbb834a72f5e0a148e7fcaf3680de0d6caa308b1decba64b4d3442b3891c04",
        6900: "89c6186c3f66d51756505ab9664a91ab2fe1d7142499c3e6fb6cb1dd81e0446f",
    },
    "herb": {
        6100: "34a74bedf95b7c2e3afe0b21333d06b759bff70b75754031c9e37ac21ea8bdea",
        7050: "68c66bd7123d77f13cb42f84ad06708f26304d40aefbf213984674007470d9f1",
    },
    "hp1": {
        6100: "6559ef05bbba4d44fbbacfcc944a6843d4461dd335db5a9349733a37de676130",
        7400: "4bd101b95d76e2ec914da3477714e9908e121164e56be8d87472b5242bf8fa78",
        10350: "61c3eb5357dec683872a861f8706ad41731fb8ec609374c5acaad0aa0d2cc26c",
    },
    "hp80": {
        6100: "34a74bedf95b7c2e3afe0b21333d06b759bff70b75754031c9e37ac21ea8bdea",
        7400: "4bd101b95d76e2ec914da3477714e9908e121164e56be8d87472b5242bf8fa78",
        10350: "61c3eb5357dec683872a861f8706ad41731fb8ec609374c5acaad0aa0d2cc26c",
    },
    "leader": {
        8100: "88ccd71dc44bbdd8e850754a645dd9e2a682ad5480692d3d8f33cdb77e5afb8d",
        15500: "fc6c663443a44a1df79b5c97a1e696869ea7cbbc77965006ec9c95cc37e18b2a",
        21100: "82de25c4242f8d3cd389076f15372eed5efb185cb147080c98f403ac6921b412",
        29500: "53c8c2dcc35d0f9d72961abad0b8259ee3af306c76eec8a0e1b16b2fc9e8483c",
        31000: "33b3ed77903890100e7b303bce949be7bd034cae319bb174baca00cfa5b1f5ec",
    },
    "enemy": {
        8100: "3a1c51bae6499b3446bc4c3bc7873712c9ca6c78c7762b3789843bc91cdf2e1f",
        15500: "cb1eb6378dc330c9a28aaf1f3218e6f1bc1b4d4948fcdfcb25e5bcfc1f49f5b8",
        21100: "e3ed521716db6b1ba606c373b4f8b0c8465db5f24b43221c6f84f3e19ca97e33",
        29500: "4bd05d7196f79698431da8af694de2eb6da107e97c9870aa78d92290305d08c8",
        31000: "19c0fc23338f84e395ec46ac4a074daba3e36e6267a0ec81597b7e59b03b970d",
    },
    "party": {
        8100: "628ceb0a1e2a2862265c3607f2b89170cf494d4fa5f4e5e3716bd893eae452d7",
        15500: "59a8d21a9228fa5f41c6ecc37ed4962484d04b34f849f57d45a202f955ac9efb",
        21100: "76c8b89521fb30e82f7bcc113ad8da13c9ad6ac690542ffe82eb03c8f32d7eb3",
        29500: "dcc9b24d0f848f72946937afb41ed8b9153ac179c8f5908703b82d1cfd293d8a",
        31000: "be6eef6fbe18fcd8f26b70549b8263c426b2463bc15210d4841f347f3c8b7b9e",
    },
    "strike": {
        5600: "8da4e3165647896e46b9ad8c37acc2bd9373666627baad50c9ee82834354906c",
        7600: "12ba872f899992cde629a29413067da3fddf0fdd3a3141612dbd9134b1081144",
        9200: "f1aea0484c5a2be09d19a83eecd4354f9bef29a1dbbf400af8f3bdddd724daa9",
    },
    "sp4": {
        7500: "96f3738c5fea3c5de76427ff1d0c043297ce49d1e1577908d7895929bc46d796",
        7850: "16850f092e57d7e9fecd85fd388af4a260a6d96c181aa1a75bc33c74523c1f2b",
    },
    "sp5": {
        7500: "5b07be407864b3a0a44d28658f45094049b65b662835fb38065e32a39b5e21c8",
        7850: "10a6b890dcf8e8c2c24bb515007e3aa14d0807be7822503d23d1eaa1f1487fd8",
    },
}


def play(exe, run, name, events):
    expected = FRAMES[name]
    stop = max(expected) + (5 if name.endswith("-long") else 50)
    lines = events.splitlines() + [f"{tick} f" for tick in expected]
    lines.sort(key=lambda line: int(line.split()[0]))
    trace = runs.replay(exe, run, "\n".join(lines) + f"\n{stop} q\n", timeout=720 if stop > 50000 else 300)
    track = 3 if name == "start" else 2
    if (
        f"exit 0 tick {stop}" not in trace
        or f"first={track}" not in trace
        or "midi=0 " in trace
    ):
        raise AssertionError(trace)
    if (name in BATTLES or name in ("turn", "ai", "strike")) and "pcm=0 " in trace:
        raise AssertionError(trace)
    frame(run, 2400, TITLE)
    for tick, digest in expected.items():
        frame(run, tick, digest)
    print(f"Verified SUPER2 {name}", flush=True)


def check(exe, game, work):
    saves = {name: checked_file(game / "SAVE", name, SAVES) for name in SAVES}
    root = runs.directory(work, "suite-")
    assets = root / "assets"
    package_assets(game, assets)

    def stage(src, dest):
        # Share only immutable assets within this fresh copy.
        if str(src).lower().endswith((".iso", ".ogg", ".bin", ".cel")):
            try:
                return os.link(src, dest)
            except OSError:
                pass
        return shutil.copyfile(src, dest)

    def stage_run(name):
        run = root / name
        shutil.copytree(assets, run, copy_function=stage)
        battle = name.removesuffix("-long")
        if name != "start":
            for filename, data in saves.items():
                if name in ("sp4", "sp5") and filename == "UJ10.SAV":
                    # Second unit's current ST. Skill cost is five.
                    data = bytearray(data)
                    data[0x2FA] = int(name[-1])
                if name in ("hp1", "hp80") and filename == "UJ10.SAV":
                    # First unit at minimum or full health before using a herb.
                    data = bytearray(data)
                    data[0x1CF] = int(name[2:])
                if battle in BATTLES and filename == "UJ10.SAV":
                    data = bytearray(data)
                    for unit in BATTLES[battle]:
                        hp = 0x1CF + unit * 0x127
                        data[hp : hp + 2] = (1).to_bytes(2, "little")
                (run / "SAVE" / filename).write_bytes(data)
        return run

    def verify_campaign(case):
        campaign.run_case(case, exe, stage_run(case[0]), saves["UJ10.SAV"])

    def verify(case):
        name, events = case
        run = stage_run(name)
        play(exe, run, name, events)
        if name in ("hp1", "hp80"):
            slot = (run / "SAVE/uj01.sav").read_bytes()
            if int.from_bytes(slot[0x1CF:0x1D1], "little") != 80:
                raise AssertionError("Herb did not restore HP to the unit maximum")
        if name.endswith("-long"):
            turn = 9 if name == "party-long" else 4
            if (run / "SAVE/FILE.IND").read_bytes()[479] != ord(str(turn)):
                raise AssertionError(f"{name} expected turn {turn}")
        if name in BATTLES:
            auto = (run / "SAVE/UJ10.SAV").read_bytes()
            index = (run / "SAVE/FILE.IND").read_bytes()
            hp = int.from_bytes(auto[0x1CF:0x1D1], "little")
            if (
                len(auto) != 12050
                or index[479:480] != b"3"
                or hp != (80 if name == "enemy" else 22)
            ):
                raise AssertionError("Unexpected palace auto-save at turn three")
        if name == "save1":
            slot = (run / "SAVE/uj01.sav").read_bytes()
            index = (run / "SAVE/FILE.IND").read_bytes()
            if (
                len(slot) != 11755
                or index[:50] != saves["FILE.IND"][450:]
                or index[50:] != saves["FILE.IND"][50:]
            ):
                raise AssertionError("Slot one or its directory record changed")
            play(exe, run, "cold", LOAD + click(3380, 320, 104) + key(4950))

    expanded = list(campaign.suite())
    parents = [case for case in expanded if case[0] not in campaign.PARENTS]
    children = [case for case in expanded if case[0] in campaign.PARENTS]
    with ThreadPoolExecutor(max_workers=min(12, os.cpu_count() or 1)) as pool:
        original = [pool.submit(verify, case) for case in cases()]
        list(pool.map(verify_campaign, parents))
        list(pool.map(verify_campaign, children))
        for task in original:
            task.result()
    if runs.coverage_dir:
        from . import paths

        return paths.check(exe, game, runs.coverage_dir)
