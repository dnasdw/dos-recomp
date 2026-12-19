#include "port.h"
#include "revision.h"
#include "step.h"
#include <stdarg.h>

int direction = 1, fpu_cmp = 1;
#ifdef DOS_COVERAGE
uint8_t hits[BLOCK_COUNT];
unsigned last_hit;
#endif

static uint32_t caller;

uint32_t missing_pc(uint32_t pc) {
    fail(GAME_EXE " missing %08x from %08x esp=%08x", pc, caller, g_esp);
    return 0;
}

// MK2 delays the spinning wheel with a counted loop.
// Limit wall-clock execution to the replay budget, without accumulating
// missed deadlines when file I/O or presentation takes longer.
static void pace(void) {
    static Uint64 deadline;
    if (dos32_virtual_clock) {
        dos32_advance(0.0004);
        return;
    }
    Uint64 now = SDL_GetTicksNS();
    deadline += 400000;
    if (deadline < now)
        deadline = now;
    if (deadline > now + 2000000)
        dos32_idle((deadline - now) * 1e-9);
    else
        dos32_advance(0);
}

void run_guest(uint32_t pc) {
    int df = direction, cmp = fpu_cmp;
    direction = 1;
    while (pc != RECOMP_RETADDR) {
        if (pc - 0xfff00000u < 4096) {
            uint32_t resume = MEM32(g_esp);
            recomp_lookup_manual(pc)();
            recomp_set_if(MEM32(g_esp) & 512);
            g_esp += 4;
            pc = resume;
            continue;
        }
        caller = g_cur_func;
        g_cur_func = pc;
        pc = step(pc);
        if (++g_backedges == 512) {
            g_backedges = 0;
            pace();
        }
    }
    direction = df;
    fpu_cmp = cmp;
}

static bool writable(const char *name) {
    return strlen(name) == 8 && !SDL_strncasecmp(name, "M3K2.S0", 7) &&
           name[7] >= '0' && name[7] <= '7';
}

int service(int n, dos32_regs *r) {
    if (n == 0x2f && !(r->eax & 65535)) // No DOS PRINT spooler.
        return 1;
    if (n == 0x66)
        return driver(r);
    if (n != 0x21)
        return 0;
    unsigned op = (r->eax >> 8) & 255;
    if (op == 0x3c || op == 0x3d || op == 0x41 || op == 0x5b || op == 0x43 || op == 0x4e) {
        const char *name = (const char *)dos32_mem(r->rm ? r->ds * 16 + (uint16_t)r->edx : r->edx);
        if (getenv("M3K2_LOG"))
            fprintf(stderr, "%08x %04x %s\n", g_cur_func, r->eax & 65535, name);
        if (name[0] && name[1] == ':')
            name += 2;
        if (*name == '\\')
            ++name;
        if (!strpbrk(name, ":/") && *name != '\\' && !strstr(name, "..")) {
            if (op == 0x3d && !writable(name))
                r->eax &= ~3u;
            if (op == 0x3d || op == 0x4e || op == 0x43 || writable(name))
                return 0;
        }
    } else if (op != 0x3b && op != 0x4b && op != 0x56) {
        return 0;
    }
    r->flags |= 1;
    r->eax = 5;
    return 1;
}

void fail(const char *format, ...) {
    va_list ap;
    va_start(ap, format);
    vfprintf(stderr, format, ap);
    va_end(ap);
    fputc('\n', stderr);
    exit(1);
}

SDL_IOStream *game_file(const char *name, const char *mode) {
    char path[1024];
    if (SDL_snprintf(path, sizeof path, "%s%s", SDL_GetBasePath(), name) >= (int)sizeof path)
        return NULL;
    return SDL_IOFromFile(path, mode);
}
