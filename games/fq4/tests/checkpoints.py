"""Exercise campaign branches through save slots and normal gameplay input."""

import re
import struct
from concurrent.futures import ThreadPoolExecutor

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
from . import commerce, counters, routes, smoke, world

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
    1: {36500: "8a083f62d81a75107ed1e6780122dec4dc363353d2ce702cdff3cf8f149b1763"},
    2: {36500: "be45a5125f6a308325a5c009b04fca42f8786122aa6c7fa38c2fbfbe17b19e72"},
    3: {36500: "bdba0d0b6879b02ff0f7891b66e0c5aa0d8609b892c05a5d9174690262971327"},
    4: {36500: "e8064de9195247ec29118dbc9f1671624688449c1a669bcf566144b1416908dd"},
    5: {36500: "d741b5d1572041efca05016fa245ac79c0df569d52d32c414b84d2497dd291d9"},
    9: {36500: "54ef875b5ca10de48ef49abcde1bbefb99d089b1ec2ed29067ef59e06da2c05a"},
    10: {36500: "3dcbd729f1449f83dd9c786159953bccf4fa5c00d320333a183199bfa5081f7c"},
    15: {36500: "b9ebecca8643caee6c14e2ec5c945667e3db587c62ab89478e5c7698a711e2ec"},
    17: {36500: "65fffdae7b0f055fc8046bd2ca75adf22527d48306d41352a5d13b464c45d2d8"},
    19: {36500: "d256167655ae1bc467f746090f0295bbe717d026411b4f0b7a82dc7db9d9619c"},
    20: {36500: "70a91639f10050192478e0c76908a9da2b3ba3dec113ecc42e65d2323a804391"},
    26: {36500: "7c6c0272e830c1c4ba7cd972542fcca02ffda8405e753cb3da472b8d70c9813b"},
    27: {36500: "c545035594125b56b63b63275ce9eb6a8f85f9d27a1dacb8fe82af0b9cde76a9"},
    29: {36500: "6fbc7dfb6f9a219c06b33a3099fe97502ca7e177f7ce0a54a9004f5063ab1996"},
    30: {36500: "7c6c0272e830c1c4ba7cd972542fcca02ffda8405e753cb3da472b8d70c9813b"},
    32: {36500: "2c5b460d0b3ad87944516aef5ce99620bd96a73252ee6733b1b4c42474feae6f"},
    33: {36500: "5cd18cf2590e4b1700ac67aafd38de9445c1f8d5916e598024d70aab411a916d"},
    37: {36500: "d4de3e4e499b4791f8b6088ef811f5cfd55285787913fbe998f22fbeadc518d7"},
    38: {36500: "a9611636bb48baa196f219a2e29d3dae0b3ea3ff795193a07bad9ebded8e63aa"},
    41: {36500: "65fffdae7b0f055fc8046bd2ca75adf22527d48306d41352a5d13b464c45d2d8"},
    42: {36500: "4698e098de724fe1ca6338cd812b942d0a53c0fbe2adaead8e6514691670a908"},
    45: {36500: "b9f7753469b59045641d0e75cd2c41eac9e264845c60425070827c1a4e6ba774"},
    47: {36500: "79d351568ce6c1f6769e4651a9221f3238f82748f9a7e3a55e1762e0bdeb55ad"},
    48: {36500: "f24a4426ee7e3b90666c5bba16e208364e8ab6d93fc0010b5c77853eeb0f9f85"},
    52: {36500: "5986b24a6d40b1cab13364daee67a7d7f32469135977a4524b0e371a9a720b50"},
    53: {36500: "67fbe2f78a541ee52b4fe95986788a400b6ce7fc30fd33d4e19c4be6bf096269"},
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
        assert (path / "FQ4GD.0").read_bytes() == save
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

    # From one prepared campaign, select the hourglass, movement,
    # diplomacy, team editor, roster and map display. The editor opens
    # both rosters before selecting a member in the destination list.
    orders = spell_save(source, 1)
    for x, y, frames in (
        (464, 80, {35000: "c91f878e3d04a64e37260bc4570597036c32c5f133592689696a47959273da40"}),
        (496, 80, {35000: "33940e354691e0a89ca8c808ca9368d32583f9cc4fe003987fe48b5f8efa2970"}),
        (560, 80, {37000: "ed4a9a5205170da6e66ad9da0da44b0c158c19097bb02872f284b58cfcb3bf78"}),
        (464, 112, {
            37000: "7a8a8dea9ae85d2224340b365a82d393ce79a6c88f53ebd70b3024c2067cf60f",
            41400: "24f355032756792329ae6d41d94809d5194d6d779155e01be81f8fbdc0744e93",
        }),
        (496, 112, {
            31300: "20ee82db24a208f0a823693a59a780ad8ed4adfeb2062e052af8b9db9015b15b",
            35000: "9fab2296a0213d2adf2c2bb20aeaca542b4ab64d22d1181b664568f8d3bb0794",
        }),
        (528, 112, {31300: "6320f83855cce39b15bdd136d072c49628034f6d80337de29f86c8c43cba3fbc"}),
    ):
        clicks = LOAD + [(30000, x, y), (32000, 466, 152)]
        if (x, y) == (464, 112):
            clicks += [(34500, 88, 77), (36200, 70, 62), (38000, 397, 115), (39600, 409, 113)]
        elif x == 560:
            clicks += [(34500, 88, 77), (36200, 70, 62)]
        run(orders, clicks, frames, max(frames))

    # Enter combat with the same team and inspect each toolbar command
    # before the first spell. Do not hold Space during these checks.
    for x, digest in (
        (132, "e4c26b68c3e6d381ce2675991fa0ac9910a66d8aa4ec697b1e0383a20b2c8c1b"),
        (420, "052cb0384a70750425b760bd9c25cef7a46ea59b23b6ad77d699597aafce301a"),
        (484, "48f79421cadd789687b536c16cd2d579b30f3e1f369cbdc05b480177d47fb33b"),
        (516, "a0e3f822f99de5b339dc5a431714a72c8aef0de4128b6a2ca91f8f245193eda0"),
        (548, "f6e4ccfff15babc7e7b916acbe1000b082de7724d2ae9a1099011e93b05833cc"),
        (580, "ec61dd1d786c912fe960bb2d5aa29dd0bda051fec19d75c1ca3a5a58491958b1"),
    ):
        run(orders, EXPLORE + [(34500, x, 14)], {33300: BEFORE_CAST, 36000: digest}, 36000)

    def cast_spell(spell):
        frames = {33300: BEFORE_CAST, **SPELLS[spell]}
        trace = run(spell_save(source, spell), EXPLORE, frames, 37000, [(33400, 57), (37000, 185)])
        casts = set(re.findall(r" spell (\d+) unit (\w+) handler (\w+)", trace))
        if spell:
            (cast,) = casts
            assert cast[:2] == (str(spell), "3480"), trace
            return spell, int(cast[2], 16)
        assert not casts, trace
        return spell, None

    # The desktop runs have private directories. Keep the shared DOS
    # reference on this thread and compare in spell order.
    with ThreadPoolExecutor(max_workers=6) as pool:
        for spell, handler in pool.map(cast_spell, sorted(SPELLS)):
            if spell:
                dispatch(spell, handler)
    print(f"Verified {len(SPELLS) - 1} combat spells against DOS dispatch, frames and a no-spell control")

    actions = EXPLORE + [(35000 + i * 1450, 317, 230) for i in range(10)]
    # Point only the third team at a new field or building. Use the same
    # exploration and dialogue clicks in combat, shops and scripted scenes.
    locations = {
        0x002: "1d636ee885ca1e4d41b32d96482caf447e263f9622c6c9ff13b1365f3224df94",
        0x004: "572e2b3ffeb324b3a6778dd1339fb7d5fa47c9c59ab7db9f3eee665abff8f28d",
        0x00C: "5f9d1cc946575d521ff952ca2c710778df23a687541b5109a64828b1581f135c",
        0x023: "7eff732b4b4757c35222aa512aaeaea1261f62f77bf7bb5ee39afaef9a264d4e",
        0x02C: "5be3056ac7db03dd061a2ca99a3a98847c52589e3eb61f38180917d31dbc7059",
        0x035: "3feb890491aa5aeaa772edb382bea6151a663239e1d8c0d9f17206002c376e47",
        0x03B: "08c21d0d60ba23671745b9900a4f69b6d8a7d7c140eb306160afa1eb676c55cc",
        0x045: "f40e2ed238dc9f5f4f65950d47c421b3795e8d53cf370cfb6b4016874ad7aa54",
        0x05E: "f948552612e9cbad014bc17c144f6a4419ea4c24ff6705f144f6279b678bb290",
        0x11E: "20c4e071518e83584f1633c8f17b2ece23e12913d55349c18db99f075ff945b6",
        0x121: "6555b06a2f2d48d2d6566e7dccd347bd69f3ac8dc786551d73a5aca400c5f31d",
        0x12B: "ce6ac1a68442e8b29d325d98d252065b4a57039951dd3e70d0dab2f7223988cf",
        0x12C: "0eea66d14bf5a149b91f0fa2acd6826d542dae8e3a13462cadf5914b7ea403a1",
        0x130: "dcd329bb90fe82d2bcfea34c8ab68fb3ee7649b2061d30febe71e69249bf99d8",
        0x13D: "9e7301436f5307b2e65ae7fe070b47dd5394773df3d143bab15df55541669c61",
        0x140: "b7efd4829d9a591e5c7c465ad5122facba41a4e2821d55b3659e47b07a3dc99d",
        0x149: "d28e2ec56b7b30827160535c6cf4a594f9fddec328a35b1368b13d75eccc71d6",
        0x153: "61e4228ef52708ee29a2d2aa67d57030d55fe3a13307b14e16d0b23fe3e9566b",
        0x155: "d72fc64e5195a73aa6970b7347319e2226d9328313347d60072763ce34fdbb01",
        0x159: "7b8e1207618bd0b9a7c0887eeb740bdb8c1ac5d14959a3f68d9df4b35e8450d6",
        0x15B: "9dac61e8238f8280205569515133c169416c05db46d96c932392640870fe7fec",
        0x15C: "af5cd98133c03905f6ee94a631e78ee6b00cdcd048666999d24757ca33e57f9a",
        0x166: "bb1d360e0367d280eebad618cf4bd12539b4ad07283b62055e1a05d89e48fe6b",
        0x17D: "28437f4aa15283ad834ee6656e7cd239c9914488de825d915d2d7a0fb975c3de",
        0x17E: "f4ef6990eda48fd8d3380c239ff7f07855e1702d62e6f5afffb0f23321e30ee1",
        0x17F: "6cebabb5bc959758144bdef10406f600f24ae79c9e10743226dec4509cd3141b",
    }

    def explore(location):
        save = bytearray(orders)
        struct.pack_into("<H", save, TEAM + 2, location)
        trace = run(save, actions, {51000: locations[location]}, 51000)
        assert f" scene {location:04x}" in trace, trace

    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(explore, locations))

    counters.check(exe, game, work, orders, TEAM, EXPLORE)
    commerce.check(exe, game, work, orders, TEAM, EXPLORE)
    world.check(exe, game, work, orders, TEAM, LOAD)
    routes.check(exe, game, work, orders, TEAM, LOAD, EXPLORE)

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
