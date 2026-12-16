"""Translate the KOUKAI2 launcher, resident AdLib driver and DOS children."""

from analyze import load_com, load_mz, mz_far_pointers
from blocks16 import ax_switch_count, discover, near_table

from common.dos import checked_file
from common.translate import generate_images

TARGET = "Koukai2Native"
VERIFY_TARGETS = ("koukai2_rules",)
HASHES = {
    "KOUKAI2.COM": "4c63247444d074de1e7543290c8967b1aa6fec60a0780999395cc2b5cc5f90c6",
    "FMDRV.COM": "eec697595070ee6aae0fdd520e27e4e5849f5123584e1c3a99171f4b845418fe",
    "OPEN.EXE": "5a4da16f21bd1c32f9fb738fd3f1d025629631af81092dfa53061434140b56fc",
    "MAIN.EXE": "5854c3fc79c53e7cdb7c6ed70ed5eb01d251786a886060c6846d468453a499bc",
    "END.EXE": "0542680f5ec876fa6fde0007cb621d4237f5b7841930bf3f87a45159d089185e",
}
ENTRY = (0x100, 0x100, 0x2D1E, 0x3374, 0x6734)


def images(inputs):
    for module, raw in enumerate(inputs):
        if module < 2:
            load, base = load_com, (0x200, 0x300)[module]
        else:
            load, base = load_mz, 0x500
        data, ss, sp, cs, ip = load(raw, base)
        assert (cs, ip) == (base, ENTRY[module])
        yield module, base, data, ss, sp


def analyze(module, base, data, raw):
    roots = [(base, ENTRY[module])]
    if module == 0:
        # Critical error handler and the INT 65h service shared with END.
        roots.extend([(base, 0x2AB), (base, 0x2E7)])
        roots.extend(near_table(data, base, 0x216, 3))
    elif module == 1:
        # Resident calls, IRQ0, driver commands and MML dispatch.
        roots.extend((base, ip) for ip in (0x108, 0x10A, 0x10C, 0x10E, 0x1D0))
        for offset, count in ((0x245, 14), (0xB44, 21), (0xE8C, 21), (0x100C, 5)):
            roots.extend(near_table(data, base, offset, count))
    else:
        # DGROUP callback regions, excluding the CRT and direct far calls.
        callbacks = {
            2: (0xA192, 0xAC7A),
            3: (0x40BC8, 0x43A2E),
            4: (0x9BD0, 0x9BF0),
        }
        roots.extend(mz_far_pointers(raw, data, *callbacks[module]))
        # DOS break/error vectors, CRT exits, mouse, timer and decompression.
        entries = {
            2: (0x3792, 0x37F1, 0x2EE2, 0x2DE0),
            3: (0x3E70, 0x3ECF, 0x3538, 0x3436, 0x2FDC, 0x3F44, 0xE48, 0xE76, 0x5A43),
            4: (0x719C, 0x71FB, 0x68F8, 0x67F6, 0x4F50, 0x4F7E, 0x299B),
        }
        roots.extend((base, ip) for ip in entries[module])
        if module == 3:
            roots.append((base + 0x1FD9, 0x1B15))

    def indirect(cs, inst, add):
        op = inst.op1
        if inst.mnemonic != "jmp" or op.seg != "cs" or module < 2:
            return
        at = (cs - base) * 16 + inst.address
        start = (cs - base) * 16 + (op.disp & 0xFFFF)
        # Graphics and decompression tables precede their jumps. END
        # dispatches on even values from 0 through 14 without SHL.
        if start < at:
            count = {42: 5, 46: 5, 73: 6, 86: 6}.get(at - start)
        elif module == 4 and at == 0x26E:
            count = 8
        else:
            count = ax_switch_count(data, base, inst)
        if not count:
            raise ValueError(f"{module}: unknown switch at {cs:04x}:{inst.address:04x}")
        for target in near_table(data, cs, start, count):
            add(*target)

    # Each EXE calls the CRT exit routine indirectly just before inline data.
    exit_call = {2: 0x2E0F, 3: 0x3465, 4: 0x6825}
    noreturn = {(base, exit_call[module])} if module in exit_call else set()

    first = (0, 0, 0x70A, 0x6F1, 0x430A)[module]
    sites = {2: (0x2FE8, 0x3072), 3: (0x363E, 0x36C8), 4: (0x69FE, 0x6A88)}

    def replace(cs, inst):
        # Each of the four glyph planes rewrites OR AL,DH to AND AL,DL
        # for a clear foreground bit. The lifter handles the MOV immediate.
        ip = inst.address
        if first and cs == base and ip in range(first, first + 60, 15):
            assert data[ip : ip + 2] == b"\x0a\xc6"
            return 2, (
                f"if (mem_read16(cpu,cpu->cs,{ip})!=0xd020) cpu->al |= cpu->dh;"
                "else cpu->al &= cpu->dl;"
                f"flags_logic8(cpu,cpu->al); cpu->ip={ip + 2};"
            )
        # int86 and int86x build INT n / RETF on the stack. Lift the call
        # as a direct host interrupt with the original vector argument.
        if cs == base and inst.address in sites.get(module, ()):
            return inst.length, (
                f"cpu->ip={inst.address + inst.length};"
                "interrupt(cpu,mem_read8(cpu,cpu->ss,cpu->bp+6));"
            )

    return discover(
        module, base, data, roots, indirect=indirect, replace=replace, noreturn_calls=noreturn
    )


def generate(game, out):
    inputs = [checked_file(game, name, HASHES) for name in HASHES]

    def translate(module, base, data):
        return analyze(module, base, data, inputs[module])

    generate_images(out, images(inputs), translate)
