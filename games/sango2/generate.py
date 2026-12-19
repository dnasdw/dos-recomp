"""Translate MAIN and the Turbo Pascal programs it runs with DOS EXEC."""

import struct

from analyze import load_mz
from blocks16 import discover, near_table, writable_interrupt
from step16 import host_far_call, pushf386
from unicorn import UC_ARCH_X86, UC_MODE_16, Uc
from unicorn.x86_const import (
    UC_X86_REG_CS,
    UC_X86_REG_DS,
    UC_X86_REG_ES,
    UC_X86_REG_IP,
    UC_X86_REG_SP,
    UC_X86_REG_SS,
)

from common.dos import checked_file, word
from common.translate import generate_images

TARGET = "Sango2Native"
VERIFY_TARGETS = ()
HASHES = {
    "MAIN.EXE": "2096134be070033f1eed55992e83a469e8484b1f145e12cad910d91c0284d830",
    "TITLE2.EXE": "aadac76f80a2ea0a40992c159164d2112408277a1aa22aec598188aa92303fc1",
    "TITLE3.EXE": "0e90529ea54e486d3f160636ad410c41d9c066f2a5637a7c77164be2dc2cd9c8",
    "ROLE.EXE": "6cbeb0a2d57d7edfbc0cfb1a329af517554ded49b1f5da979c196da239fb5cad",
    "SHOWNAME.EXE": "051a931cf441865ae67ac9d785198f3112fdd50e48c6b674ee1e73bae521e53e",
    "MARKV.EXE": "c982a5eab190a86bd9ccadb137475345702fde7706e12aa02ba3b62a1be4ea8e",
    "SANGOKU2.EXE": "c581ef1585a4d83586aaf5dc036ebcb482630164dc650a833688881f7bf4d44a",
    "FIGHT.EXE": "059942d842ad6b0360c8b8f3fad62ed2a1bd7e15528668af1710d9959faa6c77",
    "REVIEW.EXE": "822dbdc60fbb2d3c6ef702cd3ab4ce6ab77041c9c51aa5e4c877b0355a2b9e98",
    "THANK.EXE": "83e0d165d1ee5f7a2e213b62f390a9ef2582d0632cc8b5d083a5b88e814c6482",
}
ENTRY = (0x2AB, 0x110E, 0x1B96, 0xF2E, 0x6D0, 0x391, 0x2D45, 0xA801, 0x5CFA, 0x944)
# SS and SP at the PKLITE far transfer into Pascal startup.
PACKED = {
    1: (0x199B, 0x4000),
    2: (0x1B01, 0x4000),
    6: (0x41BC, 0x2DE6),
    7: (0x2D5A, 0x36B0),
    9: (0x12F1, 0x4000),
}


def images(game):
    for module, name in enumerate(HASHES):
        base = 0x600 if module else 0x200
        data, ss, sp, cs, ip = load_mz(checked_file(game, name, HASHES), base)
        if module in PACKED:
            uc = Uc(UC_ARCH_X86, UC_MODE_16)
            uc.mem_map(0, 0x100000)
            uc.mem_write(base * 16, data)
            uc.mem_write(base * 16 - 254, b"\x00\xa0")
            for reg, value in (
                (UC_X86_REG_CS, cs),
                (UC_X86_REG_SS, ss),
                (UC_X86_REG_SP, sp),
                (UC_X86_REG_DS, base - 16),
                (UC_X86_REG_ES, base - 16),
            ):
                uc.reg_write(reg, value)
            uc.emu_start(cs * 16 + ip, base * 16 + ENTRY[module], count=12000000)
            cs, ip, ss, sp = (uc.reg_read(reg) for reg in (
                UC_X86_REG_CS, UC_X86_REG_IP, UC_X86_REG_SS, UC_X86_REG_SP
            ))
            if (ss, sp) != PACKED[module]:
                raise ValueError(f"Unexpected PKLITE stack in {name}")
            data = bytes(uc.mem_read(base * 16, (ss - base) * 16))
        if (cs, ip) != (base, ENTRY[module]):
            raise ValueError(f"Unexpected startup in {name}")
        yield module, base, data, ss, sp


# Graph unit segment, detection callback registered by InstallUserDriver.
GRAPH = {
    1: (0x93E, 0x600, 0x147),
    2: (0xA24, 0x600, 0x147),
    3: (0x878, 0x600, 0x544),
    5: (0x904, 0x600, 0x58),
    6: (0x2F75, 0x2D39, 0x79),
    7: (0x1ABB, 0x10B4, 0x528),
}


