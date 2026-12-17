"""Extract PKLITE's relocated QuickBASIC image and lift it to native code."""

import shutil

from analyze import load_mz, relocated_far_calls, relocated_far_pointers
from blocks16 import discover, near_table
from unicorn import UC_ARCH_X86, UC_MODE_16, Uc
from unicorn.x86_const import (
    UC_X86_REG_CS,
    UC_X86_REG_DS,
    UC_X86_REG_ES,
    UC_X86_REG_IP,
    UC_X86_REG_SI,
    UC_X86_REG_SP,
    UC_X86_REG_SS,
)

from common.dos import checked_file, dos_file, word
from common.translate import generate_images

TARGET = "Rich3Native"
VERIFY_TARGETS = ("rich3_rules",)
HASHES = {
    "RICH3.DAT": "be14be5baba6123922952e5f1b649491cd544fc1a3a03b38a25bb881e41d189e"
}
# INT 11h reports no x87. These MSEM87 hardware-only blocks end in
# the fail-fast replacement below. Keep the trap in the executable.
DEAD_BLOCKS = {
    f"0 3013:{ip}"
    for ip in "00EE 00FB 010B 0184 018D 05FF 0617 0637 063C 064E 0651 067C 0681 0693 0698".split()
}
BASE = 0x500
ENTRY = (0x2E15, 0x42C)
BASIC = (BASE, 0x14A6, 0x1736, 0x1A2B, 0x1AC5, 0x29BA)


def unpack(raw):
    data, ss, sp, cs, ip = load_mz(raw, BASE)
    uc = Uc(UC_ARCH_X86, UC_MODE_16)
    uc.mem_map(0, 0x100000)
    uc.mem_write(BASE * 16, data)
    uc.mem_write(BASE * 16 - 254, b"\x00\xa0")
    for reg, value in (
        (UC_X86_REG_CS, cs),
        (UC_X86_REG_SS, ss),
        (UC_X86_REG_SP, sp),
        (UC_X86_REG_DS, BASE - 16),
        (UC_X86_REG_ES, BASE - 16),
    ):
        uc.reg_write(reg, value)

    # The copied unpacker has finished expanding the image. DS:SI now
    # points at groups of (count, segment, word offsets) for relocation.
    reloc = 0x3EE00 + 0x1C9
    uc.emu_start(cs * 16 + ip, reloc, count=6000000)
    assert (uc.reg_read(UC_X86_REG_CS), uc.reg_read(UC_X86_REG_IP)) == (0x3EE0, 0x1C9)
    table = uc.mem_read(
        uc.reg_read(UC_X86_REG_DS) * 16 + uc.reg_read(UC_X86_REG_SI), 0x1CB5
    )
    sites = []
    pos = 0
    while table[pos]:
        count, start = table[pos], word(table, pos + 1) * 16
        pos += 3
        sites.extend(start + word(table, pos + 2 * i) for i in range(count))
        pos += count * 2

    uc.emu_start(reloc, ENTRY[0] * 16 + ENTRY[1], count=100000)
    assert (uc.reg_read(UC_X86_REG_CS), uc.reg_read(UC_X86_REG_IP)) == ENTRY
    image = bytes(uc.mem_read(BASE * 16, 0x372A0))
    return image, uc.reg_read(UC_X86_REG_SS), uc.reg_read(UC_X86_REG_SP), sites


