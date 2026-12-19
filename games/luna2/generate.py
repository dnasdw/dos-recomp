"""Static translation of the LUNA2 resident and Microsoft LINK overlays."""

from analyze import Analyzer, load_dos, place_mz_overlays, relocated_far_pointers
from blocks16 import bx_switch_targets, discover, near_tables, stack_interrupt
from decode16 import Operand, OpType
from step16 import host_far_call, msem87_probe, staged_emu87, static_bx_jump

from common.dos import checked_file
from common.translate import generate_images

TARGET = "Luna2Native"
VERIFY_TARGETS = ()
HASHES = {"LUNA2.EXE": "a0d63f7a5a47c05058c42b8a58baf97bcfcff6ab62d62632f2bc0cdd741b4723"}
BASE = 0x200
CRT = 0x2151
DGROUP = 0x3FEF
MATH = 0x8BF0
OVERLAY = 0x5200
EMU87_RETF = (0xC000, 8)
# Hardware-only blocks behind the MSEM87 coprocessor flag. Its no-x87
# probe always clears the flag, selecting the linked software routines.
DEAD_BLOCKS = {
    f"0 {CRT:04X}:{ip:04X}" for ip in (
        0x8DAF, 0x8DC6, 0x8DD6, 0x8E4F, 0x8E58, 0x92DC, 0x92E2, 0x92F7,
        0x9317, 0x931C, 0x932E, 0x9331, 0x935C, 0x9361, 0x9373, 0x9378,
    )
}


def prepare(game):
    raw = checked_file(game, "LUNA2.EXE", HASHES)
    image, ss, sp = load_dos(raw, BASE, entry=(CRT, 0x6F2D))
    ds = (DGROUP - BASE) * 16
    # LINK records fixup positions relative to the program load base.
    body, segments = place_mz_overlays(raw, BASE, image, OVERLAY, origin_seg=0x2A7F)
    if len(segments) != 13:
        raise ValueError("Expected 13 LINK overlays")
    body.extend(bytes((EMU87_RETF[0] - BASE) * 16 + EMU87_RETF[1] - len(body)))
    body.append(0xCB)
    roots = [(CRT, 0x48C6), (CRT, 0x499B), (CRT, 0x8934), (CRT, 0x631E), EMU87_RETF]
    # Include both CRT termination ranges, including the last vector restore.
    roots.extend(t for _, t in relocated_far_pointers(
        image, Analyzer(raw).relocation_sites(), ds, ds + 0xA94A
    ) if t[0] == CRT)
    roots.extend(near_tables(body, BASE, [
        (CRT, CRT, 0x62C, 9), (CRT, CRT, 0x133B, 5), (CRT, CRT, 0x1A9B, 4),
        (CRT, CRT, 0x58CC, 8),
    ]))
    roots.extend((CRT, ip) for ip in (0x499A, 0x3873, 0x388E, 0x3966, 0x397D))
    roots.extend([(CRT, 0x3738), (CRT, 0x7B92), (CRT, 0x7B9C),
                  (0x118B, 0xE605), (0x118B, 0xE6EA)])
    tables = [(0x20, 13), (0x874, 164), (0xC14, 4), (0xC31, 4)]
    roots.extend(near_tables(body, BASE, [(CRT, CRT, MATH + off, n) for off, n in tables]))
    roots.extend((CRT, MATH + ip) for ip in (0x3A, 0xCB0, 0xC39, 0xC1C, 0xE68, 0xE8C))
    return (0, BASE, image, ss, sp), bytes(body), roots, segments


def analyze(data, roots, segments):
    def indirect(cs, inst, add):
        if cs == CRT and inst.address >= MATH:
            return
        targets = bx_switch_targets(data, BASE, cs, inst)
        for target in targets:
            add(*target)
        if targets and cs >= OVERLAY:
            static_bx_jump(inst, targets, invalid="missing")

    def replace(cs, inst):
        # The LINK handler indexes a byte table with the inline selector.
        # Retain the original five bytes for the DOS comparison.
        if inst.overlay_num >= 0:
            number = data[(DGROUP - BASE) * 16 + 0xA97E + inst.overlay_num]
            if not 1 <= number <= len(segments) or inst.overlay_off >= segments[number - 1][1]:
                raise ValueError(f"Invalid overlay at {cs:04x}:{inst.address:04x}")
            inst.mnemonic = "call"
            inst.op1 = Operand(type=OpType.FAR, far_seg=segments[number - 1][0],
                               disp=inst.overlay_off)
        if cs == CRT and inst.address in (0x4780, 0x47D8, 0x4888, 0x48AD):
            return host_far_call(inst, "sound_driver")
        if cs == CRT and inst.address >= MATH:
            if inst.address == MATH + 0xF0:
                return msem87_probe(data, BASE, inst)
            if inst.fpu and not inst.emu87_int:
                return inst.length, "missing(cpu);"
        if cs >= OVERLAY and inst.emu87_operand_ip is not None:
            return staged_emu87(inst, *EMU87_RETF, interrupt="interrupt")
        if cs == CRT and inst.address == 0x8A77:
            stack_interrupt(inst, -9)
        if cs == CRT and inst.address == 0x8B9D:
            stack_interrupt(inst, -11)

    return discover(0, BASE, data, roots, indirect=indirect, replace=replace,
                    noreturn_calls={(CRT, 0x4997)}, emu87_ints=True)


def generate(game, out):
    image, data, roots, segments = prepare(game)
    generate_images(out, [image], lambda *_: analyze(data, roots, segments))
