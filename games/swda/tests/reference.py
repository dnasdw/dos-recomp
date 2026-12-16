"""Use the DOS renderer as the oracle for the first native frame."""

from io import BytesIO

from unicorn import UC_ARCH_X86, UC_HOOK_INTR, UC_MODE_16, Uc
from unicorn import x86_const as x

from common.dos import dos_file

from ..generate import images


def first_frame(game):
    _, base, image, ss, sp = next(row for row in images(game) if row[0] == 1)
    resource = BytesIO(dos_file(game, "MEO.RSK").read_bytes())
    u = Uc(UC_ARCH_X86, UC_MODE_16)
    u.mem_map(0, 0x100000)
    u.mem_write(base * 16, image)
    for reg, value in (("CS", base), ("SS", ss), ("SP", sp), ("ES", base - 16)):
        u.reg_write(getattr(x, "UC_X86_REG_" + reg), value)

    def interrupt(cpu, number, _):
        if number == 0x10:
            return
        ah = cpu.reg_read(x.UC_X86_REG_AH)
        if number != 0x21:
            raise RuntimeError(f"Unexpected DOS reference INT {number:02x}")
        cpu.reg_write(x.UC_X86_REG_EFLAGS, cpu.reg_read(x.UC_X86_REG_EFLAGS) & ~1)
        if ah == 0x48:
            cpu.reg_write(x.UC_X86_REG_AX, ss + sp // 16 + 1)
        elif ah == 0x19:
            cpu.reg_write(x.UC_X86_REG_AL, 2)
        elif ah == 0x3D:
            cpu.reg_write(x.UC_X86_REG_AX, 5)
        elif ah == 0x3F:
            data = resource.read(cpu.reg_read(x.UC_X86_REG_CX))
            if data:
                cpu.mem_write(
                    cpu.reg_read(x.UC_X86_REG_DS) * 16 + cpu.reg_read(x.UC_X86_REG_DX), data
                )
            cpu.reg_write(x.UC_X86_REG_AX, len(data))
        elif ah not in (0x4A, 0x35, 0x25, 0x3E):
            raise RuntimeError(f"Unexpected DOS reference service {ah:02x}")

    u.hook_add(UC_HOOK_INTR, interrupt)
    # Stop after MEO unpacks the sprites and draws the board, before INT 21h/2Ch.
    u.emu_start(base * 16, base * 16 + 0x98, count=2_000_000)
    if u.reg_read(x.UC_X86_REG_IP) != 0x98:
        raise RuntimeError("DOS renderer did not finish")
    palette = u.mem_read(u.reg_read(x.UC_X86_REG_DS) * 16 + 0x3C, 768)
    colors = [
        bytes([(v & 63) * 255 // 63 for v in palette[i : i + 3][::-1]] + [0])
        for i in range(0, len(palette), 3)
    ]
    return b"".join(colors[p] for p in u.mem_read(0xA0000, 320 * 200))
