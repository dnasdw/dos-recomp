"""Resident HIOSYS loader, game, opening, ending and VIS sequences."""

from analyze import load_dos
from blocks16 import discover, near_tables, writable_far, writable_rel16

from common.dos import checked_file
from common.translate import generate_images

TARGET = "Hio2Native"
VERIFY_TARGETS = ()
HASHES = {
    "HIOSYS.EXE": "d41471d3d1c5f3b88e893b771734f2c29e57b7f018dc5585e818e4e1d525c32f",
    "HIO.EXE": "44c1fc1b77a0bceb3b76f3bd06c41461b394e79d7650754cb021a76807e37a76",
    "OP_E.EXE": "aab35eb5035da75a537bd822787e2e02606f2d189f8f9fc356c9a30be0e62675",
    "ED_E.EXE": "2f64e3bced059959960a3874a2c06e902cd1bc208bf1bc9fd76bc4174d7cd455",
    "VIS.EXE": "e24ab0a6b62672a3df2a2a74086bb002782c284b21f7db0b4b0ff77a55b752cb",
}
# INT 8Eh loads the entire EXE at CS + (3309h >> 4) + 1, then skips
# its MZ header. VIS is read at 5000:0000 by INT B5h.
BASES = (0x200, 0x6B1, 0x551, 0x551, 0x5020)


def images(game):
    for module, name in enumerate(HASHES):
        raw = checked_file(game, name, HASHES)
        base = BASES[module]
        yield module, base, *load_dos(raw, base, entry=(base, 0))


def analyze(module, base, data):
    roots = [(base, 0)]
    tables = []
    stops = []
    if module == 0:
        # Keyboard, timer, EMS, font, sound, file and overlay services.
        roots.extend((base, ip) for ip in (
            0x25, 0x48A, 0x554, 0xE12, 0xE30, 0x17BD, 0x17D1, 0x1FE8, 0x20A6, 0x226D,
            0x2271, 0x2399, 0x240C, 0x2471, 0x31CE, 0x31CF, 0x31D4, 0x3285,
        ))
        tables = [(0xF1D, 8), (0x1806, 17), (0x1ADD, 8)]
        # Restore the saved stack and jump to the exit handler.
        stops = [(base, ip) for ip in (0x224A, 0x23C4, 0x23CE, 0x394C)]
    elif module == 1:
        # Timer and mouse callback. AI handler stored at CS:DEF5.
        roots.extend([(0x2586, 0x1CE), (0x2586, 0xFA)])
        roots.extend((base, ip) for ip in (0xDA55, 0xDB30, 0xDC4D))
        # Unit commands, ten sets of sixteen terrain actions, battle and AI.
        tables = [
            (0x358, 8), (0x10E5, 5), (0x1C3D, 160), (0x3D82, 10),
            (0x49EF, 4), (0x4D3B, 9), (0x4FAC, 8), (0x601C, 27), (0x6506, 16),
            (0x6C5D, 8), (0xA4F1, 8), (0xB0A8, 4), (0xB593, 4),
            (0xBDC2, 7), (0xC361, 16), (0xC80B, 4), (0xCBB7, 4),
            (0xD2C1, 4), (0xD9AD, 8), (0xE627, 7),
        ]
        # Renderer callbacks, menus, animation and title actions.
        cs = 0x16B1
        roots.extend([(cs, 0x4B), (cs, 0x4098), (cs, 0x4100)])
        roots.extend(near_tables(data, base, [(cs, cs, off, n) for off, n in (
            (0x1AFF, 4), (0x20EB, 13), (0x3EB3, 3), (0x527E, 4),
            (0x6AD3, 4), (0x745E, 4), (0x7A99, 9), (0x880D, 4), (0x9284, 16),
        )]))
    else:
        # Timer and escape continuations.
        timer, escape = {2: (0x806, 0x7D8), 3: (0x52B, 0x513), 4: (0xE14, 0x7C)}[module]
        roots.extend([(base, timer), (base, escape)])
        if module == 4:
            roots.append((base, 0x3735))  # INT 33h mouse callback
            tables = [(0x158F, 9)]
    roots.extend(near_tables(data, base, [(base, base, off, n) for off, n in tables]))

    def replace(cs, inst):
        if module == 1 and (cs, inst.address) in ((0x257A, 0x12), (0x16B1, 0x6C)):
            # External call to the separately translated VIS image.
            writable_far(inst)
        if module == 1 and (cs, inst.address) == (base, 0x4D1E):
            # The renderer selects one of nine routines through table 4D3B.
            writable_rel16(inst)

    # INT 8Eh loads a new overlay and abandons the caller's stack.
    return discover(module, base, data, roots, replace=replace,
                    noreturn_calls=stops, noreturn_ints={0x8E})


def generate(game, out):
    generate_images(out, images(game), analyze)
