"""Static DOS images for the BGS launcher, shell and game programs."""

from hashlib import sha256

import blocks16
import step16
from analyze import load_dos

from common.dos import checked_file
from common.translate import generate_images

TARGET = "BgsNative"
VERIFY_TARGETS = ()
HASHES = {
    "BGS.COM": "f30f9f2f2d4d4c91090de99c0c3e4f45bd6ac52f97b47921a05af960d82560cb",
    "FLI.EXE": "a521d987e8343af39dd61568d3dc9719cfc97f67106edbb76592c1e582d390c6",
    "MUSIC.EXE": "b5816d404b7ab9c0d9fba0643c56008aa37911b153027c6374a3ed9477265d7b",
    "SPIC.EXE": "69fb49a352e77c2ad20e87d6b84aa59dff2972cb9f6dad1e724d9b31071d204d",
    "SHL.EXE": "6db0ab816f24b345768e3c14897a99d7090066ea5a762b2a02fef80fbb78d1a9",
    "GSOP.EXE": "40eb0bd7e5803ec9bf878b46a82a17d4de8c7ab33229bf6a51de51f464894903",
    "ICATCH.EXE": "a3a8ea51fcc82d9ce25b4434a4b48a5e5ba3af7bd1a60d490b384948ff463dcc",
    "MENU.EXE": "23ea2767cc9a51743c18d7d1739e434e5988d1b51f225adc45545876342a8248",
    "MAIN.EXE": "e0a5fa8b7cee80aa89e638a8501b7af1f686bc4e67afd5b12516e06655939dbd",
    "SELL.EXE": "b3bbc2334eb2808c0cfcb2c1db5346641188eb397c662a2f0c63d046571615e9",
    "MEND.EXE": "3e65edded96804eaeebff72ec31d2941f05629a3ce0afdeddcac5af6bbdfd086",
    "GSEND.EXE": "51fb1fc9ce4f1d3941163135c611fd050cf6a0816f2dd5cca4c2b82050a5afbf",
}

DRIVER = {"CTMIDI16.DRV": "7c2294279053e9f075d87ea93cd7d475b915cb7528de59e6fbd58b2457b8ad1e"}
BASES = (0x200, 0x260, 0x260, 0xC00, 0xC00) + (0x2000,) * 7
ENTRY = {0: (0x200, 0x100), 6: (0x20B7, 0x13C)}


def unpack(raw, base):
    # Run all three nested packers up to the jump into the outer text banner.
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_16
    from unicorn.x86_const import (
        UC_X86_REG_CS, UC_X86_REG_SS, UC_X86_REG_SP, UC_X86_REG_DS, UC_X86_REG_ES,
    )

    data, ss, sp = load_dos(raw, base, entry=(base, 0))
    u = Uc(UC_ARCH_X86, UC_MODE_16)
    u.mem_map(0, 0x100000)
    u.mem_write(base * 16, data)
    regs = (UC_X86_REG_CS, UC_X86_REG_SS, UC_X86_REG_SP, UC_X86_REG_DS, UC_X86_REG_ES)
    u.reg_write_batch(zip(regs, (base, ss, sp, base - 16, base - 16)))
    u.emu_start(base * 16, 0xADD0, count=3000000)
    image = bytes(u.mem_read(base * 16, 25760))
    if sha256(image).hexdigest() != "b651631ef8b0bd4a9cdeff8c2ae4f443042040bc50b6b7130eeb5d001ef8a2f8":
        raise ValueError("MUSIC.EXE unpack failed")
    return image, u.reg_read(UC_X86_REG_SS), u.reg_read(UC_X86_REG_SP)


def images(game):
    for module, name in enumerate(HASHES):
        base = BASES[module]
        raw = checked_file(game, name, HASHES)
        if module == 2:
            yield module, base, *unpack(raw, base)
        else:
            entry = ENTRY.get(module, (base, 0))
            yield module, base, *load_dos(raw, base, entry=entry, com=not module)
    yield 12, 0x6000, checked_file(game, "CTMIDI16.DRV", DRIVER), 0, 0


# Each PNLIB build has its own data segment and location for the XMS vector.
XMS = {4: 0x114A, 5: 0x5276, 6: 0x6DC4, 7: 0x8638, 8: 0x837C,
       9: 0x19AE, 10: 0x82F4, 11: 0x550A}
