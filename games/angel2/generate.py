"""Angel II entry points, indirect calls and writable instruction slots."""

import re
import struct

from blocks16 import discover, near_table
from decode16 import OpType

from common.dos import dos_file, word
from common.translate import generate_images

from .extract import images

TARGET = "Angel2"
VERIFY_TARGETS = ("angel2_rules",)


# INT 33h always reports a mouse and the initial allocation query
# returns 98C3h paragraphs, above GO's 8A73h minimum. GO also fails the
# EMM signature check at F000:000A, so it cannot allocate or free EMS.
DEAD_BLOCKS = {
    f"1 0200:{ip}"
    for ip in (
        "008A 00BF 0724 0728 0739 0740 074D 0754 0790 0792 "
        "079A 079E 07A3 07BF 07C2 07D1 07E3 07E6 0806 0809 "
        "0812 0826 0839 083A 083D 0849 084D 0850 0853 0864 "
        "0867 086A 0871 0878 087B 088A 0896 08B6 08C3 08D0 "
        "08D7 08DA 08E9 08EE 08F7 08F8 0908 090D 0914 0917 "
        "092B 092D 0B40 0B43 0B52 0B55 0B56 0B65 0B6D 0B72 "
        "0B7A 0B81 0B87"
    ).split()
}

# GO:07FD sets every resource handle to FFFFh on this path. The same
# loader in each overlay branches directly to file I/O for that value.
EMS_LOADERS = {
    21: 0x2A94, 23: 0x3A32, 25: 0x3328, 27: 0x31F6, 29: 0xFDB2,
    33: 0x28C6, 35: 0x2736, 37: 0x30E8, 44: 0x213A, 46: 0x26D6,
}
DEAD_BLOCKS.update(
    f"{module} 0960:{start + offset:04X}"
    for module, start in EMS_LOADERS.items()
    for offset in (
        0, 7, 0x20, 0x4D, 0x64, 0x68, 0x6F, 0x8D, 0x96, 0x9D,
        0xA0, 0xA3, 0xA4, 0xB5, 0xB6, 0xBE, 0xC4, 0xCD, 0xD0, 0xEF,
    )
)
# The return address after CALL 0725h in overlay 46 has no other caller.
# 0725h loops via the unconditional JMP at 0734h and never returns.
DEAD_BLOCKS.add("46 0960:0430")


def seeds(module, data):
    if module == 0:
        yield 0x100
        yield word(data, 0x111)
        return
    yield 0
    if module == 1:
        return
    # Keyboard/timer vectors, their writable far-call slots and INT 33 callback.
    for m in re.finditer(rb"\xba(..)\x8c\xc8\x8e\xd8\xb0[\x08\x09]\xb4\x25", data, re.DOTALL):
        yield word(m[1], 0)
    for m in re.finditer(rb"\x8c\xc8\x8e\xc0\xba(..)(?:\xe8|\xb8\x0c\x00)", data, re.DOTALL):
        yield word(m[1], 0)
    for pos in re.finditer(rb"\xba(..)\xbb(..)\xb9(..)\xe8", data[:65536], re.DOTALL):
        if data[(pos.start() + 12 + word(data, pos.start() + 10)) & 65535 :][:3] == b"\xfa\x8b\xc4":
            yield from (word(group, 0) for group in pos.groups())
    # The sound watchdog can abandon its interrupt frame, restore the
    # main stack and jump to the address originally passed in CX.
    for pos in re.finditer(rb"\x8c\xc8\x8b\xd8\xb9(..)\xe8(..)", data[:65536], re.DOTALL):
        if data[(pos.end() + word(pos[2], 0)) & 65535 :][:3] == b"\xfa\x8b\xc4":
            yield word(pos[1], 0)
    yield data.index(bytes.fromhex("1e50535152065657559c")) + 2
    if module == 29:
        # Indirect battle actions: mov ax,[slot] / call ax.
        for match in re.finditer(rb"\xa1(..)\xff\xd0", data[:65536], re.DOTALL):
            for store in re.finditer(
                rb"\xc7\x06" + re.escape(match[1]) + b"(..)", data[:65536], re.DOTALL
            ):
                yield word(store[1], 0)


