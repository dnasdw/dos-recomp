"""Static basic-block driver for pcrecomp's DOS lifter."""

import re
import struct
from collections import defaultdict

import decode16 as x86
import lift16

from .extract import dos_file, images

TARGET = "Angel2"
VERIFY_TARGETS = ("angel2_rules",)

T = x86.OpType
RETURNS = ("ret", "retf", "iret")
FLOW = ("call", "call far", "jmp", "jmp far")
LOOPS = {
    "loop": "--cpu->cx",
    "loopz": "--cpu->cx && zf(cpu)",
    "loopnz": "--cpu->cx && !zf(cpu)",
    "jcxz": "!cpu->cx",
}


def word(data, pos):
    return struct.unpack_from("<H", data, pos)[0]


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


def discover(module, base, data):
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
        for k in range(17):
            heads.add((base, word(data, ds + 0x806C + 4 * k)))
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
    pending = list(heads)
    decoders = {}
    code = {}

    def add(cs, ip):
        if (cs, ip) not in heads:
            heads.add((cs, ip))
            pending.append((cs, ip))

    while pending:
        cs, ip = pending.pop()
        start = (cs - base) * 16
        if cs not in decoders:
            decoders[cs] = x86.Decoder(data[start : start + 65536])
        decoder = decoders[cs]
        while (cs, ip) not in code:
            decoder.pos = ip
            i = decoder.decode_one()
            if not i or i.mnemonic in ("db", "?"):
                raise ValueError((module, hex(cs), hex(ip), i))
            code[cs, ip] = i
            op, m = i.op1, i.mnemonic
            nxt = (ip + i.length) & 65535
            if module == 1 and ip in (0x2F5, 0x313):
                # Load already unpacked overlay at the corresponding EXEC point.
                add(cs, nxt)
                break
            if m in RETURNS:
                break
            if m in FLOW:
                if op.type == T.FAR:
                    add(op.far_seg, op.disp)
                elif op.type in (T.REL8, T.REL16):
                    add(cs, op.disp)
                else:
                    if op.type == T.MEM and op.base == "bx":
                        if op.seg == "cs" and m == "jmp":
                            # OPL driver: five secondary and nineteen primary commands.
                            table = start + op.disp
                            if ip - op.disp == 0x8B:
                                irq = data.index(bytes.fromhex("26c7062000"), start)
                                add(cs, word(data, irq + 5))
                                for k in range(-5, 19):
                                    add(cs, word(data, table + k * 2))
                        elif m == "call":
                            for k in range(8):
                                add(cs, word(data, ds + (op.disp & 65535) + k * 2))

                if m.startswith("call"):
                    add(cs, nxt)
                break
            if m.startswith("j") or m in LOOPS:
                add(cs, op.disp)
                add(cs, nxt)
                break
            if m == "int":
                if op.disp != 0x20 and data[start + ip - 3 : start + ip] != b"\xb8\x4c\x4c":
                    add(cs, nxt)
                break
            # The engine writes a CALL FAR over the reserved five NOPs.
            if (
                module >= 21
                and cs == base
                and data[ip : ip + 5] == b"\x90" * 5
                and data[ip + 5] != 0x90
                and b"\x2e\xa2" + struct.pack("<H", ip) in data[:65536]
            ):
                i.mnemonic = "slot"
                i.length = 5
                add(cs, ip + 5)
                break
            ip = nxt
    # Handwritten sprite routines store dimensions, masks and shift counts
    # in the following instructions. Read these operands from CS at run time.
    writes = {
        (seg, i.op1.disp & 65535)
        for (seg, _), i in code.items()
        if i.mnemonic == "mov" and i.op1.seg == "cs" and not i.op1.base and not i.op1.index
    }
    for (seg, ip), i in code.items():
        op = i.op2
        if op and op.type in (T.IMM8, T.IMM16):
            size = 1 if op.type == T.IMM8 else 2
            at = ip + i.length - size
            if (seg, at) in writes:
                i.op2 = x86.Operand(type=T.MEM, seg="cs", disp=at, size=size)
    return code, heads


