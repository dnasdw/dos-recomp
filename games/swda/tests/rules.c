// Run selected basic blocks from the same objects as SwdaNative.
// rules.py supplies a data segment and the buffer at 6000:0000 for each case.
#include <stdio.h>
#include <string.h>
#include "host.h"

static uint8_t ram[MEM_SIZE];

int main(int argc, char **argv) {
    if (argc != 3)
        return 1;
    FILE *in = fopen(argv[1], "rb"), *out = fopen(argv[2], "wb");
    if (!in || !out)
        return 1;
    uint16_t id;
    while (fread(&id, sizeof id, 1, in)) {
        uint16_t args[7];
        memset(ram, 0, sizeof ram);
        if (id >= IMAGE_COUNT || !fread(args, sizeof args, 1, in) ||
            !fread(ram + 0x30000, 0x8000, 1, in) || !fread(ram + 0x60000, 0x683, 1, in))
            return 2;
        const Image *im = &images[id];
        memcpy(ram + im->base * 16, im->data, im->size);
        CPU c;
        cpu_init(&c);
        c.mem = ram;
        c.cs = im->base;
        c.ip = args[0];
        c.ax = args[3];
        c.cx = args[4];
        c.dx = args[5];
        c.si = args[6];
        c.ds = 0x3000;
        c.es = 0x6000;
        c.ss = 0x5000;
        c.sp = 0x8000;
        // A near return pops just IP. The resident service pops the entire IRET frame.
        push16(&c, 0x202);
        push16(&c, c.cs);
        push16(&c, 0xffff);
        for (unsigned n = 0; c.cs != im->base || (c.ip != args[1] && c.ip != args[2]); n++) {
            if (n == 10000) {
                fprintf(stderr, "Stalled module %u at %04x:%04x\n", id, c.cs, c.ip);
                return 3;
            }
            im->step(&c);
        }
        uint16_t regs[] = {c.ip, c.ax, c.bx, c.cx, c.dx, c.si, c.di, c.bp, c.sp, c.ds, c.es, c.ss};
        if (!fwrite(regs, sizeof regs, 1, out) || !fwrite(ram + 0x30000, 0x8000, 1, out) ||
            !fwrite(ram + im->base * 16, 0x10000, 1, out))
            return 4;
    }
    fclose(in);
    return fclose(out) != 0;
}
