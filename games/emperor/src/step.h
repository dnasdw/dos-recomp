#pragma once
#include <stdint.h>
#define RECOMP_DOS32_VGA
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
