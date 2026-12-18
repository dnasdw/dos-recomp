"""Helpers for isolated slot-one replays."""

import re
import shutil
from struct import pack, pack_into

from common.dos import checked_file, word

from . import smoke
from .frames import FRAMES

# These EXEs are data containers. Only modify private copies of known revisions.
RESOURCES = {
    "MAPA.EXE": "77d63be1aa3f81132b0affbe86e5c93a6dade5c8973c9ae4c82af575ff7b70c5",
    "CHNA1.EXE": "f56d8ee9d20fa905188ec46fde3f8f7e4c6c4bc0bb8fc493eff68b014a193cc6",
    "CHNA2.EXE": "e14680aca4632b15564deff52b9eca0871a154989b98efc285997c6ac87c3a73",
    "CHNA4.EXE": "2983ddf54c2a497762e54ed3396c368370bbd88b535b103c1b74645a19cde4d0",
    "CHNA5.EXE": "9f9eed59b96764c7a1ec289999a89e17bb9a0996f88176abb0b74b047d21721f",
    "CHAIN.DSK": "d768b2d903d2936542c265985822282a390e8fd2cb857430bd6db438ee0a469b",
    "CHNA7.EXE": "e23b53267e537142f91289bd72f011e3f1be318e0096b4689f1c1a1002b6dde0",
    "CHNA10.EXE": "745fd67e9fb5d2582c4ce52514ac07ec75a298eb668d425135fee6f6c6c4e347",
    "CHNA13.EXE": "6b232fd2452efe9f9781854531aed32cda4d042e023acca007105dee6e917af6",
    "CHNA14.EXE": "68228671942572637b7224af68b997fb685963b74e98a317ce582679c7877f65",
    "CHNA15.EXE": "a1fafd892deb12311073dddfc1c976af9c39875fdab4c4d7a8908cb5d51f765c",
    "CHNA16.EXE": "ff121aa5bf8f6d689a398beb553c1c0951598b26c48aaf9d28676a75ad203615",
}
FILES = {"BOOK.ZA": 30, "MAPZ.ZA": 65490, "NAME.DA": 514, "SAVE.ZA": 1665}


def expect(actual, expected, label):
    if actual != expected:
        raise RuntimeError(f"{label}: got {actual}, expected {expected}")


def fields(data, *offsets):
    return tuple(word(data, offset) for offset in offsets)


def script(run, name, index, *programs):
    # RPG:5A0F reads a word offset in the table after the 512-byte MZ header.
    # Append short event streams so the original scripts stay intact.
    data = bytearray(checked_file(run, name, RESOURCES))
    for program in programs:
        pack_into("<H", data, 512 + index, len(data) - 512)
        data += pack(f"<{len(program) + 1}H", *program, 0x4040)
        index += 2
    (run / name).write_bytes(data)


def save_keys(start=0, *, first=False):
    # Enter → book → save → first or fifth slot → confirm.
    keys = [
        (27000 if first else 27500, 28, 240),
        (29000, 72, 200),
        (30500, 28),
        (32000, 80),
        (32500, 80),
        (33000, 80),
        (34000, 28),
    ]
    if not first:
        keys.append((34500, 75))
    keys.extend([(37000, 28), (38000, 75), (39000, 28)])
    return [(start + t, *key) for t, *key in keys]


def fixture(game, out, name):
    run = smoke.prepare(game, out, name)
    for stem in FILES:
        path = f"SAVE/{stem}1"
        shutil.copyfile(out / "seed" / path, run / path)
    return run


def strengthen(state, hp=9999, defence=1000):
    # The opening party has no late-game gear. Keep the same two members.
    for member in (0x11D, 0x1BC):
        pack_into("<HH", state, member + 0x2D, hp, hp)
        pack_into("<HH", state, member + 0x0C, 3000, defence)
        pack_into("<H", state, member + 0x5D, 500)


def play(exe, run, extra, *, battle=False, until=None, scripted=False, modules=None):
    keys = smoke.title() + [(14500, 28), (19000, 28), (21700, 75), (22400, 28)]
    frames = dict(FRAMES[run.name])
    if until:
        frames.setdefault(until, None)
    log = smoke.play(exe, run, keys + extra, frames, scripted=scripted)
    loads = re.findall(r"^\d+ load (\d+)$", log, re.MULTILINE)
    if modules is None:
        modules = "01232" if battle else "012"
    expect(loads, list(modules), run.name)
    if battle and (
        "return 2 4649" not in log or "rb SAVE/SAVE.ZAQ " not in log.partition("return 3 434f")[2]
    ):
        raise RuntimeError(f"{run.name}: missing battle handoff")
    return log
