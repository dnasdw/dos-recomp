// Bind the actual generated pages to isolated registers and observable DOS services.
#include "step.h"

uint32_t g_eax, g_ebx, g_ecx, g_edx, g_esi, g_edi, g_ebp, g_esp;
uint16_t g_seg_cs, g_seg_ds, g_seg_es, g_seg_fs, g_seg_gs, g_seg_ss;
uint32_t g_es_base, g_fs_base, g_gs_base, g_cs_base, g_ds_base;
double g_st[8];
uint16_t g_fpu_cw;
int g_fp_top, direction, fpu_cmp;
ptrdiff_t g_mem_base;
uint8_t hits[BLOCK_COUNT];
unsigned last_hit;
static unsigned events, enabled;
static void event(uint32_t value) { events = events * 31 + value; }
void recomp_int(int n) { event(0x10000 + n); }
void recomp_cli(void) { enabled = 0; }
void recomp_sti(void) { enabled = 0x200; }
uint32_t recomp_get_if(void) { return enabled; }
void recomp_set_if(uint32_t on) { enabled = on ? 512 : 0; }
uint8_t recomp_in8(uint32_t port) {
    event(0x20000 + port);
    return 0x55;
}
void recomp_out8(uint32_t port, uint8_t v) {
    event(0x30000 + port);
    event(v);
}
void recomp_set_seg(int reg, uint32_t v) {
    uint16_t *seg[] = {&g_seg_es, &g_seg_cs, &g_seg_ss, &g_seg_ds, &g_seg_fs, &g_seg_gs};
    *seg[reg] = v;
}
uint32_t missing_pc(uint32_t pc) { return 0; }
void run_guest(uint32_t pc) { abort(); }
int dos32_selector_limit(uint16_t s, uint32_t *limit) {
    if (limit)
        *limit = 0xffffffff;
    return s == 16 || s == 8;
}

unsigned probe(uint8_t *mem, uint32_t *s) {
    g_mem_base = (ptrdiff_t)mem;
    uint32_t *regs[] = {&g_eax, &g_ebx, &g_ecx, &g_edx, &g_esi, &g_edi, &g_ebp, &g_esp};
    for (int i = 0; i < 8; ++i)
        *regs[i] = s[i];
    g_seg_cs = 8;
    g_seg_ds = g_seg_es = g_seg_ss = 16;
    g_seg_fs = g_seg_gs = 0;
    g_flag_k = FK_EFLAGS;
    g_flag_a = s[9];
    g_flag_b = 0;
    g_flag_cf = s[9] & 1;
    direction = 1;
    enabled = s[9] & 512;
    events = g_fp_top = 0;
    fpu_cmp = 1;
    g_fpu_cw = 0x37f;
    for (int i = 0; i < 8; ++i)
        g_st[i] = 1.0;
    last_hit = UINT32_MAX;
    s[8] = step(s[8]);
    for (int i = 0; i < 8; ++i)
        s[i] = *regs[i];
    s[9] = (recomp_eflags(g_flag_k, g_flag_a, g_flag_b, g_flag_cf, direction) & ~512u) | enabled;
    s[10] = events;
    return last_hit;
}
void recomp_out16(uint32_t port, uint16_t v) {
    event(0x40000 + port);
    event(v);
}
uint16_t recomp_in16(uint32_t port) {
    event(0x20000 + port);
    return 0x55;
}
uint32_t recomp_in32(uint32_t port) {
    event(0x20000 + port);
    return 0x55;
}
void recomp_out32(uint32_t port, uint32_t v) {
    event(0x60000 + port);
    event(v);
}

uint8_t screen_read(uint32_t a) { return MEM8(a); }
void screen_write(uint32_t a, uint8_t v) { MEM8(a) = v; }
void screen_out8(uint32_t p, uint8_t v) { recomp_out8(p, v); }
void screen_out16(uint32_t p, uint16_t v) { recomp_out16(p, v); }
void screen_copy(uint32_t d, uint32_t s, uint32_t n, uint32_t size, int df) {
    recomp_rep_movs(d, s, n, size, df);
}
