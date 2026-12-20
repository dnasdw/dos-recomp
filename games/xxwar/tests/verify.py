"""Launch the original programs through PLAY's menus."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256

from common.replay import directory
from ..generate import package_assets
from . import smoke
from .scenarios import roads, scenarios
from .smoke import CONTINUE, NEW, load, play

TANG = NEW + [(12200, 154, 45), (15100, 155, 100), (15800, 275, 164)]
ROLL = [(18600, 107, 128), (20400, 128, 146), (21400, 132, 134), (22400, 142, 130)]


def check(exe, game, work):
    smoke.check(exe, game, work)
    run = directory(work, "campaign-")
    package_assets(game, run)
    trace = play(exe, run, TANG, {
        15500: "44e68a089937", 18200: "8576785fd098", 29100: "cc92aacce45d",
    })
    assert "exec ACTCEL.SUN" in trace and "exit 5 4c00" in trace
    source = (run / "WDATA-A.DAT").read_bytes()
    if sha256(source).hexdigest() != "5c0303a17a15fa4d2256794d2bee8009b8df063f693ab0a08da92d6b721e8021":
        raise ValueError("Expected the shipped Qin opening in WDATA-A.DAT")
    fifth = run / "WDATA-E.DAT"
    fifth.write_bytes(source)
    play(exe, run, load(4) + ROLL, {23500: "46fc1cb9ed39"})
    for data, clicks, frames in roads(source):
        fifth.write_bytes(data)
        play(exe, run, load(4) + clicks, frames)
    play(exe, run, CONTINUE[:2] + [(11600, 150, 138)], {
        15000: "c1095974e6a2", 32000: "cd1132f5b7ff",
    })
    for x, digest in ((67, "fabedbf5cf56"), (240, "1ef64be8ca03")):
        play(exe, run, NEW + [(12200, x, 130)] + TANG[3:], {32000: digest})

    play(exe, run, [], {3000: "73be8e1747c2", 11000: "74e1ef86f6d6",
                        53000: "5a27bf6d08fe", 120000: "312fa69a95a7"}, intro=True)
    # A Space after the intro replaces the queued Escape in the guest keyboard.
    save = [(31400, 162, 153, 1, 280), (33200, 193, 121, 1, 310),
            (35100, 260, 156, 1, 215), (36600, 292, 156, 1, 180)]
    trace = play(exe, run, TANG + save, {34500: "964b730bea8b", 38500: "936d384b6708"}, space=6560)
    assert "rb+ WDATA-E.DAT" in trace
    tang = bytearray(fifth.read_bytes())
    assert len(tang) == 11080 and tang[0] == 1
    play(exe, run, load(4), {19500: "d154ee82ed58"})
    tang[38 + 2 * 80 + 42] = 2
    for month, digest in ((1, "8f16df858413"), (12, "2bc4fb637eb3")):
        tang[5] = month
        fifth.write_bytes(tang)
        clicks = [(20200 + i * 1100, 172, 161, 1, 165) for i in range(62)]
        play(exe, run, load(4) + clicks, {88000: digest})

    cases = list(scenarios(source))

    def batch(index):
        folder = directory(work, f"qin-{index}-")
        package_assets(game, folder)
        for data, actions, frames in cases[index::4]:
            assert len(data) == len(source)
            (folder / "WDATA-A.DAT").write_bytes(data)
            trace = play(exe, folder, load(0) + actions, frames)
            assert "rb WDATA-A.DAT" in trace
            if 89500 in frames:
                assert f"exec OVERCEL.SUN  END{data[8]:02}.CEL" in trace
                assert "exit 6 4c00" in trace and "exec ACTCEL.SUN  END.CEL" in trace
                assert "frame 89500 module 0 " in trace
            if 89000 in frames:
                assert "exec OVERCEL.SUN  END13.CEL" in trace and "exit 6 4c00" in trace
            if 88000 in frames:
                assert "exec OVERCEL.SUN  END00.CEL" in trace
                assert "exec ACTCEL.SUN  END.CEL" in trace

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(batch, range(4)))
