"""Exercise the supplied 1995 saves through the original menus."""

import hashlib
import shutil
import struct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common.dos import dos_file
from . import reference, scenarios, smoke

SAVES = (
    "ca4525a61073f0c95fb631ab4043b42393fd98b7a1fe0759922ac9888e24dbc0",
    "17e4bb06a74e6038eaa3576c7ab4640ec2a824ca08e30623a54da4ee94179744",
    "1893d348b157449e6e5ae313131457f0714b2d40ecde991b5804c1194dbd4c2d",
    "fc4f769764343a5e71b2b706326d5b76ff7fb222de05e63de5668445eda54635",
)
OFFICE = "2a9441af06ffa11d3a2e0be238ee218088b18545907d4a51e098250ef226a80a"


def load(slot):
    return [(33000, 315, 309), (35000, 320, 140 + slot * 20)]


def check(exe, game, work):
    reference.check(game)
    smoke.check(exe, game, work)
    smoke.play(exe, smoke.stage(game, work), [], {
        4000: "97de9ed9c8f44c0b932dbfabbeea5aa251b0fc3b23d771e99e9efbf5f051f33c",
        55000: "7272923840f685c3050d8d4b17751be1f9c9dfb9ce2015cd4b7af23456f7fb89",
        110000: "ef358bd6dce46a708bd6b54628ae364e906304acb719a72887c765978eede831",
    }, opening=True)
    files = [dos_file(game, f"STARSA0{i}.SSS") for i in range(4)]
    if any(not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest() != digest
           for f, digest in zip(files, SAVES)):
        print("Original three save slots unavailable or changed. Skipping dated save tests.")
        return

    def stage():
        run = smoke.stage(game, work)
        for f in files:
            shutil.copyfile(f, run / f.name.upper())
        return run

    run = stage()
    trace = smoke.play(exe, run, load(1) + [
        (39700, 341, 122), (41300, 425, 253), (43200, 318, 155), (44700, 484, 210),
    ], {45600: "0018c8cb2eafc3af4d07be4fbe72e270f9717136f963b2a2a6024f96b2522cfe"})
    assert "rb+ STARSA01.SSS" in trace and "wb+ STARSA05.SSS" in trace, trace
    assert (run / "STARSA05.SSS").read_bytes() == files[1].read_bytes()
    trace = smoke.play(exe, run, load(5), {41000: OFFICE})
    assert "rb+ STARSA05.SSS" in trace, trace

    for slot, x, y, digest in (
        (2, 383, 87, "656d77a8654ffecf856604b53ad5141e1ead507a2955bcd6d1dbebcc7253c180"),
        (3, 520, 140, "c1b6787119146773844b9cab1e8cf61986e2ca86e2400127909e5855df57d899"),
    ):
        trace = smoke.play(exe, stage(), load(slot) + [(41800, 341, 122), (44000, x, y)],
                           {46000: digest})
        assert f"rb+ STARSA0{slot}.SSS" in trace, trace
    print("Verified January save/reload, May schedule and July city map")

    # Ask the secretary for a week off. RUN returns to STAROPEN to resolve
    # the schedule, including a bowling event during the May replay.
    for slot, end, digest in (
        (1, 92000, "80e84b0f208064a63e43131cd1c9d6da23a37d7706c48ba4cccac3b36867df4a"),
        (2, 140000, "16d3462142b86a471e95fa717ceb9044c4a7c5bdb17e430e50ff83f66416247f"),
        (3, 140000, "27acb90a911864ea44d3d60375751dd3a95259d3ecc7287bd472d40f31501cfd"),
    ):
        run = stage()
        clicks = load(slot) + [(41800, 340, 125), (45000, 200, 130), (47000, 108, 37)]
        clicks.extend((t, 310, 162) for t in range(51000, 82000 if slot == 1 else 134000, 2000))
        trace = smoke.play(exe, run, clicks, {end: digest})
        assert trace.count("load 0") == 2, trace
        if slot == 2:
            assert "rb BOWLING.ARB" in trace, trace
        else:
            assert trace.count("load 1") == 2, trace
            data = (run / "STARSAVE.SSS").read_bytes()
            assert int.from_bytes(data[0x24A:0x24C], "little") == (4 if slot == 1 else 28)
    print("Verified January and July week changes and the May bowling event")
    extended(exe, stage)


def extended(exe, stage):
    cases = [*scenarios.weeks(), *scenarios.office(), *scenarios.city()]
    frames = {}
    for line in Path(__file__).with_name("frames.txt").read_text().splitlines():
        name, time, digest = line.split()
        frames.setdefault(name, {})[int(time)] = digest
    assert set(frames) == {case.name for case in cases}

    def play(case):
        run = stage()
        actions = case.actions
        if case.slot:
            scenarios.prepare(run, case)
            actions = load(case.slot) + actions
        try:
            trace = smoke.play(exe, run, actions, frames[case.name], exiting=case.name == "exit")
            if case.slot:
                assert f"rb+ STARSA0{case.slot}.SSS " in trace, trace
            if case.cash is not None:
                data = (run / "STARSAVE.SSS").read_bytes()
                high, = struct.unpack_from("<h", data, 0x192)
                low, = struct.unpack_from("<h", data, 0x1BA)
                assert high * 30000 + low == case.cash - 8000
            if case.name == "ending1":
                assert trace.count("load 1") == 2 and "rb STARFONA.MKB" in trace
            if case.name == "ending2":
                assert "rb STARFONA.MKB" in trace and "frame 310000 module 0" in trace
        except Exception as exc:
            raise AssertionError(f"{case.name} in {run}") from exc

    # Each replay has its own binary, saves, frames and coverage bitmap.
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(play, cases))
    print(f"Verified {len(cases)} additional office, city, weekly and ending replays")