ROOTS = {
    1: [(0x260, ip) for ip in (0x69D, 0xF31, 0x104A, 0x2FF, 0x3172, 0x31AF)],
    2: [(0x260, ip) for ip in (0x7DB, 0x100E, 0x1127, 0x1CC4, 0x1E09, 0x36A8, 0x2FF, 0x3B02, 0x3B3F)],
    3: [(0xC00, ip) for ip in (0x5CB, 0xE94, 0x1746, 0x32D, 0x26AE, 0x26D6)],
    4: [(0xC00, 0x1C0)],
    # Installed mouse vectors and the ICATCH clock handler.
    5: [(0x244F, 0xC9), (0x2304, 0x5C2), (0x237B, 0x79B), (0x2564, 0xC3)],
    6: [(0x248C, 0xBD), (0x20B7, 0x8B2), (0x2340, 0x5C5), (0x23B7, 0x79E), (0x25A0, 0xC7)],
    7: [(0x2FBB, 0xC9), (0x2E70, 0x5C2), (0x2EE7, 0x79B), (0x30D0, 0xC3),
        (0x2C92, 0xA), (0x2C92, 0x76), (0x2C92, 0x82D)],
    8: [(0x3C23, 0xBF), (0x3AD7, 0x5C8), (0x3B4E, 0x7A1), (0x3D37, 0xC9),
        (0x34C9, 0xE), (0x34C9, 0x7A), (0x34C9, 0x831), (0x39A8, 6), (0x2000, 0x410)],
    9: [(0x2640, 0xC7), (0x24F5, 0x5C0), (0x256C, 0x799), (0x2754, 0xD1),
        (0x22E3, 0), (0x22E3, 0x6C), (0x22E3, 0x823), (0x2000, 0x84)],
    10: [(0x3BFF, 0xC1), (0x3AB3, 0x5CA), (0x3B2A, 0x7A3), (0x3D13, 0xCB),
         (0x34A6, 0), (0x34A6, 0x6C), (0x34A6, 0x823), (0x3984, 8), (0x2000, 0x1F2)],
    11: [(0x23CC, 0xBB), (0x2280, 0x5C4), (0x22F7, 0x79D), (0x24E0, 0xC5)],
    12: [(0x6000, 0x103)],
}


def analyze(module, base, data):
    roots = [ENTRY.get(module, (base, 0)), *ROOTS.get(module, ())]
    if 5 <= module <= 11:
        mouse_cs, ip = ROOTS[module][0]
        roots.extend(blocks16.near_tables(data, base, [
            (mouse_cs, mouse_cs, ip - 5), (mouse_cs, mouse_cs, ip + 0x60, 5),
        ]))
    if module == 12:
        # Creative API functions, MIDI channel and system messages.
        roots.extend(blocks16.near_table(data, base, 0x1E7C, 40))
        roots.extend(blocks16.near_table(data, base, 0x21A6, 26))
        roots.extend(blocks16.near_table(data, base, 0x4328, 3))
    if module in (8, 10):
        # Scenario commands indexed by the first byte of each instruction.
        offset = 0x1F950 + 0x4762 if module == 8 else 0x1F710 + 0x46DA
        roots.extend(blocks16.near_table(data, base, offset, 54))

    def replace(cs, inst):
        if (module, cs, inst.address) in ((1, 0x260, 0x181E), (2, 0x260, 0x1854)):
            blocks16.stack_interrupt(inst, -12)
        if inst.mnemonic == "call far" and module in XMS:
            if (inst.raw == b"\xff\x5e\xfc" or
                    inst.raw == b"\xff\x1e" + XMS[module].to_bytes(2, "little")):
                return step16.host_far_call(inst, "xms")
        if module == 2 and cs == 0x7BC and inst.address in (0x41, 0x6A, 0x88, 0xB7):
            return step16.host_far_call(inst, "xms")
        if module == 0 and inst.address == 0x2CD:
            return step16.host_far_call(inst, "xms")

    indirect = blocks16.bx_switch_hook(module, base, data)
    return blocks16.discover(module, base, data, roots, indirect=indirect, replace=replace)


def generate(game, out):
    generate_images(out, images(game), analyze, movable=(12,))
