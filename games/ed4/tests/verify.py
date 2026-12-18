"""Exercise the original launcher, overlays and map scripts on a clean copy."""

import struct

from common.replay import replay

from .extended import check_more
from .saves import checkpoint, decode, encode
from .smoke import BOOT, check_frame, frame, key, keys, opening, prepare, resume


GRAVE = "255e0a9d0b274746d73e9fd454123209a3e3cba61f59d21c7c99b020d4316730"


def check(exe, game, work):
    run = prepare(game, work)
    events = BOOT + frame(160000)
    events += "".join(key(160000 + i * 300, 28) for i in range(1060))
    events += frame(479000) + key(480000, 1)
    events += "".join(key(481000 + i * 500, 80) for i in range(5))
    events += frame(483500)
    # Other > Exit > save suspended game.
    events += key(484000, 28) + keys(485000, [80] * 3, 450)
    events += key(487000, 28) + frame(488000) + key(489000, 28) + frame(491000)
    trace = replay(exe, run, events, timeout=180)
    opening(run, trace)
    assert "CD play 37 " in trace and "CD play 36 " in trace
    check_frame(run, trace, 160000, 5, "9aaba9a328fb79bafd43edafa39bf48dfa02e0b02c4bec25cc904602c00ff81c")
    check_frame(run, trace, 479000, 5, GRAVE)
    check_frame(run, trace, 488000, 5, "172daa97609f97d50baf51d4c3aafa9bd56d7edda99435d84ff096f13592d98b")
    assert "wb+ SAVE/ED4_S99_.DAT " in trace and "exit 5 4c00" in trace
    record = decode((run / "SAVE/ED4_S99_.DAT").read_bytes())

    trace = resume(exe, run, record, key(22500, 80, 1900) + frame(25000))
    check_frame(run, trace, 22000, 5, GRAVE)
    check_frame(run, trace, 25000, 5, "bfde4c2eb9b844ef61c3413498bb6d73c933f51365f98a1aed3b04e1758b3356")

    # Magic, inventory, equipment and formation.
    events = keys(23000, [1, 28]) + frame(24000)
    events += keys(24500, [1, 80, 28]) + frame(26000)
    events += keys(26500, [1, 80, 28]) + frame(28000) + key(28500, 28)
    events += keys(29500, [1, 1, 80, 28]) + frame(32000)
    trace = resume(exe, run, record, events)
    check_frame(run, trace, 26000, 5, "15a32361b6e5b85618f290af3b762a8de375faea67f1ea423069f5db9f0b60be")
    check_frame(run, trace, 28000, 5, "080cb2288bebe91cde2753f878a8894362018b0650ac2ecb3b473f6c3301198f")
    check_frame(run, trace, 32000, 5, "abd8350a55c7087592fac46def781e88b909301d7eaaa24675120d7e371c3a34")

    # Change the combat control mode through the tactics menu.
    events = keys(23000, [1, 80, 80, 80, 80, 28]) + frame(26000)
    events += keys(26500, [28, 80, 28]) + frame(28500)
    events += keys(29000, [1, 1, 1]) + frame(31000)
    trace = resume(exe, run, record, events)
    check_frame(run, trace, 26000, 5, "b93f9bd7bc83341220122887ae0039893bbd36d29f2a418e942a6f906aec4dc8")
    check_frame(run, trace, 28500, 5, "57db9fbfb26e3d803a00cadebd73095b0e2584194fcc79846bafd637a9094025")

    # Load the original state from a numbered slot.
    (run / "SAVE/ED4_S000.DAT").write_bytes(encode(record))
    events = key(23000, 1) + keys(23500, [80] * 5, 400)
    events += keys(26000, [28, 28], 1000) + frame(28000) + key(29000, 28) + frame(30000)
    trace = resume(exe, run, record, events)
    assert trace.count("rb SAVE/ED4_S000.DAT ") == 2
    check_frame(run, trace, 30000, 5, GRAVE)

    # Delete that slot and verify the empty first row after confirmation.
    events = key(23000, 1) + keys(23500, [80] * 5, 400)
    events += keys(26000, [28, 80, 28], 1000) + frame(29000)
    events += key(30000, 28) + frame(31000) + key(32000, 28) + frame(33000)
    trace = resume(exe, run, record, events)
    assert not (run / "SAVE/ED4_S000.DAT").exists()
    check_frame(run, trace, 31000, 5, "565af5257642f4ff74a28e88bb31ed40fa5e19d19fc90ad0fc51d20717c8e9a6")
    check_frame(run, trace, 33000, 5, "98cf9783321c46244d7ff8d3bec56d7732bdd70ebbf4504bd9d62bd931bf7c6f")

    # AT08100, script state 25 starts the guardian encounter.
    battle = checkpoint(game, record, 0x33, 25)
    battle[0x20:0x25] = bytes((0xCF, 0x27, 6, 6, 6))
    battle[0x26:0x28] = bytes((6, 6))
    for hp in (1, 64):
        battle[0x6A6] = hp
        trace = resume(exe, run, battle, keys(23000, [28] * 48, 400) + frame(45000))
        assert "CD play 20 " in trace and "CD play 27 " in trace
        check_frame(run, trace, 45000, 5, "40734705a8e9469b289822395a88766e1e4b099fbaa20ad82300b97c64426ff7")

    # High-level victory returns to the map and awards 49 Pisc.
    struct.pack_into("<BB4H", battle, 0x6A0, 50, 50, 999, 500, 999, 500)
    battle[0x6AA:0x6B2] = bytes([230] * 8)
    trace = resume(exe, run, battle, keys(23000, [28] * 151, 400) + frame(83300))
    assert trace.count("CD play 13 ") == 2
    check_frame(run, trace, 83300, 5, "6c86fdf497584f11daa95b0ccb9110b39a95d2c10f2e213772750b726a1c1a4b")

    # The first spell costs 6 MP. At 5 MP the game rejects it, so choose
    # the second spell (4 MP). Check the spell list and remaining MP.
    for mp, scans, menu, result in (
        (5, [28, 80, 28, 28],
         "cdffaaa52741fe1b55c351f8e882ee5ea357f1e4129e234c15588bcbb4c33a32",
         "0839cc4617f8c28cd117e945055f63218c11740776b6e4bb7ab30879f08bd6e5"),
        (6, [28, 28],
         "e6ffc7f09c608d27fa959e036eeffaa816f7cf6023a3932e6c39d2a6d69f7de8",
         "e33a540244fc2a9c3cc63d41ab3e7a06fdab8eeab4e5d61c13e099b52b73838a"),
    ):
        struct.pack_into("<H", battle, 0x6A8, mp)
        events = keys(40000, [80, 80, 28], 650) + frame(41800)
        events += keys(41950, scans, 650) + frame(49500) + frame(56000)
        trace = resume(exe, run, battle, events)
        check_frame(run, trace, 41800, 5, menu)
        check_frame(run, trace, 56000, 5, result)

    # Map zero branches on local flag 7. Only the set case calls 38E0:17CC.
    branch = checkpoint(game, record, 0)
    trace = resume(exe, run, branch, frame(23000))
    assert "overlay 7 " not in trace and "CD play 6 " in trace
    branch[0x430] = 128
    trace = resume(exe, run, branch, frame(24000))
    assert "CD play 58 " in trace and "overlay 7 " in trace

    # EN01100 stage 100 uses a different far callback to start the credits.
    ending = checkpoint(game, record, 0x6080, 99)
    trace = resume(exe, run, ending, keys(23000, [28] * 24, 400) + frame(34000))
    assert "CD play 57 " in trace and "overlay 7 " not in trace
    check_frame(run, trace, 34000, 5, "38566b1a4ae38e1cf5c62953419f6d1ba7081dad8a6f9c5e5243643bfd92f297")
    ending[0x435] = 100
    events = frame(85000) + frame(165000) + frame(330000) + key(380000, 28) + frame(390000)
    trace = resume(exe, run, ending, events)
    assert "CD play 57 " in trace and "CD play 3 " in trace and "exit 7 4c00" in trace
    check_frame(run, trace, 165000, 7, "3c656d4cd434338a22a222c823789a06e0641ac7f8f5b90ac34ef62f22e7da29")
    check_frame(run, trace, 330000, 7, "00c61aa9a0a9f374cfcc555f13c4b9fa7a236aec08674b296a9d82a0322861d8")

    check_more(exe, game, run, record)

    # Title settings and clean exit without starting a new game.
    events = keys(15500, [80, 80, 28]) + frame(17500)
    events += keys(18000, [77, 80, 77]) + frame(19700) + key(20000, 1) + frame(20800)
    events += key(21200, 80) + key(22000, 28) + frame(24000)
    trace = replay(exe, run, events)
    assert "exit 4 4c00" in trace
    check_frame(run, trace, 17500, 4, "23b25ad9584b2085669bbffbb667d17eb740bd7abcd07ad1e64f13cd4f4febae")

    # Continue falls back to the persistent checkpoint if no suspend exists.
    (run / "SAVE/ED4_S00_.DAT").write_bytes(encode(record))
    trace = replay(exe, run, frame(15000) + key(15500, 28) + frame(22000))
    assert "rb SAVE/ED4_S99_.DAT failed" in trace
    assert trace.count("rb SAVE/ED4_S00_.DAT ") == 2
    check_frame(run, trace, 22000, 5, GRAVE)
    print("Verified ED4 startup, saves, menus, combat, map callbacks and credits")
