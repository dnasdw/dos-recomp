"""Make test records from a real village save and replay them via Continue."""

import hashlib
import random
import re
import struct
from functools import reduce
from operator import xor

from unicorn import UC_ARCH_X86, UC_MODE_16, Uc
from unicorn.x86_const import (
    UC_X86_REG_CS,
    UC_X86_REG_DS,
    UC_X86_REG_ES,
    UC_X86_REG_SP,
    UC_X86_REG_SS,
)

from common.dos import checked_file
from common.replay import replay

from ..generate import HASHES, member
from .smoke import frame, key


# CD sequence and SHA-256 of the ordered 640x400 frames for each replay.
EXPECTED = {
    "chapter-map": ((3, 25), "4aa320daa5be238a18cf12f3ad6ff67ba142fc370d09801b86ca4d4e1c27dda5"),
    "cards": ((3, 36), "6bf78015b0c4d40f355d505d1cdfc43e92654be6b994eb173deca91da6c31bf7"),
    "hill": ((3, 50), "0a2742aed9348526e60c3cb331d71a3ff5a7a4858523a5580859ff24cd380da7"),
    "scene-1000": ((3, 30), "92f62ae90680699b77260af8d4885583f87d662fd36050dc6a09be03cbba927c"),
    "scene-4000": ((3, 40), "f235181f31cc63d0357feafa734564cc71c053b9d0be25db44f506c5a7973e86"),
    "scene-5068": ((3, 14), "49351e879a6c65af4aa2310878c5213defdbd4ffd2942fced606a264609fec66"),
    "scene-6057": ((3, 14), "d0b759bed71fc56b00d1a643864e5355ee4f51d3c3f725631b8b835c6d92dec2"),
    "scene-7000": ((3, 6, 46), "b0e48577d37b8b55593360d160d81baff31c8cfe8c33874a2f18bf8ca31301d5"),
    "scene-8012": ((3, 58), "8a9bb2b8f0cdd32c80f44af4986e9d0ee9084264c8994ab3119c32df540426ec"),
    "equipment": ((3, 5), "70c7fb9deaf78c14a91d80782429e75463493477e6225b788fe083082b74c1bc"),
    "tactics": ((3, 5, 8), "648336a32a46f306aef63e626facfed0b2509e8f8ef1d7ee85662b727e687869"),
    "defeat": ((3, 5, 8, 22, 5), "f3ca6c6683cc2def8119eb96eea9aaa5ea740fdeff0614b85a9752916d296d0e"),
    "victory": ((3, 5, 8, 10, 5), "1f6cd6eca3a312faaac2371384f0ce646b703ce89440e0f6c7d032ab2cb528c9"),
    "queen": (
        (3, 52, 52, 52, 56, 57, 57, 58, 58, 15, 15, 58, 58, 59, 59, 59, 27, 18, 18, 53, 34, 34, 34, 60, 60, 61, 62, 63),
        "37fffee4ffc01456b6b4f8d802a48d90d876554bfcae0026d8dfc01285f7fb29",
    ),
    "ending": ((3, 53, 34, 34, 34, 60, 60, 61, 62, 63), "25f23ac0b3e77733c8f7e402dc38640cdd4472edbf1097852cd3975231aa2a07"),
    "retreat": ((3, 5, 8, 5), "d81a78149880287986ce4622a73177bc3ab50f0003cac0c7c5dcdca7080bc8d9"),
    "load": ((3, 27, 53), "f71368da2d1542f4072eca2351ef7a6e198e4d8efa8c51e6df2ad819363958db"),
}


