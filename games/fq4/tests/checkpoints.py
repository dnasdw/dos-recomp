"""Exercise campaign branches through save slots and normal gameplay input."""

import re
import struct

from analyze import load_mz
from unicorn import UC_ARCH_X86, UC_HOOK_INTR, UC_MODE_16, Uc
from unicorn.x86_const import (
    UC_X86_REG_AH,
    UC_X86_REG_AL,
    UC_X86_REG_CS,
    UC_X86_REG_DS,
    UC_X86_REG_DX,
    UC_X86_REG_IP,
    UC_X86_REG_SP,
    UC_X86_REG_SS,
)

from common.dos import checked_file, word

from ..generate import BASE, HASHES
from . import smoke

LOAD = [(27000, 292, 166)]
EXPLORE = LOAD + [(30000, 528, 80), (32000, 466, 152)]
TEAM = 0x7332
# Each entry includes a regression frame from the matching campaign.
STORY = {
    10: {36000: "af8209f74806a52b9e48085969ad5867e261e56bb92a0c1a7359f06209ceb104"},
    8: {36000: "61982874e5dd09428f0a39cd99ce9f39d90500ad25093843a008036df103f10a"},
    6: {
        31500: "d4587bc68b64064cb1db8becf528dd5d123d8c8e049eb8fc5a93c89b92a88f24",
        36000: "0ee91a32eb35d59b4f7c8b49949934d8178ddc951291fd8604cf900c8a5e50e7",
        54000: "9553fc4ef5a9065bf5b4a45f00c3609d3d5c03f7e9e2be19217bbfebec451a48",
    },
    20: {
        31500: "8f0dfa7c57db256aac7b94817e18f09cf0964cbb5a9fd6e030661790446c2a5a",
        36000: "fa3bce529793010042b7901ab20de3e7f14870102064f2b6a70cd5c81e6132a3",
        54000: "9553fc4ef5a9065bf5b4a45f00c3609d3d5c03f7e9e2be19217bbfebec451a48",
    },
    22: {
        31500: "db1efe41e7640698da67c6389d12aabf4b34ea9ab97395c16a9d5456eff1f7ea",
        40000: "fdebe6c4c1f907d83543211044c85e5832084088bcd67af7e7195cc800f51f1d",
        54000: "c6e0de58835becba2450e0c1f06dea4d49ce3358f3ace515f970d01c69bb2550",
    },
}
SPELLS = {
    14: {34800: "6690c1417326aaca8ca977ca962b9785c858d17fb9184d506697568018b9e439"},
    35: {34800: "e8115918e35c7fe1deb6a18ecae14752768daba9466b0d6bf4234fd1e0ff363c"},
    12: {34800: "96e29209b884e0f5f29a2febf827e7f2b584937017c8886f97713d999c76cfd9"},
    13: {34800: "ce1f9fcf70d2d1b98dcf2d82cd1847b92d48aa9d4954f9702e1d19d54b190f39"},
    8: {34800: "d625d5cd2e2c3fedfd8e66ff93e18c941ca28f60ebb354a4c2f9dfe7fc31997f"},
    11: {34800: "6bf08eadbc022f1ccda199045664110f4a3e67bf195e5717f786eb5587c21b57"},
    7: {34800: "4e1343ce5e23740ffa6236815cbf1f71e1a2746a4621f3db5aad949509967ce3"},
    6: {34800: "3b5e9a96d987bd110d060f7107b93985c81a6723000526ad95744b1632d4d58d"},
    0: {
        34800: "ac5c096e6fee9f062424b8bb63df0fe2da807d8916f0ccdebe39d83537a06bb2",
    },
    28: {
        33750: "03c026a9fb8136b8b7907d342021e05667758df82bc436954704b5f067c11cf2",
    },
    36: {
        34800: "39ea5c9de6be862ef6204bedce776ad860604c0d7a88f6826dc764622d9de08c",
    },
    16: {
        34800: "539fea39cf8b11d81a0086ae33dfb8249c918f8a99bda76202fa6c0d3908057e",
    },
    34: {
        34200: "9b1e2fd866dafdb63636330b3b247632b347d9436b740f3bcd3a330bee2f8b3e",
    },
}
BEFORE_CAST = "40d08581a9662a5ec3e86a543a2fd71a4fe7be89efe4b4885c390a2b29bc0141"
ENDING = {
    34000: "4bc3735fb2dc1b7c516878bf62627fc4d512cfd1da885d66f17640ccff2968a9",
    42000: "3c9b54e5f366480f929dc1b3633f28b4957709774ba3f115d09ebdd3604d72b2",
    81000: "a2dde8d5128f06e8e1f1b4af0024049496107bdb5b0d790bb951517e863f604e",
    123000: "df17476dfea46f383b23f6a57929e8b76a770e4a2c1a042a073b1aebfcb00e1d",
    146000: "af03e8a883de7d6f04d4de03b57f9f161cc0a53ab6acd289a0e08e7aa1205468",
    160000: "87c39fa69e31169866588409b58265c31eeec6bb9ef26e0da7363f2aa72531f9",
    174000: "3f75cada58cd950814fe9762fb8676390634f49c14098d9c89dace6ab62072c6",
    210000: "f7734e5f64566595300b9b628ff04ee5e1bf0107f6395b34efce1ca35981da8f",
}


