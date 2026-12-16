"""Use the original DOS routines as a reference for the native replay trace."""

import re
import struct
from typing import NamedTuple

from analyze import load_mz
from unicorn import UC_ARCH_X86, UC_MODE_16, Uc
from unicorn.x86_const import (
    UC_X86_REG_AL,
    UC_X86_REG_AX,
    UC_X86_REG_BX,
    UC_X86_REG_CS,
    UC_X86_REG_DI,
    UC_X86_REG_DS,
    UC_X86_REG_ES,
    UC_X86_REG_IP,
    UC_X86_REG_SI,
    UC_X86_REG_SP,
    UC_X86_REG_SS,
)

from common.dos import word

from ..generate import BASE, DATA, MAIN


def machine(image):
    uc = Uc(UC_ARCH_X86, UC_MODE_16)
    uc.mem_map(0, 0x100000)
    uc.mem_write(BASE * 16, image)
    uc.reg_write(UC_X86_REG_CS, MAIN)
    uc.reg_write(UC_X86_REG_SS, BASE)
    uc.reg_write(UC_X86_REG_SP, 0x4000)
    uc.reg_write(UC_X86_REG_DS, DATA)
    return uc


def check_exepack(raw, unpacked):
    """Compare the static image and entry registers with the packed DOS stub."""
    packed, ss, sp, cs, ip = load_mz(raw, BASE)
    uc = machine(packed)
    uc.reg_write(UC_X86_REG_CS, cs)
    uc.reg_write(UC_X86_REG_SS, ss)
    uc.reg_write(UC_X86_REG_SP, sp)
    uc.reg_write(UC_X86_REG_DS, BASE - 16)
    uc.reg_write(UC_X86_REG_ES, BASE - 16)
    size = word(packed, (cs - BASE) * 16 + 12) * 16
    uc.emu_start(cs * 16 + ip, MAIN * 16, count=2000000)
    assert (uc.reg_read(UC_X86_REG_CS), uc.reg_read(UC_X86_REG_IP)) == (MAIN, 0)
    image = bytes(uc.mem_read(BASE * 16, size))
    assert (image, uc.reg_read(UC_X86_REG_SS), uc.reg_read(UC_X86_REG_SP)) == unpacked
    print(f"Verified EXEPACK entry, stack and {size} relocated bytes")


def execute(uc, start, end, count=1024):
    uc.emu_start(MAIN * 16 + start, MAIN * 16 + end, count=count)
    ip = uc.reg_read(UC_X86_REG_IP)
    assert ip == end, (hex(start), hex(ip), hex(end))


def check_event(uc, bank, slot, trace, *, conditional):
    # Let MAIN select the bank and locate the event for the saved map.
    uc.mem_write(DATA * 16 + 0x9029, slot[0x280:0x480])
    execute(uc, 0x5CF4, 0x5D1C)
    index = uc.mem_read(DATA * 16 + 0x9258, 1)[0]
    start = 320 + sum(struct.unpack_from(f"<{index}H", bank))
    data = bank[start : start + word(bank, 2 * index)]
    uc.mem_write(0x43220, data)
    execute(uc, 0xE0D0, 0xE0FD)
    entry = word(data, uc.reg_read(UC_X86_REG_BX) + 4)
    scripts = re.findall(r"^script (\w+)$", trace, re.M)
    assert (int(scripts[0], 16) if scripts else 0) == entry
    if conditional:
        # Execute the E5 flag test and F1/F2 branch, stopping after each
        # instruction in the game's event interpreter. BX is its script PC.
        assert data[entry : entry + 2] == b"\xe5\x02"
        assert data[entry + 4] in (0xF1, 0xF2)
        uc.reg_write(UC_X86_REG_BX, entry)
        for _ in range(2):
            execute(uc, 0xE268, 0xE273)
        branch = re.search(r"^branch (\w+)$", trace, re.M)
        assert branch and int(branch[1], 16) == uc.reg_read(UC_X86_REG_BX)


class Hit(NamedTuple):
    ms: int
    kind: str
    source: int
    target: int
    hp: int


def melee_roll(uc, snapshot, source, target):
    # MAIN reads two 96-byte field units, their equipment, three RNG words
    # and a 256-byte shuffle table. Start after the hit/miss decision.
    attacker, defender, weapon, armor, rng, table = struct.unpack(
        "<96s96s2s2s6s256s", bytes.fromhex(snapshot)
    )
    uc.mem_write(DATA * 16 + source, attacker)
    uc.mem_write(DATA * 16 + target, defender)
    uc.mem_write(BASE * 16 + word(attacker, 0x12) + 0x15, weapon)
    uc.mem_write(BASE * 16 + word(defender, 0x12) + 0x14, armor)
    uc.mem_write(DATA * 16 + 0xA3C, rng)
    uc.mem_write(BASE * 16 + 0x3A44, table)
    uc.reg_write(UC_X86_REG_SI, source)
    uc.reg_write(UC_X86_REG_DI, target)
    execute(uc, 0x1D77, 0x1DB6)
    return uc.reg_read(UC_X86_REG_AL)


def check_damage(uc, trace):
    # Replay each native pre-hit HP and damage value independently. Units
    # can recover HP between attacks. The lethal melee path ends before SFX.
    rolls = iter(re.findall(r"^roll (.*)$", trace, re.M))
    attacks = re.findall(r"^damage (.*)$", trace, re.M)
    results = re.findall(r"^hp (\w+) (\d+)$", trace, re.M)
    hits = []
    for attack, (unit, remaining) in zip(attacks, results, strict=True):
        ms, kind, source, target, hp, damage = attack.split()
        assert unit == target
        di = int(target, 16)
        address = DATA * 16 + di + 14
        if kind == "melee":
            roll = melee_roll(uc, next(rolls), int(source, 16), di)
            assert roll == int(damage), (attack, roll)
            assert word(uc.mem_read(address, 2), 0) == int(hp)
            execute(uc, 0x1DD1, 0x1DF4 if int(hp) > int(damage) else 0x1DDD, 4)
        else:
            assert kind == "special"
            uc.mem_write(address, struct.pack("<H", int(hp)))
            uc.reg_write(UC_X86_REG_DI, di)
            uc.reg_write(UC_X86_REG_AX, int(damage))
            execute(uc, 0x378B, 0x3795)
        assert word(uc.mem_read(address, 2), 0) == int(remaining), attack
        hits.append(Hit(int(ms), kind, int(source, 16), di, int(remaining)))
    assert next(rolls, None) is None
    return hits
