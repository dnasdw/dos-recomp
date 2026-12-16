// Run TF-SSC's viewport setup and dirty-tile pass in the actual MAIN objects.
#include <stdio.h>
#include <string.h>
#include "host.h"

static uint8_t ram[MEM_SIZE];

static int call(CPU *c, uint16_t ip) {
    push16(c, c->cs);
    push16(c, 0xffff);
    c->ip = ip;
    for (int steps = 0; steps < 1024; ++steps) {
        images[5].step(c);
        if (c->ip == 0xffff)
            return 1;
    }
    return 0;
}

int main(void) {
    const Image *im = &images[5];
    unsigned x, y, width, height;
    while (scanf("%u %u %u %u", &x, &y, &width, &height) == 4) {
        CPU c;
        cpu_init(&c);
        c.mem = ram;
        c.cs = im->base;
        c.ss = c.ds = 0x8000;
        c.sp = 0xf000;
        memcpy(ram + c.cs * 16, im->data, im->size);
        push16(&c, 208);
        push16(&c, height);
        push16(&c, width);
        push16(&c, y);
        push16(&c, x);
        if (!call(&c, 0x1d50) || !call(&c, 0x1df0))
            return 1;
        printf("%u %u %u ", c.sp, mem_read16(&c, c.cs, 0x20c6), mem_read16(&c, c.cs, 0x20fd));
        for (int i = 0; i < 1200; ++i)
            printf("%02x", mem_read8(&c, c.cs, 0x16c2 + i));
        puts("");
    }
    return 0;
}