def analyze(module, base, data, sites):
    roots = [ENTRY, (BASE, 0x30)]
    stop = set()
    # DGROUP holds relocated runtime callbacks. The six BASIC modules
    # also make direct far calls from procedures entered indirectly.
    callbacks = relocated_far_pointers(data, sites, 0x36A00, len(data))
    roots.extend(target for _, target in callbacks if target[0] < 0x3A00)
    for at, target in relocated_far_calls(data, sites, 0, (0x2A7E - base) * 16):
        roots.append(target)
        # ON ... GOTO consumes the byte count and near offsets following
        # the far CALL. The runtime returns to a case or past the table.
        if target == (0x2A7E, 0x100B):
            cs = max(s for s in BASIC if (s - base) * 16 <= at)
            ip = at - (cs - base) * 16
            stop.add((cs, ip))
            count = data[at + 5]
            roots.extend(near_table(data, cs, at + 6, count))
            roots.append((cs, ip + 6 + 2 * count))

    # Tables in the code segments. MSEM87 has adjacent groups for
    # addressing modes, math operations and special argument types.
    for cs, offset, count in (
        (0x2A7E, 0x293C, 14),
        (0x2E15, 0x1230, 20),
        (0x3013, 0x10, 13),
        (0x3013, 0x7A2, 164),
        (0x3013, 0xB57, 4),
        (0x3427, 0x8C9, 25),
        (0x34B6, 0x10C6, 256),
        (0x34B6, 0x132A, 256),
        (0x34B6, 0x15D9, 256),
        (0x34B6, 0x2B1E, 256),
        (0x3837, 0x13CD, 24),
    ):
        roots.extend(near_table(data, cs, (cs - base) * 16 + offset, count))

    # Each QuickBASIC screen descriptor ends in eight near callbacks.
    for table in (0x32CC, 0x32F5, 0x331E):
        roots.extend(near_table(data, 0x2A7E, (0x2A7E - base) * 16 + table + 25, 8))

    # Runtime, CD and Sound Blaster dispatch tables in DGROUP.
    for cs, offset, count in (
        (0x2A7E, 0x1613, 10),
        (0x2E15, 0x1E09, 7),
        (0x3994, 0x1BC3, 8),
        (0x3994, 0x1C15, 8),
    ):
        roots.extend(near_table(data, cs, (0x3A35 - base) * 16 + offset, count))

    for cs, offsets in (
        (0x2A7E, (0x03AC, 0x3874, 0x3347)),  # BASIC input and screen modes
        (0x3013, (0xBA0, 0xB5F, 0xD56)),  # MSEM87 interrupt and return paths
        (0x33D4, (0x006E,)),  # IRQ1 installed directly at 0000:0024 by 33D4:000A
        (0x3427, (0x46,)),  # writable line continuation slots
        (0x34B6, (0x22B1, 0xD8)),
        (0x3837, (0x1494, 0xCE4, 0xDF2)),  # timer and music IRQ chain
        (0x3994, (0x747, 0x764)),  # DSP probe and playback IRQs
    ):
        roots.extend((cs, ip) for ip in offsets)

    def replace(cs, inst):
        # Calls through the XMS entry installed by INT 2Fh/4310h.
        if cs == 0x2E15 and inst.raw == b"\x2e\xff\x1e\xd8\x16":
            return inst.length, f"cpu->ip={inst.address + inst.length}; xms(cpu);"

        if cs == 0x3013 and inst.fpu and not inst.emu87_int:
            # Hardware coprocessor path disabled by INT 11h.
            return inst.length, "missing(cpu);"

    return discover(
        module, base, data, roots, replace=replace, noreturn_calls=stop, emu87_ints=True
    )


def generate(game, out):
    data, ss, sp, sites = unpack(checked_file(game, "RICH3.DAT", HASHES))
    generate_images(out, [(0, BASE, data, ss, sp)], lambda *args: analyze(*args, sites))


def package_assets(game, out):
    """Stage only the original runtime resources, leaving existing saves out."""
    out.mkdir(parents=True, exist_ok=True)
    resources = """
        16.PAT BASE.GOP BB.MKF CALD.A CALD.B CARD.BLK CARDDATA.DAT CCGAME.MKF
        CHANCE.BLK DATE.BLK EVENTVOC.MKF FACE.PCV MAP.MKF MOUSE.MKF MUSIC.MKF
        NEWS.BLK NEWSVOC.MKF NUM16.FON NUM16E.FON NUM16G.FON NUM32.FON NUM8.FON
        NUM8X.FON PLAYER.DAT PPCC.MKF PPG.MKF PPM.MKF PPS.MKF PPW.MKF SAYWIN.MKF
        SCREEN.MKF SETUP.DAT SHOPGBK.DAT SHOUSE.GOP VOC.MKF WINDOW.MKF WINPPSAY.MKF
        WINTAB.MKF WOR16.ASC WOR16.FON WOR24.FON WORD.DAT
    """
    for name in resources.split():
        shutil.copyfile(dos_file(game, name), out / name)