def prepare(module, base, data):
    entry = ENTRY[module]
    rt = word(data, entry + 3)
    crt = base + (data.index(b"\xc7\x45\x10\x67\x03\x8c\x4d\x12") - 0x357) // 16
    # TextRec OpenFunc, InOutFunc and FlushFunc, assigned via procedure pointers.
    text = word(data, (rt - base) * 16 + (0x56F if module else 0x30C))
    roots = [(base, entry), (rt, text), (rt, 0xD6)]
    roots.extend((rt, ip + (0x263 if module else 0)) for ip in (0x40B, 0x43B, 0x460, 0x480))
    roots.extend((crt, ip) for ip in (0x367, 0x39F, 0x44C, 0x47D))
    if module == 6:
        # MemAvail traverses the free list with CALL BX. ReadLn calls AX.
        roots.extend((rt, off) for off in (0x2FC, 0x81E))
    if not module:
        roots.append((0x23F, 0x3E9))  # INT 66h resource reader

    image = bytearray(data)

    def align(pos, size):
        # The Pascal units move each embedded driver down to a paragraph boundary.
        start = pos & ~15
        image[start:start + size] = data[pos:pos + size]
        return base + start // 16

    if module in GRAPH:
        graph, cs, ip = GRAPH[module]
        roots.append((cs, ip))
        shift = 0x18 if module == 3 else 0
        roots.extend((graph, off + shift) for off in (0xA3, 0xB7, 0x136))
        roots.append((graph, 0x55))
        # Graph's filter dispatch chains to the linked SVGA256 driver.
        pos = data.index(b"\x2e\xff\x2e\x71\x00") - 10
        filt = align(pos, 0x19FA)
        roots.append((filt, 0))
        for off, count in ((0x4FD, 8), (0x17C9, 4), (0x184A, 4)):
            roots.extend(near_table(data, filt, pos + off, count))
        roots.extend(near_table(data, filt, pos + 0x13, 47))
        pos = data.index(b"pk\x08\x08") + 0xA0
        driver = base + pos // 16
        roots.append((driver, 0))
        # CALL DX in the bank switching test.
        roots.append((driver, 0x140A if module == 5 else 0x1477))
        # The VGA register tests select this bank routine for offscreen spans.
        roots.append((driver, 0x1185 if module == 5 else 0x118F))
        roots.extend(near_table(data, driver, pos + 0x17, 46 if module == 5 else 54))

    pos = data.find(b"\xb8\x12\x34\x8e\xd8\x8c")
    if pos >= 0:
        vector = data.index(b"\xb0\x65\x50\xbf")
        roots.append((word(data, vector + 7), word(data, vector + 4)))
        music = align(pos, 0x1B85)
        for off in (1, 0x3F, 0xB3, 0x1FE, 0x115A, 0x1172, 0x119D):
            struct.pack_into("<H", image, (music - base) * 16 + off, music)
        roots.extend((music, ip) for ip in (0, 0x38, 0x10B8))
        roots.extend(near_table(data, music, pos + 0x12A6, 7))

    pos = data.find(b"\xe9\x51\x07CT-VOICE")
    if pos >= 0:
        voice = align(pos, 0x9BD)
        roots.extend((voice, ip) for ip in (0, 0x34E, 0x3E1, 0x4F7, 0x83A))
        roots.extend(near_table(data, voice, pos + 0x85, 6))
        roots.extend(near_table(data, voice, pos + 0x93, 7))
        roots.extend(near_table(data, voice, pos + 0xA1, 8))

    def replace(cs, inst):
        if cs == rt and inst.address == 0xCA:
            return pushf386(inst)
        if cs == 0x28D and inst.raw in (b"\xff\x1e\xa6\x09", b"\x26\xff\x1e\xa6\x09"):
            return host_far_call(inst, "xms")
        if inst.raw == b"\xcd\x00":
            # Dos.Intr writes its vector directly into the INT instruction.
            writable_interrupt(inst)

    # System.Halt never returns. Some calls end immediately before data.
    return image, *discover(module, base, image, roots, replace=replace,
                            noreturn_targets={(rt, 0x116)})


def analyze(module, base, data):
    return prepare(module, base, data)[1:]


def generate(game, out):
    generate_images(out, images(game), analyze)