def save_image(game, record, *, encode=False):
    """Use the original DT11 routines for the 1024-byte resume format."""
    assert len(record) == 1024
    uc = Uc(UC_ARCH_X86, UC_MODE_16)
    uc.mem_map(0, 0x100000)
    uc.mem_write(0x10000, member(checked_file(game, "ED3_DT11.DAT", HASHES), 0))
    uc.reg_write(UC_X86_REG_CS, 0x1000)
    uc.reg_write(UC_X86_REG_DS, 0x2000)
    uc.reg_write(UC_X86_REG_ES, 0x2000)
    uc.reg_write(UC_X86_REG_SS, 0x3000)
    uc.reg_write(UC_X86_REG_SP, 0x8000)
    if encode:
        uc.mem_write(0x20000, bytes(record))
        # Start after the store to 1Ah so a scene can run its map entry script.
        uc.emu_start(0x1805E, 0x18069, count=10000)
        uc.emu_start(0x180C2, 0x180E5, count=10000)
        return bytes(uc.mem_read(0x27976, 1024))
    uc.mem_write(0x27976, record)
    uc.emu_start(0x180E6, 0x18108, count=10000)
    plain = uc.mem_read(0x27976, 1024)
    assert plain[-8:-2] == b"ED3-98"
    assert plain[-2:] == bytes([sum(plain[:-2]) & 255, reduce(xor, plain[:-2])])
    return plain


def record_data(game, village, slot, map_id, *, resume=False):
    data = bytearray(village)
    chapter, index = divmod(map_id, 4096)
    script = member((game / f"ED3_DT{chapter:02}.DAT").read_bytes(), index)
    struct.pack_into("<HBB", data, 0xE, map_id, chapter, 0)
    data[0x15] = slot
    data[0x16] = data[0x1A] = 0
    (label,) = struct.unpack_from("<H", script, 0x1A)
    name = script[label : label + 12].split(b"\x01")[0].strip()
    data[0x330:0x340] = name.ljust(16, b"\0")
    if resume or map_id in (0x2001, 0x8058):
        # Resume inside the map with the original resources and field actors.
        data[6:14] = script[:8]
        data[0x1A] = 1
        start, count = struct.unpack_from("<HH", script, 14)
        assert 0 < count <= 31
        data[0x30 : 0x30 + count * 16] = script[start : start + count * 16]
        struct.pack_into("<H", data, 0x220, count)
    if map_id == 0x2001:
        # One step north of the road's encounter strip at the second entrance.
        data[:6] = bytes.fromhex("10 1e 00 20 00 3c")
        data[0x16] = 1
        data[0x20:0x25] = bytes([31, 61, 4, 2, 0])
        if slot == 7:
            # Current/max HP, character ID, level and seven attributes.
            struct.pack_into("<HH9B", data, 0x342, 999, 999, 0, 50, *([99] * 7))
    if map_id == 0x8058:
        # Roof script state 32 executes the original encounter with 8094h.
        data[:6] = bytes.fromhex("2d 15 00 60 00 28")
        data[0x20:0x25] = bytes([61, 31, 20, 0, 0])
        data[0x235] = 32
        for i in range(4):
            at = 0x340 + i * 32
            data[at : at + 32] = village[0x340:0x360]
            data[at] = 0x10 + i
            data[0x30C + i] = i
            struct.pack_into("<HH9B", data, at + 2, 999, 999, i, 50, 200, 200, *([99] * 5))
    return data


def encode_record(game, data):
    saved = save_image(game, data, encode=True)
    assert save_image(game, saved)[:-2] == data[:-2]
    return saved


def checkpoint(game, village, slot, map_id):
    return encode_record(game, record_data(game, village, slot, map_id))


def enter(start, count, interval=500):
    return "".join(key(start + i * interval, 0x1C) for i in range(count))


