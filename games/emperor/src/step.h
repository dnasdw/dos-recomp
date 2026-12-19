#pragma once
#include <stdint.h>
#include "recomp_types.h"
#include "machine.h"

extern unsigned last_hit;
extern int direction, fpu_cmp;
extern const uint8_t program[];
extern const uint32_t program_size;
extern uint8_t hits[BLOCK_COUNT];
uint32_t missing_pc(uint32_t pc);
int dos32_selector_limit(uint16_t selector, uint32_t *limit);
uint32_t step(uint32_t pc);
void run_guest(uint32_t pc);

#ifdef RECOMP_GENERATED_CODE
uint8_t screen_read(uint32_t address);
void screen_write(uint32_t address, uint8_t value);
void screen_out8(uint32_t port, uint8_t value);
void screen_out16(uint32_t port, uint16_t value);
void screen_copy(uint32_t dst, uint32_t src, uint32_t count, uint32_t size, int df);
#define recomp_out8 screen_out8
#define recomp_out16 screen_out16
#define recomp_rep_movs screen_copy
#define _df direction
#define _fpu_cmp fpu_cmp
#define _flag_a g_flag_a
#define _flag_b g_flag_b
#define _flag_k g_flag_k
#define _cf g_flag_cf
#ifdef DOS_COVERAGE
#define HIT(n) (hits[n] = 1, last_hit = n)
#else
#define HIT(n) ((void)0)
#endif
#endif
