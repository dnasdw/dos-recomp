// Console-only test driver. Link to the same object files as Angel2.exe.
// Each input record contains a stage and the two 50 x 50 byte maps.
#include <stdio.h>
#include <string.h>
#include "host.h"

static uint8_t ram[MEM_SIZE];

static int judge(uint16_t stage, uint16_t entry) {
    const Image *im = &images[29];
    CPU c;
    cpu_init(&c);
    c.mem = ram;
    memcpy(ram + im->base * 16, im->data, im->size);
    c.ds = 0x281a;
    c.ss = 0x4000;
    c.sp = 0x8000;
    c.cs = 0x1bb7;
    c.ip = entry;
    mem_write16(&c, c.ds, 0x2e77, stage);
    mem_write16(&c, c.ds, 0x22, 0x5000);
    mem_write16(&c, c.ds, 0x24, 0x5000 + 0xa0);
    push16(&c, 0x6000);
    push16(&c, 0);
    for (unsigned n = 0; n < 100000 && c.cs != 0x6000; ++n)
        im->step(&c);
    if (c.cs != 0x6000 || c.ip != 0 || c.sp != 0x8000)
        return -1;
    return c.dx;
}

int main(int argc, char **argv) {
    FILE *in = argc == 2 ? fopen(argv[1], "rb") : NULL;
    if (!in)
        return 1;
    uint16_t stage;
    while (fread(&stage, sizeof stage, 1, in)) {
        if (fread(ram + 0x50000, 1, 2500, in) != 2500 ||
            fread(ram + 0x50a00, 1, 2500, in) != 2500)
            return 2;
        int loss = judge(stage, 0x0c);
        int win = judge(stage, 0x13);
        printf("%u %d %d\n", stage, loss, win);
    }
    fclose(in);
    return 0;
}
