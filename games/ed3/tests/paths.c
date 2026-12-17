// CPU-only tests. Compare device requests without touching files or devices.
#include "host.h"

static unsigned *events;
static int status;

static void record(unsigned value) {
    if (events[0] < 512)
        events[++events[0]] = value;
    else
        status = -1;
}

void interrupt(CPU *c, unsigned n) { record(0x10000 | n); }
uint8_t port_in8(CPU *c, uint16_t port) {
    record(0x20000 | port);
    return 0x5a;
}
uint16_t port_in16(CPU *c, uint16_t port) {
    record(0x30000 | port);
    return 0x5a5a;
}
void port_out8(CPU *c, uint16_t port, uint8_t value) {
    record(0x40000 | port);
    record(value);
}
void port_out16(CPU *c, uint16_t port, uint16_t value) {
    record(0x50000 | port);
    record(value);
}
int recomp_mem_read8(CPU *c, uint32_t addr, uint8_t *out) { return 0; }
int recomp_mem_write8(CPU *c, uint32_t addr, uint8_t v) { return 0; }
void missing(CPU *c) { status = -1; }
void recomp_div0(const char *message) { status = 1; }

// Keep the CPU layout private. All ED3 instructions have 16-bit operands or smaller.
int ed3_step(unsigned module, uint16_t *state, uint8_t *ram, unsigned *log) {
    CPU c;
    cpu_init(&c);
    c.mem = ram;
    uint16_t *regs[] = {&c.ax, &c.bx, &c.cx, &c.dx, &c.si, &c.di, &c.bp, &c.sp,
                        &c.cs, &c.ds, &c.es, &c.ss, &c.fs, &c.gs, &c.ip, &c.flags};
    if (module >= IMAGE_COUNT)
        return -1;
    for (int i = 0; i < 16; ++i)
        *regs[i] = state[i];
    events = log;
    events[0] = 0;
    status = 0;
    images[module].step(&c);
    for (int i = 0; i < 16; ++i)
        state[i] = *regs[i];
    return status;
}

int ed3_compare(const uint8_t *a, const uint8_t *b) {
    return memcmp(a, b, MEM_SIZE);
}
