// Check each compiled far jump against the DOS resolver in verify.py.
#include "host.h"
#include <stdio.h>

static uint8_t ram[MEM_SIZE];

int main(void) {
    CPU c;
    cpu_init(&c);
    c.mem = ram;
    for (int i = 1; i <= 904; ++i) {
        c.cs = 0x13bf;
        c.ip = i * 6;
        images[4].step(&c);
        printf("%u %u\n", c.cs, c.ip);
    }
    return 0;
}