def story_save(source, counter):
    save = bytearray(source)
    struct.pack_into("<H", save, 0x16, counter)
    return save


def spell_save(source, spell):
    save = bytearray(source)
    # Assign the third team's leader to class 6 and keep the spell list length.
    assert save[0x6DD:0x6DF] == b"\x06\x04"
    save[0x6DF:0x6E3] = bytes([spell]) * 4
    leader = 0xE12 + word(save, TEAM + 16)
    save[leader + 12] = 6
    save[leader + 23] = spell
    return save


def ending_save(source, enabled):
    save = bytearray(source)
    struct.pack_into("<H", save, TEAM + 2, 0x150)
    # FQFBANK 22, offset 0564 tests bit 1 of script flag 21h.
    assert not save[0x2A1] & 2
    if enabled:
        save[0x2A1] |= 2
    return save


def dos_reference(game):
    image, ss, sp, cs, _ = load_mz(checked_file(game, "MAIN.EXE", HASHES), BASE)
    uc = Uc(UC_ARCH_X86, UC_MODE_16)
    uc.mem_map(0, 0x100000)
    uc.mem_write(BASE * 16, image)
    uc.reg_write(UC_X86_REG_SS, ss)
    uc.reg_write(UC_X86_REG_SP, sp)
    uc.reg_write(UC_X86_REG_DS, 0x5000)

    def execute(segment, start, stop):
        uc.reg_write(UC_X86_REG_CS, segment)
        uc.emu_start(segment * 16 + start, segment * 16 + stop, count=128)
        assert uc.reg_read(UC_X86_REG_IP) == stop, (start, stop)

    # With a neutral caster, the original dispatcher must reach each logged handler.
    def dispatch(spell, handler):
        uc.reg_write(UC_X86_REG_AL, spell)
        execute(cs, 0xCE85, handler)

    def scene(counter, triggered):
        uc.mem_write(0x59294, struct.pack("<H", counter))
        execute(0x1A58, 0x2E2, 0x311 if triggered else 0x346)
        assert word(uc.mem_read(0x59294, 2), 0) == counter + triggered
        return uc.reg_read(UC_X86_REG_DX)

    return uc, scene, dispatch


