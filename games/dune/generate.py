"""Static translation of the Chinese floppy release of Dune."""

from analyze import load_dos
from blocks16 import discover, near_table, writable_far, writable_rel16
from lift16 import Lifter
from step16 import opcode_patch, opcode_variants

from common.dos import checked_file, word
from common.translate import generate_images

TARGET = "DuneNative"
VERIFY_TARGETS = ()
HASHES = {
    "LOGO.EXE": "275e1a3fa7694803979626b46d1c4b60a5b2ad1e988c5d017c994fd79c7f93d1",
    "DUNEPRG.EXE": "733f0b56c422efa4ef82a743a65dccf07e8fb919585e1a72a7660d6900a2f74c",
    "DUNE386.HSQ": "25d029e936edd3dc1097ab032b23dbf5f0dbe1f39fe3ed5d5cb3325cfbf7d1c8",
    "DUNESDB.HSQ": "0d64923a9e2b9c970b12f0097dbcb398f283dbbcf9956bd9313492da133e5c3a",
}


def unpack(data):
    """Decode Cryo HSQ, including overlapping backwards references."""
    pos = 6
    mask = 1
    out = bytearray()

    def bit():
        nonlocal pos, mask
        if mask == 1:
            mask = word(data, pos) | 0x10000
            pos += 2
        value = mask & 1
        mask >>= 1
        return value

    while True:
        if bit():
            out.append(data[pos])
            pos += 1
            continue
        if bit():
            pair = word(data, pos)
            pos += 2
            offset = (pair >> 3) - 8192
            count = pair & 7
            if not count:
                count = data[pos]
                pos += 1
                if not count:
                    break
        else:
            count = bit() * 2 + bit()
            offset = data[pos] - 256
            pos += 1
        for _ in range(count + 2):
            out.append(out[offset])
    if len(out) != int.from_bytes(data[:3], "little"):
        raise ValueError("Unexpected HSQ driver length")
    return bytes(out)


def images(game):
    logo = checked_file(game, "LOGO.EXE", HASHES)
    yield 3, 0x200, *load_dos(logo, 0x200, entry=(0x200, 0))
    raw = checked_file(game, "DUNEPRG.EXE", HASHES)
    image, ss, sp = load_dos(raw, 0x200, entry=(0x200, 0))
    # BC65..BC87 fills the keyboard INT slots before any call into the prompt.
    image = bytearray(image)
    for pos in range(0xBC65, 0xBC88, 7):
        slot = word(image, pos + 3)
        image[slot:slot + 2] = image[pos + 5:pos + 7]
    # Exit uses a writable far JMP to the INT 20h stub in the PSP.
    yield 0, 0x1F0, b"\xcd\x20" + bytes(254) + image, ss, sp
    for module, base, name in ((1, 0x21E2, "DUNE386.HSQ"), (2, 0x458E, "DUNESDB.HSQ")):
        driver = unpack(checked_file(game, name, HASHES))
        yield module, base, *load_dos(driver, base, com=True, entry=(base, 0x100))


def program_roots(program):
    # IRQ0 calibration, timer, IRQ1, mouse, EMS transfers and exception handlers.
    # EC9B is also the far return used for synthetic driver calls in the path tests.
    yield from (0, 0xEABF, 0xF237, 0xF2AA, 0xEC60, 0xEC9B, 0xF0CE, 0xF112, 0xEB5A, 0xEBB7)
    # 1CBB and the map, text and sprite function slots in DS and CS.
    yield from (0x316A, 0x4CB3, 0x5328, 0x734F, 0xD1E7, 0xD4A0, 0xD510, 0xD540, 0xDB76)

    # Menu records are a mode byte and a scroll position, followed by
    # (label, callback) pairs terminated by a zero label.
    for start, end in ((0x1256A, 0x12596), (0x125C6, 0x12786)):
        pos = start
        while pos < end:
            pos += 2
            while word(program, pos):
                yield word(program, pos + 2)
                pos += 4
            pos += 2
        assert pos == end

    # BP callbacks to CA67/E70A and 3A99/74E3, timed SI callbacks to DE48,
    # menu continuations (BX at D747/D760), and the return pushed at 5C1D.
    yield from (
        0x0201, 0x025F, 0x0293, 0x066B, 0x06EA, 0x07CD, 0x0A40, 0x0B69,
        0x0D25, 0x1110, 0x12EE, 0x1302, 0x1352, 0x16F9, 0x1903, 0x1917,
        0x1928, 0x19C1, 0x1BC9, 0x1E0D, 0x22A7, 0x22AF, 0x22B7, 0x295B,
        0x2AA3, 0x2AA9, 0x2BC1, 0x2BD4, 0x2D0E, 0x2D92, 0x2DD0, 0x3059,
        0x3093, 0x3127, 0x3191, 0x325F, 0x3462, 0x34C9, 0x3517, 0x37B7,
        0x3881, 0x38D1, 0x3CBE, 0x3CC5, 0x4386, 0x4430, 0x4D62, 0x4DF8,
        0x4FD3, 0x5164, 0x525D, 0x5572, 0x5578, 0x5694, 0x5962, 0x5BFC,
        0x5D71, 0x5D86, 0x5D9D, 0x5DBA, 0x5DD7, 0x5F49, 0x65E9, 0x68CA,
        0x6915, 0x6959, 0x6E4A, 0x702C, 0x741A, 0x75AE, 0x77BA, 0x7A14,
        0x7C0D, 0x7CBD, 0x7D30, 0x7D56, 0x7D79, 0x8132, 0x814B, 0x8242,
        0x82C2, 0x83AF, 0x83BF, 0x83FB, 0x8458, 0x8493, 0x84D3, 0x84F6,
        0x8BCD, 0x9096, 0x924C, 0x9598, 0xA2F5, 0xA346, 0xA37C, 0xA5DE,
        0xA752, 0xAE41, 0xAEFA, 0xAF1B, 0xB093, 0xB0E7, 0xB6AE, 0xB6CB,
        0xB7DB, 0xB8D4, 0xBC56, 0xBDD5, 0xBE02, 0xBE04, 0xBF0A, 0xC216,
        0xC350, 0xC39D, 0xC832, 0xC86C, 0xCA86, 0xD1F5, 0xD639, 0xD70E,
        0xD84B, 0xD851, 0xE278, 0xE27A,
    )


