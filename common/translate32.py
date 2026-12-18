"""Emit the DOS Ports paged dispatcher for a statically lifted LE program."""


def generate_flat(out, module, image, entry, stack, blocks, handlers, lifter, *, executable=None):
    executable = executable or f"{module.upper()}.EXE"
    print(
        f"{executable}: {len(blocks)} blocks, {sum(map(len, blocks.values()))} instructions",
        flush=True,
    )
    (out / "blocks.txt").write_text(
        "".join(f"{module} {a:08x}\n" for a in blocks), encoding="ascii"
    )
    pages = {}
    for n, (a, block) in enumerate(blocks.items()):
        pages.setdefault(a >> 12, []).append((n, a, block))
    with (out / "machine.h").open("w") as h:
        print(
            f"#define BLOCK_COUNT {len(blocks)}\n#define ENTRY {entry:#x}u\n#define STACK {stack:#x}u",
            file=h,
        )
        for p in pages:
            print(f"uint32_t page_{p:x}(uint32_t);", file=h)
    for chunk in sorted({p >> 2 for p in pages}):
        with (out / f"code_{chunk:x}.c").open("w") as f:
            print('#define RECOMP_GENERATED_CODE\n#include "step.h"', file=f)
            for p, group in pages.items():
                if p >> 2 != chunk:
                    continue
                print(
                    f"uint32_t page_{p:x}(uint32_t pc) {{ uint32_t next;\nswitch (pc) {{",
                    file=f,
                )
                for n, a, block in group:
                    print(f"case {a:#x}: {{ HIT({n});", file=f)
                    print(*lifter.lift(block), sep="\n", file=f)
                    print("}", file=f)
                print("default: return missing_pc(pc);\n}}", file=f)
    with (out / "image.c").open("w") as f:
        print('#include "step.h"\nconst uint8_t program[] = {', file=f)
        for i in range(0, len(image), 32):
            print(",".join(map(str, image[i : i + 32])) + ",", file=f)
        print("};\nconst uint32_t program_size = sizeof program;", file=f)
        print("uint32_t step(uint32_t pc) {\nswitch (pc >> 12) {", file=f)
        for p in pages:
            print(f"case {p:#x}: return page_{p:x}(pc);", file=f)
        print("default: return missing_pc(pc);\n}}", file=f)
        for a in sorted([entry, *handlers]):
            print(f"static void start_{a:x}(void) {{ run_guest({a:#x}u); }}", file=f)
        print("const recomp_dispatch_entry_t recomp_dispatch_table[] = {", file=f)
        for a in sorted([entry, *handlers]):
            print(f"{{ {a:#x}, start_{a:x} }},", file=f)
        print(
            "};\nconst uint32_t recomp_dispatch_count = sizeof recomp_dispatch_table / sizeof *recomp_dispatch_table;",
            file=f,
        )
