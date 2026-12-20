"""Turn, combat and ending cases entered through Continue."""

import re
import struct

from .smoke import replay, SYSTEM, check_frame, click, frame, key, load, stage


def prepare(run, name, units):
    data = bytearray((run / name).read_bytes())
    assert len(data) == 3692 and data[108:114] == b"Troop:" and data[3234:3240] == b"PCmdr:"
    # Each 130-byte troop has a 20-byte header and five 22-byte units.
    fields = {"x": 0, "y": 2, "hp": 6, "wp": 8, "flags": 20}
    for troop, changes in units.items():
        start = 0x86 + 130 * troop
        for field, value in changes.items():
            struct.pack_into("<H", data, start + fields[field], value)
    (run / "GAME1.DAT").write_bytes(data)


def advance(start, stop):
    return "".join(key(ms, 1 if ms % 4000 == 0 else 28) for ms in range(start, stop, 400))


def check(exe, game, work):
    run = stage(game, work)
    # End the player's turn, wait for enemy movement, then move the rider.
    events = (SYSTEM + click(8500, 380, 190) + click(9100, 372, 121) + frame(14001)
              + frame(20501) + key(22000, 28) + key(23100, 28) + click(23700, 408, 184)
              + key(24400, 75) + key(24800, 75) + key(25200, 72) + frame(25600)
              + key(26000, 28) + frame(27000))
    replay(exe, run, events)
    for ms, digest in ((14001, "a823d93a1eb79699"), (20501, "c52e26f55b114cbd"),
                       (25600, "e07699349775aeda"), (27000, "5dade739f071fcc6")):
        check_frame(run, ms, digest)

    # Bring the enemy commander within one square and attack north.
    prepare(run, "GAME1.DAT", {0: {"flags": 1}, 8: {"x": 9, "y": 2, "hp": 1}})
    duel = (load() + key(8500, 28) + click(9200, 412, 206) + key(10000, 72)
            + key(10500, 28) + click(12500, 310, 165))
    trace = replay(exe, run, duel + frame(13000) + frame(19500))
    samples = re.search(r"OPL \d+ PCM (\d+) peak", trace)
    assert "rb SPCM.BND" in trace and samples and int(samples[1]) > 10000
    assert len(set(re.findall(r"^PCM (\w+) 256$", trace, re.M))) >= 2
    check_frame(run, 13000, "f8dae52f52b587be")
    check_frame(run, 19500, "c60abcb1e975ca40")

    # Turn seven with three enemy commanders already defeated. Reuse their
    # records from the post-battle checkpoint, retaining the active opponent.
    slot = run / "GAME1.DAT"
    data = bytearray(slot.read_bytes())
    fallen = 0x72 + 130 * 9
    data[fallen:fallen + 390] = (run / "CHEC02OK.DAT").read_bytes()[fallen:fallen + 390]
    data[2] = 7
    slot.write_bytes(data)
    events = (duel + "".join(key(t, 28) for t in range(18000, 41000, 400))
              + frame(42000) + click(42500, 615, 322) + click(43500, 248, 219)
              + frame(44500) + click(45000, 283, 260) + click(47000, 618, 370) + frame(58500))
    trace = replay(exe, run, events)
    assert "rb+ GAME6.DAT" in trace and "rb STAGE02.BND" in trace
    assert struct.unpack_from("<HH", (run / "GAME6.DAT").read_bytes()) == (2, 0)
    check_frame(run, 42000, "45ed2098b935c95f")
    check_frame(run, 58500, "f281c291c2428447")

    # Reverse the HP advantage and follow the defeat back to the prologue.
    run = stage(game, work)
    prepare(run, "GAME1.DAT", {0: {"flags": 1, "hp": 1}, 8: {"x": 9, "y": 2}})
    replay(exe, run, duel + advance(18000, 30000) + frame(30200))
    check_frame(run, 30200, "d3e6a89b8c24daee")

    # Turn 11, episode 22. Place the rider west of the one-HP final boss.
    prepare(run, "CHECEND.DAT", {0: {"x": 24, "y": 3}, 8: {"hp": 1}})
    events = load() + key(8500, 28) + click(9200, 373, 206) + key(10000, 77) + key(10500, 28)
    for ms in range(14000, 110000, 400):
        events += key(ms, 28)
        if ms in (50000, 90000):
            events += frame(ms + 150)
    events += frame(110000) + frame(145000) + frame(230000) + frame(300000)
    events += frame(400000) + key(401000, 28) + click(402000, 360, 155) + frame(405000)
    trace = replay(exe, run, events)
    assert "rb KHEND.CMD " in trace and "rb END_.CGA " in trace
    check_frame(run, 145000, "40db6e0e83f08a15")
    check_frame(run, 230000, "696e4d4ba3e6def0")
    check_frame(run, 300000, "49c3e7c0977d12bb")
    check_frame(run, 50150, "e4831d1ac55bd75b")
    check_frame(run, 90150, "900f79310aaf488e")
    assert "exit 2 status 128" in trace and "rb TERM.CGA" in trace and "exit 3 status 0" in trace
    print("Turn change, movement, duel and prepared ending passed.")
