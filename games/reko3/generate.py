"""Static translation of the REKO3 shell, resident drivers and DOS children."""

from analyze import load_com, load_mz, mz_far_pointers, mz_pushed_far_pointers
from blocks16 import (
    ax_switch_count,
    discover,
    near_table,
    stack_interrupt,
    writable_disp16,
    writable_far,
)
from lift16 import patch_immediates
from step16 import opcode_variants

from common.dos import checked_file, word
from common.translate import generate_images

# The launcher's 4Ah resize leaves ZF clear and the initial free block
# exceeds 8393h paragraphs. Mouse reset always reports an installed mouse.
# Driver EXEC returns with carry clear and the host never dispatches INT 24h.
DEAD_BLOCKS = {
    f"0 0200:{ip}"
    for ip in (
        "0771 0774 0777 077A 0781 0784 07F7 07FA 0802 0805 0808 0829 "
        "099E 09A0 09A6 09AA 09AD 09B4 09B7 "
        "09D2 09DD 09DE 09F7 09FC 0A00 0A04 0A0D"
    ).split()
}

TARGET = "Reko3Native"
VERIFY_TARGETS = ("reko3_rules",)
HASHES = {
    "REKO3.COM": "15ab96b5e74368b2b1a95c79c92c1bba1fdd787e054ce7592865a275fe66e3fa",
    "SBOPL2.COM": "41143882e1a229ec4bd72902e00267056e9af601f966b347196ecd7e04f3a530",
    "GRPDRV.EXE": "bf9d3c82dcf347aaa1bac6dbb62143002f55b74a04fed46cc01a0fb6ed59064c",
    "TFDED.COM": "57db61a49d4a1ca525d14aca210457c57ec2c2caf04d58b99f4a51e053762371",
    "OPEN.EXE": "8a9703e78232ba3748045b871d043fb35f0a67e847e83b7ce51f183c205254b1",
    "MAIN.EXE": "45e0b40b34943b3dbf05266d5a5fbdbeb2d8498c85e5a4a98082a040420c1aa5",
    "END.EXE": "3da89e8e735e2bbca43bb6eda6b370b117140f0cfe0989710098ca88ab8e4aeb",
}
ENTRY = (0x100, 0x100, 0, 0x100, 0xABE, 0xBCE6, 0xE36)
BASE = (0x200, 0x300, 0x480, 0xA00, 0xB00, 0xB00, 0xB00)


def images(inputs):
    for module, raw in enumerate(inputs):
        load = load_com if module in (0, 1, 3) else load_mz
        base = BASE[module]
        data, ss, sp, cs, ip = load(raw, base)
        assert (cs, ip) == (base, ENTRY[module])
        yield module, base, data, ss, sp