def emit(i, module, cs, lift):
    m, op, ip = i.mnemonic, i.op1, i.address
    nxt = (ip + i.length) & 65535
    if module == 1 and ip == 0x2F5:
        return f"cpu->ip={nxt};"
    if module == 1 and ip == 0x313:
        return f"cpu->ip={nxt}; enter_overlay(cpu);"
    if m == "slot":
        return f"cpu->ip={nxt}; if(mem_read8(cpu,cpu->cs,{ip})==0x9a) far_slot(cpu,{ip + 1});"
    if m in RETURNS:
        line = "cpu->ip=pop16(cpu);"
        if m != "ret":
            line += "cpu->cs=pop16(cpu);"
        if m == "iret":
            line += "cpu->flags=pop16(cpu);"
        if op:
            line += f"cpu->sp+={op.disp};"
        return line
    if m == "int":
        return f"cpu->ip={nxt}; interrupt(cpu,{op.disp});"
    if m in FLOW:
        far = op.type == T.FAR or m.endswith("far")
        if op.type == T.FAR:
            target = str(op.disp)
            seg = str(op.far_seg)
        elif op.type in (T.REL8, T.REL16):
            target = str(op.disp)
        elif far:
            s, off = lift16._mem_addr(op)
            target = f"mem_read16(cpu,{s},{off})"
            seg = f"mem_read16(cpu,{s},({off})+2)"
        else:
            target = lift16._read(op)
        line = f"cpu->ip={target};"
        if m.startswith("call"):
            if far:
                line += "push16(cpu,cpu->cs);"
            line += f"push16(cpu,{nxt});"
        if far:
            line += f"cpu->cs={seg};"
        return line
    if m.startswith("j") or m in LOOPS:
        cond = LOOPS.get(m, f"cc_{m[1:]}(cpu)")
        return f"cpu->ip=({cond})?{op.disp}:{nxt};"
    lift.output = []
    lift.lift_instruction(i, 0)
    body = "\n".join(lift.output)
    if not body or any(tag in body for tag in ("UNHANDLED", "???", "TODO")):
        raise ValueError((module, hex(cs), hex(ip), i, body))
    if i.prefix:
        stop = ""
        if m.startswith(("scas", "cmps")):
            stop = "if (zf(cpu)) break;" if i.prefix == "repnz" else "if (!zf(cpu)) break;"
        body = "while(cpu->cx){--cpu->cx;\n" + body + "\n" + stop + "}"
    return body


def generate(game, out):
    table = ['#include "host.h"']
    entries = []
    for module, base, data, ss, sp in images(game):
        if module == 0:
            play = data
        if module == 21:
            # Apply PLAY.COM's one-shot INT 21 fix before decoding the payload.
            pos = data.index(play[0x122:0x12A])
            data = data[:pos] + play[0x131:0x139] + data[pos + 8 :]
        code, heads = discover(module, base, data)
        lift = lift16.Lifter()
        chunks = defaultdict(list)
        for cs, ip in sorted(heads):
            page = ip >> 11
            seq = [f"case {ip}: {{"]
            while True:
                ins = code[cs, ip]
                seq.append(emit(ins, module, cs, lift))
                ip = (ip + ins.length) & 65535
                m = ins.mnemonic
                if m in FLOW + RETURNS + ("slot", "int") or m.startswith("j") or m in LOOPS:
                    break
                if (cs, ip) in heads:
                    seq.append(f"cpu->ip={ip};")
                    break
            seq.append("return; }")
            chunks[cs, page].extend(seq)
        print(f"{module}: {len(code)} instructions, {len(heads)} blocks")
        lines = ['#include "host.h"']
        dispatch = [f"void step{module}(CPU *cpu) {{ switch ((cpu->cs<<5)|(cpu->ip>>11)) {{"]
        for (cs, page), body in chunks.items():
            fn = f"code_{cs:x}_{page}"
            lines += [
                f"static void {fn}(CPU *cpu) {{ switch(cpu->ip) {{",
                *body,
                "} missing(cpu); }",
            ]
            dispatch.append(f"case {cs * 32 + page}: return {fn}(cpu);")
        lines += dispatch + ["} missing(cpu); }"]
        (out / f"m{module}.c").write_text("\n".join(lines), newline="\n")
        table.append(f"void step{module}(CPU*);\nstatic const uint8_t data{module}[]={{")
        for k in range(0, len(data), 32):
            table.append(",".join(map(str, data[k : k + 32])) + ",")
        table.append("};")
        entries.append(
            f"[{module}]={{{base},{ss},{sp},sizeof(data{module}),data{module},step{module}}},"
        )
    (out / "images.c").write_text(
        "\n".join(table + ["const Image images[47]={", *entries, "};"]), newline="\n"
    )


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