def analyze(module, base, data):
    if module == 3:
        # The timed HNM loop at 0FEA calls BP set by 0E15.
        return discover(module, base, data, [(base, 0), (base, 0xE46)])
    program = data[256:] if module == 0 else data
    tables = {
        0: [
            # Intro and credits, progression and ending scripts.
            (0x149, 8), (0x2AB, 41, 12), (0x2B1, 41, 12),
            (0x1679, 27), (0x18E3, 12), (0x1AC8, 16),
            # Time of day, map, troop orders, script commands and cursor movement.
            (0x21BF, 16), (0x674C, 8), (0x7AD5, 16), (0x7B06, 16),
            (0xADA9, 16), (0xABEA, 15), (0xE39C, 8),
            # Characters, input handlers, clickable rectangles and menu actions.
            (0x10F3C, 16, 16), (0x120AE, 28), (0x120F4, 23, 14),
            (0x12276, 36, 14), (0x127A6, 16, 4), (0x127E8, 25, 4),
            (0x12A36, 7), (0x12A46, 7),
        ],
        1: [(0x1467, 4), (0x14F4, 4), (0x244A, 31), (0x30C4, 12), (0x38AA, 7)],
        2: [(0x131, 8), (0xB23, 14), (0xB13, 8)],
    }
    cs = 0x200 if module == 0 else base
    targets = [ip for table in tables[module] for _, ip in near_table(program, cs, *table)]
    if module == 0:
        roots = list(program_roots(program))
    else:
        # E8F4 fills 45 graphics and 11 Sound Blaster far pointers.
        roots = list(range(0x100, 0x187 if module == 1 else 0x121, 3))
        if module == 1:
            roots.extend([0x26DF, 0x274B, 0x1C4D, 0x1C4F, 0x1D8F])
        else:
            roots.extend([0xBED, 0xDD1])  # DSP probe and completion IRQs
    roots.extend(targets)

    def replace(cs, inst):
        ip = inst.address
        if module == 1:
            # The globe renderer selects a second shading loop and can
            # negate the longitude offset before indexing the map.
            if ip == 0x1D10:
                return opcode_variants(ip, (b"\x90\x90", b"\xeb\x7d"), invalid="missing", short_branches=True)
            if ip in (0x1D6B, 0x1DEE):
                writable_rel16(inst)
            # Mirrored sprites change the row stride and horizontal step.
            if ip in (0xBF6, 0xC81, 0xDB1, 0xDD0, 0xE31, 0xE8E, 0xEC0):
                return opcode_patch(inst, (b"\x81\xc7\x40\x01", b"\x81\xef\x40\x01"), invalid="missing")
            if ip == 0xDC5:
                return opcode_patch(inst, (b"\x47", b"\x4f"), invalid="missing")
            # Clipping chooses one of eight blitters by patching LOOP rel8,
            # ADD SI,imm8 and MOV BP,imm16 through CS:[SI+disp].
            if ip in (0x1595, 0x16AA):
                return 2, (f"cpu->ip={ip + 2}; if (--cpu->cx) cpu->ip += "
                           f"(int8_t)mem_read8(cpu,cpu->cs,{ip + 1});")
            if ip in (*targets[:8], 0x15F2):
                return 3, (f"cpu->si=flags_add16(cpu,cpu->si,(int8_t)mem_read8(cpu,cpu->cs,{ip+2}));"
                           f"cpu->ip={ip+3};")
            if ip - 3 in targets[:8]:
                return 3, f"cpu->bp=mem_read16(cpu,cpu->cs,{ip+1});cpu->ip={ip+3};"
        if module == 0:
            # The optional diagnostic menu swaps RET and NOP, or writes
            # a RET over the first instruction of a function.
            if ip in (0x44E3, 0x5F00, 0xACC7, 0xACD3, 0xAD1C, 0xACDD, 0xE7AB,
                      0xB182, 0xB1D4, 0xB1EB, 0xB289):
                lift = Lifter()
                if inst.mnemonic != "ret":
                    lift.lift_instruction(inst, 0)
                body = "\n".join(lift.output)
                return inst.length, (f"if(mem_read8(cpu,cpu->cs,{ip})==0xc3) cpu->ip=pop16(cpu);"
                                     f"else {{ {body} cpu->ip={ip+inst.length}; }}")
            if ip == 0xAADF:
                return opcode_patch(inst, (b"\x75\x05", b"\xeb\x05"), invalid="missing", short_branches=True)
            if ip == 0xA27C:
                return opcode_patch(inst, (b"\x25\x03\x00", b"\x25\x07\x00"), invalid="missing")
        if module == 0 and inst.address in (0xA2, 0xF29F, 0xF314, 0xF319):
            writable_far(inst)

    entries = [(cs, ip) for ip in roots]
    if module == 0:
        entries.append((base, 0))
    return discover(module, base, data, entries, replace=replace)


def generate(game, out):
    generate_images(out, images(game), analyze, movable=(1, 2))
