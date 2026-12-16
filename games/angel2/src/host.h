#pragma once
#define RECOMP_MEM_HOOK
#include "cpu.h"

typedef struct {
    uint16_t base, ss, sp;
    unsigned size;
    const uint8_t *data;
    void (*step)(CPU *);
} Image;

extern const Image images[47];
void enter_overlay(CPU *);
void interrupt(CPU *, unsigned);
void far_slot(CPU *, unsigned);
void missing(CPU *);
void recomp_div0(const char *);
void port_out8(CPU *, uint16_t, uint8_t);
void port_out16(CPU *, uint16_t, uint16_t);
uint8_t port_in8(CPU *, uint16_t);
uint16_t port_in16(CPU *, uint16_t);
