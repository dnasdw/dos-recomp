"""Amaranth KH resident sound driver and Borland real-mode programs."""

from analyze import load_dos
from blocks16 import bx_switch_targets, discover, near_table, stack_interrupt

from common.dos import checked_file
from common.translate import generate_images

TARGET = "AmakhNative"
VERIFY_TARGETS = ()
HASHES = {
    "SFMDRV.COM": "a83797b8a186f747ee9b79c0987c4f498f3dfd7313b529fb5bee92d8a72e5d4a",
    "KH_INIT.EXE": "3aadd9107eeb60f1295c7f62f0113c7b8b106b86d04d4f38b1b09394ad44b870",
    "AMYA.EXE": "140b1039005b671a794cfb4978f7226c0c01c4d52f537b2ebb10d14fe7947fde",
    "KH_TERM.EXE": "504bf44ca9e507244e37c5fe361c0d556633211dced95f28be61de5304b80836",
}
ENTRY = ((0x200, 0x100), (0x859, 0x1B9C), (0x1DF1, 0x4197), (0x826, 0x1205))


def images(game):
    for module, name in enumerate(HASHES):
        base = 0x700 if module else 0x200
        data, ss, sp = load_dos(checked_file(game, name, HASHES), base,
                                entry=ENTRY[module], com=not module)
        if module == 1:
            # KH_INIT's processor probe uses AC and SMSW. Select a real-mode
            # 386 and resume at the original store to the resident TCB.
            data = data[:0x5592] + bytes.fromhex("b0 03 e9 81 00") + data[0x5597:]
        if module == 2:
            # Both title-menu branches retain a PUSH CS with no matching
            # near CALL. Each would shift main's RETF frame by one word.
            data = bytearray(data)
            data[0x31D] = data[0x35E] = 0x90
            data = bytes(data)
        yield module, base, data, ss, sp


def analyze(module, base, data):
    runtime, _ = ENTRY[module]
    roots = [ENTRY[module]]

    def table(cs, seg, offset, count):
        roots.extend(near_table(data, cs, (seg - base) * 16 + offset, count))

    # Borland startup, cleanup and stream callbacks.
    callbacks = (
        (0x10A, 0x158, 0x1AA1),
        (0x1EFB, 0x235B, 0x2541, 0x3F70, 0x3FB8),
        (0x44E7, 0x4AE3, 0x5AB1, 0x7137, 0x7567, 0x78D0, 0x7918),
        (0x14F7, 0x17E8, 0x1910, 0x2D4E),
    )
    roots.extend((runtime, ip) for ip in callbacks[module])
    if module == 0:
        table(base, base, 0x2012, 48)
        table(base, base, 0x3BA3, 3)
        table(base, base, 0x3CAE, 8)
        table(base, base, 0x3CBE, 16)
        table(base, base, 0x3CDE, 2)
    elif module == 1:
        table(0x823, 0x823, 0x95, 4)
    elif module == 2:
        # Sparse switches, combat handlers, episode callbacks and graphics.
        for cs, offset, count in (
            (0x147E, 0x6E7, 6), (0x1B76, 0x461, 6),
            (0x1C4F, 0x92, 4), (0x1C9C, 0x424, 4),
            (runtime, 0x386C, 16), (runtime, 0x2E53, 4),
            (runtime, 0x317A, 8), (runtime, 0x33B0, 16),
        ):
            table(cs, cs, offset, count)
        table(0x147E, 0x3D49, 0x6C, 36)
        table(0x10C0, 0x3CD9, 0x364, 2)
        table(0x1682, 0x3D75, 0xE, 23)
        table(runtime, 0x45A1, 0x146, 88)
        # Far dispatch pair at 26AD:0002, atexit, signal and PCM callbacks.
        roots.extend([(0x970, 0x284), (0x970, 0x2F5),
                      (0x700, 0x3A), (0x700, 0x59B), (0x700, 0x4BF),
                      (0x970, 0xC6), (0x147E, 0x58), (0x1600, 0x423), (0x1600, 0xCE)])
    else:
        roots.extend([(0x75A, 0x20D), (0x75A, 0xBE)])
        table(0x7B6, 0x7B6, 0x9C, 4)

    def indirect(cs, inst, add):
        for target in bx_switch_targets(data, base, cs, inst):
            add(*target)

    def replace(cs, inst):
        if (cs, inst.address) in ((0x1DF1, 0x5961), (0x826, 0x202B)):
            stack_interrupt(inst, -12)

    # CRT fatal errors call _exit immediately before a data word.
    exits = ((0x859, 0x1E1D), (0x1DF1, 0x4418), (0x826, 0x1486))
    return discover(module, base, data, roots, indirect=indirect, replace=replace,
                    noreturn_calls=exits)


def generate(game, out):
    # SETTCB copies 38h words to a zero-filled paragraph array. The old
    # INT 52h vector in the second dword is supplied by the host.
    raw = checked_file(game, "SETTCB.EXE", {
        "SETTCB.EXE": "965d14bf449e69b6c78fe1ee376f77b2b38eef9873f026758e4c31c6d9b48b88",
    })
    template = raw[0x80 + 0x222:0x80 + 0x292]
    (out / "tcb.h").write_text("static const uint8_t tcb[] = {" +
                                ", ".join(map(str, template)) + "};\n", encoding="ascii")
    generate_images(out, images(game), analyze)
