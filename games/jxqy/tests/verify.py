"""Menu loads, save round trip and gameplay on private copies."""

from common.replay import replay
from .campaign import campaign, opening, repeat
from .smoke import LOAD, events, frame, smoke, stage


def round_trip(exe, run):
    # Move south, save to the first slot and leave through the WPS97 screen.
    save = run / "SAVE0.DAT"
    before = save.read_bytes()
    trace = replay(exe, run, events(
        *LOAD, (38500, 80, 400), (39500, 1), (39900, 80), (40100, 80), (40300, 80),
        (40500, 28), 40900, (41100, 28), 41500, (41600, 1), (42000, 72),
        (42500, 28), 44000, (46500, 28), 51000,
    ))
    after = save.read_bytes()
    assert "exit 1 code 0" in trace and "rb+ save0.dat " in trace
    assert len(after) == 17266 and before[1106:1112] != after[1106:1112]
    assert frame(run, 40900) == "16b10235126d705c5b383b756213f581bcc4c4a923955b7134afd96141d48db0"
    assert frame(run, 44000) == "464238a50b3d413d87b7895a4b633b68b339daa7c4e9dbb3782edd134484cf55"
    saved = frame(run, 41500)

    # Cold launch, check the saved position and inspect the hero's equipment.
    trace = replay(exe, run, events(
        *LOAD, (38700, 28), (39300, 28), 39800, (40200, 28),
        (41100, 1), (41700, 80), (41900, 28), 42400,
    ))
    assert "rb save0.dat " in trace and "rb face.inf " in trace
    assert frame(run, 38000) == saved == frame(run, 42400)
    assert frame(run, 39800) == "a76740797ecbd4b180686de8d96bd664d3ab03fd2d3c6409846377b29b3d1ded"
    print("Restored position", saved)


def check(exe, game, work):
    run = stage(game, work)
    smoke(exe, run)
    round_trip(exe, run)
    for index in range(1, 5):
        trace = replay(exe, run, events(
            *LOAD[:-2], *repeat(30300, index, 200, 80), (31600, 28), 39000,
        ))
        assert f"rb save{index}.dat " in trace and "rb map.dat " in trace
        print(f"Original slot {index + 1}", frame(run, 39000))
    campaign(exe, game, run)
    opening(exe, run)
