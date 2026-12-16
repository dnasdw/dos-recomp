// Exercise MAIN's text, random number and dice routines in the game objects.
#include <stdio.h>
#include <string.h>
#include "host.h"

static uint8_t ram[MEM_SIZE];

static int dice(const Image *image) {
    for (unsigned roll = 0; roll < 216; ++roll) {
        CPU c;
        cpu_init(&c);
        c.mem = ram;
        c.cs = 0x4006;
        c.ds = c.ss = 0x5a78;
        c.ip = 0x4e56; // Skip the animation and enter the three-die scoring code.
        c.sp = 0xf000;
        push16(&c, c.cs);
        push16(&c, 0xffff);
        push16(&c, 0);
        c.bp = c.sp;
        c.sp -= 0x14;
        push16(&c, 0); // Saved SI
        unsigned value = roll;
        for (int i = 0; i < 3; ++i, value /= 6)
            mem_write8(&c, c.ss, c.bp - 4 + i, value % 6);
        for (int steps = 0; c.ip != 0xffff; ++steps) {
            if (steps == 64)
                return 1;
            image->step(&c);
        }
        printf("%u %u %u %u %u\n", c.al, c.sp, mem_read8(&c, c.ss, 0xeff6),
               mem_read8(&c, c.ss, 0xeff7), mem_read8(&c, c.ss, 0xeff8));
    }
    return 0;
}

int main(int argc, char **argv) {
    const Image *main_image = &images[3];
    memcpy(ram + main_image->base * 16, main_image->data, main_image->size);
    if (argc == 2 && !strcmp(argv[1], "dice"))
        return dice(main_image);
    unsigned seed, input;
    while (scanf("%u %u", &seed, &input) == 2) {
        CPU c;
        cpu_init(&c);
        c.mem = ram;
        c.cs = main_image->base;
        c.ds = c.ss = 0x5a78;
        c.sp = 0xf000;
        mem_write32(&c, c.ds, 0xc6f4, seed);
        for (int i = 0; i < 2; ++i) {
            c.ip = i ? 0x5d19 : 0x6625;
            push16(&c, input);
            push16(&c, c.cs);
            push16(&c, 0xffff);
            for (int steps = 0; c.ip != 0xffff; ++steps) {
                if (steps == 64)
                    return 1;
                main_image->step(&c);
            }
            printf("%u %u ", c.ax, c.sp);
            c.sp += 2;
        }
        printf("%u\n", mem_read32(&c, c.ds, 0xc6f4));
    }
    return 0;
}
