#pragma once
#define RECOMP_MEM_HOOK
#include "cpu.h"

#ifdef DOS_COVERAGE
extern uint8_t dos_hits[];
extern const unsigned dos_hit_count;
#define DOS_HIT(i) (dos_hits[i] = 1)
#else
#define DOS_HIT(i) ((void)0)
#endif

typedef struct {
    uint16_t base, ss, sp;
    unsigned size;
    const uint8_t *data;
    void (*step)(CPU *);
} Image;

#include "game.h"
extern const Image images[IMAGE_COUNT];
void interrupt(CPU *, unsigned);
void far_slot(CPU *, unsigned);
void missing(CPU *);
void recomp_div0(const char *);
void port_out8(CPU *, uint16_t, uint8_t);
void port_out16(CPU *, uint16_t, uint16_t);
uint8_t port_in8(CPU *, uint16_t);
uint16_t port_in16(CPU *, uint16_t);