def analyze(module, base, data, raw):
    roots = [(base, ENTRY[module])]
    # Shell hooks, SBOPL2 IRQ and service stubs, GRPDRV blitters, TF-DED
    # interrupt, then each child's CRT, mouse, timer and error callbacks.
    extra = (
        (0x75E, 0x9DE, 0xA1A),
        (0x108, 0x10A, 0x10C, 0x10E, 0x225),
        (
            0x18,
            0x2163,
            0x2186,
            0x3F7F,
            0x3FE7,
            0x3E9B,
            0x3BCF,
            0x3C0D,
            0x4528,
            0x46AF,
            0x4266,
            0x424C,
            0x49EC,
            0x26B0,
            0x4061,
            0x4072,
        ),
        (0x104,),
        (0xB8B, 0xC98, 0x289E, 0x289F, 0x292E, 0x237A, 0x2C64, 0x92DA, 0x9C0E),
        (0xB947, 0xBDB3, 0xBEC0, 0xC6BE, 0xC6BF, 0xC74E, 0xCA6A),
        (0xF03, 0x1010, 0x2C16, 0x2C17, 0x2CA6, 0x26F2, 0xA34E, 0xAC48),
    )
    roots.extend((base, ip) for ip in extra[module])
    # The resident dispatchers index near pointers (including RET-based
    # dispatch in GRPDRV). The EXEs have additional in-segment jump tables.
    tables = (
        ((0x72A, 3), (0x750, 5)),
        ((0x29A, 16), (0xCA3, 21), (0xEF8, 5)),
        ((0x3D, 38), (0x4047, 12)),
        ((0x6C8, 8), (0x688, 32)),
        ((0x1370, 8), (0x27E, 5)),
        ((0x514A, 9), (0x5302, 5), (0x6FE0, 16), (0x5A06, 5), (0x8367, 5)),
        ((0x16E8, 8), (0x27E, 5), (0xABD, 5)),
    )
    for start, count in tables[module]:
        roots.extend(near_table(data, base, start, count))
    if module >= 4:
        # DGROUP initializers and callback arrays. MAIN also relocates
        # ordinary pointers into its data segment in the same range.
        ranges = {4: (0xB886, 0xB8EA), 5: (0x30E4A, 0x34F9C), 6: (0xDA56, 0xDABA)}
        for cs, ip in mz_far_pointers(raw, data, *ranges[module]):
            if module != 5 or cs != base + 0x307D:
                roots.append((cs, ip))

    if module == 5:
        # Microsoft C++ vector constructors, destructors and atexit callbacks.
        callees = {(base, ip) for ip in (0xC208, 0xC22E, 0xC35A)}
        roots.extend(mz_pushed_far_pointers(raw, data, callees))

    def indirect(cs, inst, add):
        # MAIN's C++ switches use a guarded, doubled AX index.
        if module != 5 or cs == base or inst.mnemonic != "jmp" or inst.op1.seg != "cs":
            return
        count = ax_switch_count(data, base, inst)
        if count is None:
            raise ValueError(f"Unknown MAIN switch at {cs:04x}:{inst.address:04x}")
        start = (cs - base) * 16 + (inst.op1.disp & 0xFFFF)
        for target in near_table(data, cs, start, count):
            add(*target)

    def replace(cs, inst):
        ip = inst.address
        # The shell intercepts graphics setup and teardown at INT 18h + 5.
        if module == 2 and ip == 0x18:
            writable_far(inst)
        if module == 3:
            # TF-DED switches between MOV AX,AX and ROL BL,1.
            if ip in (0x508, 0x50A):
                return opcode_variants(ip, (inst.raw, b"\xd0\xc3"), invalid="missing")
            if ip == 0x646:
                # Two initial NOPs, then one of four instructions from the driver.
                choices = [data[ip : ip + 2]]
                choices.extend(data[at : at + 2] for at in range(0x6E0, 0x6E8, 2))
                return opcode_variants(ip, choices, invalid="missing")
        if module == 5 and cs == base:
            # TF-SSC rewrites the INC destination and the indirect CALL slot.
            if ip in (0x5268, 0x6EB4):
                writable_disp16(inst)
            if ip == 0x2050:
                # INC DL or DEC DL selects the horizontal direction.
                return opcode_variants(ip, (inst.raw, b"\xfe\xca"), invalid="missing")
            if ip in range(0x6A18, 0x6A46, 15):
                # Both encodings of OR AL,DH occur, along with AND AL,DL.
                return opcode_variants(ip, (inst.raw, b"\x08\xf0", b"\x20\xd0"), invalid="missing")
        # int86 and int86x generate interrupt stubs on the stack.
        sites = {4: (0x21FD, 0x2287), 5: (0xC551, 0xC5DB), 6: (0x2575, 0x25FF)}
        if cs == base and inst.address in sites.get(module, ()):
            stack_interrupt(inst, 6)

    # The indirect CRT exit is followed by a relocated data segment word.
    exit_call = {4: 0xBC2, 5: 0xBDEA, 6: 0xF3A}
    noreturn = {(base, exit_call[module])} if module in exit_call else set()
    code, heads = discover(
        module, base, data, roots, indirect=indirect, replace=replace, noreturn_calls=noreturn
    )
    if module == 5:
        # TF-SSC writes through DS=CS and through a table of sprite segment operands.
        fields = {
            0x1D15,
            0x1D43,
            0x1DFA,
            0x1EA4,
            0x1EB5,
            0x1ED6,
            0x1EE8,
            0x1F5B,
            0x1F61,
            0x1FB9,
            0x1FC3,
            0x20C6,
            0x20C9,
            0x20CD,
            0x20D6,
            0x20FD,
            0x2111,
            0x2157,
            0x215C,
            0x224F,
            0x2254,
            0x4EF6,
            0x512B,
            0x512D,
            0x5134,
            0x5143,
            0x51C9,
            0x51EE,
            0x51FE,
            0x5254,
            0x52D6,
            0x5314,
            0x82C8,
            0x832E,
        }
        fields.update(word(data, at) for at in range(0x1E62, 0x1E72, 2))
        writes = {base * 16 + pos for pos in fields}
        for (cs, ip), inst in code.items():
            if cs == base and 0x1D14 <= ip <= 0x832C:
                patch_immediates(inst, writes, base * 16)
    return code, heads


def generate(game, out):
    inputs = [checked_file(game, name, HASHES) for name in HASHES]

    def translate(module, base, data):
        return analyze(module, base, data, inputs[module])

    generate_images(out, images(inputs), translate)
