"""Package pcrecomp blocks for the DOS Ports host and its sparse image table."""

from collections import defaultdict

from step16 import lift_blocks


def blocks(module, code, heads):
    try:
        yield from lift_blocks(code, heads, interrupt="interrupt")
    except ValueError as exc:
        raise ValueError(f"Module {module}: {exc}") from exc


def generate_images(out, images, analyze, *, movable=()):
    """Emit one translation unit per image and a sparse module table."""
    table = ['#include "host.h"']
    entries = []
    addresses = []
    for module, base, data, ss, sp in images:
        code, heads = analyze(module, base, data)
        chunks = defaultdict(list)
        for cs, ip, body in blocks(module, code, heads):
            chunks[cs, ip >> 11].extend(
                [f"case {ip}: {{ DOS_HIT({len(addresses)});", body, "return; }"]
            )
            addresses.append(f"{module} {cs:04X}:{ip:04X}\n")
        print(f"{module}: {len(code)} instructions, {len(heads)} blocks")
        lines = ['#include "host.h"']
        # Single-segment drivers can be allocated at a different paragraph on
        # each EXEC. Normalize only the page selector, never the guest CS.
        selector = "cpu->cs"
        if module in movable:
            if any(cs != base for cs, _ in chunks):
                raise ValueError(f"Module {module}: expected a single movable segment")
            selector = str(base)
        dispatch = [f"void step{module}(CPU *cpu) {{ switch (({selector}<<5)|(cpu->ip>>11)) {{"]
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
    (out / "blocks.txt").write_text("".join(addresses), encoding="ascii", newline="\n")
    table.extend([
        "#ifdef DOS_COVERAGE",
        f"uint8_t dos_hits[{len(addresses)}];",
        "const unsigned dos_hit_count = sizeof dos_hits;",
        "#endif",
    ])
    (out / "images.c").write_text(
        "\n".join(table + ["const Image images[]={", *entries, "};"]), newline="\n"
    )
