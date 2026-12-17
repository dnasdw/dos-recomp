// Exercise MAIN's stubs, calendar and unification test, plus GRP600C's brush selector.
#include "host.h"
#include <stdio.h>
#include <string.h>

static uint8_t ram[MEM_SIZE];

static int unification(CPU *c, const Image *image) {
    unsigned owner, flags;
    while (scanf("%u %u", &owner, &flags) == 2) {
        // Use the same city record fields as MAIN's ownership and status queries.
        for (int i = 0; i < 43; ++i) {
            if (i && scanf("%u %u", &owner, &flags) != 2)
                return 1;
            mem_write8(c, 0x4720, 87 * i + 23, owner);
            mem_write16(c, 0x4720, 87 * i + 83, flags);
        }
        c->cs = 0x1bde;
        c->ip = 0xc65e;
        c->sp = 0xf000;
        mem_write16(c, c->ss, c->sp, 0xffff);
        mem_write16(c, c->ss, c->sp + 2, c->cs);
        for (int j = 0; j < 4096 && c->ip != 0xffff; ++j)
            image->step(c);
        if (c->cs != 0x1bde || c->ip != 0xffff || c->sp != 0xf004)
            return 1;
        printf("%u\n", c->ax);
    }
    return 0;
}

int main(int argc, char **argv) {
    CPU c;
    cpu_init(&c);
    c.mem = ram;
    c.ss = c.ds = 0x5186;
    const Image *main_image = &images[4];
    memcpy(ram + main_image->base * 16, main_image->data, main_image->size);
    if (argc == 2 && !strcmp(argv[1], "--unification"))
        return unification(&c, main_image);
    for (int i = 1; i <= 507; ++i) {
        c.cs = 0x1a0b;
        c.ip = i * 6;
        main_image->step(&c);
        printf("%u %u\n", c.cs, c.ip);
    }
    for (unsigned month = 1; month <= 12; ++month) {
        c.sp = 0xf000;
        c.cs = 0x6c54; // Overlay 2, advance month through the first far call.
        c.ip = 0;
        mem_write16(&c, c.ds, 0x5c6, 189);
        mem_write8(&c, c.ds, 0x5c8, month);
        for (int j = 0; j < 4 && c.cs == 0x6c54; ++j)
            main_image->step(&c);
        if (c.cs != 0x1bde || c.ip != 0xe760)
            return 1;
        printf("%u %u %u\n", mem_read16(&c, c.ds, 0x5c6), mem_read8(&c, c.ds, 0x5c8),
               mem_read8(&c, c.ds, 0x5c9));
    }

    const Image *driver = &images[2];
    memcpy(ram + driver->base * 16, driver->data, driver->size);
    unsigned y;
    while (scanf("%u", &y) == 1) {
        c.cs = driver->base;
        c.ip = 0x383f;
        c.sp = 0xf000;
        c.ax = 8;
        c.bx = c.dx = y;
        c.cx = 23;
        mem_write8(&c, c.cs, 0xa6, 2);
        for (int j = 0; j < 32 && c.ip != 0x379c; ++j)
            driver->step(&c);
        if (c.ip != 0x379c)
            return 1;
        printf("%u %u %u\n", c.bx, c.si, c.di);
    }
    return 0;
}
