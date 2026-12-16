// Exercise MAIN's bounded random number routine in the actual game objects.
#include <stdio.h>
#include <string.h>
#include "host.h"

static uint8_t ram[MEM_SIZE];

int main(void) {
    const Image *main_image = &images[3];
    memcpy(ram + main_image->base * 16, main_image->data, main_image->size);
    unsigned seed, limit;
    while (scanf("%u %u", &seed, &limit) == 2) {
        CPU c;
        cpu_init(&c);
        c.mem = ram;
        c.cs = main_image->base;
        c.ip = 0x4dc4;
        c.ds = c.ss = 0x3d15;
        c.sp = 0xf000;
        c.ax = limit;
        mem_write32(&c, c.ds, 0xbd88, seed);
        push16(&c, c.cs);
        push16(&c, 0xffff);
        for (int steps = 0; c.ip != 0xffff; steps++) {
            if (steps == 64)
                return 1;
            main_image->step(&c);
        }
        printf("%u %u %u\n", c.ax, mem_read32(&c, c.ds, 0xbd88), c.sp);
    }
    return 0;
}