def check(exe, game, work, source):
    assert word(source, TEAM + 16) == 0x3480 and source[TEAM + 6] == 2
    uc, scene, dispatch = dos_reference(game)

    def run(save, actions, frames, until, keys=()):
        path = smoke.prepare(game, work)
        (path / "FQ4GD.0").write_bytes(save)
        result = smoke.play(exe, path, actions, frames, until, keys=keys)
        assert result.count("rb FQ4GD.0") >= 2
        return result

    dialogue = [(34000 + 1500 * i, 314, 190) for i in range(13)]
    for stage in sorted(STORY):
        scene(stage - 1, False)
        trace = run(
            story_save(source, stage - 1),
            LOAD,
            {
                36000: "68118fc254cb9ef242e6f51b3927a272ffb56f2ef71f8e303bf0c7b5e1f5c322",
            },
            36000,
        )
        assert " scene " not in trace, trace
        expected = scene(stage, True)
        trace = run(story_save(source, stage), LOAD + dialogue, STORY[stage], 54000)
        assert re.findall(r" scene (\w+)", trace) == [f"{expected:04x}"], trace
    print(
        "Verified 5 story scenes, dialogue, map return and preceding counters against DOS dispatch"
    )

    for spell in sorted(SPELLS):
        frames = {33300: BEFORE_CAST, **SPELLS[spell]}
        trace = run(spell_save(source, spell), EXPLORE, frames, 37000, [(33400, 57), (37000, 185)])
        casts = set(re.findall(r" spell (\d+) unit (\w+) handler (\w+)", trace))
        if spell:
            (cast,) = casts
            assert cast[:2] == (str(spell), "3480"), trace
            dispatch(spell, int(cast[2], 16))
        else:
            assert not casts, trace
    print("Verified 12 combat spells against DOS dispatch, effect frames and a no-spell control")

    actions = EXPLORE + [(35000 + i * 1450, 317, 230) for i in range(10)]
    trace = run(
        ending_save(source, False),
        actions,
        {
            34000: "73e49adf7d9872242205e2310270d6a27baeaeadeb5f26b6ba93c8a7086b75b6",
            51000: "b82713e5a36f8de74c77a466b1f42876b72fe982e7ed2d723962b59614b2c340",
        },
        51000,
    )
    assert " scene 0150" in trace and "ending script" not in trace, trace
    # Hold 1, 3 and 5 together to finish the repeating character roll.
    chord = [(215000 + i * 10, key) for i, key in enumerate((2, 4, 6))]
    trace = run(
        ending_save(source, True),
        actions,
        {**ENDING, 220000: "910c21d0042396bd7390f4f6c077d6185b1d663468076683b9b7e3b49aa8edc3"},
        220000,
        chord,
    )
    before, after = trace.split("ending script")
    assert " scene 0150" in before and before.split(" scene 0150")[1].count("rb FQ4MES") == 5
    for image in ("FQOP_09", "FQOP_04", "SUEMI_A1", "SUEMI_A2", "SUEMI_A3"):
        for plane in "EGRB":
            assert f"rb {image}.{plane}_" in after
    assert "rb CHRBANK" in after and "exit 2 " not in after
    check_terminal(uc, after)
    print("Verified ending flag, five dialogues, epilogue, credits, roster and DOS reset loop")


def check_terminal(uc, trace):
    # MAIN prints a DOS reset prompt then waits forever at the last jump.
    messages = []

    def interrupt(cpu, number, _):
        assert number == 0x21 and cpu.reg_read(UC_X86_REG_AH) == 9
        address = cpu.reg_read(UC_X86_REG_DS) * 16 + cpu.reg_read(UC_X86_REG_DX)
        messages.append(bytes(cpu.mem_read(address, 64)).split(b"$")[0])

    uc.hook_add(UC_HOOK_INTR, interrupt)
    uc.reg_write(UC_X86_REG_CS, 0x1A58)
    uc.emu_start(0x1A580 + 0x53F, 0, count=32)
    assert messages == [b"- FQ4 Fin - Please reset key!"]
    assert uc.reg_read(UC_X86_REG_IP) == 0x548
    assert "frame 220000 module 2 1a58:0548" in trace, trace
