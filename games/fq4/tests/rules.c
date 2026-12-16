// Drive MAIN's shuffle-based RNG and run-length decoder from the game objects.
#include <stdio.h>
#include "host.h"

static uint8_t ram[MEM_SIZE];

int main(int argc, char **argv) {
    if (argc != 3)
        return 1;
    FILE *in = fopen(argv[1], "rb"), *out = fopen(argv[2], "wb");
    if (!in || !out)
        return 1;
    const Image *im = &images[2];
    uint16_t ip;
    while (fread(&ip, sizeof ip, 1, in)) {
        memset(ram, 0, sizeof ram);
        memcpy(ram + im->base * 16, im->data, im->size);
        CPU c;
        cpu_init(&c);
        c.mem = ram;
        c.cs = 0xa59;
        c.ss = im->ss;
        c.ds = 0x24ec;
        c.es = 0x6000;
        c.sp = im->sp;
        c.ip = ip;
        uint8_t *state = ram + c.ds * 16 + 0xda;
        uint8_t *table = ram + c.ss * 16 + 0x7600;
        if (ip == 0xcb33) {
            if (!fread(&c.cx, 2, 1, in) || !fread(state, 5, 1, in) || !fread(table, 256, 1, in))
                return 2;
        } else {
            c.ds = 0x5000;
            if (ip != 0xed06 || !fread(ram + 0x50000, 16, 1, in))
                return 2;
        }
        push16(&c, 0xffff);
        for (int steps = 0; c.ip != 0xffff; steps++) {
            if (steps == 1024)
                return 3;
            im->step(&c);
        }
        uint16_t regs[] = {c.cx, c.si, c.di, c.sp};
        if (!fwrite(regs, sizeof regs, 1, out))
            return 4;
        if (ip == 0xcb33) {
            if (!fwrite(state, 5, 1, out) || !fwrite(table, 256, 1, out))
                return 4;
        } else if (!fwrite(ram + 0x60000, 260, 1, out))
            return 4;
    }
    fclose(in);
    return fclose(out) != 0;
}
