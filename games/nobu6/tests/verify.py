"""Compare LINK dispatch with DOS and replay a campaign in fresh processes."""

import struct
import subprocess

from analyze import Analyzer, load_mz, load_mz_overlays
from unicorn import UC_ARCH_X86, UC_MODE_16, Uc, x86_const as x

from common.dos import checked_file

from ..generate import BASE, HASHES, OVERLAY
from . import campaign
from .smoke import LOAD, START, TITLE, check as smoke, play, stage


def compare_stubs(exe, game):
    raw = checked_file(game, "MAIN.EXE", HASHES)
    resident, _, _, manager, _ = load_mz(raw, BASE[4])
    # Read the actual overlay numbers from the MZ headers independently
    # of the compact index used by the generator.
    segments = {}
    at = (Analyzer(raw).img_size + 511) & ~511
    cs = OVERLAY
    for part, _ in load_mz_overlays(raw, BASE[4]):
        number, = struct.unpack_from("<H", raw, at + 26)
        segments[number] = cs, len(part)
        at += (Analyzer(raw[at:]).img_size + 511) & ~511
        cs += (len(part) + 15) // 16
    assert len(segments) == 45 and 41 not in segments
    rules = exe.with_name("nobu6_rules" + exe.suffix)
    jumps = subprocess.check_output([rules], timeout=15, text=True).splitlines()
    assert len(jumps) == 904
    u = Uc(UC_ARCH_X86, UC_MODE_16)
    u.mem_map(0, 0x100000)
    u.mem_write(BASE[4] * 16, resident)
    u.reg_write(x.UC_X86_REG_CS, manager)
    for i, jump in enumerate(jumps, 1):
        u.reg_write(x.UC_X86_REG_ES, 0x13BF)
        u.reg_write(x.UC_X86_REG_BX, i * 6 + 2)
        u.emu_start(manager * 16 + 0x7CA, manager * 16 + 0x7E8, count=16)
        seg, size = segments[u.reg_read(x.UC_X86_REG_CX)]
        ip = u.reg_read(x.UC_X86_REG_DX)
        assert ip < size and jump == f"{seg} {ip}", (i, jump, seg, ip)
    print("Matched all 904 compiled overlay entries with the DOS INT 3Fh resolver")


INTRO = {
    15200: "d299a311d870ea79fdbdd460323b44e22292faab7056c607623bbda3e25ac8cc",
    45000: "253a76305750d611300d4e83e7c0f04c8be4bb97368b72eb74a0bef2e65f1ea6",
    110000: "af18e1ac2da96079fcade9d750d8f553b4b3abab3f634e617ea604a27e43d022",
}
EXIT = {
    13500: "aee5d2b478aaa42133483a39cfbf91144d12acb96f6b5021acb4e8c94845cf8c",
}
BLANK = {
    23000: "fcb67b30160ebe21993844c1ef971ccc43fc4adbd0987ea7144fa0a4233b033a",
}
SAVE = START + [(81000, 271, 23), (82700, 121, 73), (85500, 311, 243), (87200, 271, 162)]
SAVED = {
    80000: "13dddf4cf0ac573b481d4f982e3014a32d96ed7dc0372c0a4d939c3caacfac07",
    84500: "8b92a914a1cd6f86f47e6ae4ecc6738c61b1f48aced26e893bd6a4e51866f5cb",
    86500: "e63cb0a3fc16f86d13f374f10eee8920c611f65a0f61f06d9208823715382e5c",
    90000: "13dddf4cf0ac573b481d4f982e3014a32d96ed7dc0372c0a4d939c3caacfac07",
}
RESUME = LOAD + [(16500, 315, 242), (18000, 273, 162)]
LOADED = {
    16000: "8774d611d8a8cb1c676beabb0b74800a3186bacd2cbc4c267599dd1a6a2e62be",
    17000: "ff3d12ea74e58bb32c5895a11279ec8f6d503dcf7f6253717feac88543645c71",
    24700: "13dddf4cf0ac573b481d4f982e3014a32d96ed7dc0372c0a4d939c3caacfac07",
}

