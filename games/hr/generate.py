"""Translate the real-mode programs launched by HR.BAT."""

import re
import struct

import blocks16
import step16
import vroomm
from analyze import load_dos

from common.dos import checked_file, word
from common.translate import generate_images

TARGET = "HrNative"
VERIFY_TARGETS = ()
HASHES = {
    "SIG.COM": "512f0feeb6835cf99d9211a7c74606e153219968a34689b77ec0fe18d8a52981",
    "OP.EXE": "8154bb80d018210d8d96493bcdb80c44d1c0adb81419966539ae83812e79d2e2",
    "MAIN.EXE": "08ed144e8f8d6e97d19f0759bce2420665998143f2f0f056ab7adc718e550e3e",
    "END.EXE": "7734e3fb0f39fb047dda0fbf39643a4874d519ba9da96ce6fb1e64b59d2b2c60",
}


def overlays(raw, data, base):
    # Keep A000 for planar graphics and E000 for the EMS page frame.
    image = bytearray(data)
    relocs = []
    placed = vroomm.place(image, relocs, raw, 0x58580, base, [(0xB000, 0xE000)])
    if len(placed) != 138 or sum(n for _, _, _, n in placed) != 608:
        raise ValueError("Unexpected MAIN.EXE overlay directory")
    for ip, seg in relocs:
        pos = seg * 16 + ip
        struct.pack_into("<H", image, pos, word(image, pos) + base)
    # Disable the startup and exit records for the disk overlay manager.
    # All far jump slots already point to their final code segments.
    for record in (0xAFE, 0xB0A):
        image[0x52FF0 + record] = 0xFF
    return bytes(image)


def images(game):
    for module, name in enumerate(HASHES):
        raw = checked_file(game, name, HASHES)
        base = 0x200 if module else 0x100
        entry = (base, 0 if module else 0x100)
        data, ss, sp = load_dos(raw, base, entry=entry, com=not module)
        if module == 2:
            data = overlays(raw, data, base)
        if module:
            # CTMIDI.DRV is absent. Supply a host far pointer in the two
            # locals that normally receive the driver's address, then resume
            # at the original registration code (including DMA setup).
            pos = (0, 0xE630, 0x181B0, 0xFBF0)[module] + (0x3DB if module == 1 else 0x3D3)
            if data[pos:pos+2] != b"\x1e\x68" or data[pos+91:pos+94] != b"\x8b\x56\xf6":
                raise ValueError(f"Unexpected CTMIDI loader in {name}")
            stub = bytes.fromhex("c7 46 f6 00 f0 c7 46 f4 00 02 eb 4f")
            data = data[:pos] + stub + data[pos + len(stub):]
        yield module, base, data, ss, sp


def analyze(module, base, data):
    if not module:
        # SIG's INT 81h dispatcher and its three functions.
        roots = [(base, 0x100), (base, 0x105)]
        roots.extend(blocks16.near_tables(data, base, [(base, base, 0x120, 3)]))
        return blocks16.discover(module, base, data, roots)

    roots = [(base, 0)]
    # Borland C++ startup, termination and stdio callbacks.
    ds = (word(data, 1) - base) * 16
    for pos in range(ds + word(data, 0x10D), ds + word(data, 0x13F), 6):
        if data[pos] != 0xFF:
            roots.append((word(data, pos + 4) if data[pos] else base, word(data, pos + 2)))
    for addr in ((0x132, 0x374, 0x588, 0x58C) if module == 2 else (0x132, 0x374, 0x584, 0x588)):
        roots.append((base, word(data, ds + addr - 2)))
    # Addresses stored into Borland's exit handlers and passed as callbacks
    # to formatted file and string I/O.
    callbacks = {
        1: (0x2740, 0x4315, 0x1A27, 0x4365, 0xA70, 0x3A60, 0x3F6C, 0x3F42),
        2: (0x29DD, 0x58A2, 0x1CB3, 0x58F2, 0xBAE, 0x46EB, 0x4B28, 0x4BF7, 0x4BCD,
            0x3F96, 0x5637),
        3: (0x26B3, 0x435F, 0x19FF, 0x43AF, 0xA48, 0x3AAA, 0x3EE7, 0x3FB6, 0x3F8C),
    }
    roots.extend((base, ip) for ip in callbacks[module])
    # scanf uses CALL $+3 / JMP near to push a continuation. Its common
    # reader adds three to the return address and jumps through CX.
    roots.extend((base, match.end()) for match in
                 re.finditer(rb"\xe8\0\0\xe9..", data[:0x1600], re.S))
    # Invalid opcode and critical error vectors installed through setvect.
    vectors = {
        1: ((0x10D2, 0xB), (0x10D9, 0xE)),
        2: ((0x1B75, 0xF), (0x1BBD, 0)),
        3: ((0x122E, 3), (0x1235, 6)),
    }
    roots.extend(vectors[module])
    # Hardware timer callback and the near floating-point error vectors.
    roots.append(((0, 0x10E4, 0x207A, 0x1240)[module], (0, 0xC7, 0xCB, 0xBF)[module]))
    table = (0, 0x888, 0xAD8, 0x8A6)[module]
    roots.extend(blocks16.near_tables(data, base, [(base, base + ds // 16, table, 4)]))
    if module == 2:
        # Sparse case labels precede 22 near addresses.
        roots.extend(blocks16.near_tables(data, base, [(base, base, 0x5203, 22)]))
        for pos in range(0x54CD0, 0x54CD0 + 400 * 8, 8):
            entry = pos - 0x4A00
            if word(data, entry + 4) == 3:
                seg = word(data, entry) - base
                count = word(data, seg * 16 + 12)
                roots.extend((base + seg, 0x20 + 5 * n) for n in range(count))

    def replace(cs, inst):
        # CPU detection tests whether the high FLAGS nibble is writable.
        probe = (0, 0x1DC4, 0x2061, 0x1D9C)[module]
        if cs == base and inst.address == probe:
            return step16.pushf386(inst)
        # The next probe toggles AC using PUSH EAX / POPFD / PUSHFD.
        # The 16-bit CPU stores only FLAGS. EAX still contains the AC bit
        # supplied to POPFD at the second read.
        if cs == base and inst.address in (probe + 0x13, probe + 0x24):
            if inst.raw != b"\x66\x9c":
                raise ValueError(f"{module}: expected PUSHFD at {inst.address:04x}")
            ac = " | (cpu->eax & 0x40000)" if inst.address == probe + 0x24 else ""
            return 2, f"push32(cpu, (cpu_flags16(cpu) & 0x7fd7){ac}); cpu->ip={inst.address+2};"
        if cs == base and inst.address == (0, 0x253F, 0x27DC, 0x24B2)[module]:
            blocks16.stack_interrupt(inst, -12)

    def indirect(cs, inst, add):
        if inst.mnemonic != "jmp" or inst.op1.seg != "cs" or (cs, inst.address) == (base, 0x4D77):
            return
        # Borland bounds BX directly, then doubles it for a word table.
        pos = (cs - base) * 16 + inst.address
        guard = re.search(rb"\x83\xfb(.)(?:\x77.|\x76\x03\xe9..)\x03\xdb\Z",
                          data[pos-10:pos], re.S)
        count = guard[1][0] + 1 if guard else None
        targets = blocks16.bx_switch_targets(data, base, cs, inst, default_count=count)
        if not targets:
            raise ValueError(f"{module}: unknown switch at {cs:04x}:{inst.address:04x}")
        for target in targets:
            add(*target)

    return blocks16.discover(module, base, data, roots, replace=replace, indirect=indirect)


def generate(game, out):
    generate_images(out, images(game), analyze)