def analyze(module, base, data):
    heads = {(base, ip) for ip in seeds(module, data)}
    if module >= 21:
        ds = (word(data, data.index(b"\x8e\xd8") - 2) - base) * 16
        # The cursor renderer passes a near callback in BX.
        for pos in re.finditer(rb"\xbb(..)\xe8(..)", data[:65536], re.DOTALL):
            target = (pos.end() + word(pos[2], 0)) & 65535
            if (
                data[target : target + 2] == b"\x83\x3e"
                and data[target + 4 : target + 7] == b"\x59\x74\x01"
            ):
                heads.add((base, word(pos[1], 0)))
    if module == 29:
        # The large-model battle executable calls animation routines through
        # AX and through near pointers in multiple code segments. Offsets here
        # refer to this specific relocated image, verified by extract.py.
        for ip in (0x65CD, 0x6607, 0x65A5, 0x1DE):
            heads.add((base, ip))
        # The enemy AI also passes immediate action offsets to CALL AX / RETF
        # at 0960:CADE. Stage 26 uses CC3B, absent from both skill tables.
        for action in re.finditer(rb"\xb8(..)\x9a\xde\xca\x60\x09", data[:ds], re.DOTALL):
            heads.add((base, word(action[1], 0)))
        for offset, stride, seg in [
            (ds + 0x52A2, 6, base),
            (ds + 0xEE8, 10, base),
            (0x12570 + 0x1F1, 6, 0x1BB7),
            (0x12570 + 0x2EF, 6, 0x1BB7),
        ]:
            while word(data, offset) != 0xFFFF:
                heads.add((seg, word(data, offset + 2)))
                if stride == 10:
                    heads.add((0x1AA7, word(data, offset + 6)))
                offset += stride
        heads.update(near_table(data, base, ds + 0x806C, 17, stride=4))
        for seg, slot in [(0x19D0, 0x42C), (0x1CFD, 0x1F0B), (0x1CFD, 0x1F1A), (0x1AA7, 0xA79)]:
            for st in re.finditer(
                b"\xc7\x06" + re.escape(struct.pack("<H", slot)) + b"(..)", data[:ds], re.DOTALL
            ):
                heads.add((seg, word(st[1], 0)))
    if module >= 21:
        # DSP hardware probe and the streaming sample completion interrupt.
        init = re.search(
            rb"\xb8(..)\xe8..\x8c\xda\xb8..\xe8..\xb9\x01\x00\xb6\x45", data, re.DOTALL
        )
        probe = word(init[1], 0)
        pos = data.index(bytes.fromhex("1e5052b8"), init.start())
        assert (pos - probe) % 16 == 0
        sound = base + (pos - probe) // 16
        heads.update(((sound, probe), (sound, probe + 0x1D)))

    def indirect(cs, i, add):
        op = i.op1
        if op.type != OpType.MEM or op.base != "bx":
            return
        if op.seg == "cs" and i.mnemonic == "jmp" and i.address - op.disp == 0x8B:
            # OPL driver: five secondary and nineteen primary commands.
            start = (cs - base) * 16
            irq = data.index(bytes.fromhex("26c7062000"), start)
            add(cs, word(data, irq + 5))
            for target in near_table(data, cs, start + op.disp - 5 * 2, 24):
                add(*target)
        elif i.mnemonic == "call":
            for target in near_table(data, cs, ds + (op.disp & 65535), 8):
                add(*target)

    def replace(cs, i):
        ip = i.address
        if module == 1 and ip in (0x2F5, 0x313):
            # GO loads an already unpacked overlay at the second EXEC point.
            enter = " enter_overlay(cpu);" if ip == 0x313 else ""
            return i.length, f"cpu->ip={ip + i.length};{enter}"
        # The engine writes a CALL FAR over the reserved five NOPs.
        if (
            module >= 21
            and cs == base
            and data[ip : ip + 5] == b"\x90" * 5
            and data[ip + 5] != 0x90
            and b"\x2e\xa2" + struct.pack("<H", ip) in data[:65536]
        ):
            return 5, f"cpu->ip={ip + 5}; if(mem_read8(cpu,cpu->cs,{ip})==0x9a) far_slot(cpu,{ip + 1});"

    return discover(module, base, data, heads, indirect=indirect, replace=replace)


def patched_images(game):
    for module, base, data, ss, sp in images(game):
        if module == 0:
            play = data
        if module == 21:
            # Apply PLAY.COM's one-shot INT 21 fix before decoding the payload.
            pos = data.index(play[0x122:0x12A])
            data = data[:pos] + play[0x131:0x139] + data[pos + 8 :]
        yield module, base, data, ss, sp


def generate(game, out):
    generate_images(out, patched_images(game), analyze)


def package_assets(game, out):
    """Stage only known read-only resources, never the player's saves."""
    files = [
        "A",
        "B",
        "BK",
        "C",
        "CHA",
        "D",
        "DATA",
        "E",
        "M_00",
        "MAGIC",
        "MAP",
        "MUSIC",
        "NUM",
        "SAY",
        "UN",
        "Y_00",
    ]
    assets = {f"{name}.SWF": dos_file(game, f"{name}.SWF").read_bytes() for name in files}
    config = dos_file(game, "SET.TXT")
    assets["SET.TXT"] = config.read_bytes() if config.exists() else b"Y13\r\n\x1a"
    out.mkdir(exist_ok=True)
    for entry in out.iterdir():
        if entry.name not in assets or entry.is_symlink():
            raise ValueError(f"Unexpected file in package directory: {entry}")
    for name, data in assets.items():
        path = out / name
        if not path.exists() or path.read_bytes() != data:
            path.write_bytes(data)
