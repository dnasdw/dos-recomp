#pragma once
#include "host.h"

// FLAGS bit 1 always reads as set, including after arithmetic operations
// that rebuild the runtime's internal flag mask.
static inline void guest_vector(CPU *c, unsigned n, uint16_t resume) {
    push16(c, c->flags | 2);
    push16(c, c->cs);
    push16(c, resume);
    c->flags &= ~FLAG_IF;
    c->cs = mem_read16(c, 0, n * 4 + 2);
    c->ip = mem_read16(c, 0, n * 4);
}