def cases():
    # Six seeded samples from the ship, forest, castles and later towns.
    scenes = [0x1000, 0x3000, 0x4000, 0x5068, 0x604C, 0x6057, 0x605A, 0x7000, 0x8012, 0x804A, 0x8052]
    for slot, scene in enumerate(sorted(random.Random(0xED3).sample(scenes, 6))):
        yield slot, scene, f"scene-{scene:04x}", enter(25000, 20), (24000, 36000)

    # Exercise the shared script segment in each dispatcher. These temporary
    # Continue records do not need numbered slots.
    yield None, 0x1068, "chapter-map", "", (21500, 36000)
    rules = key(24000, 0x50) + key(24700, 0x1C) + key(28000, 0x1C)
    yield None, 0x203B, "cards", rules, (23000, 26500, 30000)
    yield None, 0x7037, "hill", "", (21500, 36000)

    # Inspect equipment, back out to the field and walk east.
    field = key(22000, 1) + key(23600, 0x50) + key(24100, 0x1C) + key(25800, 0x1C)
    field += "".join(key(t, 1) for t in (28000, 28700, 30000)) + key(31500, 0x4D, 850)
    yield 7, 0x2001, "equipment", field, (27000, 31000, 33400)

    down = key(22000, 0x50, 300)
    # Change the first character's orders to row 2 and resume combat.
    tactics = down + key(30000, 1) + key(31000, 0x1C) + key(32500, 0x1C)
    tactics += key(34000, 0x50) + key(34500, 0x1C) + key(36500, 1) + key(38000, 1)
    yield 7, 0x2001, "tactics", tactics, (30600, 35500, 48000)
    retreat = down + key(30000, 1) + key(31000, 0x50) + key(32000, 0x1C) + key(33700, 0x1C)
    yield 7, 0x2001, "retreat", retreat, (33000, 42000)
    yield 6, 0x2001, "defeat", down + key(40500, 0x1C), (39000, 44000)
    victory = down + "".join(key(t, 0x1C) for t in (54000, 55600, 58000, 59000))
    yield 7, 0x2001, "victory", victory, (40000, 53000, 57000, 62000)

    # Fight on the rooftop and follow the entire journey back to the village.
    # Leave the credits running without further input until the DOS exit.
    queen = enter(110430, 2767, 430) + frame(1750000)
    yield 8, 0x8058, "queen", queen, (
        29500, 63000, 110000, 160000, 460000, 900000, 1000000, 1200000, 1400000, 1500000, 1600000,
    )

    # Homecoming, festival, hilltop conversation, credits, Fin and DOS exit.
    yield 9, 0x807D, "ending", enter(32500, 411), (32000, 65000, 230000, 260000, 420000, 580000, 640000)

    # Leave Continue at the village and check all ten slots in Other > Load.
    menu = key(22000, 1) + "".join(key(22600 + 500 * i, 0x50) for i in range(4))
    menu += key(24600, 0x1C) + key(26000, 0x50) + key(26600, 0x1C)
    menu += "".join(key(28500 + i * 400, 0x50) for i in range(9)) + key(32600, 0x1C)
    yield None, 0, "load", menu, (28000, 49000)


def run_case(exe, run, record, name, keys, times, expected):
    (run / "SAVE/ED3_S00@.DAT").write_bytes(record)
    events = key(15500, 0x1C) + keys + "".join(frame(t) for t in times)
    lines = sorted(events.splitlines(keepends=True), key=lambda line: int(line.split()[0]))
    trace = replay(exe, run, "".join(lines), timeout=300)
    assert "rb SAVE/ED3_S00@.DAT " in trace
    out = run / "checks" / name
    out.mkdir(parents=True)
    for filename in ("replay.txt", "trace.txt"):
        (run / filename).replace(out / filename)
    digest = hashlib.sha256()
    for t in times:
        credits = (name == "queen" and t >= 1300000) or (name == "ending" and t >= 260000)
        module = 5 if credits else 6
        assert f"frame {t} module {module} " in trace, trace[-600:]
        path = run / f"frame{t}.raw"
        digest.update(path.read_bytes())
        path.replace(out / path.name)
    tracks = tuple(map(int, re.findall(r"CD play (\d+)", trace)))
    actual = tracks, digest.hexdigest()
    assert actual == expected, (name, actual)
    if name in ("queen", "ending"):
        assert "overlay 5 12f0:0000" in trace and "rb ED3_DT14.DAT " in trace
        assert "exit 5 4c00" in trace
    if name == "load":
        assert trace.count("rb SAVE/ED3_S009.DAT ") == 2
    print(f"Verified {name}", flush=True)


def check(exe, run, save):
    village = save_image(run, save)
    assert save_image(run, village, encode=True) == save
    slots = {}
    for slot, scene, name, keys, times in cases():
        if slot is None:
            record = checkpoint(run, village, 0, scene) if scene else save
        else:
            if slot not in slots:
                slots[slot] = checkpoint(run, village, slot, scene)
                (run / f"SAVE/ED3_S00{slot}.DAT").write_bytes(slots[slot])
            record = slots[slot]
        run_case(exe, run, record, name, keys, times, EXPECTED[name])
    assert (run / "SAVE/ED3_S00@.DAT").read_bytes() == save
    print(f"Verified {len(slots)} slots in {run / 'SAVE'} with evidence in {run / 'checks'}")
