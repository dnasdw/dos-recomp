// Exercise the compiled dispatcher in isolation. Device requests are recorded
// for comparison with DOS and never reach the filesystem or the real devices.
#include "host.h"
#include <setjmp.h>

static unsigned *events;
static int math_vectors;
static jmp_buf stop;

static void record(unsigned value) {
    // A VGA palette upload can issue 768 byte writes in one REP OUTSB.
    if (events[0] >= 2048)
        longjmp(stop, 2);
    events[++events[0]] = value;
}

void interrupt(CPU *c, unsigned n) {
    record(0x10000 | n);
    // Transfer control to the game's own MSEM87 handler.
    if (math_vectors && n >= 0x34 && n <= 0x3c)
        cpu_interrupt16(c, n, c->ip);
}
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
void xms(CPU *c) { record(0x60000); }
void enter_overlay(CPU *c) { record(0x70000); }
uint8_t retrace(void) { return port_in8(NULL, 0x3da); }
void far_slot(CPU *c, unsigned at) {
    push16(c, c->cs);
    push16(c, c->ip);
    c->ip = mem_read16(c, c->cs, at);
    c->cs = mem_read16(c, c->cs, at + 2);
}
int recomp_mem_read8(CPU *c, uint32_t addr, uint8_t *out) { return 0; }
int recomp_mem_write8(CPU *c, uint32_t addr, uint8_t value) { return 0; }
void missing(CPU *c) { longjmp(stop, 2); }
void recomp_div0(const char *message) { longjmp(stop, 1); }

int dos_step(unsigned module, unsigned index, uint32_t *state, uint8_t *ram, unsigned *log,
             int use_math) {
    CPU c;
    cpu_init(&c);
    c.mem = ram;
    uint32_t *wide[] = {&c.eax, &c.ebx, &c.ecx, &c.edx, &c.esi, &c.edi, &c.ebp, &c.esp};
    uint16_t *narrow[] = {&c.cs, &c.ds, &c.es, &c.ss, &c.fs, &c.gs, &c.ip, &c.flags};
    if (module >= IMAGE_COUNT || !images[module].step || index >= dos_hit_count)
        return -1;
    for (int i = 0; i < 8; ++i) {
        *wide[i] = state[i];
        *narrow[i] = (uint16_t)state[8+i];
    }
    events = log;
    math_vectors = use_math;
    events[0] = 0;
    dos_hits[index] = 0;
    switch (setjmp(stop)) {
    case 1: return 1;
    case 2: return 2;
    }
    images[module].step(&c);
    if (!dos_hits[index])
        return -1;
    for (int i = 0; i < 8; ++i) {
        state[i] = *wide[i];
        state[8+i] = *narrow[i];
    }
    return 0;
}

int dos_compare(const uint8_t *a, const uint8_t *b) {
    return memcmp(a, b, MEM_SIZE);
}
