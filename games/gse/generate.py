"""Static images for the GSE batch file, resident services and EXEC chain."""

import blocks16
import step16
from analyze import load_dos

from common.dos import checked_file
from common.translate import generate_images

TARGET = "GseNative"
VERIFY_TARGETS = ()
HASHES = {
    "SIM98.EXE": "28e7a8405185e3fc5376162ef8cfdb40ff5a0c614dd9e6cb649c14e9ebeed7df",
    "N18.EXE": "f91f90de122e933e0694ddb46b84e07ad3b1f1c059040be9bcdbfa7d73edf6b5",
    "TSR.EXE": "9f8e60b316c1da5a9070fcd905c1bf8f3c267327aece586920e6110332a0573d",
    "CDSHELL.EXE": "d95f9bbafb274f9dfc4db528d85ab15fa7c38d061651f724dc8f33648ceebcba",
    "TALKDRV.EXE": "e18ca83a0b19c5476cca34df68d8796c2b6f4bbc3461c9cb2b8bd51f0e3e7347",
    "CDDRV.COM": "3e01020d16dfc7ce5c158f2e4dc7ffb4a1e1e892e5a2cd39123c5c160cba3866",
    "GAME.EXE": "325b1409579c7e7aceef4d9c4174b4e8f7b4465bff7d6a6d650d3a6cddef18e6",
    "LOGO.EXE": "2a077c5a4d740e43e74f58f3c28bd635ca27c2a5cc0cfc70db4bfcb4511d6ea6",
    "ICATCH.EXE": "fde678d19398511b48fedad681a5b66469a8bb205502085de8546d6e2874efc9",
    "SELECT.EXE": "c026778d05b9061c7307be0b96f5c71d6c9c9107e652b5b45b97f5416a65d2fd",
    "OPEN.EXE": "4faf06203e42e564660982c3ec08e6fbf68963e0a43e6d78ff846d59d304f025",
    "MENU.EXE": "e68f8335b735902bbec4c97d5f7001913d05044a3da24f9bed232729e73ec854",
    "MAIN.EXE": "bb4bbede4571ac64a6de0d79695c236c12f9a171772d4cce0a49f1bcadb6e0af",
    "SETENV.EXE": "f2b3fe451658c7afcc91446455590278ba1c0ea5ae44d97fc53f2c919b7eebf4",
    "VA.EXE": "298541b152211c60787f2c2a73be791ae12caeac8e1d91d492a81026cf78f3ef",
    "VB.EXE": "7666b8751f256f6b543a5a65f21bb32d1dde80c93a23736fab879ce04f3b4e8d",
    "END0.EXE": "c05c24d37815c696bdd02524cfbc60dbd374b3faabd7a91c37f0d65eb3dceadf",
    "END1.EXE": "85cdbbe963c37cf4b7467f26a1294a6d2dbf8e60955136f1f166aa8fd09b11e0",
    "END2.EXE": "5b264c3761500df03822b429a4d20c112fd5dd136423eebb9895a3828e5e8659",
    "END3.EXE": "c96e1fddaea018e3933a291e0d286e26e211fd2b04938df35cbaa5a10c361089",
    "END4.EXE": "d46fcca6982dc39be24c82ac300ad2c972851b78844d186a8989288dac900896",
    "END5.EXE": "5415649ff3a8ff341b15930530487f7449cb2bf332e9d9f1208e3c4b26ca6076",
    "END6.EXE": "fd5f3c700cb9a3bd457e7d66c06cdeca0c9d351fd7d912f6c9a874570b7de24c",
    "END7.EXE": "4650fa0494a6b65a5400fe664b933f65e104896b911a7fcbe5a2c13f0b8ece40",
    "PROTCD.EXE": "cc18ab7a1f5aa56273d4b7bece5f3b88efdc6b0cc0c6007772a086e52603091b",
    "SB207.EXE": "ed418ea661fc810d0488d87f4569f99eef780130098aab2770e39e39f1daa43a",
}
RESOURCES = {
    "CONFIG.INI": "49dc0e2c4f865324b95b11b09c817da8a1106c56f405f5c741dff8892f2e7d62",
    "TBL/SCEENTRY.TBL": "abcc8812c09863a56b30d40433ada72b138c4845569cb1ea18ebcc0d87bc95d0",
}
BASES = (0x200, 0x300, 0x700, 0x1000, 0x1300, 0x900, 0x1A00) + (0x2000,) * 18 + (0xB00,)
ENTRY_IP = {4: 0x773, 5: 0x100, 25: 0x1A8E}

# XMS entry pointers returned by INT 2Fh, AX=4310h. The font TSR uses
# both ES and CS overrides for the vector at offset 0374h.
XMS_CALLS = {
    2: (b"\x26\xff\x1e\x74\x03", b"\x2e\xff\x1e\x74\x03"),
    4: (b"\x2e\xff\x1e\x08\x00",),
    25: (b"\x2e\xff\x1e\x1a\x03",),
}

# Vectors installed by PLAY.BAT services and Borland runtime callbacks.
ROOTS = {
    0: (0x10, 0x11),
    1: (0xAED, 0x1067, 0x106B, 0xF69, 0x1094, 0x106F, 0x1070, 0x1066, 0xB42),
    2: (0x383,),
    3: (0x1A3, 0x561, 0x1B64, 0x1B8A, 0x7E0, 0xBC5),
    4: (0x66, 0x13D),
    5: (0x33E, 0x280),
    6: (0x2F9,),
    10: (0x282A,),  # OPEN timer callback installed through N18
    25: (0xB8F, 0xD3A),
}
TABLES = {
    0: (0x200, 0x200, 0x26, 15),    # SIM98 INT F0h functions
    1: (0x300, 0x452, 0xB1, 256),   # N18 INT 18h functions
    5: (0x900, 0x900, 0x35C, 4),     # CD-DA requests
    9: (0x2000, 0x25CB, 0x2D6, 2),  # New game and load
    10: (0x2000, 0x2532, 0x1B28, 2),
    12: (0x2DC9, 0x3FFE, 0x568B, 70),  # Scenario opcodes
    14: (0x2000, 0x23FF, 0xDF8, 2),
    15: (0x2000, 0x241E, 0xCCE, 2),
}


def images(game):
    for name in RESOURCES:
        checked_file(game, name, RESOURCES)
    for module, name in enumerate(HASHES):
        base = BASES[module]
        raw = checked_file(game, name, HASHES)
        entry = base, ENTRY_IP.get(module, 0)
        yield module, base, *load_dos(raw, base, entry=entry, com=module == 5)


def analyze(module, base, data):
    roots = [(base, ENTRY_IP.get(module, 0))]
    roots.extend((base, ip) for ip in ROOTS.get(module, ()))
    if module in TABLES:
        roots.extend(blocks16.near_tables(data, base, [TABLES[module]]))
    if module == 12:
        roots.append((0x355C, 0x112B))

    def replace(cs, inst):
        if inst.mnemonic == "call far" and inst.raw in XMS_CALLS.get(module, ()):
            return step16.host_far_call(inst, "xms")

    indirect = blocks16.bx_switch_hook(module, base, data)
    return blocks16.discover(module, base, data, roots, indirect=indirect, replace=replace)


def generate(game, out):
    generate_images(out, images(game), analyze)
