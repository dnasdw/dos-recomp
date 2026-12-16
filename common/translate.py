"""Static basic-block driver for pcrecomp's DOS lifter."""

from collections import defaultdict

import decode16 as x86
import lift16

T = x86.OpType
RETURNS = ("ret", "retf", "iret")
FLOW = ("call", "call far", "jmp", "jmp far")
LOOPS = {
    "loop": "--cpu->cx",
    "loopz": "--cpu->cx && zf(cpu)",
    "loopnz": "--cpu->cx && !zf(cpu)",
    "jcxz": "!cpu->cx",
}


def discover(module, base, data, heads, *, indirect=None, replace=None):
    """Follow direct edges from CS:IP roots. Ports supply computed targets and patches."""
    heads = set(heads)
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
        if start < 0 or start + ip >= len(data):
            raise ValueError(f"Module {module}: out-of-image target {cs:04x}:{ip:04x}")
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
            if replace and (patch := replace(cs, i)):
                i.length, i.body = patch
                i.mnemonic = "patch"
                add(cs, ip + i.length)
                break
            if m in RETURNS:
                break
            if m in FLOW:
                if op.type == T.FAR:
                    add(op.far_seg, op.disp)
                elif op.type in (T.REL8, T.REL16):
                    add(cs, op.disp)
                elif indirect:
                    indirect(cs, i, add)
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
    if m == "patch":
        return i.body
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


def generate_images(out, images, analyze):
    """Emit one translation unit per image and a sparse module table."""
    table = ['#include "host.h"']
    entries = []
    for module, base, data, ss, sp in images:
        code, heads = analyze(module, base, data)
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
                if m in FLOW + RETURNS + ("patch", "int") or m.startswith("j") or m in LOOPS:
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
        "\n".join(table + ["const Image images[]={", *entries, "};"]), newline="\n"
    )