# First order in politics, personnel, corps, commerce, diplomacy and espionage.
ORDERS = (
    (39, "3345b3685a882047bbc48ce04c5be970ac323b098f91f36c49d049d6eb10518d"),
    (72, "541799299116bc5b6fa11a6c7613aeb8945e73e515f2150cb99b592f03ae769c"),
    (104, "c738a340d3fa949aba5210005c6852d91a7307b4f4e556f07cb74c5d9f7e84bb"),
    (137, "1181baabe3a4c661abf7d93c5c84be945ff63d49d95072f921e21862d6f9489b"),
    (169, "af0a73d0eef378e22d412e3f55c387b7246c534e23421fd713501ded8811b7a2"),
    (201, "3631a2427815e9a3c4882b6162c460f13a7ddf7996b2d4c03117cd5f8acd353a"),
)
TURN = RESUME + [
    (26000, 303, 21), (28100, 280, 273), (94000, 320, 294),
    (104000, 320, 294), (116000, 320, 294),
]
SEASON = {
    91000: "4122fec1125725ff350d86058e3fe29be7045236ac8beb14c0add95eaa365a15",
    129000: "b69f6097f028ac01e15a880a46d3b2650e4295324edbd74e71f0cc3026123f09",
}
BATTLE = RESUME + [
    # Declare war against Ishikawa and decline pre-battle diplomacy.
    (26000, 233, 199), (27800, 321, 274), (29500, 253, 216), (31500, 360, 90),
    (35400, 440, 90), (39000, 441, 91), (41700, 441, 91), (44200, 276, 261),
    # Select two officers, deploy and delegate the rest of the battle.
    (51200, 270, 274), (52800, 270, 294), (54800, 213, 214), (57200, 210, 220),
    (59500, 560, 95), (61700, 569, 111), (70000, 83, 53), (72500, 79, 82),
]
FIELD = {
    48000: "8857e8c925d2b6b0d4eb27ebc31cbe127c2d38ac258bcf9545c3e3606157e589",
    54000: "7124a91b18f7aeb6695eecffdf09f91c8588e2d3586caedb4a9834a8f96430c1",
    69000: "0e5ae3324975677e6d84200bf8f8436a5edd52b56749d453c9e0f472f3101996",
    71500: "937344486d270c31c4934dfeb89aac14d7f818198cae66bf0b3e5fa7399dcfb9",
    91000: "b40e54ca336cb532ab33ffbe38b2f1135b789bad1818bf5fa8a7c227c7cb7bba",
    230000: "9cc8aef85e2c46ababc97d33b6bc682f853760c41c38fc647f7b79e3dfcd35d2",
    340000: "e1364179ac0cc539c2f46afcdeda44c7c9ee44b6530e8359eaa88a0c565c1d1d",
    480000: "c0b732bf000279f6047245ccbc4f844a35e4272e16b17789647b28ce7d26fa54",
}


def check(exe, game, work):
    compare_stubs(exe, game)
    smoke(exe, game, work)
    run = stage(game, work)
    save = run / "SAVEDAT.NB6"
    trace = play(exe, run, LOAD + [(13500, 279, 274)], BLANK)
    assert "wb+ SAVEDAT.NB6" in trace
    blank = save.read_bytes()
    assert len(blank) == 751359 and blank[11:27] == bytes(16)
    play(exe, run, SAVE, SAVED)
    saved = save.read_bytes()
    assert len(saved) == len(blank) and saved[:15] == blank[:15]
    assert saved[15:27] == bytes([1]) + bytes(11)
    play(exe, run, RESUME, LOADED)
    assert (run / "frame80000.raw").read_bytes() == (run / "frame24700.raw").read_bytes()
    for pos, digest in ORDERS:
        play(exe, run, RESUME + [(26000, pos, 199), (27800, 60, 248)], {31400: digest})
    play(exe, run, TURN, SEASON)
    play(exe, run, BATTLE, FIELD)
    assert save.read_bytes() == saved
    print("Verified slot three, cold reload, orders, seasonal events and a delegated battle")
    play(exe, run, [], INTRO, keys=())
    trace = play(exe, run, TITLE + [(12000, 320, 272), (15100, 320, 270)], EXIT, stop=27000)
    assert "exit 4 4c01" in trace and "exit 0 " in trace
    campaign.check(exe, game, work, saved, RESUME, BATTLE)
