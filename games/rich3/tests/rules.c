// Exercise the signed long comparison used for prices and cash balances.
#include <stdio.h>
#include <string.h>
#include "host.h"

static uint8_t ram[MEM_SIZE];

int main(void) {
    const Image *game = &images[0];
    memcpy(ram + game->base * 16, game->data, game->size);
    unsigned left, right;
    while (scanf("%u %u", &left, &right) == 2) {
        CPU c;
        cpu_init(&c);
        c.mem = ram;
        c.cs = 0x2a7e;
        c.ip = 0x95;
        c.ss = c.ds = 0x3a35;
        c.sp = 0xf000;
        push16(&c, left >> 16);
        push16(&c, left);
        push16(&c, right >> 16);
        push16(&c, right);
        push16(&c, c.cs);
        push16(&c, 0xffff);
        for (int steps = 0; c.ip != 0xffff; steps++) {
            if (steps == 8)
                return 1;
            game->step(&c);
        }
        printf("%u %u\n", c.flags & (FLAG_SF | FLAG_OF | FLAG_ZF | FLAG_CF), c.sp);
    }
    return 0;
}
